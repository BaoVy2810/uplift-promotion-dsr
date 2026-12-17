"""Cross-fitted Hillstrom uplift models for the preregistered RQ2 analysis."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd
from econml.dml import CausalForestDML
from lightgbm import LGBMClassifier, LGBMRegressor
from sklearn.compose import ColumnTransformer
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import StratifiedKFold
from sklearn.preprocessing import OneHotEncoder
from sklift.metrics import qini_auc_score, uplift_auc_score, uplift_at_k

from uplift_lab.data import default_raw_dir, load_hillstrom_data, sha256_file

HILLSTROM_FEATURES = [
    "recency", "history_segment", "history", "mens", "womens", "zip_code", "newbie", "channel"
]
NUMERIC_FEATURES = ["recency", "history", "mens", "womens", "newbie"]
CATEGORICAL_FEATURES = ["history_segment", "zip_code", "channel"]
SEEDS = (42, 101, 202, 303, 404)
BUDGETS = (0.05, 0.10, 0.20, 0.30, 0.50)
LIGHTGBM_PARAMS = {
    "n_estimators": 200,
    "learning_rate": 0.05,
    "num_leaves": 15,
    "min_child_samples": 50,
    "reg_lambda": 1.0,
    "verbosity": -1,
    "n_jobs": -1,
}


def _classifier(seed: int) -> LGBMClassifier:
    return LGBMClassifier(**LIGHTGBM_PARAMS, random_state=seed)


def _regressor(seed: int) -> LGBMRegressor:
    return LGBMRegressor(**LIGHTGBM_PARAMS, random_state=seed)


def _probability(model: LGBMClassifier, X: np.ndarray) -> np.ndarray:
    classes = list(model.classes_)
    return model.predict_proba(X)[:, classes.index(1)]


def _fit_predict_fold(
    X_train: pd.DataFrame,
    X_valid: pd.DataFrame,
    y_train: np.ndarray,
    t_train: np.ndarray,
    seed: int,
) -> dict[str, np.ndarray]:
    transform = ColumnTransformer(
        [
            ("numeric", "passthrough", NUMERIC_FEATURES),
            ("categorical", OneHotEncoder(handle_unknown="ignore", sparse_output=False), CATEGORICAL_FEATURES),
        ],
        sparse_threshold=0,
    )
    Xtr = np.asarray(transform.fit_transform(X_train), dtype=np.float32)
    Xva = np.asarray(transform.transform(X_valid), dtype=np.float32)
    y_train = np.asarray(y_train, dtype=np.int8)
    t_train = np.asarray(t_train, dtype=np.int8)
    preds: dict[str, np.ndarray] = {}

    # Response baseline: estimate P(Y=1 | X, T=1) using treated customers only.
    response = _classifier(seed)
    response.fit(Xtr[t_train == 1], y_train[t_train == 1])
    preds["response_baseline"] = _probability(response, Xva)

    # S-Learner: one outcome model, evaluated under both treatment assignments.
    Xtr_s = np.column_stack([Xtr, t_train])
    s_model = _classifier(seed + 1)
    s_model.fit(Xtr_s, y_train)
    Xva_t1 = np.column_stack([Xva, np.ones(len(Xva), dtype=np.int8)])
    Xva_t0 = np.column_stack([Xva, np.zeros(len(Xva), dtype=np.int8)])
    preds["s_learner"] = _probability(s_model, Xva_t1) - _probability(s_model, Xva_t0)

    # T-Learner: separate response models for the two randomized arms.
    model_t = _classifier(seed + 2)
    model_c = _classifier(seed + 3)
    model_t.fit(Xtr[t_train == 1], y_train[t_train == 1])
    model_c.fit(Xtr[t_train == 0], y_train[t_train == 0])
    preds["t_learner"] = _probability(model_t, Xva) - _probability(model_c, Xva)

    # X-Learner: impute treatment effects in each arm and blend by the known
    # randomized assignment share estimated from the training fold.
    mu_t = _classifier(seed + 4)
    mu_c = _classifier(seed + 5)
    mu_t.fit(Xtr[t_train == 1], y_train[t_train == 1])
    mu_c.fit(Xtr[t_train == 0], y_train[t_train == 0])
    tau_t = _regressor(seed + 6)
    tau_c = _regressor(seed + 7)
    tau_t.fit(
        Xtr[t_train == 1],
        y_train[t_train == 1] - _probability(mu_c, Xtr[t_train == 1]),
    )
    tau_c.fit(
        Xtr[t_train == 0],
        _probability(mu_t, Xtr[t_train == 0]) - y_train[t_train == 0],
    )
    propensity = float(t_train.mean())
    preds["x_learner"] = propensity * tau_c.predict(Xva) + (1.0 - propensity) * tau_t.predict(Xva)

    # Balanced class transformation, as registered for the randomized pairs.
    z = y_train * t_train + (1 - y_train) * (1 - t_train)
    cvt = _classifier(seed + 8)
    cvt.fit(Xtr, z)
    preds["class_transformation"] = 2.0 * _probability(cvt, Xva) - 1.0

    # Causal forest, with cross-fitted nuisance estimates inside EconML.
    forest = CausalForestDML(
        model_y=_regressor(seed + 9),
        model_t=LogisticRegression(max_iter=1000, random_state=seed),
        discrete_treatment=True,
        n_estimators=100,
        subforest_size=4,
        min_samples_leaf=50,
        max_samples=0.45,
        cv=2,
        random_state=seed,
        n_jobs=1,
        verbose=0,
    )
    forest.fit(y_train.astype(float), t_train, X=Xtr)
    preds["causal_forest"] = np.asarray(forest.effect(Xva)).reshape(-1)
    return preds


def _pair_data(df: pd.DataFrame, treatment_group: str) -> tuple[pd.DataFrame, np.ndarray, np.ndarray]:
    pair = df.loc[df["group"].isin(["control", treatment_group])].copy().reset_index(drop=True)
    X = pair[HILLSTROM_FEATURES]
    treatment = pair["group"].eq(treatment_group).to_numpy(dtype=np.int8)
    outcome = pair["visit"].to_numpy(dtype=np.int8)
    if set(np.unique(treatment)) != {0, 1}:
        raise ValueError(f"Pair {treatment_group} vs control must contain both randomized arms.")
    return X, treatment, outcome


def _metrics(y: np.ndarray, treatment: np.ndarray, score: np.ndarray) -> dict[str, float]:
    if not np.isfinite(score).all():
        raise ValueError("Non-finite out-of-fold uplift score encountered.")
    result = {
        "qini_auc": float(qini_auc_score(y, score, treatment)),
        "auuc": float(uplift_auc_score(y, score, treatment)),
    }
    for k in BUDGETS:
        result[f"uplift_at_{int(k * 100)}pct"] = float(
            uplift_at_k(y, score, treatment, strategy="overall", k=k)
        )
    return result


def _decile_rows(
    pair: str,
    model_name: str,
    seed: int,
    y: np.ndarray,
    treatment: np.ndarray,
    score: np.ndarray,
) -> list[dict[str, Any]]:
    """Compare mean predicted and observed uplift by score-value quantiles.

    Tied scores stay together; duplicate quantile edges reduce the number of
    groups instead of splitting equal scores by row order.
    """
    if model_name in {"random", "response_baseline"}:
        return []
    score_series = pd.Series(score)
    if score_series.nunique(dropna=True) < 2:
        bins = pd.Series(np.zeros(len(score_series), dtype=int))
    else:
        bins = pd.qcut(score_series, q=10, labels=False, duplicates="drop")
        bins = bins.fillna(0).astype(int)
    top_ranked_bin = int(bins.max())
    deciles = top_ranked_bin - bins + 1
    frame = pd.DataFrame(
        {"decile": deciles, "y": y, "treatment": treatment, "score": score}
    )
    rows = []
    for decile, group in frame.groupby("decile", sort=True):
        treated = group.loc[group["treatment"] == 1, "y"]
        control = group.loc[group["treatment"] == 0, "y"]
        if not len(treated) or not len(control):
            observed, se = np.nan, np.nan
        else:
            p_t, p_c = float(treated.mean()), float(control.mean())
            observed = p_t - p_c
            se = float(np.sqrt(p_t * (1 - p_t) / len(treated) + p_c * (1 - p_c) / len(control)))
        rows.append(
            {
                "pair": pair,
                "outcome": "visit",
                "model": model_name,
                "seed": seed,
                "decile_high_to_low": int(decile),
                "n": int(len(group)),
                "n_treatment": int((group["treatment"] == 1).sum()),
                "n_control": int((group["treatment"] == 0).sum()),
                "mean_predicted_uplift": float(group["score"].mean()),
                "observed_uplift": observed,
                "observed_uplift_se": se,
            }
        )
    return rows


def train_hillstrom_crossfit(
    root: Path,
    mlflow_run_id: str,
    commit_sha: str,
    data_home: Path | None = None,
) -> dict[str, Any]:
    """Train registered Hillstrom RQ2 learners and save OOF ranking metrics."""
    root = Path(root).resolve()
    df = load_hillstrom_data(data_home=data_home)
    rows: list[dict[str, Any]] = []
    decile_rows: list[dict[str, Any]] = []
    source_path = (Path(data_home) if data_home else default_raw_dir()) / "hillstorm_no_indices.csv.gz"
    source_hash = sha256_file(source_path)

    for treatment_group in ("men", "women"):
        X, treatment, outcome = _pair_data(df, treatment_group)
        stratum = np.char.add(
            np.char.add(treatment.astype(str), "_"), outcome.astype(str)
        )
        for seed in SEEDS:
            splitter = StratifiedKFold(n_splits=5, shuffle=True, random_state=seed)
            predictions = {
                name: np.empty(len(X), dtype=np.float64)
                for name in (
                    "random", "response_baseline", "s_learner", "t_learner",
                    "x_learner", "class_transformation", "causal_forest",
                )
            }
            rng = np.random.default_rng(seed)
            predictions["random"] = rng.random(len(X))
            for fold, (train_idx, valid_idx) in enumerate(splitter.split(X, stratum), start=1):
                fold_preds = _fit_predict_fold(
                    X.iloc[train_idx],
                    X.iloc[valid_idx],
                    outcome[train_idx],
                    treatment[train_idx],
                    seed + fold * 100,
                )
                for name, values in fold_preds.items():
                    predictions[name][valid_idx] = values
                print(
                    f"pair={treatment_group}_vs_control seed={seed} fold={fold}/5 complete",
                    flush=True,
                )
            for model_name, score in predictions.items():
                metric_values = _metrics(outcome, treatment, score)
                rows.append(
                    {
                        "dataset": "hillstrom",
                        "pair": f"{treatment_group}_vs_control",
                        "outcome": "visit",
                        "model": model_name,
                        "seed": seed,
                        "n": int(len(outcome)),
                        "treatment_rate": float(treatment.mean()),
                        "visit_rate": float(outcome.mean()),
                        **metric_values,
                    }
                )
                decile_rows.extend(
                    _decile_rows(
                        pair=f"{treatment_group}_vs_control",
                        model_name=model_name,
                        seed=seed,
                        y=outcome,
                        treatment=treatment,
                        score=score,
                    )
                )

    by_seed = pd.DataFrame(rows)
    metric_cols = ["qini_auc", "auuc"] + [f"uplift_at_{int(k * 100)}pct" for k in BUDGETS]
    summary = by_seed.groupby(["dataset", "pair", "outcome", "model"])[metric_cols].agg(["mean", "std"])
    summary.columns = [
        "_".join(str(piece) for piece in column if piece).rstrip("_")
        if isinstance(column, tuple)
        else str(column)
        for column in summary.columns
    ]
    summary = summary.reset_index()
    report_dir = root / "lab" / "reports" / "tables" / "hillstrom_modeling"
    report_dir.mkdir(parents=True, exist_ok=True)
    per_seed_path = report_dir / "hillstrom_rq2_metrics_by_seed.csv"
    summary_path = report_dir / "hillstrom_rq2_metrics_summary.csv"
    deciles_path = report_dir / "hillstrom_rq2_decile_diagnostics.csv"
    by_seed.to_csv(per_seed_path, index=False)
    summary.to_csv(summary_path, index=False)
    pd.DataFrame(decile_rows).to_csv(deciles_path, index=False)

    import mlflow
    active_run = mlflow.active_run()
    if active_run is None or active_run.info.run_id != mlflow_run_id:
        raise RuntimeError("train_hillstrom_crossfit must run inside the supplied active MLflow run.")
    mlflow.log_param("commit_sha", commit_sha)
    mlflow.log_param("analysis_plan", "analysis-plan-v2.8")
    mlflow.log_param("dataset_sha256", source_hash)
    mlflow.log_param("outcome", "visit")
    mlflow.log_param("pairs", "men_vs_control;women_vs_control")
    mlflow.log_param("seeds", ",".join(map(str, SEEDS)))
    mlflow.log_param("folds", 5)
    mlflow.log_param("lightgbm_params", str(LIGHTGBM_PARAMS))
    mlflow.log_param("causal_forest_estimators", 100)
    for _, row in summary.iterrows():
        for metric in metric_cols:
            mean_col = f"{metric}_mean"
            std_col = f"{metric}_std"
            mlflow.log_metric(f"{row['pair']}.{row['model']}.{metric}.mean", float(row[mean_col]))
            if pd.notna(row[std_col]):
                mlflow.log_metric(f"{row['pair']}.{row['model']}.{metric}.sd", float(row[std_col]))
    mlflow.log_artifact(str(per_seed_path))
    mlflow.log_artifact(str(summary_path))
    mlflow.log_artifact(str(deciles_path))
    return {
        "run_id": mlflow_run_id,
        "source_sha256": source_hash,
        "per_seed_path": per_seed_path,
        "summary_path": summary_path,
        "deciles_path": deciles_path,
        "metrics_by_seed": by_seed,
        "metrics_summary": summary,
    }
