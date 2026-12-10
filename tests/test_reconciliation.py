"""Regression tests for output-count reconciliation (Step 1)."""
from datetime import datetime, timedelta, timezone

import numpy as np
import pandas as pd

from src.longitudinal.dataset import build_analysis_dataset
from src.longitudinal.linkage import count_linked_observations
from src.storage import duckdb_store


def _snapshot(sid: str, day: int) -> dict:
    return {
        "snapshot_id": sid,
        "repo_id": "test/repo",
        "commit_sha": f"sha{day}",
        "commit_date": (datetime(2024, 1, 1, tzinfo=timezone.utc) + timedelta(days=day)).isoformat(),
        "total_comparable_paths": 10,
    }


def test_missing_repo_metadata_uses_last_snapshot_as_observation_end():
    """Without repository metadata, the last snapshot has no follow-up and is censored."""
    snapshots = pd.DataFrame([_snapshot("s1", 0), _snapshot("s2", 40), _snapshot("s3", 80)])
    divergences = pd.DataFrame(
        [{"divergence_id": "d1", "repo_id": "test/repo", "snapshot_id": "s1", "config_path": "a"}]
    )
    events = pd.DataFrame(
        [{"event_id": "e1", "repo_id": "test/repo", "event_date": "2024-02-20T00:00:00+00:00", "category": "corrective_fix"}]
    )

    result = build_analysis_dataset(
        snapshots, divergences, events, pd.DataFrame(), window_days=90, min_post_snapshot_days=30
    )

    # s3 is the latest known commit (0 days of follow-up); s2 has 40 days; s1 is uncensored.
    assert result["snapshot_id"].tolist() == ["s1", "s2"]
    assert result["exposure_days"].tolist() == [80, 40]


def test_linked_observation_count_ignores_null_sentinels():
    linkage = pd.DataFrame({"linked_event_ids": ["a|b", "", np.nan, "nan", "None", "c"]})
    assert count_linked_observations(linkage) == 2


def test_append_mode_preserves_existing_parquet_rows(tmp_path, monkeypatch):
    class _DummyConnection:
        def register(self, *args, **kwargs):
            return None

        def execute(self, *args, **kwargs):
            return self

        def fetchone(self):
            return (1,)

        def close(self):
            return None

    monkeypatch.setattr(duckdb_store, "_connect", lambda _: _DummyConnection())

    first = pd.DataFrame({"run_id": ["r1"], "stage": ["1-17"]})
    second = pd.DataFrame({"run_id": ["r2"], "stage": ["1-17"]})
    kwargs = {
        "schema": "derived",
        "table_name": "run_manifests",
        "db_path": tmp_path / "test.duckdb",
        "parquet_dir": tmp_path,
    }
    duckdb_store.save_table(first, mode="replace", **kwargs)
    duckdb_store.save_table(second, mode="append", **kwargs)

    stored = pd.read_parquet(tmp_path / "derived" / "run_manifests.parquet")
    assert stored["run_id"].tolist() == ["r1", "r2"]
