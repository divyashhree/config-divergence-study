#!/usr/bin/env python
"""Build a reproducible multi-repository ConfigDrift dataset.

Workflow
--------
1. Read the shallow deployment-environment screen (``data/cohort_scan/screen.json``).
2. Full-clone every screened repository that actually has multi-environment
   deployment configuration (resumable under ``data/repos/``).
3. Run the study's own ``assess_eligibility`` against the full clone and record
   every criterion, pass/fail, and exclusion reason.
4. For eligible repositories only, run pipeline stages 4-8 and 12-15 with the
   existing stage implementations.
5. Aggregate per-repository artifacts into a versioned dataset with manifests
   and checksums.

This script never invents labels or repositories. It records failures as
failures and keeps excluded candidates in the manifest.

Usage:
    python scripts/build_multi_repo_dataset.py --screen data/cohort_scan/screen.json
    python scripts/build_multi_repo_dataset.py --screen ... --limit 8 --timeout 900
"""
from __future__ import annotations

import argparse
import hashlib
import json
import shutil
import subprocess
import sys
import traceback
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd

PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

import run_pipeline as rp
from src.discovery.eligibility import assess_eligibility
from src.utils.config import get_section, load_study_config, resolve_project_path
from src.utils.git_ops import clone_repo, get_default_branch, get_head_sha, is_shallow_clone
from src.utils.logging_config import setup_logging


def utc_now() -> str:
    return datetime.now(timezone.utc).isoformat()


