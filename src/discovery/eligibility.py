"""
Strict repository eligibility assessment for ConfigDrift.

Implements all inclusion/exclusion criteria from `config/study_config.yaml`:
- Not a fork, not archived, not a template/tutorial repository
- Minimum GitHub stars (>= 5 by default)
- Contains Kubernetes configuration (Helm charts and/or Kustomize overlays)
- At least 2 distinct deployment environments (strictly enforced by default)
- At least 3 distinct contributors
- At least 50 commits touching configuration files
- At least 365 days (12 months) of history after the first multi-environment commit
- At least 90 days of follow-up observation window

Records structured per-criterion results (observed value, threshold, pass/fail)
for full methodological transparency without silently relaxing thresholds.
"""
import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import pandas as pd

from src.parsing.filters import filter_deployment_files
from src.parsing.helm import discover_chart_directories, discover_env_values_files
from src.parsing.kustomize import discover_kustomize_structures
from src.storage.duckdb_store import save_table
from src.utils.config import get_section
from src.utils.git_ops import (
    get_commit_log,
    get_contributor_count,
    get_head_sha,
    list_files_at_commit,
)
from src.utils.logging_config import get_logger

logger = get_logger("eligibility")


def _criterion(
    name: str,
    observed: Any,
    threshold: Any,
    passed: bool,
    detail: str = "",
) -> dict[str, Any]:
    return {
        "criterion": name,
        "observed_value": observed,
        "required_threshold": threshold,
        "passed": bool(passed),
        "detail": detail,
    }


def _is_tutorial_or_template(
    repo_id: str,
    metadata: dict[str, Any],
    patterns: list[str],
) -> tuple[bool, str]:
    if metadata.get("is_template"):
        return True, "Repository marked is_template=true on GitHub"
    name_part = repo_id.split("/")[-1].lower()
    desc = (metadata.get("description") or "").lower()
    for pat in patterns:
        p = pat.lower()
        if p in name_part:
            return True, f"Repository name matches tutorial/example pattern '{pat}'"
        if f" {p} " in f" {desc} " and p in ("example", "tutorial", "demo", "sample", "workshop"):
            return True, f"Repository description matches tutorial/example pattern '{pat}'"
    return False, ""


def _find_first_multi_env_commit(
    repo_path: Path,
    config_commits: list[dict[str, Any]],
    min_environments: int = 2,
) -> tuple[str | None, str | None]:
    """
    Locate the earliest commit in `config_commits` where >= `min_environments`
    distinct deployment environments are present in the repository tree.

    Uses binary search over chronological commits for efficiency.
    """
    if not config_commits:
        return None, None

    # config_commits from git log are newest-first -> reverse to oldest-first
    chronological = list(reversed(config_commits))

    def env_count_at(sha: str) -> int:
        try:
            files = list_files_at_commit(repo_path, sha)
        except Exception:
            return 0
        files = filter_deployment_files(files)
        envs: set[str] = set()
        for cd in discover_chart_directories(repo_path, files):
            envs.update(discover_env_values_files(files, cd).keys())
        for ov in discover_kustomize_structures(files):
            envs.update(ov.environments)
        return len(envs)

    # Check latest commit first
    if env_count_at(chronological[-1]["sha"]) < min_environments:
        return None, None

    # Binary search for earliest commit meeting min_environments
    lo, hi = 0, len(chronological) - 1
    first_idx = hi
    while lo <= hi:
        mid = (lo + hi) // 2
        if env_count_at(chronological[mid]["sha"]) >= min_environments:
            first_idx = mid
            hi = mid - 1
        else:
            lo = mid + 1

    c = chronological[first_idx]
    return c["sha"], c["date"]


