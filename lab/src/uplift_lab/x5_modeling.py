"""Locked-split X5 uplift training and policy/fairness evaluation."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import mlflow
import numpy as np
import pandas as pd
from econml.dml import CausalForestDML
from lightgbm import LGBMClassifier, LGBMRegressor
from sklearn.compose import ColumnTransformer
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import train_test_split
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder
from sklift.metrics import qini_auc_score, uplift_auc_score, uplift_at_k

from uplift_lab.data import default_raw_dir, sha256_file
from uplift_lab.features import build_x5_analysis_frame

X5_SEED = 42
X5_BUDGETS = (0.05, 0.10, 0.20, 0.30, 0.40, 0.50, 1.00)
X5_COSTS = (0.01, 0.05, 0.10, 0.50)
X5_DISCOUNTS = (0.0, 0.25, 0.50, 0.75, 1.0, 2.0, 3.0, 5.0)
X5_GRID = (
    {"n_estimators": 100, "learning_rate": 0.05, "num_leaves": 7,
     "min_child_samples": 50, "reg_lambda": 1.0},
    {"n_estimators": 100, "learning_rate": 0.05, "num_leaves": 15,
     "min_child_samples": 50, "reg_lambda": 1.0},
    {"n_estimators": 200, "learning_rate": 0.05, "num_leaves": 7,
     "min_child_samples": 50, "reg_lambda": 1.0},
    {"n_estimators": 200, "learning_rate": 0.05, "num_leaves": 15,
     "min_child_samples": 50, "reg_lambda": 1.0},
)
MARGIN = 10.0
BOOTSTRAP_REPS = 1000
BOOTSTRAP_COST = 0.05
BOOTSTRAP_DISCOUNT = 1.0
LEARNERS = ("response_baseline", "s_learner", "t_learner", "x_learner",
            "class_transformation", "causal_forest")
UPLIFT_LEARNERS = LEARNERS[1:]
BASE_NUMERIC = (
    "frequency", "monetary", "avg_basket", "std_basket", "total_units",
    "n_active_days", "tenure_days", "recency_days", "no_pre_purchase",
)


def _split_indices(df: pd.DataFrame) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    treatment = df["treatment"].to_numpy(dtype=np.int8)
    outcome = df["target"].to_numpy(dtype=np.int8)
    strata = treatment.astype(str) + "_" + outcome.astype(str)
    train_idx, rest_idx = train_test_split(
        np.arange(len(df)), train_size=0.60, random_state=X5_SEED, stratify=strata
    )
    val_idx, test_idx = train_test_split(
        rest_idx, test_size=0.50, random_state=X5_SEED, stratify=strata[rest_idx]
    )
    if (len(train_idx), len(val_idx), len(test_idx)) != (120023, 40008, 40008):
        raise ValueError("X5 split sizes differ from the registered 120023/40008/40008.")
    return train_idx, val_idx, test_idx


def _feature_columns(config: str) -> tuple[list[str], list[str]]:
    numeric = list(BASE_NUMERIC)
    categorical: list[str] = []
    if config == "reference":
        categorical = ["gender", "age_band"]
    elif config != "primary":
        raise ValueError("config must be 'primary' or 'reference'.")
    return numeric, categorical


def _encode_pair(
    train: pd.DataFrame, evaluate: pd.DataFrame, config: str
) -> tuple[np.ndarray, np.ndarray]:
    numeric, categorical = _feature_columns(config)
    transformers = [
        ("numeric", SimpleImputer(strategy="median", keep_empty_features=True), numeric),
    ]
    if categorical:
        transformers.append(("categorical", Pipeline([
                ("imputer", SimpleImputer(strategy="constant", fill_value="unknown")),
                ("onehot", OneHotEncoder(handle_unknown="ignore", sparse_output=False)),
            ]), categorical))
    transformer = ColumnTransformer(
        transformers,
        remainder="drop", sparse_threshold=0,
    )
    x_train = np.asarray(transformer.fit_transform(train), dtype=np.float32)
    x_eval = np.asarray(transformer.transform(evaluate), dtype=np.float32)
    if not np.isfinite(x_train).all() or not np.isfinite(x_eval).all():
        raise ValueError("Non-finite values remain after X5 feature preprocessing.")
    return x_train, x_eval


def _lgbm_classifier(params: dict[str, Any], seed: int) -> LGBMClassifier:
    return LGBMClassifier(**params, verbosity=-1, n_jobs=-1, random_state=seed)


def _lgbm_regressor(params: dict[str, Any], seed: int) -> LGBMRegressor:
    return LGBMRegressor(**params, verbosity=-1, n_jobs=-1, random_state=seed)


def _probability(model: LGBMClassifier, x: np.ndarray) -> np.ndarray:
    return model.predict_proba(x)[:, list(model.classes_).index(1)]


def _fit_one(
    name: str,
    x: np.ndarray,
    y: np.ndarray,
    treatment: np.ndarray,
    x_eval: np.ndarray,
    params: dict[str, Any],
    seed: int,
) -> np.ndarray:
    y = np.asarray(y, dtype=np.int8)
    treatment = np.asarray(treatment, dtype=np.int8)
    if name == "response_baseline":
        model = _lgbm_classifier(params, seed)
        model.fit(x[treatment == 1], y[treatment == 1])
        return _probability(model, x_eval)
    if name == "s_learner":
        model = _lgbm_classifier(params, seed + 1)
        model.fit(np.column_stack([x, treatment]), y)
        xt = np.column_stack([x_eval, np.ones(len(x_eval), dtype=np.int8)])
        xc = np.column_stack([x_eval, np.zeros(len(x_eval), dtype=np.int8)])
        return _probability(model, xt) - _probability(model, xc)
    if name == "t_learner":
        mt, mc = _lgbm_classifier(params, seed + 2), _lgbm_classifier(params, seed + 3)
        mt.fit(x[treatment == 1], y[treatment == 1])
        mc.fit(x[treatment == 0], y[treatment == 0])
        return _probability(mt, x_eval) - _probability(mc, x_eval)
    if name == "x_learner":
        mt, mc = _lgbm_classifier(params, seed + 4), _lgbm_classifier(params, seed + 5)
        mt.fit(x[treatment == 1], y[treatment == 1])
        mc.fit(x[treatment == 0], y[treatment == 0])
        tau_t, tau_c = _lgbm_regressor(params, seed + 6), _lgbm_regressor(params, seed + 7)
        tau_t.fit(x[treatment == 1], y[treatment == 1] - _probability(mc, x[treatment == 1]))
        tau_c.fit(x[treatment == 0], _probability(mt, x[treatment == 0]) - y[treatment == 0])
        propensity = float(treatment.mean())
        return propensity * tau_c.predict(x_eval) + (1.0 - propensity) * tau_t.predict(x_eval)
    if name == "class_transformation":
        if not np.isclose(treatment.mean(), 0.5, atol=0.02):
            raise ValueError("X5 class transformation requires balanced treatment allocation.")
        z = y * treatment + (1 - y) * (1 - treatment)
        model = _lgbm_classifier(params, seed + 8)
        model.fit(x, z)
        return 2.0 * _probability(model, x_eval) - 1.0
    if name == "causal_forest":
        forest = CausalForestDML(
            model_y=_lgbm_regressor(params, seed + 9),
            model_t=LogisticRegression(max_iter=1000, random_state=seed),
            discrete_treatment=True, n_estimators=100, subforest_size=4,
            min_samples_leaf=50, max_samples=0.45, cv=2,
            random_state=seed, n_jobs=1, verbose=0,
        )
        forest.fit(y.astype(float), treatment, X=x)
        return np.asarray(forest.effect(x_eval)).reshape(-1)
    raise ValueError(f"Unknown learner: {name}")


def _qini(y: np.ndarray, treatment: np.ndarray, score: np.ndarray) -> float:
    return float(qini_auc_score(y, score, treatment))


def _choose(scores: np.ndarray, budget: float, positive_only: bool = False) -> np.ndarray:
    n = len(scores)
    n_top = max(1, int(np.ceil(n * budget)))
    selected = np.zeros(n, dtype=bool)
    selected[np.argsort(-scores, kind="stable")[:n_top]] = True
    if positive_only:
        selected &= scores > 0
    return selected


def _profit(
    selected: np.ndarray, treatment: np.ndarray, outcome: np.ndarray,
    contact_cost: float, discount: float,
) -> float:
    chosen = selected
    if not chosen.any():
        return 0.0
    treated = chosen & (treatment == 1)
    control = chosen & (treatment == 0)
    if not treated.any() or not control.any():
        return float("nan")
    p_t = float(outcome[treated].mean())
    p_c = float(outcome[control].mean())
    return float(chosen.sum() * ((p_t - p_c) * MARGIN - discount * p_t - contact_cost))


def _policy_masks(
    scores: dict[str, np.ndarray], budget: float, cost: float, discount: float
) -> dict[str, np.ndarray]:
    masks = {
        "random": _choose(scores["random"], budget),
        "response_baseline": _choose(scores["response_baseline"], budget),
    }
    for learner in UPLIFT_LEARNERS:
        masks[f"uplift:{learner}"] = _choose(scores[learner], budget)
        expected = scores[learner] * MARGIN - discount * scores["response_baseline"] - cost
        masks[f"profit_uplift:{learner}"] = _choose(expected, budget, positive_only=True)
    return masks


def _evaluate_config(
    df: pd.DataFrame,
    config: str,
    train_idx: np.ndarray,
    val_idx: np.ndarray,
    test_idx: np.ndarray,
) -> dict[str, Any]:
    feature_cols = [*_feature_columns(config)[0], *_feature_columns(config)[1]]
    X = df[feature_cols].copy()
    y = df["target"].to_numpy(dtype=np.int8)
    treatment = df["treatment"].to_numpy(dtype=np.int8)
    x_train, x_val = _encode_pair(X.iloc[train_idx], X.iloc[val_idx], config)
    y_train, t_train = y[train_idx], treatment[train_idx]
    y_val, t_val = y[val_idx], treatment[val_idx]

    validation_rows: list[dict[str, Any]] = []
    best: dict[str, tuple[float, dict[str, Any]]] = {}
    for grid_idx, params in enumerate(X5_GRID, start=1):
        for learner in LEARNERS[:-1]:
            score = _fit_one(learner, x_train, y_train, t_train, x_val, params, X5_SEED + grid_idx)
            metric = _qini(y_val, t_val, score)
            validation_rows.append({"config": config, "learner": learner,
                                    "grid_id": grid_idx, **params, "validation_qini": metric})
            if learner not in best or metric > best[learner][0]:
                best[learner] = (metric, params)
    forest_score = _fit_one("causal_forest", x_train, y_train, t_train, x_val,
                            X5_GRID[-1], X5_SEED)
    forest_qini = _qini(y_val, t_val, forest_score)
    best["causal_forest"] = (forest_qini, X5_GRID[-1])
    validation_rows.append({"config": config, "learner": "causal_forest", "grid_id": "fixed",
                            **X5_GRID[-1], "validation_qini": forest_qini})

    train_val_idx = np.concatenate([train_idx, val_idx])
    x_trainval, x_test = _encode_pair(X.iloc[train_val_idx], X.iloc[test_idx], config)
    scores: dict[str, np.ndarray] = {
        "random": np.random.default_rng(X5_SEED).random(len(test_idx))
    }
    selected_params = []
    for learner in LEARNERS:
        metric, params = best[learner]
        scores[learner] = _fit_one(
            learner, x_trainval, y[train_val_idx], treatment[train_val_idx],
            x_test, params, X5_SEED,
        )
        selected_params.append({"config": config, "learner": learner,
                                "validation_qini": metric, **params})
    return {
        "scores": scores,
        "validation": pd.DataFrame(validation_rows),
        "selected_params": pd.DataFrame(selected_params),
        "test_idx": test_idx,
        "test_y": y[test_idx],
        "test_treatment": treatment[test_idx],
    }


def _fairness_rows(
    df: pd.DataFrame, test_idx: np.ndarray, config: str,
    policy_masks: dict[float, dict[str, np.ndarray]], treatment: np.ndarray,
    outcome: np.ndarray,
) -> list[dict[str, Any]]:
    rows = []
    groups = df.iloc[test_idx].reset_index(drop=True)
    for budget, masks in policy_masks.items():
        for policy, selected in masks.items():
            for attribute in ("gender", "age_band"):
                group_values = groups[attribute].fillna("unknown").astype(str)
                rates: dict[str, float] = {}
                group_masks: dict[str, np.ndarray] = {}
                for value in sorted(group_values.unique()):
                    group = group_values.eq(value).to_numpy()
                    group_masks[value] = group
                    rates[value] = (float((selected & group).sum() / group.sum())
                                    if group.any() else np.nan)
                finite_rates = [rate for rate in rates.values() if np.isfinite(rate)]
                min_max_ratio = (min(finite_rates) / max(finite_rates)
                                 if finite_rates and max(finite_rates) > 0 else np.nan)
                for value, group in group_masks.items():
                    group_selected = selected & group
                    treated = group_selected & (treatment == 1)
                    control = group_selected & (treatment == 0)
                    uplift = (float(outcome[treated].mean() - outcome[control].mean())
                              if treated.any() and control.any() else np.nan)
                    rows.append({
                        "config": config, "policy": policy, "budget": budget,
                        "attribute": attribute, "group": value,
                        "group_n": int(group.sum()), "selected_n": int(group_selected.sum()),
                        "selection_rate": rates[value],
                        "selection_rate_min_max_ratio": min_max_ratio,
                        "observed_uplift_in_selected": uplift,
                    })
    return rows


def _decile_rows(
    config: str, y: np.ndarray, treatment: np.ndarray,
    scores: dict[str, np.ndarray],
) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    for learner in UPLIFT_LEARNERS:
        score = pd.Series(scores[learner])
        bins = (pd.qcut(score, q=10, labels=False, duplicates="drop")
                if score.nunique(dropna=True) > 1 else pd.Series(np.zeros(len(score), dtype=int)))
        bins = bins.fillna(0).astype(int)
        decile = int(bins.max()) - bins + 1
        frame = pd.DataFrame({"decile_high_to_low": decile, "score": score,
                              "target": y, "treatment": treatment})
        for value, group in frame.groupby("decile_high_to_low", sort=True):
            treated = group.loc[group.treatment == 1, "target"].to_numpy(dtype=float)
            control = group.loc[group.treatment == 0, "target"].to_numpy(dtype=float)
            if treated.size and control.size:
                observed = float(treated.mean() - control.mean())
                se = float(np.sqrt(treated.var(ddof=1) / len(treated)
                                   + control.var(ddof=1) / len(control)))
            else:
                observed, se = np.nan, np.nan
            rows.append({
                "config": config, "learner": learner,
                "decile_high_to_low": int(value), "n": len(group),
                "n_treatment": int((group.treatment == 1).sum()),
                "n_control": int((group.treatment == 0).sum()),
                "mean_predicted_uplift": float(group.score.mean()),
                "observed_uplift": observed, "observed_uplift_se": se,
            })
    return rows


def train_x5(
    root: Path, mlflow_run_id: str, commit_sha: str,
    data_home: Path | None = None, interim_home: Path | None = None,
) -> dict[str, Any]:
    root = Path(root).resolve()
    data_home = Path(data_home) if data_home else default_raw_dir() / "x5"
    df = build_x5_analysis_frame(data_home=data_home, interim_home=interim_home,
                                 download_if_missing=False)
    train_idx, val_idx, test_idx = _split_indices(df)
    configs = {
        config: _evaluate_config(df, config, train_idx, val_idx, test_idx)
        for config in ("primary", "reference")
    }
    y_test = df.iloc[test_idx]["target"].to_numpy(dtype=np.int8)
    t_test = df.iloc[test_idx]["treatment"].to_numpy(dtype=np.int8)
    result_rows: list[dict[str, Any]] = []
    rq2_rows: list[dict[str, Any]] = []
    fairness_rows: list[dict[str, Any]] = []
    decile_rows: list[dict[str, Any]] = []
    bootstrap_rows: list[dict[str, Any]] = []
    masks_for_bootstrap: dict[str, dict[float, dict[str, np.ndarray]]] = {}
    for config, fitted in configs.items():
        scores = fitted["scores"]
        for learner, score in scores.items():
            metrics = {"qini_normalized": _qini(y_test, t_test, score),
                       "auuc_normalized": float(uplift_auc_score(y_test, score, t_test))}
            for budget in X5_BUDGETS:
                metrics[f"uplift_at_{int(budget * 100)}pct"] = float(
                    uplift_at_k(y_test, score, t_test, strategy="overall", k=budget)
                )
            rq2_rows.append({"config": config, "learner": learner,
                             "n_test": len(test_idx), **metrics})
        decile_rows.extend(_decile_rows(config, y_test, t_test, scores))
        config_masks: dict[float, dict[str, np.ndarray]] = {}
        for budget in X5_BUDGETS:
            reference_masks = _policy_masks(
                scores, budget, BOOTSTRAP_COST, BOOTSTRAP_DISCOUNT
            )
            config_masks[budget] = reference_masks
            for cost in X5_COSTS:
                for discount in X5_DISCOUNTS:
                    masks = _policy_masks(scores, budget, cost, discount)
                    for policy, selected in masks.items():
                        result_rows.append({
                            "config": config, "policy": policy, "budget": budget,
                            "contact_cost": cost, "discount": discount,
                            "n_selected": int(selected.sum()),
                            "observed_profit": _profit(selected, t_test, y_test, cost, discount),
                        })
            fairness_rows.extend(_fairness_rows(
                df, test_idx, config, {budget: reference_masks}, t_test, y_test
            ))
        masks_for_bootstrap[config] = config_masks
    rng = np.random.default_rng(20261228)
    policies = list(masks_for_bootstrap["primary"][X5_BUDGETS[0]])
    boot_policy = {budget: {name: np.empty(BOOTSTRAP_REPS) for name in policies}
                   for budget in X5_BUDGETS}
    boot_primary = {budget: {name: np.empty(BOOTSTRAP_REPS) for name in policies}
                    for budget in X5_BUDGETS}
    boot_reference = {budget: {name: np.empty(BOOTSTRAP_REPS) for name in policies}
                      for budget in X5_BUDGETS}
    for rep in range(BOOTSTRAP_REPS):
        # One paired customer resample is shared across both configs, every policy,
        # and every registered budget in this replicate.
        sample = rng.integers(0, len(test_idx), size=len(test_idx))
        sampled_t, sampled_y = t_test[sample], y_test[sample]
        for budget in X5_BUDGETS:
            primary = masks_for_bootstrap["primary"][budget]
            reference = masks_for_bootstrap["reference"][budget]
            for name in policies:
                p_val = _profit(primary[name][sample], sampled_t, sampled_y,
                                BOOTSTRAP_COST, BOOTSTRAP_DISCOUNT)
                r_val = _profit(reference[name][sample], sampled_t, sampled_y,
                                BOOTSTRAP_COST, BOOTSTRAP_DISCOUNT)
                boot_primary[budget][name][rep] = p_val
                boot_reference[budget][name][rep] = r_val
                if name != "response_baseline":
                    baseline = _profit(primary["response_baseline"][sample], sampled_t,
                                       sampled_y, BOOTSTRAP_COST, BOOTSTRAP_DISCOUNT)
                    boot_policy[budget][name][rep] = p_val - baseline
    for budget in X5_BUDGETS:
        for name in policies:
            if name != "response_baseline":
                vals = boot_policy[budget][name][np.isfinite(boot_policy[budget][name])]
                bootstrap_rows.append({
                    "comparison": "policy_minus_primary_response_baseline",
                    "config": "primary", "policy": name, "budget": budget,
                    "contact_cost": BOOTSTRAP_COST, "discount": BOOTSTRAP_DISCOUNT,
                    "bootstrap_reps": BOOTSTRAP_REPS,
                    "bootstrap_valid_reps": int(vals.size),
                    "difference_mean": float(vals.mean()) if vals.size else np.nan,
                    "ci95_lower": float(np.quantile(vals, 0.025)) if vals.size else np.nan,
                    "ci95_upper": float(np.quantile(vals, 0.975)) if vals.size else np.nan,
                })
            delta = boot_reference[budget][name] - boot_primary[budget][name]
            delta = delta[np.isfinite(delta)]
            bootstrap_rows.append({
                "comparison": "reference_minus_primary_fairness_price",
                "config": "both", "policy": name, "budget": budget,
                "contact_cost": BOOTSTRAP_COST, "discount": BOOTSTRAP_DISCOUNT,
                "bootstrap_reps": BOOTSTRAP_REPS,
                "bootstrap_valid_reps": int(delta.size),
                "difference_mean": float(delta.mean()) if delta.size else np.nan,
                "ci95_lower": float(np.quantile(delta, 0.025)) if delta.size else np.nan,
                "ci95_upper": float(np.quantile(delta, 0.975)) if delta.size else np.nan,
            })

    out_dir = root / "lab" / "reports" / "tables" / "x5_modeling"
    out_dir.mkdir(parents=True, exist_ok=True)
    paths = {
        "validation": out_dir / "x5_validation_grid.csv",
        "selected_params": out_dir / "x5_selected_parameters.csv",
        "rq2": out_dir / "x5_rq2_metrics.csv",
        "rq1": out_dir / "x5_rq1_policy_metrics.csv",
        "deciles": out_dir / "x5_rq2_decile_diagnostics.csv",
        "fairness": out_dir / "x5_fairness_metrics.csv",
        "bootstrap": out_dir / "x5_paired_bootstrap.csv",
    }
    pd.concat([v["validation"] for v in configs.values()], ignore_index=True).to_csv(paths["validation"], index=False)
    pd.concat([v["selected_params"] for v in configs.values()], ignore_index=True).to_csv(paths["selected_params"], index=False)
    pd.DataFrame(rq2_rows).to_csv(paths["rq2"], index=False)
    pd.DataFrame(result_rows).to_csv(paths["rq1"], index=False)
    pd.DataFrame(decile_rows).to_csv(paths["deciles"], index=False)
    pd.DataFrame(fairness_rows).to_csv(paths["fairness"], index=False)
    pd.DataFrame(bootstrap_rows).to_csv(paths["bootstrap"], index=False)

    hashes = {name: sha256_file(data_home / name) for name in
              ("clients.csv", "purchases.csv", "uplift_train.csv")}
    active = mlflow.active_run()
    if active is None or active.info.run_id != mlflow_run_id:
        raise RuntimeError("train_x5 must run inside the supplied active MLflow run.")
    mlflow.log_params({
        "commit_sha": commit_sha, "git_status": "clean", "analysis_plan": "analysis-plan-v2.8",
        "split_seed": X5_SEED, "n_train": len(train_idx), "n_validation": len(val_idx),
        "n_test": len(test_idx), "budget_grid": str(X5_BUDGETS),
        "contact_cost_grid": str(X5_COSTS), "discount_grid": str(X5_DISCOUNTS),
        "bootstrap_reps": BOOTSTRAP_REPS,
    })
    for filename, digest in hashes.items():
        mlflow.log_param(f"sha256_{filename.replace('.', '_')}", digest)
    for path in paths.values():
        mlflow.log_artifact(str(path))
    return {"run_id": mlflow_run_id, "paths": paths, "hashes": hashes,
            "rq2": pd.DataFrame(rq2_rows), "rq1": pd.DataFrame(result_rows)}
