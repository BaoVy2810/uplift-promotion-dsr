"""Run cross-fitted Hillstrom RQ1 policy evaluation.

The script refuses to start unless `git status` is clean, then records that
commit SHA in the MLflow run.
"""

from __future__ import annotations

import argparse
from pathlib import Path

import mlflow

from uplift_lab.modeling import LIGHTGBM_PARAMS, SEEDS
from uplift_lab.reproducibility import require_clean_commit
from uplift_lab.rq1 import train_hillstrom_rq1


def project_root() -> Path:
    for parent in Path(__file__).resolve().parents:
        if (parent / "environment.yml").is_file():
            return parent
    raise RuntimeError("Could not locate repository root.")


def main() -> None:
    root = project_root()
    parser = argparse.ArgumentParser()
    parser.add_argument("--experiment-name", default="uplift-lab-hillstrom-rq1")
    parser.add_argument("--data-home", type=Path, default=root / "data" / "raw")
    args = parser.parse_args()
    commit_sha = require_clean_commit(root)
    mlflow.set_tracking_uri(f"sqlite:///{root / 'mlflow.db'}")
    mlflow.set_experiment(args.experiment_name)
    with mlflow.start_run(run_name="hillstrom-conversion-policy-crossfit") as run:
        mlflow.set_tags({
            "dataset": "Hillstrom MineThatData",
            "analysis_plan": "analysis-plan-v2.8",
            "git_commit": commit_sha,
            "git_status": "clean",
            "experiment_scope": "RQ1; conversion profit and observed gross incremental spend",
        })
        mlflow.log_params({"seeds": ",".join(map(str, SEEDS)), "folds": 5,
                           "lightgbm_params": str(LIGHTGBM_PARAMS)})
        result = train_hillstrom_rq1(root, run.info.run_id, commit_sha, args.data_home)
        print(f"MLflow run ID: {result['run_id']}")
        print(f"Commit SHA: {commit_sha}")
        print(f"Dataset SHA-256: {result['dataset_sha256']}")
        print(f"Policy metrics: {result['metrics_path']}")
        print(f"Paired bootstrap: {result['bootstrap_path']}")
        print(result["metrics"].query("pair == 'men_vs_control' and budget == 0.2 and contact_cost == 0.05 and discount == 1.0")
              [["policy", "conversion_uplift", "conversion_profit", "incremental_spend"]]
              .to_string(index=False))


if __name__ == "__main__":
    main()
