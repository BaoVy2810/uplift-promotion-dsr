"""Cross-fitted Hillstrom RQ1 policy evaluation (conversion and spend)."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import mlflow
import numpy as np
import pandas as pd
from sklearn.model_selection import StratifiedKFold

from uplift_lab.data import default_raw_dir, load_hillstrom_data, sha256_file
from uplift_lab.modeling import (
    LIGHTGBM_PARAMS,
    SEEDS,
    _fit_predict_fold,
    _pair_data,
)

MARGIN = 10.0
CONTACT_COSTS = (0.01, 0.05, 0.1, 0.5)
DISCOUNTS = (0.0, 1.0, 2.0, 3.0, 5.0)
RQ1_BUDGETS = (0.05, 0.10, 0.20, 0.30, 0.40, 0.50, 1.00)
BOOTSTRAP_REPS = 1000
BOOTSTRAP_BUDGET = 0.20
BOOTSTRAP_CONTACT_COST = 0.05
BOOTSTRAP_DISCOUNT = 1.0
UPLIFT_MODELS = (
    "s_learner", "t_learner", "x_learner", "class_transformation", "causal_forest"
)


def _policy_scores(predictions: dict[str, np.ndarray], seed: int) -> dict[str, np.ndarray]:
    scores = {"random": predictions["random"], "response_baseline": predictions["response_baseline"]}
    scores.update({name: predictions[name] for name in UPLIFT_MODELS})
    return scores


def _choose(scores: np.ndarray, k: float, positive_only: bool = False) -> np.ndarray:
    n = len(scores)
    count = max(1, int(np.ceil(n * k)))
    order = np.argsort(-scores, kind="stable")
    chosen = np.zeros(n, dtype=bool)
    chosen[order[:count]] = True
    if positive_only:
        chosen &= scores > 0
    return chosen


def _observed_metrics(
    selected: np.ndarray,
    treatment: np.ndarray,
    conversion: np.ndarray,
    spend: np.ndarray,
    contact_cost: float,
    discount: float,
) -> dict[str, float]:
    mask_t = selected & (treatment == 1)
    mask_c = selected & (treatment == 0)
    n = int(selected.sum())
    if n == 0:
        return {"n_selected": 0, "conversion_uplift": np.nan,
                "conversion_profit": 0.0, "incremental_spend": 0.0,
                "treated_conversion_rate": np.nan, "control_conversion_rate": np.nan}
    if not mask_t.any() or not mask_c.any():
        return {"n_selected": n, "conversion_uplift": np.nan, "conversion_profit": np.nan,
                "incremental_spend": np.nan}
    p_t, p_c = float(conversion[mask_t].mean()), float(conversion[mask_c].mean())
    return {
        "n_selected": n,
        "conversion_uplift": p_t - p_c,
        "conversion_profit": n * ((p_t - p_c) * MARGIN - discount * p_t - contact_cost),
        # Report the randomized, observed gross incremental spend separately;
        # net spend profit requires margin/discount assumptions not in the plan.
        "incremental_spend": n * (float(spend[mask_t].mean()) - float(spend[mask_c].mean())),
        "treated_conversion_rate": p_t,
        "control_conversion_rate": p_c,
    }


def _bootstrap_policy_differences(
    masks: dict[str, np.ndarray],
    treatment: np.ndarray,
    conversion: np.ndarray,
    spend: np.ndarray,
    rng: np.random.Generator,
) -> list[dict[str, Any]]:
    """Paired customer bootstrap at the 20% budget/reference cost scenario."""
    names = list(masks)
    n = len(treatment)
    out_profit = {name: np.empty(BOOTSTRAP_REPS) for name in names}
    out_spend = {name: np.empty(BOOTSTRAP_REPS) for name in names}
    # Resample the same customer indices for every policy in each replicate.
    for start in range(0, BOOTSTRAP_REPS, 20):
        stop = min(start + 20, BOOTSTRAP_REPS)
        draws = rng.integers(0, n, size=(stop - start, n))
        for local, sample in enumerate(draws):
            row = start + local
            sampled_t = treatment[sample]
            for name, mask in masks.items():
                chosen = mask[sample]
                mt = chosen & (sampled_t == 1)
                mc = chosen & (sampled_t == 0)
                n_selected = int(chosen.sum())
                if not mt.any() or not mc.any():
                    out_profit[name][row] = np.nan
                    out_spend[name][row] = np.nan
                    continue
                pt = float(conversion[sample][mt].mean())
                pc = float(conversion[sample][mc].mean())
                st = float(spend[sample][mt].mean())
                sc = float(spend[sample][mc].mean())
                out_profit[name][row] = n_selected * (
                    (pt - pc) * MARGIN - BOOTSTRAP_DISCOUNT * pt - BOOTSTRAP_CONTACT_COST
                )
                out_spend[name][row] = n_selected * (st - sc)
    baseline = "response_baseline"
    rows = []
    for name in names:
        if name == baseline:
            continue
        for outcome, values in (("conversion_profit", out_profit), ("incremental_spend", out_spend)):
            delta = values[name] - values[baseline]
            delta = delta[np.isfinite(delta)]
            rows.append({
                "policy": name,
                "reference_policy": baseline,
                "outcome": outcome,
                "budget": BOOTSTRAP_BUDGET,
                "contact_cost": BOOTSTRAP_CONTACT_COST,
                "discount": BOOTSTRAP_DISCOUNT,
                "bootstrap_reps": BOOTSTRAP_REPS,
                "difference_mean": float(delta.mean()),
                "ci95_lower": float(np.quantile(delta, 0.025)),
                "ci95_upper": float(np.quantile(delta, 0.975)),
            })
    return rows


def train_hillstrom_rq1(
    root: Path, mlflow_run_id: str, commit_sha: str, data_home: Path | None = None
) -> dict[str, Any]:
    """Fit conversion models by five-fold cross-fitting and evaluate targeting policies."""
    root = Path(root).resolve()
    df = load_hillstrom_data(data_home=data_home)
    source = (Path(data_home) if data_home else default_raw_dir()) / "hillstorm_no_indices.csv.gz"
    source_hash = sha256_file(source)
    metric_rows: list[dict[str, Any]] = []
    bootstrap_rows: list[dict[str, Any]] = []

    for group in ("men", "women"):
        X, treatment, _ = _pair_data(df, group)
        pair = df.loc[df.group.isin(["control", group])].reset_index(drop=True)
        conversion = pair["conversion"].to_numpy(dtype=np.int8)
        spend = pair["spend"].to_numpy(dtype=float)
        strata = np.char.add(np.char.add(treatment.astype(str), "_"), conversion.astype(str))
        predictions_by_model = {
            name: [] for name in ("random", "response_baseline", *UPLIFT_MODELS)
        }
        for seed in SEEDS:
            predictions = {
                name: np.empty(len(X), dtype=np.float64) for name in predictions_by_model
            }
            predictions["random"] = np.random.default_rng(seed).random(len(X))
            splitter = StratifiedKFold(n_splits=5, shuffle=True, random_state=seed)
            for fold, (train_idx, valid_idx) in enumerate(splitter.split(X, strata), start=1):
                fold_predictions = _fit_predict_fold(
                    X.iloc[train_idx], X.iloc[valid_idx], conversion[train_idx],
                    treatment[train_idx], seed + fold * 100,
                )
                for name, values in fold_predictions.items():
                    predictions[name][valid_idx] = values
                print(f"RQ1 pair={group}_vs_control seed={seed} fold={fold}/5 complete", flush=True)
            for name, values in predictions.items():
                predictions_by_model[name].append(values)

        # Average the five independent out-of-fold scores before selecting customers.
        scores = {name: np.mean(values, axis=0) for name, values in predictions_by_model.items()}
        policy_masks: dict[str, np.ndarray] = {}
        for k in RQ1_BUDGETS:
            for cost in CONTACT_COSTS:
                for discount in DISCOUNTS:
                    for name, score in scores.items():
                        if name == "random":
                            policy_name = "random"
                            policy_score = score
                        elif name == "response_baseline":
                            policy_name = "response_baseline"
                            policy_score = score
                        else:
                            policy_name = f"uplift:{name}"
                            policy_score = score
                        selected = _choose(policy_score, k)
                        metrics = _observed_metrics(
                            selected, treatment, conversion, spend, cost, discount
                        )
                        metric_rows.append({
                            "pair": f"{group}_vs_control", "policy": policy_name,
                            "model": name, "budget": k, "contact_cost": cost,
                            "discount": discount, **metrics,
                        })
                    for name in UPLIFT_MODELS:
                        p_t = scores["response_baseline"]
                        profit_score = scores[name] * MARGIN - discount * p_t - cost
                        policy_name = f"profit_uplift:{name}"
                        selected = _choose(profit_score, k, positive_only=True)
                        metrics = _observed_metrics(
                            selected, treatment, conversion, spend, cost, discount
                        )
                        metric_rows.append({
                            "pair": f"{group}_vs_control", "policy": policy_name,
                            "model": name, "budget": k, "contact_cost": cost,
                            "discount": discount, **metrics,
                        })
                    if (k, cost, discount) == (BOOTSTRAP_BUDGET, BOOTSTRAP_CONTACT_COST, BOOTSTRAP_DISCOUNT):
                        policy_masks = {
                            "random": _choose(scores["random"], k),
                            "response_baseline": _choose(scores["response_baseline"], k),
                        }
                        for name in UPLIFT_MODELS:
                            policy_masks[f"uplift:{name}"] = _choose(scores[name], k)
                            profit_score = scores[name] * MARGIN - discount * scores["response_baseline"] - cost
                            policy_masks[f"profit_uplift:{name}"] = _choose(profit_score, k, positive_only=True)
        bootstrap_rows.extend(
            {"pair": f"{group}_vs_control", **row}
            for row in _bootstrap_policy_differences(
                policy_masks, treatment, conversion, spend, np.random.default_rng(20261218)
            )
        )

    out_dir = root / "lab" / "reports" / "tables" / "hillstrom_modeling"
    out_dir.mkdir(parents=True, exist_ok=True)
    metrics_path = out_dir / "hillstrom_rq1_policy_metrics.csv"
    bootstrap_path = out_dir / "hillstrom_rq1_paired_bootstrap.csv"
    metrics = pd.DataFrame(metric_rows)
    bootstrap = pd.DataFrame(bootstrap_rows)
    metrics.to_csv(metrics_path, index=False)
    bootstrap.to_csv(bootstrap_path, index=False)
    active = mlflow.active_run()
    if active is None or active.info.run_id != mlflow_run_id:
        raise RuntimeError("train_hillstrom_rq1 must run in the supplied active MLflow run.")
    mlflow.log_params({
        "commit_sha": commit_sha, "analysis_plan": "analysis-plan-v2.8",
        "dataset_sha256": source_hash, "outcome": "conversion",
        "pairs": "men_vs_control;women_vs_control", "seeds": ",".join(map(str, SEEDS)),
        "folds": 5, "lightgbm_params": str(LIGHTGBM_PARAMS),
        "margin": MARGIN, "contact_cost_grid": str(CONTACT_COSTS),
        "discount_grid": str(DISCOUNTS), "bootstrap_reps": BOOTSTRAP_REPS,
        "bootstrap_reference": f"k={BOOTSTRAP_BUDGET};c={BOOTSTRAP_CONTACT_COST};delta={BOOTSTRAP_DISCOUNT}",
        "spend_metric": "gross_incremental_spend; net spend profit not calculated",
    })
    mlflow.log_artifact(str(metrics_path))
    mlflow.log_artifact(str(bootstrap_path))
    return {"run_id": mlflow_run_id, "source_sha256": source_hash,
            "metrics_path": metrics_path, "bootstrap_path": bootstrap_path,
            "metrics": metrics, "bootstrap": bootstrap}
