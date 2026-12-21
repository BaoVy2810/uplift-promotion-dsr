"""Run the preregistered Hillstrom RQ2 cross-fitting experiment.

The script refuses to start unless `git status` is clean, then records that
commit SHA in the MLflow run.
"""

from __future__ import annotations

import argparse
from pathlib import Path

import mlflow

from uplift_lab.modeling import LIGHTGBM_PARAMS, SEEDS, train_hillstrom_crossfit
from uplift_lab.reproducibility import require_clean_commit


def project_root() -> Path:
    here = Path(__file__).resolve()
    for parent in here.parents:
        if (parent / "environment.yml").is_file():
            return parent
    raise RuntimeError("Could not locate project root containing environment.yml")


def main() -> None:
    root = project_root()
    parser = argparse.ArgumentParser()
    parser.add_argument("--experiment-name", default="uplift-lab-hillstrom-rq2")
    parser.add_argument("--data-home", type=Path, default=root / "data" / "raw")
    args = parser.parse_args()

    commit_sha = require_clean_commit(root)
    mlflow.set_tracking_uri(f"sqlite:///{root / 'mlflow.db'}")
    mlflow.set_experiment(args.experiment_name)
    with mlflow.start_run(run_name="hillstrom-visit-5fold-5seed") as run:
        mlflow.set_tags(
            {
                "dataset": "Hillstrom MineThatData",
                "analysis_plan": "analysis-plan-v2.8",
                "git_commit": commit_sha,
                "git_status": "clean",
                "experiment_scope": "RQ2; visit; men vs control primary; women vs control robustness",
            }
        )
        mlflow.log_params(
            {
                "seeds": ",".join(map(str, SEEDS)),
                "folds": 5,
                "lightgbm_params": str(LIGHTGBM_PARAMS),
                "causal_forest_estimators": 100,
            }
        )
        result = train_hillstrom_crossfit(
            root=root,
            mlflow_run_id=run.info.run_id,
            commit_sha=commit_sha,
            data_home=args.data_home,
        )
        print(f"MLflow run ID: {result['run_id']}")
        print(f"Commit SHA: {commit_sha}")
        print(f"Dataset SHA-256: {result['source_sha256']}")
        print(f"Metrics by seed: {result['per_seed_path']}")
        print(f"Summary: {result['summary_path']}")
        print(result["metrics_summary"].to_string(index=False))


if __name__ == "__main__":
    main()
