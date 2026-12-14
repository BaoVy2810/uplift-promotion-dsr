"""
Hàm xuất bảng, hình và khung EDA dùng chung cho Hillstrom, X5 và Criteo.
Kết quả khóa luận phải đến từ các hàm đã có test, không chép lại công thức trong notebook.
"""

from __future__ import annotations

from pathlib import Path
from typing import Iterable, Optional, Sequence

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from uplift_lab.evaluate import (
    calculate_ate,
    calculate_mean_and_ci,
    calculate_smd,
    calculate_subgroup_ate,
    check_randomization_balance,
    test_treatment_interaction,
)


def prepare_report_dirs(root: Path, experiment: str) -> tuple[Path, Path]:
    fig = root / "lab" / "reports" / "figures" / experiment
    tab = root / "lab" / "reports" / "tables" / experiment
    fig.mkdir(parents=True, exist_ok=True)
    tab.mkdir(parents=True, exist_ok=True)
    return fig, tab


def save_table(df: pd.DataFrame, path: Path) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(path, index=False)
    return path


def group_distribution(df: pd.DataFrame, group_col: str = "group") -> pd.DataFrame:
    counts = df[group_col].value_counts(dropna=False).rename("n").reset_index()
    counts.columns = [group_col, "n"]
    counts["share"] = counts["n"] / counts["n"].sum()
    return counts


def outcomes_by_group(
    df: pd.DataFrame,
    outcome_cols: Sequence[str],
    group_col: str = "group",
) -> pd.DataFrame:
    rows = []
    for group, part in df.groupby(group_col, dropna=False):
        row = {group_col: group, "n": int(len(part))}
        for col in outcome_cols:
            stats = calculate_mean_and_ci(part[col])
            row[f"{col}_mean"] = stats["mean"]
            row[f"{col}_ci_low"] = stats["ci_low"]
            row[f"{col}_ci_high"] = stats["ci_high"]
            row[f"{col}_n_events"] = float(part[col].sum()) if pd.api.types.is_numeric_dtype(part[col]) else np.nan
        rows.append(row)
    return pd.DataFrame(rows)


def pairwise_ate(
    df: pd.DataFrame,
    outcome_cols: Sequence[str],
    treatment_value: str = "treatment",
    control_value: str = "control",
    group_col: str = "group",
) -> pd.DataFrame:
    rows = []
    t_mask = df[group_col] == treatment_value
    c_mask = df[group_col] == control_value
    for col in outcome_cols:
        res = calculate_ate(df.loc[t_mask, col], df.loc[c_mask, col])
        res["outcome"] = col
        res["pair"] = f"{treatment_value} vs {control_value}"
        res["n_treatment"] = int(t_mask.sum())
        res["n_control"] = int(c_mask.sum())
        rows.append(res)
    return pd.DataFrame(rows)


def numeric_smd_table(
    df: pd.DataFrame,
    feature_cols: Sequence[str],
    treatment_value: str = "treatment",
    control_value: str = "control",
    group_col: str = "group",
) -> pd.DataFrame:
    usable = [c for c in feature_cols if c in df.columns and pd.api.types.is_numeric_dtype(df[c])]
    smd = calculate_smd(df, group_col, treatment_value, control_value, usable)
    return smd.rename("smd").reset_index().rename(columns={"index": "variable"})


def plot_smd_bars(smd_df: pd.DataFrame, path: Path, title: str) -> Path:
    fig, ax = plt.subplots(figsize=(8, max(3.5, 0.35 * len(smd_df))))
    order = smd_df.assign(abs_smd=smd_df["smd"].abs()).sort_values("abs_smd")
    ax.barh(order["variable"], order["smd"].abs(), color="steelblue")
    ax.axvline(0.1, color="red", linestyle="--", label="Ngưỡng |SMD| = 0.10")
    ax.set_xlabel("|SMD|")
    ax.set_title(title)
    ax.legend(loc="lower right")
    fig.tight_layout()
    path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(path, dpi=150)
    plt.close(fig)
    return path


def plot_outcome_rates(
    outcomes: pd.DataFrame,
    outcome: str,
    path: Path,
    title: str,
    group_col: str = "group",
) -> Path:
    fig, ax = plt.subplots(figsize=(7, 4.5))
    x = np.arange(len(outcomes))
    means = outcomes[f"{outcome}_mean"]
    yerr = np.vstack(
        [
            means - outcomes[f"{outcome}_ci_low"],
            outcomes[f"{outcome}_ci_high"] - means,
        ]
    )
    palette = {"control": "#7f7f7f", "men": "#2c7fb8", "women": "#41ab5d"}
    colors = [palette.get(str(group), "#2c7fb8") for group in outcomes[group_col]]
    ax.bar(x, means, yerr=yerr, capsize=4, color=colors)
    ax.set_xticks(x)
    ax.set_xticklabels(outcomes[group_col].astype(str))
    ax.set_ylabel(outcome)
    ax.set_title(title)
    fig.tight_layout()
    path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(path, dpi=150)
    plt.close(fig)
    return path


