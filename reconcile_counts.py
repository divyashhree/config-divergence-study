"""Reconcile stale summary counts with the persisted tables they describe.

Only fields that can be recomputed from an artifact are changed:
  * stage 14 ``with_events`` from ``linkage.csv``
  * stage 15 ``rows`` from ``analysis_dataset.csv``
  * RQ3 top-level ``n_observations`` from ``analysis_dataset.csv``

Run IDs and original timestamps are preserved. A ``reconciliation`` block records
the old values and the artifacts used.
"""
from __future__ import annotations

import json
import sys
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd

from src.longitudinal.linkage import count_linked_observations


def main(run_dir: str, rq3_path: str = "data/results/rq3_association.json") -> int:
    run = Path(run_dir)
    final_path = run / "final_results.json"
    if not final_path.exists():
        print(f"Missing {final_path}")
        return 1

    linkage = pd.read_csv(run / "linkage.csv")
    dataset = pd.read_csv(run / "analysis_dataset.csv")
    with_events = count_linked_observations(linkage)
    rows = len(dataset)

    final = json.loads(final_path.read_text(encoding="utf-8"))
    stages = final.get("stage_results", {})
    changes: dict[str, dict[str, int]] = {}
    for stage, field, value in (
        ("14", "with_events", with_events),
        ("15", "rows", rows),
    ):
        bucket = stages.setdefault(stage, {})
        old = bucket.get(field)
        if old != value:
            changes[f"stage {stage}.{field}"] = {"old": old, "new": value}
            bucket[field] = value

    if changes:
        final["reconciliation"] = {
            "reconciled_at": datetime.now(timezone.utc).isoformat(),
            "artifacts": {
                "linkage.csv": "count_linked_observations",
                "analysis_dataset.csv": "row count",
            },
            "changes": changes,
        }
        final_path.write_text(json.dumps(final, indent=2), encoding="utf-8")
        print(f"Updated {final_path}: {changes}")
    else:
        print(f"No summary changes needed in {final_path}")

    rq3_file = Path(rq3_path)
    if rq3_file.exists():
        rq3 = json.loads(rq3_file.read_text(encoding="utf-8"))
        old = rq3.get("n_observations")
        if old != rows:
            rq3["n_observations"] = rows
            rq3.setdefault("reconciliation", {})["n_observations"] = {
                "old": old,
                "new": rows,
                "artifact": "analysis_dataset.csv",
            }
            rq3_file.write_text(json.dumps(rq3, indent=2), encoding="utf-8")
            print(f"Updated {rq3_file}: n_observations {old} -> {rows}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(*sys.argv[1:]))
