"""
Pipeline EDA tái lập cho X5 RetailHero và Criteo.
Notebook chỉ gọi các hàm này; không huấn luyện mô hình uplift.
"""

from __future__ import annotations

from pathlib import Path
from typing import Optional

import pandas as pd
import numpy as np

from uplift_lab.data import (
    criteo_feature_columns,
    ensure_criteo_parquet,
    load_criteo_frame,
    split_data_stratified,
)
from uplift_lab.eda import (
    add_quantile_bins,
    group_distribution,
    heterogeneity_bundle,
    numeric_smd_table,
    outcomes_by_group,
    pairwise_ate,
    plot_forest,
    plot_outcome_rates,
    plot_rfm_baseline_and_ate,
    plot_smd_bars,
    prepare_report_dirs,
    save_table,
    summarize_feature_ties,
)
from uplift_lab.evaluate import calculate_ate, calculate_subgroup_ate, check_randomization_balance
from uplift_lab.evaluate import test_treatment_interaction
from uplift_lab.data import load_hillstrom_data
from uplift_lab.features import build_x5_analysis_frame, x5_categorical_features, x5_numeric_features


def run_hillstrom_heterogeneity(
    df: pd.DataFrame,
    subgroup_cols: tuple[str, ...] = (
        "mens", "womens", "newbie", "channel", "zip_code", "history_segment"
    ),
    outcome_cols: tuple[str, ...] = ("visit", "conversion"),
) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Phân tích dị biệt Hillstrom cho cả cặp email nam/nữ và đối chứng.

    Đây là phân tích thăm dò; không dùng p-value nhóm con để chọn biến hoặc cặp.
    """
    subgroup_rows = []
    interaction_rows = []
    for treatment_group in ("men", "women"):
        t_mask = df["group"] == treatment_group
        c_mask = df["group"] == "control"
        pair_name = f"{treatment_group} vs control"
        pair_df = df.loc[t_mask | c_mask].copy()
        pair_df["treatment_binary"] = (pair_df["group"] == treatment_group).astype(int)

        for outcome in outcome_cols:
            for feature in subgroup_cols:
                if feature not in pair_df.columns:
                    continue
                part = calculate_subgroup_ate(
                    pair_df,
                    treatment_mask=pair_df["treatment_binary"] == 1,
                    control_mask=pair_df["treatment_binary"] == 0,
                    subgroup_col=feature,
                    outcome_col=outcome,
                )
                if not part.empty:
                    part["pair"] = pair_name
                    part["outcome"] = outcome
                    subgroup_rows.append(part)

                interaction = test_treatment_interaction(
                    pair_df,
                    treatment_col="treatment_binary",
                    feature_col=feature,
                    outcome_col=outcome,
                    is_categorical=True,
                )
                if not interaction.empty:
                    interaction = interaction.copy()
                    interaction["pair"] = pair_name
                    interaction["outcome"] = outcome
                    interaction["variable"] = feature
                    interaction_rows.append(interaction)

    sub = pd.concat(subgroup_rows, ignore_index=True) if subgroup_rows else pd.DataFrame()
    interactions = (
        pd.concat(interaction_rows, ignore_index=True) if interaction_rows else pd.DataFrame()
    )
    return sub, interactions


def run_hillstrom_eda(root: Optional[Path] = None, data_home: Optional[Path] = None) -> dict:
    """Nạp Hillstrom qua uplift_lab và xuất các bảng EDA dùng chung."""
    root = project_root_from(root)
    fig_dir, tab_dir = prepare_report_dirs(root, "hillstrom_eda")
    df = load_hillstrom_data(data_home=data_home)

    save_table(group_distribution(df), tab_dir / "hillstrom_group_distribution.csv")
    pairs = []
    for treatment_group in ("men", "women"):
        pair_df = df.loc[df["group"].isin((treatment_group, "control"))].copy()
        pair_df["pair_group"] = pair_df["group"]
        smd = numeric_smd_table(
            pair_df,
            ["recency", "history", "mens", "womens", "newbie"],
            treatment_value=treatment_group,
            control_value="control",
            group_col="pair_group",
        )
        smd["pair"] = f"{treatment_group} vs control"
        pairs.append(smd)
        plot_smd_bars(
            smd,
            fig_dir / f"hillstrom_{treatment_group}_smd.png",
            f"Hillstrom: |SMD| ({treatment_group} vs control)",
        )
    save_table(pd.concat(pairs, ignore_index=True), tab_dir / "hillstrom_smd.csv")

    balance_rows = []
    for treatment_group in ("men", "women"):
        pair_df = df.loc[df["group"].isin((treatment_group, "control"))].copy()
        pair_df["pair_group"] = pair_df["group"]
        result = check_randomization_balance(
            pair_df,
            "pair_group",
            ["recency", "history"],
            ["mens", "womens", "newbie", "history_segment", "zip_code", "channel"],
        )
        result["pair"] = f"{treatment_group} vs control"
        balance_rows.append(result)
    save_table(pd.concat(balance_rows, ignore_index=True), tab_dir / "hillstrom_balance_tests.csv")

    outcomes = outcomes_by_group(df, ("visit", "conversion", "spend"))
    save_table(outcomes, tab_dir / "hillstrom_outcomes_by_group.csv")
    for outcome in ("visit", "conversion", "spend"):
        plot_outcome_rates(
            outcomes,
            outcome,
            fig_dir / f"hillstrom_{outcome}_by_group.png",
            f"Hillstrom: {outcome} theo nhóm, KTC 95%",
        )
    ate_rows = []
    for treatment_group in ("men", "women"):
        pair_df = df.loc[df["group"].isin((treatment_group, "control"))].copy()
        pair_df["pair_group"] = pair_df["group"]
        result = pairwise_ate(
            pair_df,
            ("visit", "conversion", "spend"),
            treatment_value=treatment_group,
            control_value="control",
            group_col="pair_group",
        )
        ate_rows.append(result)
    save_table(pd.concat(ate_rows, ignore_index=True), tab_dir / "hillstrom_ate.csv")

    sub, interactions = run_hillstrom_heterogeneity(df)
    save_table(sub, tab_dir / "hillstrom_subgroup_ate.csv")
    save_table(interactions, tab_dir / "hillstrom_interaction_tests.csv")
    for pair in ("men vs control", "women vs control"):
        plot_forest(
            sub.loc[(sub["pair"] == pair) & (sub["outcome"] == "visit")],
            fig_dir / f"hillstrom_{pair.split()[0]}_subgroup_forest.png",
            f"Hillstrom: ATE visit theo nhóm con ({pair}, thăm dò)",
        )
    return {"df": df, "fig_dir": fig_dir, "tab_dir": tab_dir, "subgroup_ate": sub}


def project_root_from(start: Optional[Path] = None) -> Path:
    cur = Path(start or Path.cwd()).resolve()
    while cur != cur.parent:
        if (cur / "environment.yml").exists():
            return cur
        cur = cur.parent
    raise FileNotFoundError("Không tìm thấy thư mục gốc repo (thiếu environment.yml).")


def run_x5_eda(root: Optional[Path] = None, download_if_missing: bool = False) -> dict:
    root = project_root_from(root)
    fig_dir, tab_dir = prepare_report_dirs(root, "x5_eda")
    df = build_x5_analysis_frame(download_if_missing=download_if_missing)

    if "first_redeem_after_cutoff" in df.columns:
        treated = df["treatment"] == 1
        control = df["treatment"] == 0
        redeem_test = calculate_ate(
            df.loc[treated, "first_redeem_after_cutoff"],
            df.loc[control, "first_redeem_after_cutoff"],
        )
        redeem_audit = pd.DataFrame([{
            "cutoff": pd.to_datetime(df["first_redeem_cutoff_ts"].iloc[0]).isoformat(),
            "n_treatment": int(treated.sum()),
            "n_control": int(control.sum()),
            "post_cutoff_rate_treatment": float(df.loc[treated, "first_redeem_after_cutoff"].mean()),
            "post_cutoff_rate_control": float(df.loc[control, "first_redeem_after_cutoff"].mean()),
            "difference_treatment_minus_control": redeem_test["ate"],
            "ci_low": redeem_test["ci_low"],
            "ci_high": redeem_test["ci_high"],
            "p_value": redeem_test["p_value"],
            "feature_decision": (
                "exclude first_redeem fields" if redeem_test["p_value"] < 0.05
                else "cutoff-safe candidate fields available; confirm before modeling"
            ),
        }])
    else:
        redeem_audit = pd.DataFrame([{"feature_decision": "first_redeem_date unavailable"}])
    save_table(redeem_audit, tab_dir / "x5_first_redeem_audit.csv")

    quality = pd.DataFrame(
        {
            "metric": [
                "n_labeled_customers",
                "n_treatment",
                "n_control",
                "treatment_share",
                "outcome_rate",
                "n_missing_client_id",
                "n_no_pre_purchase",
                "age_invalid_share",
            ],
            "value": [
                len(df),
                int((df["treatment"] == 1).sum()),
                int((df["treatment"] == 0).sum()),
                float(df["treatment"].mean()),
                float(df["outcome"].mean()),
                int(df["client_id"].isna().sum()) if "client_id" in df.columns else -1,
                int(df["no_pre_purchase"].sum()),
                float(df["age_invalid"].mean()),
            ],
        }
    )
    save_table(quality, tab_dir / "x5_quality.csv")
    save_table(group_distribution(df), tab_dir / "x5_group_distribution.csv")

    num_cols = [c for c in x5_numeric_features() if c in df.columns]
    cat_cols = x5_categorical_features()
    smd_input = df.copy()
    if "age_clean" in smd_input.columns:
        smd_input["age_clean"] = smd_input["age_clean"].fillna(smd_input["age_clean"].median())
    if "std_basket" in smd_input.columns:
        smd_input["std_basket"] = smd_input["std_basket"].fillna(0)
    if "tenure_days" in smd_input.columns:
        smd_input["tenure_days"] = smd_input["tenure_days"].fillna(0)
    smd = numeric_smd_table(smd_input, num_cols)
    save_table(smd, tab_dir / "x5_smd.csv")
    plot_smd_bars(smd, fig_dir / "x5_smd.png", "X5: |SMD| đặc trưng trước can thiệp")

    balance = check_randomization_balance(df, "group", num_cols, cat_cols)
    save_table(balance, tab_dir / "x5_balance_tests.csv")

    outcomes = outcomes_by_group(df, ["outcome"])
    save_table(outcomes, tab_dir / "x5_outcomes_by_group.csv")
    plot_outcome_rates(
        outcomes,
        "outcome",
        fig_dir / "x5_outcomes.png",
        "X5: tỷ lệ mua sau liên lạc kèm KTC 95%",
    )

    ate = pairwise_ate(df, ["outcome"])
    save_table(ate, tab_dir / "x5_ate.csv")

    rfm_rows = []
    treatment_mask = df["treatment"] == 1
    control_mask = df["treatment"] == 0
    for feature, band_col in (("monetary", "rfm_monetary_band"),
                              ("frequency", "rfm_frequency_band")):
        subgroup = calculate_subgroup_ate(
            df, treatment_mask, control_mask, band_col, "outcome"
        ).rename(columns={"subgroup": "quartile"})
        baseline = (
            df.loc[control_mask].groupby(band_col, observed=False)["outcome"]
            .mean().rename("control_rate").reset_index()
            .rename(columns={band_col: "quartile"})
        )
        baseline["quartile"] = baseline["quartile"].astype(str)
        subgroup["variable"] = feature
        rfm_rows.append(subgroup.merge(baseline, on="quartile", how="left"))
    rfm = pd.concat(rfm_rows, ignore_index=True)
    save_table(rfm, tab_dir / "x5_rfm_baseline_ate.csv")
    plot_rfm_baseline_and_ate(rfm, fig_dir / "x5_rfm_baseline_ate.png")

    subgroup_cols = ["gender", "age_band", "rfm_monetary_band", "rfm_frequency_band", "rfm_recency_band"]
    sub, inter = heterogeneity_bundle(df, subgroup_cols, outcome_col="outcome")
    save_table(sub, tab_dir / "x5_subgroup_ate.csv")
    save_table(inter, tab_dir / "x5_interaction_tests.csv")
    if not sub.empty:
        plot_forest(
            sub,
            fig_dir / "x5_subgroup_forest.png",
            "X5: ATE theo nhóm con (thăm dò)",
            overall_ate=float(ate["ate"].iloc[0]),
        )

    # Chỉ tạo chỉ số chia mẫu; không huấn luyện mô hình.
    train_df, val_df, test_df = split_data_stratified(
        df[["client_id", "treatment", "outcome"]],
        treatment_col="treatment",
        outcome_col="outcome",
        random_state=42,
    )
    split_summary = pd.DataFrame(
        [
            {"split": "train", "n": len(train_df), "treatment_share": train_df["treatment"].mean(), "outcome_rate": train_df["outcome"].mean()},
            {"split": "val", "n": len(val_df), "treatment_share": val_df["treatment"].mean(), "outcome_rate": val_df["outcome"].mean()},
            {"split": "test", "n": len(test_df), "treatment_share": test_df["treatment"].mean(), "outcome_rate": test_df["outcome"].mean()},
        ]
    )
    save_table(split_summary, tab_dir / "x5_split_summary.csv")

    return {"df": df, "fig_dir": fig_dir, "tab_dir": tab_dir, "ate": ate}


def criteo_full_dataset_summaries(parquet_path: Path) -> dict[str, pd.DataFrame]:
    """Calculate Criteo counts, rates, ATE and SMD from the full Parquet in DuckDB.

    This follows G-02.12.26: descriptive rates, ATE and SMD use all 13,979,592
    records; only plots and quick balance/heterogeneity checks use the 10% sample.
    """
    import duckdb
    from scipy import stats

    features = criteo_feature_columns()
    outcome_cols = ["visit", "conversion"]
    columns = [*features, "treatment", "conversion", "visit", "exposure"]
    selected = ["COUNT(*) AS n"]
    for col in [*outcome_cols, "exposure", *features]:
        selected.extend([f'AVG("{col}") AS "{col}_mean"', f'STDDEV_SAMP("{col}") AS "{col}_std"'])
        if col in features:
            selected.append(f'VAR_SAMP("{col}") AS "{col}_var"')
        if col in outcome_cols:
            selected.append(f'SUM("{col}") AS "{col}_events"')
    path_sql = str(parquet_path.resolve()).replace("'", "''")
    missing_condition = " OR ".join(f'"{col}" IS NULL' for col in columns)
    query = f"""
        SELECT treatment, {", ".join(selected)},
               COUNT(*) FILTER (WHERE {missing_condition}) AS rows_with_missing
        FROM read_parquet('{path_sql}')
        GROUP BY treatment
        ORDER BY treatment
    """
    con = duckdb.connect(database=":memory:")
    try:
        grouped = con.execute(query).df()
        total_rows = int(grouped["n"].sum())
        missing_rows = int(grouped["rows_with_missing"].sum())
    finally:
        con.close()

    by_treatment = grouped.set_index("treatment")
    n_control = int(by_treatment.loc[0, "n"])
    n_treatment = int(by_treatment.loc[1, "n"])
    group_distribution = pd.DataFrame([
        {"group": "control", "n": n_control, "share": n_control / total_rows, "analysis_scope": "full_dataset"},
        {"group": "treatment", "n": n_treatment, "share": n_treatment / total_rows, "analysis_scope": "full_dataset"},
    ])

    quality_rows = [
        {"metric": "n_rows_full_dataset", "value": total_rows, "analysis_scope": "full_dataset"},
        {"metric": "treatment_share", "value": n_treatment / total_rows, "analysis_scope": "full_dataset"},
        {"metric": "exposure_share", "value": float((by_treatment.loc[0, "exposure_mean"] * n_control + by_treatment.loc[1, "exposure_mean"] * n_treatment) / total_rows), "analysis_scope": "full_dataset"},
        {"metric": "visit_rate", "value": float((by_treatment.loc[0, "visit_events"] + by_treatment.loc[1, "visit_events"]) / total_rows), "analysis_scope": "full_dataset"},
        {"metric": "conversion_rate", "value": float((by_treatment.loc[0, "conversion_events"] + by_treatment.loc[1, "conversion_events"]) / total_rows), "analysis_scope": "full_dataset"},
        {"metric": "n_missing_rows", "value": missing_rows, "analysis_scope": "full_dataset"},
    ]

    outcome_rows = {
        0: {"group": "control", "n": n_control, "analysis_scope": "full_dataset"},
        1: {"group": "treatment", "n": n_treatment, "analysis_scope": "full_dataset"},
    }
    ate_rows = []
    for outcome in outcome_cols:
        arm_stats = {}
        for treatment, group_name in ((0, "control"), (1, "treatment")):
            row = by_treatment.loc[treatment]
            n = int(row["n"])
            mean = float(row[f"{outcome}_mean"])
            std = float(row[f"{outcome}_std"])
            se = std / np.sqrt(n)
            arm_stats[treatment] = (n, mean, std)
            outcome_rows[treatment].update({
                f"{outcome}_mean": mean,
                f"{outcome}_ci_low": mean - 1.959963984540054 * se,
                f"{outcome}_ci_high": mean + 1.959963984540054 * se,
                f"{outcome}_n_events": int(row[f"{outcome}_events"]),
            })
        n1, mean1, std1 = arm_stats[1]
        n0, mean0, std0 = arm_stats[0]
        ate = mean1 - mean0
        se = float(np.sqrt((std1 ** 2) / n1 + (std0 ** 2) / n0))
        z = ate / se if se else 0.0
        ate_rows.append({
            "ate": ate,
            "se": se,
            "ci_low": ate - 1.959963984540054 * se,
            "ci_high": ate + 1.959963984540054 * se,
            "p_value": float(2 * stats.norm.sf(abs(z))),
            "outcome": outcome,
            "pair": "treatment vs control",
            "n_treatment": n1,
            "n_control": n0,
            "analysis_scope": "full_dataset",
        })

    smd_rows = []
    for feature in features:
        mean_t = float(by_treatment.loc[1, f"{feature}_mean"])
        mean_c = float(by_treatment.loc[0, f"{feature}_mean"])
        var_t = float(by_treatment.loc[1, f"{feature}_var"])
        var_c = float(by_treatment.loc[0, f"{feature}_var"])
        pooled_sd = np.sqrt((var_t + var_c) / 2)
        smd_rows.append({
            "variable": feature,
            "smd": (mean_t - mean_c) / pooled_sd if pooled_sd else np.nan,
            "analysis_scope": "full_dataset",
        })

    return {
        "quality": pd.DataFrame(quality_rows),
        "group_distribution": group_distribution,
        "outcomes": pd.DataFrame(list(outcome_rows.values())),
        "ate": pd.DataFrame(ate_rows),
        "smd": pd.DataFrame(smd_rows),
    }


def run_criteo_eda(
    root: Optional[Path] = None,
    download_if_missing: bool = True,
    percent10: bool = True,
    sample_frac: Optional[float] = None,
) -> dict:
    root = project_root_from(root)
    fig_dir, tab_dir = prepare_report_dirs(root, "criteo_eda")
    full_parquet = ensure_criteo_parquet(
        percent10=False,
        download_if_missing=download_if_missing,
    )
    full_summary = criteo_full_dataset_summaries(full_parquet)
    df = load_criteo_frame(
        percent10=percent10,
        download_if_missing=download_if_missing,
        sample_frac=sample_frac,
        random_state=42,
    )
    sample_scope = "stratified_10pct_sample" if percent10 else "full_dataset"
    if sample_frac is not None and sample_frac < 1.0:
        sample_scope = f"{sample_scope}_resampled_{sample_frac:g}"
    feat_cols = [c for c in criteo_feature_columns() if c in df.columns]

    sample_size_row = pd.DataFrame([{
        "metric": "n_rows_eda_sample",
        "value": len(df),
        "analysis_scope": sample_scope,
    }])
    quality = pd.concat([full_summary["quality"], sample_size_row], ignore_index=True)
    save_table(quality, tab_dir / "criteo_quality.csv")
    save_table(full_summary["group_distribution"], tab_dir / "criteo_group_distribution.csv")

    smd = full_summary["smd"]
    save_table(smd, tab_dir / "criteo_smd.csv")
    plot_smd_bars(smd, fig_dir / "criteo_smd.png", "Criteo: |SMD| 12 đặc trưng ẩn danh")

    balance = check_randomization_balance(df, "group", feat_cols, [])
    balance["analysis_scope"] = sample_scope
    save_table(balance, tab_dir / "criteo_balance_tests.csv")

    outcomes = full_summary["outcomes"]
    save_table(outcomes, tab_dir / "criteo_outcomes_by_group.csv")
    plot_outcome_rates(outcomes, "visit", fig_dir / "criteo_visit.png", "Criteo: tỷ lệ visit kèm KTC 95%")
    plot_outcome_rates(
        outcomes, "conversion", fig_dir / "criteo_conversion.png", "Criteo: tỷ lệ conversion kèm KTC 95%"
    )

    ate = full_summary["ate"]
    save_table(ate, tab_dir / "criteo_ate.csv")

    ties = summarize_feature_ties(df, feat_cols[:4])
    ties["analysis_scope"] = sample_scope
    save_table(ties, tab_dir / "criteo_feature_ties.csv")

    binned = add_quantile_bins(df, feat_cols[:4], q=4)
    sub, inter = heterogeneity_bundle(
        binned,
        subgroup_cols=[f"{c}_band" for c in feat_cols[:4]],
        outcome_col="visit",
    )
    if not sub.empty:
        sub["control_share"] = sub["n_control"] / (sub["n_treatment"] + sub["n_control"])
    sub["analysis_scope"] = sample_scope
    inter["analysis_scope"] = sample_scope
    save_table(sub, tab_dir / "criteo_subgroup_ate.csv")
    save_table(inter, tab_dir / "criteo_interaction_tests.csv")
    visit_ate = float(ate.loc[ate["outcome"] == "visit", "ate"].iloc[0])
    if not sub.empty:
        plot_forest(
            sub,
            fig_dir / "criteo_subgroup_forest.png",
            "Criteo: ATE visit theo tứ phân vị f0–f3 (thăm dò, đặc trưng ẩn danh)",
            overall_ate=visit_ate,
        )

    train_df, val_df, test_df = split_data_stratified(
        df[["treatment", "visit"]],
        treatment_col="treatment",
        outcome_col="visit",
        random_state=42,
    )
    split_summary = pd.DataFrame(
        [
            {"split": "train", "n": len(train_df), "treatment_share": train_df["treatment"].mean(), "visit_rate": train_df["visit"].mean()},
            {"split": "val", "n": len(val_df), "treatment_share": val_df["treatment"].mean(), "visit_rate": val_df["visit"].mean()},
            {"split": "test", "n": len(test_df), "treatment_share": test_df["treatment"].mean(), "visit_rate": test_df["visit"].mean()},
        ]
    )
    split_summary["analysis_scope"] = sample_scope
    save_table(split_summary, tab_dir / "criteo_split_summary.csv")

    return {"df": df, "fig_dir": fig_dir, "tab_dir": tab_dir, "ate": ate}
