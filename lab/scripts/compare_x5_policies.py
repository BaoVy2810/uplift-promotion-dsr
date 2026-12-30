"""Run the post-hoc X5 policy comparisons of D-012 from a clean committed snapshot."""

from __future__ import annotations

import argparse
from pathlib import Path

import mlflow

from uplift_lab.reproducibility import require_clean_commit
from uplift_lab.x5_posthoc import run_x5_posthoc


def project_root() -> Path:
    for parent in Path(__file__).resolve().parents:
        if (parent / "environment.yml").is_file():
            return parent
    raise RuntimeError("Could not locate repository root.")


def main() -> None:
    root = project_root()
    parser = argparse.ArgumentParser()
    parser.add_argument("--experiment-name", default="uplift-lab-x5-posthoc")
    parser.add_argument("--data-home", type=Path, default=root / "data" / "raw" / "x5")
    parser.add_argument("--interim-home", type=Path, default=root / "data" / "interim" / "x5")
    args = parser.parse_args()

    commit_sha = require_clean_commit(root)
    tables_dir = root / "lab" / "reports" / "tables" / "x5_modeling"
    mlflow.set_tracking_uri(f"sqlite:///{root / 'mlflow.db'}")
    mlflow.set_experiment(args.experiment_name)
    with mlflow.start_run(run_name="x5-posthoc-policy-comparisons"):
        mlflow.set_tags({
            "dataset": "X5 RetailHero", "decision": "D-012", "analysis": "post-hoc",
            "git_commit": commit_sha, "git_status": "clean",
        })
        result = run_x5_posthoc(
            tables_dir=tables_dir, out_dir=tables_dir, commit_sha=commit_sha,
            data_home=args.data_home, interim_home=args.interim_home,
        )
    print(f"MLflow run ID: {result['run_id']}")
    print(f"Commit SHA: {commit_sha}")
    print(f"Comparisons: {result['path']}")


if __name__ == "__main__":
    main()
