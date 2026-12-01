"""
Pipeline EDA tái lập cho X5 RetailHero và Criteo.
Notebook chỉ gọi các hàm này; không huấn luyện mô hình uplift.
"""

from __future__ import annotations

from pathlib import Path
from typing import Optional

import pandas as pd

from uplift_lab.data import (
    criteo_feature_columns,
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
    plot_smd_bars,
    prepare_report_dirs,
    save_table,
)
from uplift_lab.evaluate import check_randomization_balance
from uplift_lab.evaluate import calculate_subgroup_ate, test_treatment_interaction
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


def run_x5_eda(root: Optional[Path] = None, download_if_missing: bool = True) -> dict:
    root = project_root_from(root)
    fig_dir, tab_dir = prepare_report_dirs(root, "x5_eda")
    df = build_x5_analysis_frame(download_if_missing=download_if_missing)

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


def run_criteo_eda(
    root: Optional[Path] = None,
    download_if_missing: bool = True,
    percent10: bool = True,
    sample_frac: Optional[float] = None,
) -> dict:
    root = project_root_from(root)
    fig_dir, tab_dir = prepare_report_dirs(root, "criteo_eda")
    df = load_criteo_frame(
        percent10=percent10,
        download_if_missing=download_if_missing,
        sample_frac=sample_frac,
        random_state=42,
    )
    feat_cols = [c for c in criteo_feature_columns() if c in df.columns]

    quality = pd.DataFrame(
        {
            "metric": [
                "n_rows",
                "percent10_file",
                "additional_sample_frac",
                "treatment_share",
                "exposure_share",
                "visit_rate",
                "conversion_rate",
                "n_missing",
            ],
            "value": [
                len(df),
                int(percent10),
                sample_frac if sample_frac is not None else 1.0,
                float(df["treatment"].mean()),
                float(df["exposure"].mean()) if "exposure" in df.columns else float("nan"),
                float(df["visit"].mean()),
                float(df["conversion"].mean()),
                float(df.isna().sum().sum()),
            ],
        }
    )
    save_table(quality, tab_dir / "criteo_quality.csv")
    save_table(group_distribution(df), tab_dir / "criteo_group_distribution.csv")

    smd = numeric_smd_table(df, feat_cols)
    save_table(smd, tab_dir / "criteo_smd.csv")
    plot_smd_bars(smd, fig_dir / "criteo_smd.png", "Criteo: |SMD| 12 đặc trưng ẩn danh")

    balance = check_randomization_balance(df, "group", feat_cols, [])
    save_table(balance, tab_dir / "criteo_balance_tests.csv")

    outcomes = outcomes_by_group(df, ["visit", "conversion"])
    save_table(outcomes, tab_dir / "criteo_outcomes_by_group.csv")
    plot_outcome_rates(outcomes, "visit", fig_dir / "criteo_visit.png", "Criteo: tỷ lệ visit kèm KTC 95%")
    plot_outcome_rates(
        outcomes, "conversion", fig_dir / "criteo_conversion.png", "Criteo: tỷ lệ conversion kèm KTC 95%"
    )

    ate = pairwise_ate(df, ["visit", "conversion"])
    save_table(ate, tab_dir / "criteo_ate.csv")

    binned = add_quantile_bins(df, feat_cols[:4], q=4)
    sub, inter = heterogeneity_bundle(
        binned,
        subgroup_cols=[f"{c}_band" for c in feat_cols[:4]],
        outcome_col="visit",
    )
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
    save_table(split_summary, tab_dir / "criteo_split_summary.csv")

    return {"df": df, "fig_dir": fig_dir, "tab_dir": tab_dir, "ate": ate}