def plot_rfm_baseline_and_ate(summary: pd.DataFrame, path: Path) -> Path:
    """Show control purchase rate and experimental ATE (percentage points) by RFM quartile."""
    fig, axes = plt.subplots(1, 2, figsize=(11.5, 4.8))

    # Shared axis limits so monetary and frequency panels are directly comparable.
    ate_pp_low = float((summary["ci_low"] * 100.0).min())
    ate_pp_high = float((summary["ci_high"] * 100.0).max())
    ate_span = max(0.5, ate_pp_high - ate_pp_low)
    ate_ylim = (min(0.0, ate_pp_low - 0.12 * ate_span), ate_pp_high + 0.15 * ate_span)

    ctrl_max = float(summary["control_rate"].max())
    ctrl_ylim = (0.0, min(1.0, max(0.1, ctrl_max * 1.12)))

    legend_handles = None
    legend_labels = None
    for ax, (variable, title) in zip(
        axes,
        (("monetary", "Chi tiêu (monetary)"), ("frequency", "Tần suất mua (frequency)")),
    ):
        part = summary.loc[summary["variable"] == variable].copy()
        part["quartile"] = pd.Categorical(
            part["quartile"], categories=["Q1", "Q2", "Q3", "Q4"], ordered=True
        )
        part = part.sort_values("quartile")
        x = np.arange(len(part))
        bars = ax.bar(x, part["control_rate"], width=0.55, color="#7f7f7f", label="Tỷ lệ mua đối chứng")
        ax.set_ylim(ctrl_ylim)

        ate_ax = ax.twinx()
        ate_pp = part["ate"] * 100.0
        err_low = (part["ate"] - part["ci_low"]) * 100.0
        err_high = (part["ci_high"] - part["ate"]) * 100.0
        points = ate_ax.errorbar(
            x,
            ate_pp,
            yerr=[err_low, err_high],
            fmt="o",
            capsize=4,
            color="#2c7fb8",
            label="ATE (treatment − control, điểm %), KTC 95%",
        )
        ate_ax.axhline(0.0, color="black", linewidth=0.8)
        ate_ax.set_ylim(ate_ylim)
        ax.set_xticks(x)
        ax.set_xticklabels(part["quartile"])
        ax.set_title(title)
        ax.set_ylabel("Tỷ lệ mua nhóm đối chứng")
        ate_ax.set_ylabel("ATE (điểm %)")
        if legend_handles is None:
            legend_handles = [bars, points]
            legend_labels = [bars.get_label(), points.get_label()]

    fig.suptitle("X5: tỷ lệ mua nền và ATE theo tứ phân vị RFM", y=0.98)
    if legend_handles is not None:
        fig.legend(
            legend_handles,
            legend_labels,
            loc="upper center",
            bbox_to_anchor=(0.5, 0.92),
            ncol=2,
            frameon=False,
            fontsize=9,
        )
    fig.tight_layout(rect=(0.0, 0.0, 1.0, 0.84))
    path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(path, dpi=150)
    plt.close(fig)
    return path


def plot_forest(sub_df: pd.DataFrame, path: Path, title: str, overall_ate: Optional[float] = None) -> Path:
    plot_df = sub_df.reset_index(drop=True)
    fig, ax = plt.subplots(figsize=(9, max(4, 0.4 * len(plot_df) + 1)))
    y_pos = np.arange(len(plot_df))
    labels = [f"{r.variable} = {r.subgroup}" for r in plot_df.itertuples()]
    ax.errorbar(
        plot_df["ate"],
        y_pos,
        xerr=[plot_df["ate"] - plot_df["ci_low"], plot_df["ci_high"] - plot_df["ate"]],
        fmt="o",
        color="navy",
        ecolor="steelblue",
        elinewidth=2,
        capsize=4,
    )
    ax.axvline(0, color="black", linewidth=1)
    if overall_ate is not None:
        ax.axvline(overall_ate, color="red", linestyle="--", label=f"ATE tổng thể ({overall_ate:.4f})")
        ax.legend(loc="lower right")
    ax.set_yticks(y_pos)
    ax.set_yticklabels(labels)
    ax.invert_yaxis()
    ax.set_xlabel("ATE kèm KTC 95%")
    ax.set_title(title)
    fig.tight_layout()
    path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(path, dpi=150)
    plt.close(fig)
    return path


