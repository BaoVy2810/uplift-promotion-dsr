"""Run the first X5 modeling experiment from a clean committed snapshot."""

from __future__ import annotations

import argparse
from pathlib import Path

import mlflow

from uplift_lab.reproducibility import require_clean_commit
from uplift_lab.x5_modeling import train_x5


def project_root() -> Path:
    for parent in Path(__file__).resolve().parents:
        if (parent / "environment.yml").is_file():
            return parent
    raise RuntimeError("Could not locate repository root.")


def main() -> None:
    root = project_root()
    parser = argparse.ArgumentParser()
    parser.add_argument("--experiment-name", default="uplift-lab-x5-initial")
    parser.add_argument("--data-home", type=Path, default=root / "data" / "raw" / "x5")
    parser.add_argument("--interim-home", type=Path, default=root / "data" / "interim" / "x5")
    args = parser.parse_args()

    commit_sha = require_clean_commit(root)
    mlflow.set_tracking_uri(f"sqlite:///{root / 'mlflow.db'}")
    mlflow.set_experiment(args.experiment_name)
    with mlflow.start_run(run_name="x5-targeting-two-configurations") as run:
        mlflow.set_tags({
            "dataset": "X5 RetailHero",
            "analysis_plan": "analysis-plan-v2.8",
            "decision": "D-011",
            "git_commit": commit_sha,
            "git_status": "clean",
            "experiment_scope": "RQ1/RQ2; held-out test; primary/reference fairness configurations",
        })
        result = train_x5(
            root=root,
            mlflow_run_id=run.info.run_id,
            commit_sha=commit_sha,
            data_home=args.data_home,
            interim_home=args.interim_home,
        )
        print(f"MLflow run ID: {result['run_id']}")
        print(f"Commit SHA: {commit_sha}")
        print("Dataset SHA-256:")
        for name, digest in result["hashes"].items():
            print(f"  {name}: {digest}")
        for name, path in result["paths"].items():
            print(f"{name}: {path}")
        print(result["rq2"].to_string(index=False))


if __name__ == "__main__":
    main()
