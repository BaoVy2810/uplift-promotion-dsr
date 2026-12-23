"""Build a reproducible screening base from the 17 official search exports."""

from __future__ import annotations

import argparse
import io
import re
import unicodedata
import zipfile
from pathlib import Path

import pandas as pd


# Order follows the Search Protocol: S15, S26, S43, Scopus, S28, then AIS.
RUNS = [
    ("S15", "s15-q3-v1-lens.csv", "Lens.org"),
    ("S26", "s26-q2-v3-lens.csv", "Lens.org"),
    ("S43", "s43-q1-v4-lens.csv", "Lens.org"),
    ("S44", "s44-q1-v4-scopus.csv", "Scopus"),
    ("S45", "s45-q2-v3-scopus.csv", "Scopus"),
    ("S46", "s46-q3-v1-scopus.csv", "Scopus"),
    ("S47", "s47-q4-v3-scopus.csv", "Scopus"),
    ("S28", "s28-q4-v3-lens.csv", "Lens.org"),
    ("S52", "S52-Q1-AIS-v3-a.ris", "AIS"),
    ("S53", "S53-Q1-AIS-v3-a-T.ris", "AIS"),
    ("S54", "S54-Q1-AIS-v3-b.ris", "AIS"),
    ("S55", "S55-Q1-AIS-v3-c.ris", "AIS"),
    ("S56", "S56-Q2-AIS-v3.ris", "AIS"),
    ("S57", None, "AIS"),  # Search_log records 0 exported records.
    ("S58", "S58-Q3-AIS-v3-b.ris", "AIS"),
    ("S59", "S59-Q3-AIS-v3-c.ris", "AIS"),
    ("S60", "S60-Q4-AIS-v3.ris", "AIS"),
]
PRE_2015_RUNS = {"S15", "S26", "S28"}


def normalize_doi(value: object) -> str:
    doi = str(value or "").strip().lower()
    doi = re.sub(r"^(https?://(dx\.)?doi\.org/|doi:\s*)", "", doi)
    doi = re.sub(r"\s+", "", doi)
    return "" if doi in {"nan", "none", "null", "n/a"} else doi


def normalize_title(value: object) -> str:
    title = unicodedata.normalize("NFKD", str(value or "").lower())
    title = "".join(c for c in title if not unicodedata.combining(c))
    return re.sub(r"\s+", " ", re.sub(r"[^a-z0-9]+", " ", title)).strip()


def read_ris(raw: bytes) -> list[dict]:
    records, record = [], {}
    for line in raw.decode("utf-8-sig", errors="replace").splitlines():
        match = re.match(r"^([A-Z0-9]{2})  - (.*)$", line)
        if match and match.group(1) == "TY" and record:
            records.append(record)
            record = {}
        if match:
            tag, value = match.groups()
            record[tag] = f"{record[tag]} {value}".strip() if tag in record else value
        elif line.startswith("      ") and record:
            tag = next(reversed(record), None)
            if tag:
                record[tag] += " " + line.strip()
    if record:
        records.append(record)
    return [{"title": r.get("TI", r.get("T1", "")), "year": r.get("PY", ""),
             "doi": r.get("DO", ""), "abstract": r.get("AB", r.get("N2", ""))}
            for r in records]


def read_run(archive: zipfile.ZipFile, member: str, source: str) -> pd.DataFrame:
    raw = archive.read(member)
    if member.lower().endswith(".ris"):
        return pd.DataFrame(read_ris(raw))
    df = pd.read_csv(io.BytesIO(raw), dtype=str, keep_default_na=False)
    year_col = "Publication Year" if source == "Lens.org" else "Year"
    return pd.DataFrame({"title": df.get("Title", ""), "year": df.get(year_col, ""),
                         "doi": df.get("DOI", ""), "abstract": df.get("Abstract", "")})


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("archive", type=Path, help="ZIP containing the original CSV/RIS exports")
    parser.add_argument("output_dir", type=Path, help="Directory outside the Git repository")
    args = parser.parse_args()
    args.output_dir.mkdir(parents=True, exist_ok=True)
    unique, report, key_to_id, by_id = [], [], {}, {}
    with zipfile.ZipFile(args.archive) as archive:
        members = set(archive.namelist())
        for run_id, member, source in RUNS:
            frame = pd.DataFrame() if member is None else read_run(archive, member, source)
            if member and member not in members:
                raise FileNotFoundError(f"Missing export in ZIP: {member}")
            frame = frame.fillna("")
            counts = {"new": 0, "same_run": 0, "prior_run": 0, "pre2015": 0}
            for order, row in enumerate(frame.to_dict("records"), 1):
                year_text = str(row.get("year", "")).strip()
                year_match = re.search(r"\b(19|20)\d{2}\b", year_text)
                year = int(year_match.group()) if year_match else ""
                if run_id in PRE_2015_RUNS and year and year < 2015:
                    counts["pre2015"] += 1
                    continue
                title, doi = str(row.get("title", "")).strip(), normalize_doi(row.get("doi", ""))
                title_key = normalize_title(title)
                key = (("doi", doi) if doi else ("title_year", title_key, year)
                       if title_key else ("no_key", run_id, order))
                if key not in key_to_id:
                    record_id = f"R{len(unique) + 1:05d}"
                    key_to_id[key] = record_id
                    base = {"record_id": record_id, "first_run_id": run_id,
                                   "source_order": order, "title": title, "publication_year": year,
                                   "doi": doi, "abstract": str(row.get("abstract", "")).strip(),
                                   "all_run_ids": run_id, "source_positions": f"{run_id}:{order}",
                                   "_title_key": title_key}
                    unique.append(base)
                    by_id[record_id] = base
                    counts["new"] += 1
                else:
                    base = by_id[key_to_id[key]]
                    if run_id not in base["all_run_ids"].split(";"):
                        base["all_run_ids"] += ";" + run_id
                    base["source_positions"] += f";{run_id}:{order}"
                    counts["same_run" if base["first_run_id"] == run_id else "prior_run"] += 1
            exported = len(frame)
            if exported - counts["pre2015"] != counts["new"] + counts["same_run"] + counts["prior_run"]:
                raise AssertionError(f"Reconciliation failed for {run_id}")
            report.append({"run_id": run_id, "source": source, "exported": exported,
                           "pre_2015": counts["pre2015"], "new_records": counts["new"],
                           "duplicate_same_run": counts["same_run"],
                           "duplicate_prior_run": counts["prior_run"]})
    by_title = {}
    for item in unique:
        if item["_title_key"]:
            by_title.setdefault(item["_title_key"], []).append(item)
    for item in unique:
        same_title = by_title.get(item["_title_key"], [])
        item["same_title_other_year_ids"] = ";".join(x["record_id"] for x in same_title
            if x["record_id"] != item["record_id"] and x["publication_year"] != item["publication_year"])
        item["doi_missing_title_match_ids"] = ";".join(x["record_id"] for x in same_title
            if x["record_id"] != item["record_id"] and bool(x["doi"]) != bool(item["doi"])
            and x["publication_year"] == item["publication_year"])
        item.pop("_title_key")
    pd.DataFrame(unique).to_csv(args.output_dir / "screening_base.csv", index=False)
    pd.DataFrame(report).to_csv(args.output_dir / "dedup_report.csv", index=False)


if __name__ == "__main__":
    main()