def slug(repo_id: str) -> str:
    return repo_id.replace("/", "__")


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with open(path, "rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def git_output(repo_path: Path, *args: str) -> str:
    result = subprocess.run(
        ["git", *args], cwd=repo_path, capture_output=True, text=True, timeout=60
    )
    return result.stdout.strip() if result.returncode == 0 else ""


def load_metadata_cache(path: Path) -> dict:
    if path.exists():
        return json.loads(path.read_text(encoding="utf-8"))
    return {}


def fetch_metadata(repo_id: str, cache: dict, cache_path: Path) -> dict:
    """Fetch public repository metadata, using a local cache and no credentials."""
    if repo_id in cache:
        return cache[repo_id]
    import urllib.request

    url = f"https://api.github.com/repos/{repo_id}"
    request = urllib.request.Request(
        url,
        headers={
            "Accept": "application/vnd.github+json",
            "User-Agent": "ConfigDrift-multi-repo/1.0",
        },
    )
    try:
        with urllib.request.urlopen(request, timeout=30) as response:
            payload = json.load(response)
        record = {
            "repo_id": repo_id,
            "url": payload.get("html_url", f"https://github.com/{repo_id}"),
            "description": payload.get("description") or "",
            "stars": payload.get("stargazers_count", 0),
            "forks": payload.get("forks_count", 0),
            "is_fork": bool(payload.get("fork", False)),
            "is_archived": bool(payload.get("archived", False)),
            "is_template": bool(payload.get("is_template", False)),
            "default_branch": payload.get("default_branch", "main"),
            "created_at": payload.get("created_at"),
            "pushed_at": payload.get("pushed_at"),
            "language": payload.get("language"),
            "fetched_at": utc_now(),
            "source": "github_api_unauthenticated",
        }
    except Exception as exc:  # noqa: BLE001 - metadata failure is recorded, not hidden
        record = {
            "repo_id": repo_id,
            "url": f"https://github.com/{repo_id}",
            "description": "",
            "stars": None,
            "forks": None,
            "is_fork": None,
            "is_archived": None,
            "is_template": None,
            "default_branch": None,
            "error": f"{type(exc).__name__}: {exc}",
            "fetched_at": utc_now(),
            "source": "github_api_unauthenticated_failed",
        }
    cache[repo_id] = record
    cache_path.parent.mkdir(parents=True, exist_ok=True)
    cache_path.write_text(json.dumps(cache, indent=2), encoding="utf-8")
    return record


def ensure_full_clone(repo_id: str, repos_dir: Path, timeout: int, metadata: dict) -> tuple[Path, dict]:
    """Clone or repair a full-history working tree. Returns (path, info)."""
    dest = repos_dir / slug(repo_id)
    info = {"repo_id": repo_id, "path": str(dest), "action": "reused"}
    if dest.exists() and (dest / ".git").exists():
        if is_shallow_clone(dest):
            info["action"] = "unshallowed"
            subprocess.run(
                ["git", "fetch", "--unshallow"],
                cwd=dest,
                capture_output=True,
                text=True,
                timeout=timeout,
            )
        info["head_sha"] = get_head_sha(dest)
        info["default_branch"] = get_default_branch(dest)
        return dest, info

    if dest.exists():
        shutil.rmtree(dest, ignore_errors=True)
    branch = metadata.get("default_branch") or "main"
    clone_repo(
        url=f"https://github.com/{repo_id}.git",
        dest=dest,
        shallow=False,
        timeout=timeout,
    )
    # If the default branch guess is irrelevant (normal clone checks out HEAD),
    # record the actual branch rather than the guess.
    info.update(
        {
            "action": "cloned",
            "head_sha": get_head_sha(dest),
            "default_branch": get_default_branch(dest) or branch,
        }
    )
    return dest, info


def assessment_row(repo_id: str, assessment: dict, metadata: dict) -> dict:
    criteria = {c["criterion"]: c for c in assessment.get("criteria_results", [])}
    return {
        "repo_id": repo_id,
        "url": metadata.get("url", ""),
        "stars": metadata.get("stars"),
        "eligible": bool(assessment.get("eligible", False)),
        "passed_all": bool(assessment.get("eligible", False)),
        "exclusion_reasons": "|".join(assessment.get("exclusion_reasons", [])),
        "config_types": "|".join(assessment.get("config_types", [])),
        "environments_detected": "|".join(assessment.get("environments_detected", [])),
        "total_charts": assessment.get("total_charts", 0),
        "total_environments": assessment.get("total_environments", 0),
        "config_file_count": assessment.get("config_file_count", 0),
        "config_commit_count": assessment.get("config_commit_count", 0),
        "contributor_count": assessment.get("contributor_count", 0),
        "history_days": criteria.get("min_history_days_post_multi_env", {}).get("observed_value", 0),
        "first_multi_env_commit_sha": assessment.get("first_multi_env_commit_sha"),
        "first_multi_env_commit_date": assessment.get("first_multi_env_commit_date"),
        "last_commit_date": assessment.get("last_commit_date"),
        "head_sha": assessment.get("head_sha"),
        "assessed_at": assessment.get("assessed_at"),
        "warnings": "|".join(assessment.get("warnings", [])),
    }


def run_repo_pipeline(
    repo_id: str,
    repo_path: Path,
    row: dict,
    out_root: Path,
    log_level: str,
) -> dict:
    """Run stages 4-8 and 12-15 for one eligible repository."""
    repo_out = out_root / slug(repo_id)
    repo_out.mkdir(parents=True, exist_ok=True)
    marker = repo_out / "_COMPLETE.json"
    if marker.exists():
        return json.loads(marker.read_text(encoding="utf-8"))

    args = argparse.Namespace(
        fixtures=False,
        repo_path=str(repo_path),
        repo_id=repo_id,
        output_dir=str(out_root),
        max_candidates=None,
        log_level=log_level,
        skip_cached=False,
        annotations_csv=None,
    )
    ctx = rp._make_ctx(args)
    ctx["output_dir"] = repo_out
    repos_df = pd.DataFrame([row])
    ctx["repositories"] = repos_df
    ctx["candidates"] = [{"repo_id": repo_id, "repo_path": str(repo_path)}]

    stages = [4, 5, 6, 7, 8, 12, 13, 14, 15]
    for stage in stages:
        try:
            rp.STAGE_FUNCS[stage](ctx)
        except Exception as exc:  # noqa: BLE001 - keep other stages running
            rp._stage_error(ctx, stage, exc)
            ctx["logger"].warning(f"Stage {stage} failed for {repo_id}: {exc}")

    errors = {
        int(stage): info
        for stage, info in ctx["stage_results"].items()
        if info.get("status") == "error"
    }
    artifacts = {
        name: str(repo_out / name)
        for name in (
            "snapshots.csv",
            "divergences.csv",
            "maintenance_events.csv",
            "linkage.csv",
            "analysis_dataset.csv",
            "lifecycle.csv",
        )
        if (repo_out / name).exists()
    }
    manifest = {
        "repo_id": repo_id,
        "run_id": ctx["run_id"],
        "repo_path": str(repo_path),
        "output_dir": str(repo_out),
        "completed_at": utc_now(),
        "stages": {str(k): v for k, v in ctx["stage_results"].items()},
        "stage_errors": list(errors),
        "artifacts": artifacts,
        "counts": {
            "snapshots": int(len(ctx.get("snapshots", []))) if hasattr(ctx.get("snapshots"), "__len__") else 0,
            "divergences": int(len(ctx.get("divergences", []))) if hasattr(ctx.get("divergences"), "__len__") else 0,
            "maintenance_events": int(len(ctx.get("maintenance_events", []))) if hasattr(ctx.get("maintenance_events"), "__len__") else 0,
            "linked_records": int(len(ctx.get("linkage", []))) if hasattr(ctx.get("linkage"), "__len__") else 0,
        },
    }
    marker.write_text(json.dumps(manifest, indent=2, default=str), encoding="utf-8")
    if errors:
        failed = repo_out / "_FAILED.json"
        failed.write_text(json.dumps(manifest, indent=2, default=str), encoding="utf-8")
        if marker.exists():
            marker.unlink()
    return manifest


def read_artifact(path: Path) -> pd.DataFrame:
    if not path.exists() or path.stat().st_size == 0:
        return pd.DataFrame()
    try:
        return pd.read_csv(path)
    except pd.errors.EmptyDataError:
        return pd.DataFrame()


def aggregate(
    run_root: Path,
    dataset_dir: Path,
    assessments: pd.DataFrame,
    repo_manifests: list[dict],
    screen_records: list[dict],
    metadata: dict,
    run_id: str,
) -> dict:
    dataset_dir.mkdir(parents=True, exist_ok=True)
    frames: dict[str, list[pd.DataFrame]] = {
        name: []
        for name in (
            "snapshots.csv",
            "divergences.csv",
            "maintenance_events.csv",
            "linkage.csv",
            "analysis_dataset.csv",
            "lifecycle.csv",
        )
    }
    for manifest in repo_manifests:
        repo_out = Path(manifest["output_dir"])
        for name in frames:
            frame = read_artifact(repo_out / name)
            if not frame.empty:
                frame["pipeline_run_id"] = manifest["run_id"]
                frames[name].append(frame)

    counts = {}
    for name, parts in frames.items():
        combined = pd.concat(parts, ignore_index=True) if parts else pd.DataFrame()
        combined.to_csv(dataset_dir / name, index=False)
        counts[name] = len(combined)

    screen_df = pd.DataFrame(screen_records)
    screen_df.to_csv(dataset_dir / "candidate_screen.csv", index=False)

    included_ids = {m["repo_id"] for m in repo_manifests}
    assessments = assessments.copy()
    assessments["in_dataset"] = assessments["repo_id"].isin(included_ids)
    assessments.to_csv(dataset_dir / "repositories.csv", index=False)

    # Provenance manifest per repository.
    repo_manifest = []
    for manifest in repo_manifests:
        repo_id = manifest["repo_id"]
        row = assessments[assessments["repo_id"] == repo_id]
        repo_manifest.append(
            {
                **manifest,
                "eligible": bool(row.iloc[0]["eligible"]) if not row.empty else False,
                "head_sha": row.iloc[0].get("head_sha") if not row.empty else None,
                "environments": row.iloc[0].get("environments_detected") if not row.empty else None,
                "metadata": metadata.get(repo_id),
            }
        )

    manifest = {
        "dataset_version": dataset_dir.name,
        "run_id": run_id,
        "created_at": utc_now(),
        "repositories_eligible": int(assessments["eligible"].sum()) if "eligible" in assessments else 0,
        "repositories_assessed": int(len(assessments)),
        "repositories_screened": int(len(screen_records)),
        "repositories_in_dataset": len(repo_manifests),
        "row_counts": counts,
        "repositories": repo_manifest,
        "pipeline_stages_run": [4, 5, 6, 7, 8, 12, 13, 14, 15],
        "pipeline_stages_excluded": [1, 2, 3, 9, 10, 11, 16, 17],
        "excluded_stage_reasons": {
            "1-3": "Discovery/clone/eligibility are performed by this builder with explicit records.",
            "9-11": "Annotation task generation, human import, and agreement analysis require human labels.",
            "16-17": "Statistical inference and case studies are downstream analyses, not dataset construction.",
        },
        "config_sha256": sha256_file(PROJECT_ROOT / "config" / "study_config.yaml"),
        "builder_sha256": sha256_file(Path(__file__).resolve()),
        "data_filters": {
            "deployment_paths": "test/example/vendor/docs paths excluded from environment discovery",
        },
    }
    (dataset_dir / "manifest.json").write_text(json.dumps(manifest, indent=2), encoding="utf-8")

    checksums = {}
    for path in sorted(dataset_dir.glob("*")):
        if path.is_file() and path.name != "checksums.sha256":
            checksums[path.name] = sha256_file(path)
    (dataset_dir / "checksums.sha256").write_text(
        "\n".join(f"{digest}  {name}" for name, digest in checksums.items()) + "\n",
        encoding="utf-8",
    )
    return manifest


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--screen", default="data/cohort_scan/screen.json")
    parser.add_argument("--metadata-cache", default="data/cohort_scan/metadata.json")
    parser.add_argument("--repos-dir", default="data/repos")
    parser.add_argument("--outputs-root", default="data/outputs/multi_repo")
    parser.add_argument("--datasets-dir", default="data/datasets")
    parser.add_argument("--run-id", default=None)
    parser.add_argument("--limit", type=int, default=None, help="Max screened multi-env repos to assess")
    parser.add_argument("--timeout", type=int, default=900, help="Clone/fetch timeout seconds")
    parser.add_argument("--log-level", default="INFO")
    args = parser.parse_args()

    setup_logging(level=args.log_level)
    run_id = args.run_id or datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S")
    screen_path = Path(args.screen)
    if not screen_path.exists():
        raise SystemExit(f"Missing screen file: {screen_path}")
    screen_records = json.loads(screen_path.read_text(encoding="utf-8"))
    multi = [r for r in screen_records if r.get("multi_environment") and r.get("status") == "scanned"]
    if args.limit:
        multi = multi[: args.limit]
    print(f"Screened records: {len(screen_records)}; multi-environment: {len(multi)}")

    repos_dir = resolve_project_path(args.repos_dir)
    outputs_root = resolve_project_path(args.outputs_root) / run_id
    outputs_root.mkdir(parents=True, exist_ok=True)
    cache_path = Path(args.metadata_cache)
    metadata_cache = load_metadata_cache(cache_path)

    assessment_rows: list[dict] = []
    assessment_json: list[dict] = []
    repo_manifests: list[dict] = []

    for index, record in enumerate(multi, 1):
        repo_id = record["repo_id"]
        print(f"[{index}/{len(multi)}] {repo_id}: clone + assess", flush=True)
        meta = fetch_metadata(repo_id, metadata_cache, cache_path)
        try:
            repo_path, clone_info = ensure_full_clone(repo_id, repos_dir, args.timeout, meta)
            assessment = assess_eligibility(
                repo_path=repo_path,
                repo_id=repo_id,
                metadata={
                    **meta,
                    "fork": meta.get("is_fork"),
                    "archived": meta.get("is_archived"),
                    "is_template": meta.get("is_template"),
                },
            )
            assessment["clone_info"] = clone_info
            assessment_json.append(assessment)
            row = assessment_row(repo_id, assessment, meta)
            assessment_rows.append(row)
            print(
                f"    eligible={row['eligible']} envs={row['environments_detected']} "
                f"config_commits={row['config_commit_count']} "
                f"contributors={row['contributor_count']} history_days={row['history_days']}",
                flush=True,
            )
            if row["eligible"]:
                manifest = run_repo_pipeline(
                    repo_id=repo_id,
                    repo_path=repo_path,
                    row=row,
                    out_root=outputs_root,
                    log_level=args.log_level,
                )
                if manifest["stage_errors"]:
                    print(
                        f"    pipeline excluded from dataset: stage errors {manifest['stage_errors']}",
                        flush=True,
                    )
                else:
                    repo_manifests.append(manifest)
                    print("    pipeline stages complete", flush=True)
        except Exception as exc:  # noqa: BLE001 - one repository must not abort the cohort
            traceback.print_exc()
            assessment_rows.append(
                {
                    "repo_id": repo_id,
                    "url": meta.get("url", ""),
                    "stars": meta.get("stars"),
                    "eligible": False,
                    "passed_all": False,
                    "exclusion_reasons": f"assessment_or_pipeline_error: {type(exc).__name__}: {exc}",
                    "head_sha": None,
                }
            )

    assessments = pd.DataFrame(assessment_rows)
    assessments.to_csv(outputs_root / "eligibility.csv", index=False)
    (outputs_root / "eligibility.json").write_text(
        json.dumps(assessment_json, indent=2, default=str), encoding="utf-8"
    )

    if repo_manifests:
        dataset_dir = resolve_project_path(args.datasets_dir) / f"configdrift_multirepo_{run_id}"
        manifest = aggregate(
            outputs_root,
            dataset_dir,
            assessments,
            repo_manifests,
            screen_records,
            metadata_cache,
            run_id,
        )
        latest = resolve_project_path(args.datasets_dir) / "LATEST.txt"
        latest.write_text(str(dataset_dir), encoding="utf-8")
        print(f"\nDataset: {dataset_dir}")
        print(f"Eligible repositories: {manifest['repositories_eligible']}")
        print(f"Rows: {manifest['row_counts']}")
    else:
        print("\nNo eligible repositories; no dataset directory was created.")
        print(f"Assessments: {outputs_root / 'eligibility.csv'}")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
