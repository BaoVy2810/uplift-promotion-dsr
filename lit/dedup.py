"""Build a private screening base from official search exports.

Input may be a ZIP or a directory. Outputs contain abstracts: keep them outside
the repository. Optional overrides use source,target,reason, where positions
are written as S15:1. Targets must precede sources in protocol order.
"""
from __future__ import annotations

import argparse
import io
import re
import unicodedata
import zipfile
from collections import defaultdict
from pathlib import Path

import pandas as pd

RUNS = [
    ("S15", "s15-q3-v1-lens.csv", "Lens"),
    ("S26", "s26-q2-v3-lens.csv", "Lens"),
    ("S43", "s43-q1-v4-lens.csv", "Lens"),
    ("S44", "s44-q1-v4-scopus.csv", "Scopus"),
    ("S45", "s45-q2-v3-scopus.csv", "Scopus"),
    ("S46", "s46-q3-v1-scopus.csv", "Scopus"),
    ("S47", "s47-q4-v3-scopus.csv", "Scopus"),
    ("S28", "s28-q4-v3-lens.csv", "Lens"),
    ("S52", "S52-Q1-AIS-v3-a.ris", "AIS"),
    ("S53", "S53-Q1-AIS-v3-a-T.ris", "AIS"),
    ("S54", "S54-Q1-AIS-v3-b.ris", "AIS"),
    ("S55", "S55-Q1-AIS-v3-c.ris", "AIS"),
    ("S56", "S56-Q2-AIS-v3.ris", "AIS"),
    ("S57", None, "AIS"),
    ("S58", "S58-Q3-AIS-v3-b.ris", "AIS"),
    ("S59", "S59-Q3-AIS-v3-c.ris", "AIS"),
    ("S60", "S60-Q4-AIS-v3.ris", "AIS"),
]


def norm_doi(value):
    s = re.sub(r"\s+", "", str(value).lower().strip())
    return re.sub(r"^(?:https?://(?:dx\.)?doi\.org/|doi:)", "", s)


def norm_title(value):
    s = unicodedata.normalize("NFKD", str(value).lower())
    s = "".join(c for c in s if not unicodedata.combining(c))
    return " ".join("".join(c if c.isalnum() else " " for c in s).split())


def parse(raw, source):
    if source != "AIS":
        df = pd.read_csv(io.BytesIO(raw), dtype=str, keep_default_na=False)
        cols = ["Title", "Publication Year" if source == "Lens" else "Year", "DOI", "Abstract"]
        if cols[0] not in df or cols[1] not in df:
            raise ValueError(f"Missing required columns: {cols[:2]}")
        return df.reindex(columns=cols, fill_value="").set_axis(
            ["title", "year", "doi", "abstract"], axis=1).to_dict("records")
    records, row = [], {}
    last_tag = None
    for line in raw.decode("utf-8-sig").splitlines():
        m = re.match(r"^([A-Z0-9]{2})  - ?(.*)$", line)
        if not m:
            if line.startswith("      ") and last_tag and row:
                row[last_tag] += " " + line.strip()
            continue
        tag, value = m.groups()
        if tag in {"TY", "ER"} and row:
            records.append(row)
            row = {}
        if tag != "ER":
            row[tag] = value
            last_tag = tag
        else:
            last_tag = None
    if row:
        records.append(row)
    return [dict(title=r.get("TI", r.get("T1", "")), year=r.get("PY", ""),
                 doi=r.get("DO", ""), abstract=r.get("AB", r.get("N2", "")))
            for r in records]


