"""
DuckDB + Parquet research storage layer for ConfigDrift.

Maintains strict separation between:
- raw schema: repository discovery candidates, eligibility assessments, snapshots
- derived schema: divergences, L0-L3 classifications, maintenance events, linkage, analysis panel
- annotations schema: independent human annotations, adjudications, maintenance validation labels

Provides idempotent table writes, Parquet exports, dataset versioning, and run manifests.
"""
import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import pandas as pd

from src.utils.config import get_section, resolve_project_path
from src.utils.logging_config import get_logger

logger = get_logger("storage")


def get_duckdb_path(db_path: str | Path | None = None) -> Path:
    """Resolve the DuckDB database path from config or explicit argument."""
    if db_path is not None:
        return Path(db_path)
    storage_cfg = get_section("storage")
    return resolve_project_path(storage_cfg.get("duckdb_path", "data/duckdb/configdrift.duckdb"))


def get_parquet_dir(parquet_dir: str | Path | None = None) -> Path:
    """Resolve the Parquet output directory."""
    if parquet_dir is not None:
        return Path(parquet_dir)
    storage_cfg = get_section("storage")
    return resolve_project_path(storage_cfg.get("parquet_dir", "data/processed/parquet"))


def _connect(db_path: Path):
    import duckdb
    db_path.parent.mkdir(parents=True, exist_ok=True)
    con = duckdb.connect(str(db_path))
    con.execute("CREATE SCHEMA IF NOT EXISTS raw;")
    con.execute("CREATE SCHEMA IF NOT EXISTS derived;")
    con.execute("CREATE SCHEMA IF NOT EXISTS annotations;")
    con.execute(
        """
        CREATE TABLE IF NOT EXISTS derived.run_manifests (
            run_id VARCHAR PRIMARY KEY,
            stage VARCHAR,
            dataset_version VARCHAR,
            started_at VARCHAR,
            finished_at VARCHAR,
            status VARCHAR,
            parameters_json VARCHAR,
            metrics_json VARCHAR,
            git_head VARCHAR
        );
        """
    )
    return con


def save_table(
    df: pd.DataFrame,
    schema: str,
    table_name: str,
    db_path: str | Path | None = None,
    parquet_dir: str | Path | None = None,
    csv_path: str | Path | None = None,
    mode: str = "replace",
) -> dict[str, Any]:
    """
    Persist a DataFrame to DuckDB (schema.table_name), Parquet, and optionally CSV.

    Args:
        df: DataFrame to persist.
        schema: Logical schema ('raw', 'derived', 'annotations').
        table_name: Table name.
        mode: 'replace' or 'append'.
    """
    if schema not in {"raw", "derived", "annotations"}:
        raise ValueError(f"Invalid schema '{schema}'; expected raw, derived, or annotations")

    resolved_db = get_duckdb_path(db_path)
    resolved_pq_dir = get_parquet_dir(parquet_dir) / schema
    resolved_pq_dir.mkdir(parents=True, exist_ok=True)
    pq_path = resolved_pq_dir / f"{table_name}.parquet"

    out_info: dict[str, Any] = {
        "schema": schema,
        "table": table_name,
        "rows": len(df),
        "duckdb_path": str(resolved_db),
        "parquet_path": str(pq_path),
    }

    if df.empty:
        # Ensure schema-typed placeholder isn't corrupted when empty; only write CSV if requested
        if csv_path:
            Path(csv_path).parent.mkdir(parents=True, exist_ok=True)
            df.to_csv(csv_path, index=False)
        return out_info

    # Normalize list/dict columns to JSON strings for DuckDB & Parquet portability
    clean_df = df.copy()
    for col in clean_df.columns:
        if clean_df[col].dtype == object:
            sample = clean_df[col].dropna()
            if not sample.empty and sample.apply(lambda v: isinstance(v, (list, dict))).any():
                clean_df[col] = clean_df[col].apply(
                    lambda v: json.dumps(v, sort_keys=True, default=str)
                    if isinstance(v, (list, dict))
                    else v
                )

    # In append mode the Parquet export must contain the full table, not just the
    # new rows; otherwise the next load silently loses earlier runs.
    output_df = clean_df
    if mode == "append" and pq_path.exists():
        try:
            existing = pd.read_parquet(pq_path)
            output_df = pd.concat([existing, clean_df], ignore_index=True)
        except Exception as exc:
            logger.warning(f"Could not read existing Parquet at {pq_path}: {exc}")

    # Save Parquet
    output_df.to_parquet(pq_path, index=False)

    # Save CSV if requested
    if csv_path:
        cp = Path(csv_path)
        cp.parent.mkdir(parents=True, exist_ok=True)
        output_df.to_csv(cp, index=False)
        out_info["csv_path"] = str(cp)

    # Save DuckDB
    con = _connect(resolved_db)
    try:
        con.register("_tmp_df", output_df)
        if mode == "replace":
            con.execute(f"CREATE OR REPLACE TABLE {schema}.{table_name} AS SELECT * FROM _tmp_df;")
        else:
            exists = con.execute(
                """
                SELECT COUNT(*) FROM information_schema.tables
                WHERE table_schema = ? AND table_name = ?
                """,
                [schema, table_name],
            ).fetchone()[0]
            if exists:
                con.execute(f"INSERT INTO {schema}.{table_name} SELECT * FROM _tmp_df;")
            else:
                con.execute(f"CREATE TABLE {schema}.{table_name} AS SELECT * FROM _tmp_df;")
    finally:
        con.close()

    logger.info(f"Saved {len(output_df)} rows to {schema}.{table_name} (DuckDB + Parquet)")
    return out_info


