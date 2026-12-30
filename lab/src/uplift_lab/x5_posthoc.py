"""Post-hoc X5 policy comparisons defined in D-012.

The official D-011 run did not store customer scores, so the learners are refitted
with the parameters it selected. Nothing is tuned here, and the run stops if the
refitted policies differ from the official RQ1 table.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

import mlflow
import numpy as np
import pandas as pd

from uplift_lab.data import default_raw_dir, sha256_file
from uplift_lab.features import build_x5_analysis_frame
from uplift_lab.x5_modeling import (
    BOOTSTRAP_COST,
    BOOTSTRAP_DISCOUNTS,
    BOOTSTRAP_REPS,
    LEARNERS,
    MARGIN,
    UPLIFT_LEARNERS,
    X5_BUDGETS,
    X5_SEED,
    _encode_pair,
    _feature_columns,
    _fit_one,
    _policy_masks,
    _profit,
    _split_indices,
)

BOOTSTRAP_SEED = 20261228  # Same customer resamples as the official D-011 bootstrap.
CONFIGS = ("primary", "reference")
PARAM_TYPES = {"n_estimators": int, "learning_rate": float, "num_leaves": int,
               "min_child_samples": int, "reg_lambda": float}


def _bootstrap_counts(n: int, reps: int, seed: int) -> np.ndarray:
    """Number of times each customer appears in each resample (reps x customers)."""
    rng = np.random.default_rng(seed)
    return np.stack([np.bincount(rng.integers(0, n, size=n), minlength=n)
                     for _ in range(reps)]).astype(np.float64)


def _bootstrap_profit(
    counts: np.ndarray, selected: np.ndarray, treatment: np.ndarray,
    outcome: np.ndarray, contact_cost: float, discount: float,
) -> np.ndarray:
    """Vectorised `_profit`: 0 when nobody is selected, NaN when one arm is missing."""
    treated = (selected & (treatment == 1)).astype(np.float64)
    control = (selected & (treatment == 0)).astype(np.float64)
    n_t, n_c = counts @ treated, counts @ control
    with np.errstate(divide="ignore", invalid="ignore"):
        p_t = (counts @ (treated * outcome)) / n_t
        p_c = (counts @ (control * outcome)) / n_c
        profit = (n_t + n_c) * ((p_t - p_c) * MARGIN - discount * p_t - contact_cost)
    profit[(n_t == 0) | (n_c == 0)] = np.nan
    profit[(n_t + n_c) == 0] = 0.0
    return profit


def _undefined_reason(selected: np.ndarray, treatment: np.ndarray) -> str:
    if not selected.any():
        return ""
    if not (selected & (treatment == 1)).any():
        return "no treated customer selected"
    if not (selected & (treatment == 0)).any():
        return "no control customer selected"
    return ""


def compare_policies(
    masks: dict[str, np.ndarray], treatment: np.ndarray, outcome: np.ndarray,
    counts: np.ndarray, contact_cost: float, discount: float,
) -> list[dict[str, Any]]:
    """Paired D-012 differences for one configuration, budget and cost cell.

    `random_expected` is the average over all random rankings: the selected share
    times the profit of contacting everyone. `random_draw` is the single seeded
    ranking reported in the official table and carries its own sampling noise.
    """
    everyone = np.ones(len(treatment), dtype=bool)
    share = masks["random"].mean()

    def observed(mask: np.ndarray) -> float:
        return _profit(mask, treatment, outcome, contact_cost, discount)

    def resampled(mask: np.ndarray) -> np.ndarray:
        return _bootstrap_profit(counts, mask, treatment, outcome, contact_cost, discount)

    expected = share * observed(everyone)
    boot_expected = share * resampled(everyone)
    draw, boot_draw = observed(masks["random"]), resampled(masks["random"])
    rows = []
    for learner in UPLIFT_LEARNERS:
        uplift_mask = masks[f"uplift:{learner}"]
        profit_mask = masks[f"profit_uplift:{learner}"]
        uplift, boot_uplift = observed(uplift_mask), resampled(uplift_mask)
        profit, boot_profit = observed(profit_mask), resampled(profit_mask)
        for comparison, mask, reference_mask, value, reference, boot in (
            ("uplift_minus_random_expected", uplift_mask, everyone,
             uplift, expected, boot_uplift - boot_expected),
            ("uplift_minus_random_draw", uplift_mask, masks["random"],
             uplift, draw, boot_uplift - boot_draw),
            ("profit_uplift_minus_uplift", profit_mask, uplift_mask,
             profit, uplift, boot_profit - boot_uplift),
        ):
            reason = (_undefined_reason(mask, treatment)
                      or _undefined_reason(reference_mask, treatment))
            valid = boot[np.isfinite(boot)]
            has_ci = valid.size > 0 and not reason
            rows.append({
                "comparison": comparison, "learner": learner,
                "n_selected": int(mask.sum()),
                "policy_profit": value, "reference_profit": reference,
                "difference": value - reference,
                "ci95_lower": float(np.quantile(valid, 0.025)) if has_ci else np.nan,
                "ci95_upper": float(np.quantile(valid, 0.975)) if has_ci else np.nan,
                "bootstrap_reps": len(counts), "bootstrap_valid_reps": int(valid.size),
                "undefined_reason": reason,
            })
    return rows


def refit_official_scores(
    df: pd.DataFrame, config: str, selected_params: pd.DataFrame,
    train_val_idx: np.ndarray, test_idx: np.ndarray,
) -> dict[str, np.ndarray]:
    """Repeat the final D-011 fit (train + validation) with its selected parameters."""
    numeric, categorical = _feature_columns(config)
    features = df[[*numeric, *categorical]]
    x_train, x_test = _encode_pair(
        features.iloc[train_val_idx], features.iloc[test_idx], config
    )
    y = df["target"].to_numpy(dtype=np.int8)[train_val_idx]
    treatment = df["treatment"].to_numpy(dtype=np.int8)[train_val_idx]
    params = selected_params[selected_params["config"] == config].set_index("learner")
    scores = {"random": np.random.default_rng(X5_SEED).random(len(test_idx))}
    for learner in LEARNERS:
        chosen = {name: cast(params.loc[learner, name]) for name, cast in PARAM_TYPES.items()}
        scores[learner] = _fit_one(learner, x_train, y, treatment, x_test, chosen, X5_SEED)
    return scores


def check_against_official(
    masks: dict[str, np.ndarray], treatment: np.ndarray, outcome: np.ndarray,
    official: pd.DataFrame, config: str, budget: float, discount: float,
) -> None:
    """Stop unless every policy matches the official RQ1 table in this cell."""
    cell = official[
        (official["config"] == config) & np.isclose(official["budget"], budget)
        & np.isclose(official["contact_cost"], BOOTSTRAP_COST)
        & np.isclose(official["discount"], discount)
    ].set_index("policy")
    for policy, mask in masks.items():
        profit = _profit(mask, treatment, outcome, BOOTSTRAP_COST, discount)
        row = cell.loc[policy]
        if int(row["n_selected"]) != int(mask.sum()) or not np.isclose(
            row["observed_profit"], profit, rtol=0, atol=1e-6, equal_nan=True
        ):
            raise RuntimeError(
                f"Refit differs from the official D-011 table: {config}, {policy}, "
                f"budget={budget}, discount={discount}."
            )


def run_x5_posthoc(
    tables_dir: Path, out_dir: Path, commit_sha: str,
    data_home: Path | None = None, interim_home: Path | None = None,
) -> dict[str, Any]:
    """Refit, verify against D-011, then write the D-012 comparison table."""
    active = mlflow.active_run()
    if active is None:
        raise RuntimeError("run_x5_posthoc must run inside an active MLflow run.")
    data_home = Path(data_home) if data_home else default_raw_dir() / "x5"
    selected_params = pd.read_csv(Path(tables_dir) / "x5_selected_parameters.csv")
    official = pd.read_csv(Path(tables_dir) / "x5_rq1_policy_metrics.csv")
    df = build_x5_analysis_frame(data_home=data_home, interim_home=interim_home,
                                 download_if_missing=False)
    train_idx, val_idx, test_idx = _split_indices(df)
    train_val_idx = np.concatenate([train_idx, val_idx])
    treatment = df["treatment"].to_numpy(dtype=np.int8)[test_idx]
    outcome = df["target"].to_numpy(dtype=np.int8)[test_idx]

    cells: list[tuple[str, float, float, dict[str, np.ndarray]]] = []
    for config in CONFIGS:
        scores = refit_official_scores(df, config, selected_params, train_val_idx, test_idx)
        for discount in BOOTSTRAP_DISCOUNTS:
            for budget in X5_BUDGETS:
                masks = _policy_masks(scores, budget, BOOTSTRAP_COST, discount)
                check_against_official(masks, treatment, outcome, official,
                                       config, budget, discount)
                cells.append((config, budget, discount, masks))

    counts = _bootstrap_counts(len(test_idx), BOOTSTRAP_REPS, BOOTSTRAP_SEED)
    rows = []
    for config, budget, discount, masks in cells:
        for row in compare_policies(masks, treatment, outcome, counts,
                                    BOOTSTRAP_COST, discount):
            rows.append({"config": config, "budget": budget,
                         "contact_cost": BOOTSTRAP_COST, "discount": discount, **row})
    result = pd.DataFrame(rows)
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    path = out_dir / "x5_posthoc_policy_comparisons.csv"
    result.to_csv(path, index=False)

    mlflow.log_params({
        "commit_sha": commit_sha, "decision": "D-012", "n_test": len(test_idx),
        "contact_cost": BOOTSTRAP_COST, "discounts": str(BOOTSTRAP_DISCOUNTS),
        "budgets": str(X5_BUDGETS), "bootstrap_reps": BOOTSTRAP_REPS,
        "bootstrap_seed": BOOTSTRAP_SEED, "matches_official_rq1": True,
    })
    for name in ("clients.csv", "purchases.csv", "uplift_train.csv"):
        mlflow.log_param(f"sha256_{name.replace('.', '_')}", sha256_file(data_home / name))
    mlflow.log_artifact(str(path))
    return {"run_id": active.info.run_id, "path": path, "comparisons": result}