def main():
    p = argparse.ArgumentParser()
    p.add_argument("source", type=Path, help="Directory or ZIP of official exports")
    p.add_argument("output", type=Path, help="Private output directory outside Git")
    p.add_argument("--expected", type=Path, help="CSV with run_id,exported")
    p.add_argument("--overrides", type=Path, help="Reviewed CSV with source,target,reason")
    args = p.parse_args()
    root = next((x for x in Path(__file__).resolve().parents if (x / ".git").exists()), Path(__file__).resolve().parent)
    if args.output.resolve().is_relative_to(root):
        raise ValueError("Output must be outside the repository")
    if args.source.is_dir():
        files = defaultdict(list)
        for f in args.source.rglob("*"):
            if f.is_file():
                files[f.name.lower()].append(f)
        def read(name):
            hits = files[name.lower()]
            if len(hits) != 1:
                raise FileNotFoundError(f"Expected exactly one {name}; found {len(hits)}")
            return hits[0].read_bytes()
    else:
        archive = zipfile.ZipFile(args.source)
        files = defaultdict(list)
        for name in archive.namelist():
            files[Path(name).name.lower()].append(name)
        def read(name):
            hits = files[name.lower()]
            if len(hits) != 1:
                raise FileNotFoundError(f"Expected exactly one {name}; found {len(hits)}")
            return archive.read(hits[0])

    expected = {}
    if args.expected:
        e = pd.read_csv(args.expected, dtype={"run_id": str})
        if e.run_id.duplicated().any() or set(e.run_id) != {r[0] for r in RUNS}:
            raise ValueError("Expected counts must include exactly the 17 protocol runs")
        expected = dict(zip(e.run_id, e.exported.astype(int)))
    overrides = {}
    if args.overrides:
        o = pd.read_csv(args.overrides, dtype=str, keep_default_na=False)
        if o.source.duplicated().any() or (o.reason.str.strip() == "").any():
            raise ValueError("Overrides require unique sources and a reason")
        overrides = dict(zip(o.source, o.target))

    base, report, positions = [], [], {}
    doi_index, title_index = {}, defaultdict(set)
    review, used = [], set()
    for run, name, source in RUNS:
        rows = parse(read(name), source) if name else []
        if expected and len(rows) != expected[run]:
            raise ValueError(f"{run}: exported {len(rows)}, expected {expected[run]}")
        counts = dict(new=0, same=0, prior=0, pre=0)
        for order, row in enumerate(rows, 1):
            pos = f"{run}:{order}"
            match = re.search(r"\b(?:19|20)\d{2}\b", str(row["year"]))
            year = int(match.group()) if match else ""
            if run in {"S15", "S26", "S28"} and year and year < 2015:
                counts["pre"] += 1
                continue
            doi, title = norm_doi(row["doi"]), norm_title(row["title"])
            key = (title, year)
            idx = doi_index.get(doi) if doi else None
            if idx is None and title:
                candidates = title_index[key]
                eligible = {i for i in candidates if not doi or not base[i]["doi"]}
                if len(eligible) == 1:
                    idx = next(iter(eligible))
                elif len(eligible) > 1:
                    review.append(dict(source=pos, reason="ambiguous title/year",
                                       candidates=";".join(base[i]["record_id"] for i in sorted(eligible))))
            if pos in overrides:
                used.add(pos)
                target = overrides[pos]
                if target and target not in positions:
                    raise ValueError(f"Override target must precede {pos}: {target}")
                idx = positions[target] if target else None
            if idx is None:
                idx = len(base)
                base.append(dict(record_id=f"R{idx+1:05d}", first_run_id=run,
                                 source_order=order, title=row["title"], publication_year=year,
                                 doi=doi, abstract=row["abstract"], all_run_ids=run,
                                 source_positions=pos))
                counts["new"] += 1
            else:
                b = base[idx]
                counts["same" if b["first_run_id"] == run else "prior"] += 1
                b["source_positions"] += ";" + pos
                if run not in b["all_run_ids"].split(";"):
                    b["all_run_ids"] += ";" + run
                if not b["doi"] and doi:
                    b["doi"] = doi
            positions[pos] = idx
            if doi:
                if doi in doi_index and doi_index[doi] != idx:
                    raise ValueError(f"Conflicting DOI override at {pos}")
                doi_index[doi] = idx
            if title:
                title_index[key].add(idx)
        assert len(rows) - counts["pre"] == counts["new"] + counts["same"] + counts["prior"]
        report.append(dict(run_id=run, source=source, exported=len(rows), pre_2015=counts["pre"],
                           new_records=counts["new"], duplicate_same_run=counts["same"],
                           duplicate_prior_run=counts["prior"]))
    if used != set(overrides):
        raise ValueError(f"Unused overrides: {sorted(set(overrides) - used)}")
    titles = defaultdict(list)
    for b in base:
        titles[norm_title(b["title"])].append(b)
    for b in base:
        b["same_title_other_year_ids"] = ";".join(
            x["record_id"] for x in titles[norm_title(b["title"])]
            if x["publication_year"] != b["publication_year"] and norm_title(b["title"]))
    args.output.mkdir(parents=True, exist_ok=True)
    pd.DataFrame(base).to_csv(args.output / "screening_base.csv", index=False)
    pd.DataFrame(report).to_csv(args.output / "dedup_report.csv", index=False)
    pd.DataFrame(review, columns=["source", "reason", "candidates"]).to_csv(
        args.output / "dedup_review.csv", index=False)


if __name__ == "__main__":
    main()
