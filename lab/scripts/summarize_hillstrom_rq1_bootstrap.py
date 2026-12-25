"""Join the official Hillstrom RQ1 bootstrap with selected counts and point estimates.

Reads the two official CSV files and writes a derived table; no model is
retrained and the official files are not modified.
"""

from __future__ import annotations

from pathlib import Path

import pandas as pd

KEYS = ["pair", "budget", "contact_cost", "discount"]
METRICS = ["conversion_profit", "incremental_spend"]
REFERENCE = "response_baseline"


def build_summary(bootstrap: pd.DataFrame, metrics: pd.DataFrame) -> pd.DataFrame:
    long = metrics.melt(
        id_vars=[*KEYS, "policy", "n_selected"], value_vars=METRICS,
        var_name="outcome", value_name="estimate",
    )
    reference = long[long["policy"] == REFERENCE].drop(columns="policy").rename(
        columns={"n_selected": "n_selected_reference", "estimate": "reference_estimate"}
    )
    merged = bootstrap.merge(
        long, on=[*KEYS, "policy", "outcome"], how="left", validate="one_to_one"
    ).merge(reference, on=[*KEYS, "outcome"], how="left", validate="many_to_one")
    if merged[["estimate", "reference_estimate"]].isna().any().any():
        raise ValueError("Some bootstrap rows have no matching policy metrics.")
    merged["difference_point"] = merged["estimate"] - merged["reference_estimate"]
    return merged.rename(columns={"difference_mean": "difference_bootstrap_mean"})[[
        "pair", "policy", "reference_policy", "outcome", "budget", "contact_cost",
        "discount", "n_selected", "n_selected_reference", "difference_point",
        "difference_bootstrap_mean", "ci95_lower", "ci95_upper", "bootstrap_reps",
    ]]


def main() -> None:
    tables = Path(__file__).resolve().parents[1] / "reports/tables/hillstrom_modeling"
    summary = build_summary(
        pd.read_csv(tables / "hillstrom_rq1_paired_bootstrap.csv"),
        pd.read_csv(tables / "hillstrom_rq1_policy_metrics.csv"),
    )
    out = tables / "hillstrom_rq1_bootstrap_summary.csv"
    summary.to_csv(out, index=False)
    print(f"{len(summary)} rows -> {out}")


if __name__ == "__main__":
    main()