def assign_value_quantile_bins(
    series: pd.Series,
    q: int = 4,
    dominant_share: float = 0.25,
) -> pd.Series:
    """Chia nhóm theo giá trị trên dữ liệu gộp (giá trị bằng nhau luôn cùng nhóm).

    Nếu một giá trị chiếm hơn `dominant_share` (mặc định 25%) số dòng hợp lệ, giá trị đó
    được tách thành một nhóm riêng và phần còn lại chia theo phân vị, chấp nhận ít hơn `q` nhóm.
    """
    valid = pd.to_numeric(series, errors="coerce").dropna()
    out = pd.Series("unknown", index=series.index, dtype="object")
    if valid.empty:
        return out.astype(str)

    vc = valid.value_counts(normalize=True)
    dom_vals = sorted(vc[vc > dominant_share].index.tolist())

    if not dom_vals:
        cats = pd.qcut(valid, q=q, duplicates="drop")
        codes = cats.cat.codes
        labels = {code: f"Q{code + 1}" for code in sorted(codes.unique()) if code >= 0}
        out.loc[valid.index] = codes.map(labels).astype(str)
        return out.astype(str)

    segments = []
    prev = -np.inf
    for dv in dom_vals:
        mask = valid < dv if prev == -np.inf else (valid > prev) & (valid < dv)
        if mask.any():
            segments.append(("range", mask))
        segments.append(("exact", valid == dv))
        prev = dv
    tail_mask = valid > prev
    if tail_mask.any():
        segments.append(("range", tail_mask))

    group_idx = 1
    n_total = len(valid)
    for kind, mask in segments:
        if kind == "exact":
            out.loc[valid.index[mask]] = f"Q{group_idx}"
            group_idx += 1
        else:
            seg = valid.loc[mask]
            share = len(seg) / n_total
            k_seg = max(1, min(q, int(round(q * share))))
            if k_seg == 1 or seg.nunique() == 1:
                out.loc[seg.index] = f"Q{group_idx}"
                group_idx += 1
            else:
                cats = pd.qcut(seg, q=k_seg, duplicates="drop")
                codes = cats.cat.codes
                for c in sorted(codes.unique()):
                    if c >= 0:
                        out.loc[seg.index[codes == c]] = f"Q{group_idx}"
                        group_idx += 1
    return out.astype(str)


def add_quantile_bins(
    df: pd.DataFrame,
    cols: Iterable[str],
    q: int = 4,
    dominant_share: float = 0.25,
) -> pd.DataFrame:
    """Thêm các cột `<col>_band` chia theo giá trị trên dữ liệu gộp."""
    out = df.copy()
    for col in cols:
        out[f"{col}_band"] = assign_value_quantile_bins(
            out[col], q=q, dominant_share=dominant_share
        )
    return out


def summarize_feature_ties(
    df: pd.DataFrame,
    feature_cols: Sequence[str],
    treatment_col: str = "treatment",
) -> pd.DataFrame:
    """Thống kê số giá trị phân biệt, tỷ lệ giá trị phổ biến nhất và kiểm tra thứ tự dòng."""
    rows = []
    n_rows = len(df)
    head_n = min(10_000, n_rows)
    tail_n = min(10_000, n_rows)
    head_t_share = float(df[treatment_col].iloc[:head_n].mean()) if n_rows else np.nan
    tail_t_share = float(df[treatment_col].iloc[-tail_n:].mean()) if n_rows else np.nan
    for col in feature_cols:
        if col not in df.columns:
            continue
        s = df[col].dropna()
        vc = s.value_counts()
        top_val = float(vc.index[0]) if not vc.empty else np.nan
        top_cnt = int(vc.iloc[0]) if not vc.empty else 0
        top_mask = df[col] == vc.index[0] if not vc.empty else pd.Series(False, index=df.index)
        rows.append({
            "variable": col,
            "n_rows": n_rows,
            "n_unique": int(s.nunique()),
            "top_value": top_val,
            "top_count": top_cnt,
            "top_share": float(top_cnt / len(s)) if len(s) else np.nan,
            "treatment_share_at_top_value": float(df.loc[top_mask, treatment_col].mean()) if top_mask.any() else np.nan,
            "treatment_share_first_10k_rows": head_t_share,
            "treatment_share_last_10k_rows": tail_t_share,
        })
    return pd.DataFrame(rows)


def heterogeneity_bundle(
    df: pd.DataFrame,
    subgroup_cols: Sequence[str],
    outcome_col: str,
    treatment_col: str = "treatment",
) -> tuple[pd.DataFrame, pd.DataFrame]:
    """ATE theo nhóm con + kiểm định tương tác. Phân tích thăm dò, không dùng p-value để chọn biến."""
    t_mask = df[treatment_col] == 1
    c_mask = df[treatment_col] == 0
    parts = []
    interactions = []
    for col in subgroup_cols:
        if col not in df.columns:
            continue
        parts.append(
            calculate_subgroup_ate(
                df,
                treatment_mask=t_mask,
                control_mask=c_mask,
                subgroup_col=col,
                outcome_col=outcome_col,
            )
        )
        inter = test_treatment_interaction(
            df,
            treatment_col=treatment_col,
            feature_col=col,
            outcome_col=outcome_col,
            is_categorical=True,
        )
        if not inter.empty:
            inter = inter.copy()
            inter["variable"] = col
            interactions.append(inter)
    sub = pd.concat(parts, ignore_index=True) if parts else pd.DataFrame()
    inter_df = pd.concat(interactions, ignore_index=True) if interactions else pd.DataFrame()
    return sub, inter_df