def load_table(
    schema: str,
    table_name: str,
    db_path: str | Path | None = None,
    parquet_dir: str | Path | None = None,
) -> pd.DataFrame:
    """Load a table from DuckDB, falling back to Parquet if DB is unavailable."""
    resolved_pq = get_parquet_dir(parquet_dir) / schema / f"{table_name}.parquet"
    resolved_db = get_duckdb_path(db_path)

    if resolved_db.exists():
        con = _connect(resolved_db)
        try:
            exists = con.execute(
                """
                SELECT COUNT(*) FROM information_schema.tables
                WHERE table_schema = ? AND table_name = ?
                """,
                [schema, table_name],
            ).fetchone()[0]
            if exists:
                return con.execute(f"SELECT * FROM {schema}.{table_name}").fetchdf()
        finally:
            con.close()

    if resolved_pq.exists():
        return pd.read_parquet(resolved_pq)

    return pd.DataFrame()


def record_run_manifest(
    run_id: str,
    stage: str,
    status: str,
    parameters: dict[str, Any] | None = None,
    metrics: dict[str, Any] | None = None,
    dataset_version: str = "0.2.0",
    started_at: str | None = None,
    git_head: str | None = None,
    db_path: str | Path | None = None,
) -> dict[str, Any]:
    """Record a stage execution manifest in DuckDB and JSON."""
    now = datetime.now(timezone.utc).isoformat()
    manifest = {
        "run_id": run_id,
        "stage": stage,
        "dataset_version": dataset_version,
        "started_at": started_at or now,
        "finished_at": now,
        "status": status,
        "parameters_json": json.dumps(parameters or {}, sort_keys=True, default=str),
        "metrics_json": json.dumps(metrics or {}, sort_keys=True, default=str),
        "git_head": git_head or "",
    }
    con = _connect(get_duckdb_path(db_path))
    try:
        con.execute(
            """
            INSERT OR REPLACE INTO derived.run_manifests
            (run_id, stage, dataset_version, started_at, finished_at, status,
             parameters_json, metrics_json, git_head)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            [
                manifest["run_id"],
                manifest["stage"],
                manifest["dataset_version"],
                manifest["started_at"],
                manifest["finished_at"],
                manifest["status"],
                manifest["parameters_json"],
                manifest["metrics_json"],
                manifest["git_head"],
            ],
        )
    finally:
        con.close()
    return manifest


def list_run_manifests(db_path: str | Path | None = None) -> pd.DataFrame:
    """List recorded pipeline run manifests."""
    resolved_db = get_duckdb_path(db_path)
    if not resolved_db.exists():
        return pd.DataFrame()
    con = _connect(resolved_db)
    try:
        return con.execute(
            "SELECT * FROM derived.run_manifests ORDER BY finished_at DESC"
        ).fetchdf()
    finally:
        con.close()