def assess_eligibility(
    repo_path: Path,
    repo_id: str,
    metadata: dict[str, Any] | None = None,
    min_environments: int | None = None,
    min_stars: int | None = None,
    min_history_days: int | None = None,
    min_observation_days: int | None = None,
    min_config_commits: int | None = None,
    min_contributors: int | None = None,
    allow_single_env_with_defaults: bool | None = None,
    exclude_archived: bool | None = None,
    exclude_forks: bool | None = None,
    exclude_templates_tutorials: bool | None = None,
) -> dict[str, Any]:
    """
    Evaluate a repository against all study eligibility criteria.

    Does not short-circuit on the first failure: evaluates every criterion and
    records observed value, required threshold, pass/fail result, and exclusion reasons.
    """
    elig_cfg = get_section("eligibility")
    min_environments = min_environments if min_environments is not None else int(elig_cfg.get("min_environments", 2))
    min_stars = min_stars if min_stars is not None else int(elig_cfg.get("min_stars", 5))
    min_history_days = min_history_days if min_history_days is not None else int(elig_cfg.get("min_history_days", 365))
    min_observation_days = (
        min_observation_days if min_observation_days is not None
        else int(elig_cfg.get("min_observation_days", 90))
    )
    min_config_commits = (
        min_config_commits if min_config_commits is not None
        else int(elig_cfg.get("min_config_commits", 50))
    )
    min_contributors = (
        min_contributors if min_contributors is not None
        else int(elig_cfg.get("min_contributors", 3))
    )
    allow_single_env_with_defaults = (
        allow_single_env_with_defaults if allow_single_env_with_defaults is not None
        else bool(elig_cfg.get("allow_single_env_with_defaults", False))
    )
    exclude_archived = exclude_archived if exclude_archived is not None else bool(elig_cfg.get("exclude_archived", True))
    exclude_forks = exclude_forks if exclude_forks is not None else bool(elig_cfg.get("exclude_forks", True))
    exclude_templates_tutorials = (
        exclude_templates_tutorials if exclude_templates_tutorials is not None
        else bool(elig_cfg.get("exclude_templates_tutorials", True))
    )
    tutorial_patterns = elig_cfg.get(
        "tutorial_name_patterns",
        ["example", "examples", "tutorial", "demo", "sample", "starter", "template", "workshop"],
    )

    repo_path = Path(repo_path)
    metadata = metadata or {}

    assessment: dict[str, Any] = {
        "repo_id": repo_id,
        "url": metadata.get("url", ""),
        "assessed_at": datetime.now(timezone.utc).isoformat(),
        "eligible": False,
        "criteria_results": [],
        "exclusion_reasons": [],
        "config_types": [],
        "environments_detected": [],
        "environment_evidence": {},
        "charts_found": [],
        "kustomize_overlays_found": [],
        "head_sha": "",
        "first_multi_env_commit_sha": None,
        "first_multi_env_commit_date": None,
        "last_commit_date": None,
        "config_commit_count": 0,
        "contributor_count": 0,
        "config_file_count": 0,
        "total_charts": 0,
        "total_environments": 0,
        "warnings": [],
    }

    criteria: list[dict[str, Any]] = []

    # 1. Fork check
    is_fork = bool(metadata.get("fork", False))
    fork_ok = (not exclude_forks) or (not is_fork)
    criteria.append(_criterion("not_fork", is_fork, False if exclude_forks else "any", fork_ok))

    # 2. Archived check
    is_archived = bool(metadata.get("archived", False))
    arch_ok = (not exclude_archived) or (not is_archived)
    criteria.append(_criterion("not_archived", is_archived, False if exclude_archived else "any", arch_ok))

    # 3. Tutorial / template check
    is_tut, tut_reason = _is_tutorial_or_template(repo_id, metadata, tutorial_patterns)
    tut_ok = (not exclude_templates_tutorials) or (not is_tut)
    criteria.append(_criterion(
        "not_template_or_tutorial",
        is_tut,
        False if exclude_templates_tutorials else "any",
        tut_ok,
        detail=tut_reason,
    ))

    # 4. Stars check
    stars = metadata.get("stars") if metadata.get("stars") is not None else metadata.get("stargazers_count")
    stars_known = stars is not None
    stars_val = int(stars) if stars_known else 0
    stars_ok = (stars_val >= min_stars) if stars_known else (min_stars <= 0)
    criteria.append(_criterion(
        "min_stars",
        stars if stars_known else "unknown",
        f">= {min_stars}",
        stars_ok,
        detail="" if stars_known else "GitHub metadata stars unavailable",
    ))

    # 5. Filesystem / Git tree inspection
    file_list: list[str] = []
    if repo_path.exists():
        try:
            for f in repo_path.rglob("*"):
                if f.is_file() and ".git" not in f.parts:
                    rel = str(f.relative_to(repo_path)).replace("\\", "/")
                    file_list.append(rel)
        except Exception as e:
            assessment["warnings"].append(f"Filesystem scan error: {e}")

    yaml_files = [f for f in file_list if f.endswith((".yaml", ".yml"))]
    assessment["config_file_count"] = len(yaml_files)

    deployment_files = filter_deployment_files(file_list)
    excluded_count = len(file_list) - len(deployment_files)
    if excluded_count:
        assessment["warnings"].append(
            f"Excluded {excluded_count} test/example/vendor files from environment detection"
        )

    # Helm charts
    chart_dirs = discover_chart_directories(repo_path, deployment_files) if deployment_files else []
    assessment["charts_found"] = chart_dirs
    assessment["total_charts"] = len(chart_dirs)

    env_details: dict[str, Any] = {}
    all_envs: set[str] = set()
    has_helm_defaults = False
    for cd in chart_dirs:
        env_files = discover_env_values_files(deployment_files, cd)
        if env_files:
            env_details[f"helm:{cd or 'root'}"] = {
                "type": "helm",
                "environments": sorted(env_files.keys()),
                "files": env_files,
            }
            all_envs.update(env_files.keys())
        default_v = f"{cd}/values.yaml" if cd else "values.yaml"
        if default_v in deployment_files:
            has_helm_defaults = True

    # Kustomize overlays
    kustomize_overlays = discover_kustomize_structures(deployment_files) if deployment_files else []
    assessment["kustomize_overlays_found"] = [ov.root_name for ov in kustomize_overlays]
    for ov in kustomize_overlays:
        env_details[f"kustomize:{ov.root_name}"] = {
            "type": "kustomize",
            "environments": ov.environments,
            "files": ov.env_files,
            "base_dir": ov.base_dir,
        }
        all_envs.update(ov.environments)

    config_types = []
    if chart_dirs:
        config_types.append("helm")
    if kustomize_overlays:
        config_types.append("kustomize")
    assessment["config_types"] = config_types
    assessment["environment_evidence"] = env_details
    assessment["environments_detected"] = sorted(all_envs)
    assessment["total_environments"] = len(all_envs)

    has_k8s_config = bool(chart_dirs or kustomize_overlays)
    criteria.append(_criterion(
        "has_k8s_config",
        config_types or ["none"],
        "helm and/or kustomize",
        has_k8s_config,
    ))

    # 6. Environment count check
    effective_min_envs = min_environments
    if allow_single_env_with_defaults and len(all_envs) >= 1 and has_helm_defaults:
        effective_min_envs = 1
    envs_ok = len(all_envs) >= effective_min_envs
    criteria.append(_criterion(
        "min_environments",
        len(all_envs),
        f">= {effective_min_envs}",
        envs_ok,
        detail=f"Detected environments: {sorted(all_envs)}",
    ))

    # 7. Git history metrics (contributors, config commits, multi-env span)
    has_git = (repo_path / ".git").exists()
    contrib_count = int(metadata.get("contributors_count") or 0)
    config_commits: list[dict[str, Any]] = []
    history_days = 0
    observation_days = 0

    if has_git:
        try:
            assessment["head_sha"] = get_head_sha(repo_path)
        except Exception:
            pass
        git_contribs = get_contributor_count(repo_path)
        contrib_count = max(contrib_count, git_contribs)

        config_commits = get_commit_log(
            repo_path,
            max_count=None,
            paths=["*.yaml", "*.yml", "Kustomization"],
        )
        all_commits = get_commit_log(repo_path, max_count=1)
        if all_commits:
            assessment["last_commit_date"] = all_commits[0]["date"]

        first_sha, first_date = _find_first_multi_env_commit(
            repo_path, config_commits, min_environments=min_environments
        )
        assessment["first_multi_env_commit_sha"] = first_sha
        assessment["first_multi_env_commit_date"] = first_date

        if first_date and assessment["last_commit_date"]:
            try:
                d0 = datetime.fromisoformat(first_date.replace("Z", "+00:00"))
                d1 = datetime.fromisoformat(assessment["last_commit_date"].replace("Z", "+00:00"))
                history_days = max((d1 - d0).days, 0)
                # Follow-up history available beyond the initial snapshot month
                observation_days = history_days
            except ValueError:
                pass
    else:
        assessment["warnings"].append("No .git history available locally; git criteria evaluated as 0")

    assessment["contributor_count"] = contrib_count
    assessment["config_commit_count"] = len(config_commits)

    criteria.append(_criterion(
        "min_contributors",
        contrib_count,
        f">= {min_contributors}",
        contrib_count >= min_contributors,
    ))
    criteria.append(_criterion(
        "min_config_commits",
        len(config_commits),
        f">= {min_config_commits}",
        len(config_commits) >= min_config_commits,
    ))
    criteria.append(_criterion(
        "min_history_days_post_multi_env",
        history_days,
        f">= {min_history_days}",
        history_days >= min_history_days,
        detail="Days from first multi-environment commit to latest commit",
    ))
    criteria.append(_criterion(
        "min_follow_up_observation_days",
        observation_days,
        f">= {min_observation_days}",
        observation_days >= min_observation_days,
    ))

    assessment["criteria_results"] = criteria
    exclusion_reasons = [
        f"{c['criterion']}: observed {c['observed_value']} (required {c['required_threshold']})"
        + (f" [{c['detail']}]" if c.get("detail") else "")
        for c in criteria
        if not c["passed"]
    ]
    assessment["exclusion_reasons"] = exclusion_reasons
    assessment["eligible"] = len(exclusion_reasons) == 0

    status_txt = "ELIGIBLE" if assessment["eligible"] else f"EXCLUDED ({len(exclusion_reasons)} failed)"
    logger.info(
        f"Assessed {repo_id}: {status_txt} | envs={assessment['environments_detected']} "
        f"commits={assessment['config_commit_count']} contribs={contrib_count} history={history_days}d"
    )
    return assessment


