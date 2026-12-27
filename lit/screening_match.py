"""Compare a private screening workbook with the generated base in both directions."""
import argparse
from collections import defaultdict
from pathlib import Path

import pandas as pd

from dedup import norm_doi, norm_title


def main():
    p = argparse.ArgumentParser()
    p.add_argument("base", type=Path)
    p.add_argument("workbook", type=Path)
    p.add_argument("output", type=Path)
    args = p.parse_args()
    root = next((x for x in Path(__file__).resolve().parents if (x / ".git").exists()), None)
    if root and args.output.resolve().is_relative_to(root):
        raise ValueError("Output must be outside the repository")
    base = pd.read_csv(args.base, dtype=str, keep_default_na=False)
    sheet = pd.read_excel(args.workbook, sheet_name="Screening", header=None,
                          skiprows=4, dtype=str, keep_default_na=False)
    doi, title = defaultdict(set), defaultdict(set)
    for i, row in base.iterrows():
        if row.doi:
            doi[norm_doi(row.doi)].add(i)
        if row.title:
            title[norm_title(row.title)].add(i)
    matches, covered = [], set()
    for i, row in sheet.iterrows():
        if not row[4] or row[1] != "Cơ sở dữ liệu":
            continue
        d, t = norm_doi(row[5]), norm_title(row[4])
        candidates = doi.get(d, set()) if d else set()
        method = "doi"
        if not candidates:
            candidates = title.get(t, set()) if t else set()
            if d:
                candidates = {j for j in candidates if not base.loc[j, "doi"]
                              or norm_doi(base.loc[j, "doi"]) == d}
            method = "title"
        if len(candidates) == 1:
            idx = next(iter(candidates))
            covered.add(idx)
            rid = base.loc[idx, "record_id"]
            status = "matched"
        else:
            rid, status = "", "ambiguous" if candidates else "unmatched"
        matches.append(dict(excel_row=i+5, title=row[4], base_id=rid,
                            method=method if status == "matched" else "", status=status))
    args.output.mkdir(parents=True, exist_ok=True)
    pd.DataFrame(matches).to_csv(args.output / "screening_to_base.csv", index=False)
    base.loc[~base.index.isin(covered)].to_csv(args.output / "base_not_in_screening.csv", index=False)
    print(f"Screening rows: {len(matches)}; matched base records: {len(covered)}; "
          f"base records without match: {len(base)-len(covered)}")


if __name__ == "__main__":
    main()
