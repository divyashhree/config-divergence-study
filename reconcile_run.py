"""Replay stages 14-17 from an existing run's persisted artifacts.

This rebuilds linkage, the analysis panel, statistics, case studies and the run
summary using the current code, without recloning repositories or re-extracting
divergences. It exists so stale summary counts can be regenerated deterministically
instead of edited by hand.

Usage:
    python reconcile_run.py data/outputs/<run_id> data/outputs/<new_run_id>
"""
from __future__ import annotations

import json
import shutil
import sys
from argparse import Namespace
from pathlib import Path

import pandas as pd

from run_pipeline import (
    run_stage_14,
    run_stage_15,
    run_stage_16,
    run_stage_17,
)
from src.utils.config import load_study_config
from src.utils.logging_config import get_logger, setup_logging

ARTIFACTS = [
    "snapshots.csv",
    "divergences.csv",
    "maintenance_events.csv",
    "maintenance_events_raw.csv",
    "lifecycle.csv",
    "case_studies.json",
    "annotation_tasks.csv",
]


def _load_repositories() -> pd.DataFrame:
    """Build the repository frame used by the panel from persisted assessments.

    ``eligibility_assessment.csv`` stores stars/contributors only inside the
    criteria JSON, so promote them to the column names the dataset builder reads.
    """
    eligibility = pd.read_csv("data/processed/eligibility_assessment.csv")
    records = []
    for _, row in eligibility.iterrows():
        criteria = json.loads(row.get("criteria_results_json") or "[]")
        observed = {c.get("criterion"): c.get("observed_value") for c in criteria}
        records.append(
            {
                "repo_id": row["repo_id"],
                "last_commit_date": row.get("last_commit_date"),
                "first_commit_date": row.get("first_multi_env_commit_date"),
                "head_sha": row.get("head_sha"),
                "stars": int(observed.get("min_stars") or 0),
                "contributors": int(observed.get("min_contributors") or 0),
                "environments_detected": row.get("environments_detected"),
            }
        )
    return pd.DataFrame(records)


def main(source: str, destination: str) -> int:
    src = Path(source)
    dst = Path(destination)
    if not (src / "snapshots.csv").exists():
        print(f"Missing snapshots.csv in {src}")
        return 1
    if dst.exists():
        print(f"Destination already exists: {dst}")
        return 1

    dst.mkdir(parents=True)
    for name in ARTIFACTS:
        if (src / name).exists():
            shutil.copy2(src / name, dst / name)

    setup_logging(level="INFO")
    logger = get_logger("reconcile")

    args = Namespace(skip_cached=False, output_dir=str(dst))
    repositories = _load_repositories()
    ctx = {
        "cfg": load_study_config(),
        "run_id": dst.name,
        "args": args,
        "output_dir": dst,
        "logger": logger,
        "candidates": [{"repo_id": "stefanprodan/podinfo"}],
        "repositories": repositories,
        "snapshots": pd.read_csv(dst / "snapshots.csv"),
        "divergences": pd.read_csv(dst / "divergences.csv"),
        "maintenance_events": pd.read_csv(dst / "maintenance_events.csv"),
        "episodes": pd.read_csv(dst / "maintenance_events.csv"),
        "linkage": pd.DataFrame(),
        "analysis_dataset": pd.DataFrame(),
        "annotations": pd.DataFrame(),
        "resolved_labels": pd.DataFrame(),
        "lifecycle_df": pd.DataFrame(),
        "stage_results": {},
    }

    for stage in (14, 15, 16, 17):
        if stage == 14:
            run_stage_14(ctx)
        elif stage == 15:
            run_stage_15(ctx)
        elif stage == 16:
            run_stage_16(ctx)
        else:
            run_stage_17(ctx)

    print(f"\nRebuilt {dst}")
    for stage, result in sorted(ctx["stage_results"].items()):
        print(f"  stage {stage}: {result}")
    return 0


if __name__ == "__main__":
    if len(sys.argv) != 3:
        print(__doc__)
        raise SystemExit(2)
    raise SystemExit(main(sys.argv[1], sys.argv[2]))
