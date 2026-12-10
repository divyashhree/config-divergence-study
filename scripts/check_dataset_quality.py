#!/usr/bin/env python
"""Dataset quality checks for a ConfigDrift multi-repository dataset.

Reads a versioned dataset directory and writes ``quality_report.json`` and
``quality_report.md``. Checks are intentionally factual: every result reports the
observed count and the threshold used. A failing check is never hidden.

Usage:
    python scripts/check_dataset_quality.py data/datasets/configdrift_multirepo_<id>
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd

SHA_RE = re.compile(r"^[0-9a-f]{40}$")
REQUIRED_DIVERGENCE_COLUMNS = {
    "divergence_id",
    "repo_id",
    "snapshot_id",
    "commit_sha",
    "env_pair",
    "config_path",
    "config_tool",
    "comparison_layer",
}
REQUIRED_SNAPSHOT_COLUMNS = {
    "snapshot_id",
    "repo_id",
    "commit_sha",
    "commit_date",
    "snapshot_month",
}


def read_csv(path: Path) -> pd.DataFrame:
    if not path.exists() or path.stat().st_size == 0:
        return pd.DataFrame()
    try:
        return pd.read_csv(path)
    except pd.errors.EmptyDataError:
        return pd.DataFrame()


def check(name: str, status: str, value, detail: str = "") -> dict:
    return {"name": name, "status": status, "value": value, "detail": detail}


def write_checksums(dataset_dir: Path) -> None:
    """Rewrite checksums.sha256 so it covers every current dataset file."""
    lines = []
    for path in sorted(dataset_dir.glob("*")):
        if path.is_file() and path.name != "checksums.sha256":
            lines.append(f"{hashlib.sha256(path.read_bytes()).hexdigest()}  {path.name}")
    (dataset_dir / "checksums.sha256").write_text("\n".join(lines) + "\n", encoding="utf-8")


def verify_checksums(dataset_dir: Path) -> dict:
    path = dataset_dir / "checksums.sha256"
    if not path.exists():
        return check("checksums", "fail", None, "checksums.sha256 missing")
    bad = []
    checked = 0
    for line in path.read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        digest, name = line.split("  ", 1)
        target = dataset_dir / name
        checked += 1
        if not target.exists():
            bad.append(f"missing:{name}")
            continue
        actual = hashlib.sha256(target.read_bytes()).hexdigest()
        if actual != digest:
            bad.append(f"mismatch:{name}")
    return check(
        "checksums",
        "pass" if not bad else "fail",
        {"checked": checked, "bad": bad},
        "SHA-256 of every dataset file matches checksums.sha256",
    )


def month_gaps(months: list[str]) -> list[str]:
    parsed = sorted({m for m in months if isinstance(m, str) and re.match(r"^\d{4}-\d{2}$", m)})
    if not parsed:
        return []
    missing = []
    start_year, start_month = map(int, parsed[0].split("-"))
    end_year, end_month = map(int, parsed[-1].split("-"))
    year, month = start_year, start_month
    present = set(parsed)
    while (year, month) <= (end_year, end_month):
        key = f"{year:04d}-{month:02d}"
        if key not in present:
            missing.append(key)
        month += 1
        if month == 13:
            year += 1
            month = 1
    return missing


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("dataset_dir")
    args = parser.parse_args()
    dataset_dir = Path(args.dataset_dir)
    if not dataset_dir.exists():
        raise SystemExit(f"Missing dataset directory: {dataset_dir}")

    manifest = {}
    manifest_path = dataset_dir / "manifest.json"
    if manifest_path.exists():
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))

    repos = read_csv(dataset_dir / "repositories.csv")
    divergences = read_csv(dataset_dir / "divergences.csv")
    snapshots = read_csv(dataset_dir / "snapshots.csv")
    lifecycle = read_csv(dataset_dir / "lifecycle.csv")
    maintenance = read_csv(dataset_dir / "maintenance_events.csv")
    linkage = read_csv(dataset_dir / "linkage.csv")
    panel = read_csv(dataset_dir / "analysis_dataset.csv")

    checks: list[dict] = [verify_checksums(dataset_dir)]
    checks.append(
        check(
            "manifest_present",
            "pass" if manifest else "fail",
            bool(manifest),
            "manifest.json records run ID, versions, and row counts",
        )
    )
    checks.append(
        check(
            "repositories_present",
            "pass" if not repos.empty else "fail",
            len(repos),
            "At least one eligible repository must be present",
        )
    )
    eligible = int(repos["eligible"].sum()) if "eligible" in repos.columns else 0
    included = int(repos["in_dataset"].sum()) if "in_dataset" in repos.columns else 0
    checks.append(
        check(
            "eligible_repository_count",
            "pass" if eligible > 0 and included == eligible else "fail",
            {"eligible": eligible, "in_dataset": included},
            "Every repository included in the dataset is eligible under the recorded criteria",
        )
    )

    missing_cols = sorted(REQUIRED_DIVERGENCE_COLUMNS - set(divergences.columns))
    checks.append(
        check(
            "divergence_schema",
            "pass" if not missing_cols else "fail",
            missing_cols,
            "Required divergence columns are present",
        )
    )
    missing_snap_cols = sorted(REQUIRED_SNAPSHOT_COLUMNS - set(snapshots.columns))
    checks.append(
        check(
            "snapshot_schema",
            "pass" if not missing_snap_cols else "fail",
            missing_snap_cols,
            "Required snapshot columns are present",
        )
    )

    if not divergences.empty and not missing_cols:
        duplicate_ids = int(divergences["divergence_id"].duplicated().sum())
        checks.append(
            check(
                "duplicate_divergence_ids",
                "pass" if duplicate_ids == 0 else "fail",
                duplicate_ids,
                "Deterministic divergence IDs must be unique",
            )
        )
        invalid_sha = int(
            (~divergences["commit_sha"].astype(str).str.match(SHA_RE)).sum()
        )
        checks.append(
            check(
                "invalid_commit_shas",
                "pass" if invalid_sha == 0 else "fail",
                invalid_sha,
                "Every divergence carries a full 40-character Git SHA",
            )
        )
        null_keys = {
            col: int(divergences[col].isna().sum())
            for col in ("repo_id", "snapshot_id", "commit_sha", "env_pair", "config_path")
        }
        checks.append(
            check(
                "missing_key_values",
                "pass" if sum(null_keys.values()) == 0 else "fail",
                null_keys,
                "Key provenance fields are non-null",
            )
        )
        malformed_pairs = int(
            (~divergences["env_pair"].astype(str).str.match(r"^[^:]+::[^:]+$")).sum()
        )
        checks.append(
            check(
                "env_pair_format",
                "pass" if malformed_pairs == 0 else "warn",
                malformed_pairs,
                "Environment pairs use the env_a::env_b convention",
            )
        )
        business = [
            c
            for c in (
                "repo_id",
                "commit_sha",
                "env_pair",
                "comparison_layer",
                "config_path",
                "resource_kind",
                "resource_name",
            )
            if c in divergences.columns
        ]
        duplicate_business = int(divergences.duplicated(subset=business).sum())
        checks.append(
            check(
                "duplicate_observations",
                "pass" if duplicate_business == 0 else "warn",
                duplicate_business,
                "Duplicate (repo, commit, env pair, layer, resource) observations",
            )
        )

    if not divergences.empty and not snapshots.empty and "snapshot_id" in divergences:
        orphans = int(
            (~divergences["snapshot_id"].astype(str).isin(snapshots["snapshot_id"].astype(str))).sum()
        )
        checks.append(
            check(
                "orphan_divergences",
                "pass" if orphans == 0 else "warn",
                orphans,
                "Divergences whose snapshot_id is absent from snapshots.csv",
            )
        )

    if not snapshots.empty:
        invalid_dates = int(pd.to_datetime(snapshots["commit_date"], errors="coerce", utc=True).isna().sum())
        checks.append(
            check(
                "invalid_snapshot_dates",
                "pass" if invalid_dates == 0 else "fail",
                invalid_dates,
                "Snapshot commit dates parse as real Git timestamps",
            )
        )
        coverage = []
        for repo_id, group in snapshots.groupby("repo_id"):
            months = group["snapshot_month"].astype(str).tolist()
            gaps = month_gaps(months)
            coverage.append(
                {
                    "repo_id": repo_id,
                    "snapshots": int(len(group)),
                    "first_month": min(months) if months else None,
                    "last_month": max(months) if months else None,
                    "missing_months_between_bounds": gaps,
                }
            )
        checks.append(
            check(
                "snapshot_coverage",
                "pass" if coverage else "fail",
                coverage,
                "Monthly coverage is recorded; gaps between first and last month are listed",
            )
        )
        incomplete = int(snapshots.get("incomplete_history", pd.Series(dtype=bool)).astype(str).str.lower().eq("true").sum())
        checks.append(
            check(
                "incomplete_history",
                "pass" if incomplete == 0 else "warn",
                incomplete,
                "Snapshots derived from shallow clones",
            )
        )

    if not divergences.empty:
        render_counts = (
            divergences["render_status"].fillna("missing").astype(str).value_counts().to_dict()
            if "render_status" in divergences.columns
            else {}
        )
        checks.append(
            check(
                "render_status",
                "pass" if not render_counts.get("error") else "warn",
                render_counts,
                "Kustomize/Helm rendering outcomes recorded per observation",
            )
        )
        provenance_cols = [c for c in ("source_file_a", "source_file_b", "provenance") if c in divergences.columns]
        provenance_missing = {
            c: int(divergences[c].isna().sum()) for c in provenance_cols
        }
        checks.append(
            check(
                "provenance_completeness",
                "pass" if all(v == 0 for v in provenance_missing.values()) else "warn",
                provenance_missing,
                "Source files and provenance are populated",
            )
        )
        per_repo = divergences.groupby("repo_id").size().to_dict()
        checks.append(
            check(
                "per_repository_divergences",
                "pass" if per_repo and all(v > 0 for v in per_repo.values()) else "warn",
                per_repo,
                "Each repository contributes at least one observation",
            )
        )

    if not lifecycle.empty:
        human = lifecycle.get("human_label", pd.Series(dtype=object))
        labelled = int(human.notna().sum())
        checks.append(
            check(
                "human_labels",
                "pass" if labelled == 0 else "warn",
                labelled,
                "No human labels exist in this dataset; non-zero would require provenance review",
            )
        )

    stage_errors = []
    for entry in manifest.get("repositories", []):
        if entry.get("stage_errors"):
            stage_errors.append({"repo_id": entry.get("repo_id"), "errors": entry["stage_errors"]})
    checks.append(
        check(
            "stage_errors",
            "pass" if not stage_errors else "fail",
            stage_errors,
            "No pipeline stage reported an error",
        )
    )

    statuses = [c["status"] for c in checks]
    overall = "fail" if "fail" in statuses else ("warn" if "warn" in statuses else "pass")
    report = {
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "dataset_dir": str(dataset_dir),
        "dataset_version": manifest.get("dataset_version"),
        "overall_status": overall,
        "counts": {
            "repositories": len(repos),
            "eligible_repositories": eligible,
            "snapshots": len(snapshots),
            "divergences": len(divergences),
            "lifecycle_signatures": len(lifecycle),
            "maintenance_events": len(maintenance),
            "linkage_rows": len(linkage),
            "panel_rows": len(panel),
        },
        "checks": checks,
    }
    (dataset_dir / "quality_report.json").write_text(
        json.dumps(report, indent=2, default=str), encoding="utf-8"
    )

    lines = [
        "# Dataset Quality Report",
        "",
        f"- Dataset: `{dataset_dir}`",
        f"- Generated: {report['generated_at']}",
        f"- Overall status: **{overall.upper()}**",
        "",
        "| Metric | Value |",
        "|---|---|",
    ]
    for key, value in report["counts"].items():
        lines.append(f"| {key.replace('_', ' ').title()} | {value} |")
    lines += ["", "| Check | Status | Observed | Detail |", "|---|---|---|---|"]
    for item in checks:
        value = json.dumps(item["value"], default=str)
        if len(value) > 220:
            value = value[:217] + "..."
        lines.append(
            f"| {item['name']} | {item['status'].upper()} | `{value}` | {item['detail']} |"
        )
    lines += [
        "",
        "## Interpretation",
        "",
        "A `warn` is a documented data limitation, not a corrected result. A `fail`",
        "means the dataset should not be used until the check is resolved. This",
        "report does not contain human labels and does not evaluate annotation quality.",
        "",
    ]
    (dataset_dir / "quality_report.md").write_text("\n".join(lines), encoding="utf-8")
    write_checksums(dataset_dir)

    print(json.dumps(report["counts"], indent=2))
    print(f"Overall: {overall}")
    for item in checks:
        if item["status"] != "pass":
            print(f"  {item['status'].upper()}: {item['name']} -> {item['value']}")
    return 0 if overall != "fail" else 1


if __name__ == "__main__":
    raise SystemExit(main())
