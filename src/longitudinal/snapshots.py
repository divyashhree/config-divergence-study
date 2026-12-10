"""
Historical monthly snapshot engine for ConfigDrift.

Reconstructs genuine point-in-time repository snapshots from Git commit history:
- Selects the last commit per calendar month (UTC) over the study history.
- Inspects repository files at each commit SHA via `git ls-tree` (non-destructive).
- Identifies Helm charts (with multi-env values) and Kustomize overlays present at that commit.
- Uses actual Git commit timestamps (never wall-clock pipeline runtime dates).
- Records added/deleted/renamed configuration files across consecutive snapshots.
- Generates deterministic UUID5 snapshot IDs reproducible from (repo_id, commit_sha, paths).
"""
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import pandas as pd

from src.parsing.filters import filter_deployment_files
from src.parsing.helm import discover_chart_directories, discover_env_values_files
from src.parsing.kustomize import discover_kustomize_structures
from src.utils.config import get_section
from src.utils.git_ops import (
    get_commit_log,
    get_default_branch,
    is_shallow_clone,
    list_files_at_commit,
)
from src.utils.logging_config import get_logger

logger = get_logger("snapshots")

_NAMESPACE = uuid.UUID("6ba7b810-9dad-11d1-80b4-00c04fd430c8")


def deterministic_snapshot_id(repo_id: str, commit_sha: str, config_paths: list[str]) -> str:
    """Compute a deterministic UUID5 snapshot identifier."""
    key = f"configdrift:snapshot:{repo_id}:{commit_sha}:{','.join(sorted(config_paths))}"
    return str(uuid.uuid5(_NAMESPACE, key))


def _select_monthly_commits(commits: list[dict[str, Any]]) -> list[tuple[str, dict[str, Any]]]:
    """
    Given commits (newest-first or arbitrary order), group by UTC `YYYY-MM`
    and select the chronologically latest commit in each month.
    """
    by_month: dict[str, tuple[datetime, dict[str, Any]]] = {}
    for commit in commits:
        try:
            dt = datetime.fromisoformat(commit["date"].replace("Z", "+00:00")).astimezone(timezone.utc)
        except (ValueError, KeyError):
            continue
        month_key = dt.strftime("%Y-%m")
        prev = by_month.get(month_key)
        if prev is None or dt > prev[0]:
            by_month[month_key] = (dt, commit)

    ordered = sorted(by_month.items(), key=lambda kv: kv[0])
    return [(month, pair[1]) for month, pair in ordered]


def _inspect_commit_configs(
    repo_path: Path,
    commit_sha: str,
    env_patterns: dict[str, list[str]] | None = None,
) -> dict[str, Any]:
    """Inspect Helm charts and Kustomize overlays present at `commit_sha`."""
    file_list = list_files_at_commit(repo_path, commit_sha)
    file_list = filter_deployment_files(file_list)
    chart_dirs = discover_chart_directories(repo_path, file_list)

    helm_envs: dict[str, dict[str, str]] = {}
    config_paths: list[str] = []
    all_envs: set[str] = set()

    for cd in chart_dirs:
        env_files = discover_env_values_files(file_list, cd, env_patterns=env_patterns)
        if env_files:
            helm_envs[cd or "root"] = env_files
            all_envs.update(env_files.keys())
            config_paths.extend(env_files.values())
            defaults = f"{cd}/values.yaml" if cd else "values.yaml"
            if defaults in file_list:
                config_paths.append(defaults)

    kustomize_overlays = discover_kustomize_structures(file_list, env_patterns=env_patterns)
    kust_info: dict[str, dict[str, str]] = {}
    for ov in kustomize_overlays:
        kust_info[ov.root_name] = ov.env_files
        all_envs.update(ov.environments)
        config_paths.extend(ov.env_files.values())
        if ov.base_dir:
            config_paths.append(f"{ov.base_dir}/kustomization.yaml")

    config_types = []
    if helm_envs:
        config_types.append("helm")
    if kust_info:
        config_types.append("kustomize")

    return {
        "file_list": file_list,
        "chart_dirs": chart_dirs,
        "helm_envs": helm_envs,
        "kustomize_overlays": kust_info,
        "environments": sorted(all_envs),
        "config_types": config_types,
        "config_paths": sorted(set(config_paths)),
    }


def generate_monthly_snapshots(
    repo_path: Path,
    repo_id: str,
    branch: str | None = None,
    max_months: int | None = None,
    min_environments: int = 2,
    since: str | None = None,
    until: str | None = None,
    env_patterns: dict[str, list[str]] | None = None,
) -> list[dict[str, Any]]:
    """
    Generate historical monthly snapshots from Git history for a repository.

    Only generates snapshots for months where valid multi-environment
    configurations exist at that commit (no artificial snapshots).
    """
    repo_path = Path(repo_path)
    snap_cfg = get_section("snapshots")
    if max_months is None:
        max_months = int(snap_cfg.get("max_months_per_repo", 60))

    active_branch = branch or get_default_branch(repo_path)
    shallow = is_shallow_clone(repo_path)
    if shallow:
        logger.warning(f"Repository {repo_id} is a shallow clone; history may be incomplete")

    commits = get_commit_log(
        repo_path=repo_path,
        max_count=None,  # Recover full history
        since=since,
        until=until,
        ref="HEAD",
    )
    if not commits:
        logger.warning(f"No commits found in {repo_path}")
        return []

    monthly = _select_monthly_commits(commits)
    if max_months and len(monthly) > max_months:
        monthly = monthly[-max_months:]

    snapshots: list[dict[str, Any]] = []
    prev_paths: set[str] = set()

    for month_key, commit in monthly:
        sha = commit["sha"]
        inspected = _inspect_commit_configs(repo_path, sha, env_patterns=env_patterns)

        # Require actual multi-environment config at this historical commit
        if len(inspected["environments"]) < min_environments:
            continue

        cur_paths = set(inspected["config_paths"])
        added_files = sorted(cur_paths - prev_paths) if prev_paths else []
        deleted_files = sorted(prev_paths - cur_paths) if prev_paths else []
        prev_paths = cur_paths

        snap_id = deterministic_snapshot_id(repo_id, sha, inspected["config_paths"])
        snapshots.append({
            "snapshot_id": snap_id,
            "repo_id": repo_id,
            "branch": active_branch,
            "snapshot_month": month_key,
            "commit_sha": sha,
            "commit_date": commit["date"],  # Real Git commit UTC timestamp
            "config_types": "|".join(inspected["config_types"]),
            "environments": "|".join(inspected["environments"]),
            "environment_count": len(inspected["environments"]),
            "config_paths": "|".join(inspected["config_paths"]),
            "config_file_count": len(inspected["config_paths"]),
            "added_config_files": "|".join(added_files),
            "deleted_config_files": "|".join(deleted_files),
            "incomplete_history": shallow,
            "total_comparable_paths": 0,  # Populated during extraction
        })

    logger.info(
        f"Generated {len(snapshots)} monthly historical snapshots for {repo_id} "
        f"(from {len(monthly)} active months)"
    )
    return snapshots


def snapshots_to_dataframe(snapshots: list[dict[str, Any]]) -> pd.DataFrame:
    """Convert snapshot records into a standardized DataFrame."""
    if not snapshots:
        return pd.DataFrame(columns=[
            "snapshot_id", "repo_id", "branch", "snapshot_month",
            "commit_sha", "commit_date", "config_types", "environments",
            "environment_count", "config_paths", "config_file_count",
            "added_config_files", "deleted_config_files", "incomplete_history",
            "total_comparable_paths",
        ])
    return pd.DataFrame(snapshots)