def batch_assess(
    assessments: list[dict[str, Any]],
    output_path: Path,
    persist_duckdb: bool = True,
    db_path: str | Path | None = None,
) -> pd.DataFrame:
    """
    Save structured eligibility assessments (JSON, CSV, DuckDB/Parquet) and
    generate a feasibility warning if eligible count is below regression minimum.
    """
    output_path = Path(output_path)
    output_path.parent.mkdir(parents=True, exist_ok=True)

    json_path = output_path.with_suffix(".json")
    with open(json_path, "w", encoding="utf-8") as f:
        json.dump(assessments, f, indent=2, default=str)

    rows = []
    for a in assessments:
        rows.append({
            "repo_id": a["repo_id"],
            "url": a.get("url", ""),
            "eligible": bool(a["eligible"]),
            "exclusion_reasons": "; ".join(a.get("exclusion_reasons", [])),
            "config_types": ",".join(a.get("config_types", [])),
            "environments_detected": ",".join(a.get("environments_detected", [])),
            "total_charts": a.get("total_charts", 0),
            "total_environments": a.get("total_environments", 0),
            "config_file_count": a.get("config_file_count", 0),
            "config_commit_count": a.get("config_commit_count", 0),
            "contributor_count": a.get("contributor_count", 0),
            "first_multi_env_commit_date": a.get("first_multi_env_commit_date") or "",
            "last_commit_date": a.get("last_commit_date") or "",
            "head_sha": a.get("head_sha") or "",
            "criteria_results_json": json.dumps(a.get("criteria_results", []), default=str),
            "assessed_at": a.get("assessed_at", ""),
        })

    df = pd.DataFrame(rows)
    csv_path = output_path.with_suffix(".csv")
    df.to_csv(csv_path, index=False)

    if persist_duckdb and not df.empty:
        save_table(df, schema="raw", table_name="eligibility_assessments", db_path=db_path)

    eligible_n = int(df["eligible"].sum()) if not df.empty else 0
    total_n = len(df)
    logger.info(
        f"Eligibility summary: {eligible_n}/{total_n} eligible "
        f"({eligible_n / max(total_n, 1) * 100:.1f}%)"
    )

    min_repos = int(get_section("analysis").get("min_repos_for_regression", 8))
    if eligible_n < min_repos:
        logger.warning(
            f"Feasibility notice: {eligible_n} eligible repos < {min_repos} needed for regression. "
            "Recommend expanding discovery or conducting a documented sensitivity analysis — "
            "criteria were NOT relaxed."
        )

    return df
