"""Post-hoc exploratory baseline decile check for visit or conversion.

Computes out-of-fold response baseline scores P(Y=1 | X, T=1) via the same
5-fold x 5-seed cross-fitting setup as D-008, splits customers into 10 value
deciles, and reports treated/control outcome rates, rate difference, and rate ratio.
Explicitly marked post-hoc exploratory (does not modify preregistered RQ1/RQ2 runs).
"""

from __future__ import annotations

import argparse
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.model_selection import StratifiedKFold

from uplift_lab.data import load_hillstrom_data
from uplift_lab.modeling import SEEDS, _classifier, _pair_data, _probability
from sklearn.compose import ColumnTransformer
from sklearn.preprocessing import OneHotEncoder
from uplift_lab.modeling import CATEGORICAL_FEATURES, NUMERIC_FEATURES


def compute_baseline_decile_check(
    data_home: Path | None = None, outcome_name: str = "visit"
) -> pd.DataFrame:
    if outcome_name not in {"visit", "conversion"}:
        raise ValueError("outcome_name must be 'visit' or 'conversion'.")
    df = load_hillstrom_data(data_home=data_home)
    rows: list[dict[str, object]] = []

    for treatment_group in ("men", "women"):
        X, treatment, _ = _pair_data(df, treatment_group)
        pair = df.loc[df.group.isin(["control", treatment_group])].reset_index(drop=True)
        outcome = pair[outcome_name].to_numpy(dtype=np.int8)
        stratum = np.char.add(
            np.char.add(treatment.astype(str), "_"), outcome.astype(str)
        )
        oof_by_seed = []
        for seed in SEEDS:
            preds = np.empty(len(X), dtype=np.float64)
            splitter = StratifiedKFold(n_splits=5, shuffle=True, random_state=seed)
            for fold, (train_idx, valid_idx) in enumerate(splitter.split(X, stratum), start=1):
                transform = ColumnTransformer(
                    [
                        ("numeric", "passthrough", NUMERIC_FEATURES),
                        ("categorical", OneHotEncoder(handle_unknown="ignore", sparse_output=False), CATEGORICAL_FEATURES),
                    ],
                    sparse_threshold=0,
                )
                Xtr = np.asarray(transform.fit_transform(X.iloc[train_idx]), dtype=np.float32)
                Xva = np.asarray(transform.transform(X.iloc[valid_idx]), dtype=np.float32)
                t_tr = treatment[train_idx]
                y_tr = outcome[train_idx]
                model = _classifier(seed + fold * 100)
                model.fit(Xtr[t_tr == 1], y_tr[t_tr == 1])
                preds[valid_idx] = _probability(model, Xva)
            oof_by_seed.append(preds)

        mean_score = np.mean(oof_by_seed, axis=0)
        bins = pd.qcut(pd.Series(mean_score), q=10, labels=False, duplicates="drop").astype(int)
        deciles = int(bins.max()) - bins + 1
        frame = pd.DataFrame({
            "decile_high_to_low": deciles,
            "score": mean_score,
            "treatment": treatment,
            outcome_name: outcome,
        })
        for decile, grp in frame.groupby("decile_high_to_low", sort=True):
            t_grp = grp.loc[grp["treatment"] == 1, outcome_name]
            c_grp = grp.loc[grp["treatment"] == 0, outcome_name]
            p_t = float(t_grp.mean())
            p_c = float(c_grp.mean())
            se = np.sqrt(p_t * (1 - p_t) / len(t_grp) +
                         p_c * (1 - p_c) / len(c_grp)) if len(t_grp) and len(c_grp) else np.nan
            rows.append({
                "analysis_stage": "post_hoc_exploratory",
                "pair": f"{treatment_group}_vs_control",
                "outcome": outcome_name,
                "decile_high_to_low": int(decile),
                "n_total": int(len(grp)),
                "n_treatment": int(len(t_grp)),
                "n_control": int(len(c_grp)),
                "mean_baseline_score": float(grp["score"].mean()),
                f"treated_{outcome_name}_rate": p_t,
                f"control_{outcome_name}_rate": p_c,
                "rate_diff": p_t - p_c,
                "rate_diff_se": float(se),
                "rate_ratio": (p_t / p_c) if p_c > 0 else np.nan,
            })

    return pd.DataFrame(rows)


def main() -> None:
    root = Path(__file__).resolve().parents[2]
    parser = argparse.ArgumentParser()
    parser.add_argument("--data-home", type=Path, default=root / "data" / "raw")
    parser.add_argument("--outcome", choices=("visit", "conversion"), default="visit")
    args = parser.parse_args()
    out = compute_baseline_decile_check(data_home=args.data_home, outcome_name=args.outcome)
    out_path = root / "lab" / "reports" / "tables" / "hillstrom_modeling" / f"hillstrom_baseline_deciles_{args.outcome}_posthoc.csv"
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out.to_csv(out_path, index=False)
    print(f"Saved: {out_path}")
    print(out[out["pair"] == "men_vs_control"][
        ["decile_high_to_low", f"control_{args.outcome}_rate", f"treated_{args.outcome}_rate", "rate_diff", "rate_ratio"]
    ].round(4).to_string(index=False))


if __name__ == "__main__":
    main()
