"""
Unified 17-Stage ConfigDrift Research Pipeline CLI

Usage:
    python run_pipeline.py --fixtures
    python run_pipeline.py --stage 1-5
    python run_pipeline.py --stage 8
    python run_pipeline.py --repo-path /path/to/repo --repo-id owner/name
    python run_pipeline.py --stage 1-17 --max-candidates 200

Stages:
  1  GitHub repository discovery
  2  Eligibility assessment
  3  Repository cloning
  4  Monthly snapshot generation (real Git timestamps)
  5  Helm divergence extraction per snapshot
  6  Kustomize divergence extraction per snapshot
  7  Heuristic classification
  8  Save divergences to DuckDB + CSV
  9  Generate annotation tasks
  10 Import human annotations (if CSV present)
  11 Agreement analysis (if annotations exist)
  12 Maintenance event mining
  13 Deduplication + episode grouping
  14 Divergence-maintenance linkage
  15 Build analysis dataset
  16 Statistical analysis (descriptive + inferential + survival)
  17 Case studies + final results JSON + run manifest to DuckDB
"""
from __future__ import annotations

import argparse
import json
import shutil
import subprocess
import sys
import tempfile
import traceback
import uuid
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import pandas as pd

# Ensure src is importable from project root
sys.path.insert(0, str(Path(__file__).parent))

from src.utils.logging_config import setup_logging, get_logger
from src.utils.config import load_study_config, resolve_project_path

# ---------------------------------------------------------------------------
# Context helpers
# ---------------------------------------------------------------------------

@contextmanager
def _materialized_commit(repo_path: Path, commit_sha: str):
    """Check out a historical commit into a temporary Git worktree.

    Kustomize rendering reads files from disk, so rendering an old snapshot must
    use that snapshot's tree, not the current HEAD working tree.
    """
    temp_dir = Path(tempfile.mkdtemp(prefix="configdrift-snapshot-"))
    added = False
    try:
        result = subprocess.run(
            ["git", "worktree", "add", "--detach", "--force", str(temp_dir), commit_sha],
            cwd=repo_path,
            capture_output=True,
            text=True,
            timeout=300,
        )
        if result.returncode != 0:
            raise RuntimeError(
                f"git worktree add failed for {commit_sha}: {result.stderr.strip()[:300]}"
            )
        added = True
        yield temp_dir
    finally:
        if added:
            subprocess.run(
                ["git", "worktree", "remove", "--force", str(temp_dir)],
                cwd=repo_path,
                capture_output=True,
                text=True,
                timeout=300,
            )
        shutil.rmtree(temp_dir, ignore_errors=True)

def _make_ctx(args: argparse.Namespace) -> dict[str, Any]:
    """Build the shared pipeline context dict."""
    cfg = load_study_config()
    run_id = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S") + "_" + str(uuid.uuid4())[:6]
    output_dir = Path(args.output_dir) / run_id
    output_dir.mkdir(parents=True, exist_ok=True)

    logger = get_logger("pipeline")
    logger.info(f"Run ID: {run_id}")
    logger.info(f"Output directory: {output_dir}")

    return {
        "cfg": cfg,
        "run_id": run_id,
        "args": args,
        "output_dir": output_dir,
        "logger": logger,
        # Accumulated data (populated as stages run)
        "candidates": [],           # list[dict] from discovery
        "repositories": pd.DataFrame(),
        "snapshots": pd.DataFrame(),
        "divergences": pd.DataFrame(),
        "maintenance_events": pd.DataFrame(),
        "episodes": pd.DataFrame(),
        "linkage": pd.DataFrame(),
        "analysis_dataset": pd.DataFrame(),
        "annotations": pd.DataFrame(),
        "resolved_labels": pd.DataFrame(),
        "lifecycle_df": pd.DataFrame(),
        # Stage status tracking
        "stage_results": {},
    }


def _cached(ctx: dict[str, Any], key: str, path: Path) -> bool:
    """Return True and log if --skip-cached and the file exists."""
    if ctx["args"].skip_cached and path.exists():
        ctx["logger"].info(f"[SKIP-CACHED] {key}: {path} already exists")
        return True
    return False


def _stage_ok(ctx: dict[str, Any], stage: int, msg: str, **counts) -> None:
    info = {"status": "ok", "message": msg, **counts}
    ctx["stage_results"][stage] = info
    count_str = "  ".join(f"{k}={v}" for k, v in counts.items())
    ctx["logger"].info(f"[Stage {stage}] OK — {msg}  {count_str}")


def _stage_skip(ctx: dict[str, Any], stage: int, reason: str = "") -> None:
    ctx["stage_results"][stage] = {"status": "skipped", "reason": reason}
    ctx["logger"].info(f"[Stage {stage}] SKIPPED — {reason}")


def _stage_error(ctx: dict[str, Any], stage: int, exc: Exception) -> None:
    tb = traceback.format_exc()
    ctx["stage_results"][stage] = {"status": "error", "error": str(exc), "traceback": tb}
    ctx["logger"].error(f"[Stage {stage}] ERROR — {exc}\n{tb}")


# ---------------------------------------------------------------------------
# Stage implementations
# ---------------------------------------------------------------------------

def run_stage_1(ctx: dict[str, Any]) -> None:
    """GitHub repository discovery."""
    from src.discovery.github_search import search_repositories, save_candidates, load_candidates

    args = ctx["args"]
    output_dir = ctx["output_dir"]
    logger = ctx["logger"]

    # Single-repo bypass
    if args.repo_path:
        repo_id = args.repo_id or Path(args.repo_path).name
        ctx["candidates"] = [{"repo_id": repo_id, "repo_path": str(args.repo_path), "url": f"https://github.com/{repo_id}"}]
        _stage_ok(ctx, 1, "Single-repo mode — discovery bypassed", candidates=1)
        return

    # Fixture mode
    if args.fixtures:
        fixture_path = Path(__file__).parent / "tests" / "fixtures" / "helm_chart"
        ctx["candidates"] = [{"repo_id": "fixtures/helm_chart", "repo_path": str(fixture_path), "url": ""}]
        _stage_ok(ctx, 1, "Fixture mode — using test fixtures", candidates=1)
        return

    checkpoint = output_dir / "candidates_raw.json"
    if _cached(ctx, "candidates_raw", checkpoint):
        ctx["candidates"] = load_candidates(checkpoint)
        _stage_ok(ctx, 1, "Loaded from cache", candidates=len(ctx["candidates"]))
        return

    cfg_disc = ctx["cfg"].get("discovery", {})
    max_cand = getattr(args, "max_candidates", None) or cfg_disc.get("max_candidates", 200)

    try:
        candidates = search_repositories(
            max_results_per_query=min(int(max_cand), 100),
            rate_limit_pause=float(cfg_disc.get("requests_per_second", 1.0)),
            checkpoint_path=checkpoint,
        )
        ctx["candidates"] = candidates
        save_candidates(candidates, checkpoint)
        _stage_ok(ctx, 1, "Discovery complete", candidates=len(candidates))
    except Exception as exc:
        _stage_error(ctx, 1, exc)


def run_stage_2(ctx: dict[str, Any]) -> None:
    """Eligibility assessment."""
    from src.discovery.eligibility import assess_eligibility

    if ctx["args"].fixtures or ctx["args"].repo_path:
        # In fixture/single-repo mode, skip formal eligibility — repo is pre-approved
        fake_row = {"repo_id": ctx["candidates"][0]["repo_id"], "eligible": True, "passed_all": True}
        ctx["repositories"] = pd.DataFrame([fake_row])
        _stage_skip(ctx, 2, "Fixture/single-repo mode — eligibility bypassed")
        return

    if not ctx["candidates"]:
        _stage_skip(ctx, 2, "No candidates from Stage 1")
        return

    output_dir = ctx["output_dir"]
    out_csv = output_dir / "eligibility.csv"
    if _cached(ctx, "eligibility", out_csv):
        ctx["repositories"] = pd.read_csv(out_csv)
        _stage_ok(ctx, 2, "Loaded from cache", eligible=int(ctx["repositories"]["eligible"].sum()) if "eligible" in ctx["repositories"].columns else "?")
        return

    eligible_rows = []
    repos_dir = resolve_project_path(ctx["cfg"].get("storage", {}).get("repos_dir", "data/repos"))

    for cand in ctx["candidates"]:
        repo_id = cand["repo_id"]
        repo_path = Path(cand.get("repo_path", repos_dir / repo_id.replace("/", "_")))
        if not repo_path.exists():
            ctx["logger"].debug(f"Skipping eligibility for {repo_id} — not yet cloned")
            continue
        try:
            result = assess_eligibility(repo_path=repo_path, repo_id=repo_id, metadata=cand)
            row = {
                "repo_id": repo_id,
                "url": cand.get("url", ""),
                "eligible": result.get("eligible", False),
                "passed_all": result.get("passed_all", False),
                "exclusion_reasons": "|".join(result.get("exclusion_reasons", [])),
                "stars": cand.get("stars", 0),
            }
            eligible_rows.append(row)
        except Exception as exc:
            ctx["logger"].warning(f"Eligibility failed for {repo_id}: {exc}")

    df = pd.DataFrame(eligible_rows)
    df.to_csv(out_csv, index=False)
    ctx["repositories"] = df
    eligible_count = int(df["eligible"].sum()) if "eligible" in df.columns else 0
    _stage_ok(ctx, 2, "Assessment complete", assessed=len(df), eligible=eligible_count)


def run_stage_3(ctx: dict[str, Any]) -> None:
    """Repository cloning."""
    from src.utils.git_ops import clone_repo

    if ctx["args"].fixtures or ctx["args"].repo_path:
        _stage_skip(ctx, 3, "Fixture/single-repo mode — no cloning needed")
        return

    cfg_disc = ctx["cfg"].get("discovery", {})
    repos_dir = resolve_project_path(ctx["cfg"].get("storage", {}).get("repos_dir", "data/repos"))
    repos_dir.mkdir(parents=True, exist_ok=True)

    cloned = 0
    errors = 0
    to_clone = ctx["candidates"]

    for cand in to_clone:
        repo_id = cand["repo_id"]
        clone_url = cand.get("clone_url", f"https://github.com/{repo_id}.git")
        dest = repos_dir / repo_id.replace("/", "_")
        if dest.exists():
            ctx["logger"].debug(f"Already cloned: {repo_id}")
            cloned += 1
            continue
        try:
            clone_repo(url=clone_url, dest=dest)
            cloned += 1
        except Exception as exc:
            ctx["logger"].warning(f"Clone failed for {repo_id}: {exc}")
            errors += 1

    _stage_ok(ctx, 3, "Cloning complete", cloned=cloned, errors=errors)


def run_stage_4(ctx: dict[str, Any]) -> None:
    """Monthly snapshot generation using real Git commit timestamps."""
    from src.longitudinal.snapshots import generate_monthly_snapshots, snapshots_to_dataframe

    output_dir = ctx["output_dir"]
    out_csv = output_dir / "snapshots.csv"
    if _cached(ctx, "snapshots", out_csv):
        ctx["snapshots"] = pd.read_csv(out_csv)
        _stage_ok(ctx, 4, "Loaded from cache", snapshots=len(ctx["snapshots"]))
        return

    args = ctx["args"]
    cfg_snap = ctx["cfg"].get("snapshots", {})
    repos_dir = resolve_project_path(ctx["cfg"].get("storage", {}).get("repos_dir", "data/repos"))

    # Build list of (repo_id, repo_path) to process
    targets: list[tuple[str, Path]] = []

    if args.fixtures:
        fixture_path = Path(__file__).parent / "tests" / "fixtures" / "helm_chart"
        targets = [("fixtures/helm_chart", fixture_path)]
    elif args.repo_path:
        repo_id = args.repo_id or Path(args.repo_path).name
        targets = [(repo_id, Path(args.repo_path))]
    else:
        # Use eligible repos
        eligible_df = ctx["repositories"]
        for _, row in eligible_df.iterrows():
            if row.get("eligible"):
                rid = row["repo_id"]
                rpath = repos_dir / rid.replace("/", "_")
                if rpath.exists():
                    targets.append((rid, rpath))

    all_snapshots: list[dict] = []
    for repo_id, repo_path in targets:
        try:
            snaps = generate_monthly_snapshots(
                repo_path=repo_path,
                repo_id=repo_id,
                max_months=int(cfg_snap.get("max_months_per_repo", 60)),
                min_environments=int(ctx["cfg"].get("eligibility", {}).get("min_environments", 2)),
            )
            all_snapshots.extend(snaps)
            ctx["logger"].info(f"  {repo_id}: {len(snaps)} monthly snapshots")
        except Exception as exc:
            ctx["logger"].warning(f"Snapshot generation failed for {repo_id}: {exc}")

    df = snapshots_to_dataframe(all_snapshots)
    df.to_csv(out_csv, index=False)
    ctx["snapshots"] = df
    _stage_ok(ctx, 4, "Snapshots generated", snapshots=len(df), repos=len(targets))


def run_stage_5(ctx: dict[str, Any]) -> None:
    """Helm divergence extraction per snapshot."""
    from src.parsing.helm import parse_helm_chart, discover_chart_directories
    from src.parsing.filters import filter_deployment_files
    from src.divergence.extractor import extract_divergences
    from src.utils.git_ops import list_files_at_commit, get_file_at_commit

    output_dir = ctx["output_dir"]
    out_csv = output_dir / "helm_divergences.csv"
    if _cached(ctx, "helm_divergences", out_csv):
        existing = pd.read_csv(out_csv)
        ctx["divergences"] = pd.concat([ctx["divergences"], existing], ignore_index=True) if not ctx["divergences"].empty else existing
        _stage_ok(ctx, 5, "Loaded from cache", divergences=len(existing))
        return

    args = ctx["args"]
    repos_dir = resolve_project_path(ctx["cfg"].get("storage", {}).get("repos_dir", "data/repos"))
    snapshots = ctx["snapshots"]

    # Fixture short-circuit: run directly on fixture directory at HEAD
    if args.fixtures or (args.repo_path and snapshots.empty):
        fixture_path = Path(__file__).parent / "tests" / "fixtures" / "helm_chart" if args.fixtures else Path(args.repo_path)
        repo_id = "fixtures/helm_chart" if args.fixtures else (args.repo_id or fixture_path.name)
        try:
            file_list = [str(p.relative_to(fixture_path)) for p in fixture_path.rglob("*") if p.is_file()]
            file_list = filter_deployment_files(file_list)
            chart_dirs = discover_chart_directories(fixture_path, file_list)
            all_divs: list[dict] = []
            for cd in chart_dirs:
                chart = parse_helm_chart(fixture_path, cd, file_list=file_list)
                if chart:
                    divs = extract_divergences(chart, repo_id=repo_id, commit_sha="HEAD", snapshot_id="fixture")
                    all_divs.extend(divs)
            df = pd.DataFrame(all_divs)
            df.to_csv(out_csv, index=False)
            ctx["divergences"] = df
            _stage_ok(ctx, 5, "Fixture Helm extraction complete", divergences=len(df))
        except Exception as exc:
            _stage_error(ctx, 5, exc)
        return

    if snapshots.empty:
        _stage_skip(ctx, 5, "No snapshots from Stage 4")
        return

    all_divs = []
    for _, snap in snapshots.iterrows():
        repo_id = snap["repo_id"]
        commit_sha = snap["commit_sha"]
        snapshot_id = snap["snapshot_id"]
        commit_date = snap.get("commit_date", "")
        config_types = str(snap.get("config_types", ""))
        if "helm" not in config_types:
            continue

        repo_path = Path(args.repo_path) if args.repo_path else (repos_dir / repo_id.replace("/", "_"))
        if not repo_path.exists():
            continue

        try:
            file_list = list_files_at_commit(repo_path, commit_sha)
            file_list = filter_deployment_files(file_list)
            chart_dirs = discover_chart_directories(repo_path, file_list)
            file_reader = lambda p, rp=repo_path, c=commit_sha: get_file_at_commit(rp, c, p)
            for cd in chart_dirs:
                chart = parse_helm_chart(repo_path, cd, file_list=file_list, file_reader=file_reader)
                if chart:
                    divs = extract_divergences(
                        chart, repo_id=repo_id, commit_sha=commit_sha,
                        commit_date=commit_date, snapshot_id=snapshot_id,
                    )
                    all_divs.extend(divs)
        except Exception as exc:
            ctx["logger"].warning(f"Helm extraction failed {repo_id}@{commit_sha}: {exc}")

    df = pd.DataFrame(all_divs)
    df.to_csv(out_csv, index=False)
    ctx["divergences"] = pd.concat([ctx["divergences"], df], ignore_index=True) if not ctx["divergences"].empty else df
    _stage_ok(ctx, 5, "Helm extraction complete", divergences=len(df))


def run_stage_6(ctx: dict[str, Any]) -> None:
    """Kustomize divergence extraction per snapshot."""
    output_dir = ctx["output_dir"]
    out_csv = output_dir / "kustomize_divergences.csv"
    if _cached(ctx, "kustomize_divergences", out_csv):
        existing = pd.read_csv(out_csv)
        ctx["divergences"] = pd.concat([ctx["divergences"], existing], ignore_index=True)
        _stage_ok(ctx, 6, "Loaded from cache", divergences=len(existing))
        return

    args = ctx["args"]
    if args.fixtures:
        # Fixtures are Helm-only; Kustomize stage is a no-op
        pd.DataFrame().to_csv(out_csv, index=False)
        _stage_skip(ctx, 6, "Fixture mode — no Kustomize fixtures")
        return

    from src.parsing.kustomize import parse_kustomize_overlay, discover_kustomize_structures
    from src.parsing.filters import filter_deployment_files
    from src.divergence.extractor import extract_kustomize_divergences
    from src.utils.git_ops import list_files_at_commit

    repos_dir = resolve_project_path(ctx["cfg"].get("storage", {}).get("repos_dir", "data/repos"))
    snapshots = ctx["snapshots"]

    if args.repo_path and snapshots.empty:
        repo_path = Path(args.repo_path)
        repo_id = args.repo_id or repo_path.name
        try:
            file_list = [str(p.relative_to(repo_path)) for p in repo_path.rglob("*") if p.is_file()]
            file_list = filter_deployment_files(file_list)
            structures = discover_kustomize_structures(file_list)
            all_divs = []
            for overlay in structures:
                parsed_overlay = parse_kustomize_overlay(repo_path, overlay)
                if parsed_overlay:
                    divs = extract_kustomize_divergences(parsed_overlay, repo_id=repo_id, commit_sha="HEAD", snapshot_id="single")
                    all_divs.extend(divs)
            df = pd.DataFrame(all_divs)
            df.to_csv(out_csv, index=False)
            ctx["divergences"] = pd.concat([ctx["divergences"], df], ignore_index=True) if not ctx["divergences"].empty else df
            _stage_ok(ctx, 6, "Kustomize extraction (single-repo)", divergences=len(df))
        except Exception as exc:
            _stage_error(ctx, 6, exc)
        return

    if snapshots.empty:
        _stage_skip(ctx, 6, "No snapshots from Stage 4")
        return

    all_divs = []
    for _, snap in snapshots.iterrows():
        repo_id = snap["repo_id"]
        commit_sha = snap["commit_sha"]
        snapshot_id = snap["snapshot_id"]
        commit_date = snap.get("commit_date", "")
        config_types = str(snap.get("config_types", ""))
        if "kustomize" not in config_types:
            continue

        repo_path = Path(args.repo_path) if args.repo_path else (repos_dir / repo_id.replace("/", "_"))
        if not repo_path.exists():
            continue

        try:
            file_list = list_files_at_commit(repo_path, commit_sha)
            file_list = filter_deployment_files(file_list)
            structures = discover_kustomize_structures(file_list)
            with _materialized_commit(repo_path, commit_sha) as snapshot_path:
                for overlay in structures:
                    parsed_overlay = parse_kustomize_overlay(snapshot_path, overlay)
                    if parsed_overlay:
                        divs = extract_kustomize_divergences(
                            parsed_overlay, repo_id=repo_id, commit_sha=commit_sha,
                            commit_date=commit_date, snapshot_id=snapshot_id,
                        )
                        all_divs.extend(divs)
        except Exception as exc:
            ctx["logger"].warning(f"Kustomize extraction failed {repo_id}@{commit_sha}: {exc}")

    df = pd.DataFrame(all_divs)
    df.to_csv(out_csv, index=False)
    ctx["divergences"] = pd.concat([ctx["divergences"], df], ignore_index=True) if not ctx["divergences"].empty else df
    _stage_ok(ctx, 6, "Kustomize extraction complete", divergences=len(df))


def run_stage_7(ctx: dict[str, Any]) -> None:
    """Heuristic classification (L0/L1) on all divergences."""
    from src.classification.heuristics import apply_heuristics_batch

    divs = ctx["divergences"]
    if divs.empty:
        _stage_skip(ctx, 7, "No divergences to classify")
        return

    try:
        records = divs.to_dict("records")
        classified = apply_heuristics_batch(records)
        ctx["divergences"] = pd.DataFrame(classified)
        l1_count = int(ctx["divergences"].get("evidence_level", pd.Series([])).eq("L1").sum()) if "evidence_level" in ctx["divergences"].columns else "?"
        _stage_ok(ctx, 7, "Heuristic classification complete", total=len(classified), l1=l1_count)
    except Exception as exc:
        _stage_error(ctx, 7, exc)


def run_stage_8(ctx: dict[str, Any]) -> None:
    """Save divergences to DuckDB + CSV."""
    from src.storage.duckdb_store import save_table

    divs = ctx["divergences"]
    out_csv = ctx["output_dir"] / "divergences.csv"

    if divs.empty:
        ctx["logger"].warning("[Stage 8] No divergences to save — writing empty CSV")
        pd.DataFrame().to_csv(out_csv, index=False)
        _stage_ok(ctx, 8, "Empty divergences saved", rows=0)
        return

    try:
        result = save_table(
            divs,
            schema="derived",
            table_name="divergences",
            csv_path=out_csv,
        )
        _stage_ok(ctx, 8, "Divergences saved", rows=result.get("rows", len(divs)))
    except Exception as exc:
        # Fallback: at minimum write CSV
        try:
            divs.to_csv(out_csv, index=False)
        except Exception:
            pass
        _stage_error(ctx, 8, exc)


def run_stage_9(ctx: dict[str, Any]) -> None:
    """Generate annotation tasks."""
    from src.classification.labeling import generate_annotation_tasks

    divs_path = ctx["output_dir"] / "divergences.csv"
    out_path = ctx["output_dir"] / "annotation_tasks.csv"

    if _cached(ctx, "annotation_tasks", out_path):
        _stage_skip(ctx, 9, "annotation_tasks.csv already exists")
        return

    if not divs_path.exists() or ctx["divergences"].empty:
        _stage_skip(ctx, 9, "No divergences available for annotation tasks")
        return

    try:
        cfg_ann = ctx["cfg"].get("annotation", {})
        tasks = generate_annotation_tasks(
            divergences_path=divs_path,
            output_path=out_path,
            sample_size=cfg_ann.get("sample_size"),
            random_seed=int(cfg_ann.get("random_seed", 42)),
        )
        _stage_ok(ctx, 9, "Annotation tasks generated", tasks=len(tasks))
    except Exception as exc:
        _stage_error(ctx, 9, exc)


def run_stage_10(ctx: dict[str, Any]) -> None:
    """Import human annotations if CSV present."""
    from src.classification.labeling import import_annotations_csv, build_final_resolved_labels

    args = ctx["args"]
    ann_csv = Path(args.annotations_csv) if args.annotations_csv else None
    ann_store = ctx["output_dir"] / "annotations.csv"

    if ann_csv is None:
        _stage_skip(ctx, 10, "No --annotations-csv provided")
        return

    if not ann_csv.exists():
        _stage_skip(ctx, 10, f"annotations-csv not found: {ann_csv}")
        return

    try:
        n = import_annotations_csv(
            import_csv_path=ann_csv,
            annotations_path=ann_store,
        )
        # Load the annotations into context
        if ann_store.exists():
            ctx["annotations"] = pd.read_csv(ann_store)
        else:
            ctx["annotations"] = pd.read_csv(ann_csv)

        # Build resolved labels
        if not ctx["annotations"].empty:
            ctx["resolved_labels"] = build_final_resolved_labels(ctx["annotations"], adjudications=pd.DataFrame())

        _stage_ok(ctx, 10, "Annotations imported", imported=n)
    except Exception as exc:
        _stage_error(ctx, 10, exc)


def run_stage_11(ctx: dict[str, Any]) -> None:
    """Agreement analysis (only if annotations exist)."""
    from src.classification.agreement import compute_agreement_report

    annotations = ctx["annotations"]
    if annotations.empty:
        _stage_skip(ctx, 11, "No annotations available — skipping agreement analysis")
        return

    output_dir = ctx["output_dir"]
    out_json = output_dir / "agreement_report.json"

    cfg_ann = ctx["cfg"].get("annotation", {})
    reviewer_a = cfg_ann.get("reviewer_a_id", "reviewer_A")
    reviewer_b = cfg_ann.get("reviewer_b_id", "reviewer_B")

    try:
        report = compute_agreement_report(
            annotations=annotations,
            reviewer_a_id=reviewer_a,
            reviewer_b_id=reviewer_b,
        )
        out_json.write_text(json.dumps(report, indent=2, default=str))
        status = report.get("status", "unknown")
        kappa = report.get("kappa", "N/A")
        _stage_ok(ctx, 11, f"Agreement analysis: status={status} kappa={kappa}", n_cases=report.get("n_cases", 0))
    except Exception as exc:
        _stage_error(ctx, 11, exc)


def run_stage_12(ctx: dict[str, Any]) -> None:
    """Maintenance event mining."""
    from src.maintenance.events import extract_maintenance_events

    output_dir = ctx["output_dir"]
    out_csv = output_dir / "maintenance_events_raw.csv"
    if _cached(ctx, "maintenance_events_raw", out_csv):
        ctx["maintenance_events"] = pd.read_csv(out_csv)
        _stage_ok(ctx, 12, "Loaded from cache", events=len(ctx["maintenance_events"]))
        return

    args = ctx["args"]
    repos_dir = resolve_project_path(ctx["cfg"].get("storage", {}).get("repos_dir", "data/repos"))
    snapshots = ctx["snapshots"]

    if args.fixtures or (args.repo_path and snapshots.empty):
        # Fixture mode — no real git history to mine
        pd.DataFrame().to_csv(out_csv, index=False)
        _stage_skip(ctx, 12, "Fixture/single-repo HEAD mode — maintenance mining skipped")
        return

    if snapshots.empty:
        _stage_skip(ctx, 12, "No snapshots — cannot mine maintenance events")
        return

    all_events: list[dict] = []
    for repo_id in snapshots["repo_id"].unique():
        repo_path = Path(args.repo_path) if args.repo_path else (repos_dir / repo_id.replace("/", "_"))
        if not repo_path.exists():
            continue
        repo_snaps = snapshots[snapshots["repo_id"] == repo_id]
        since = repo_snaps["commit_date"].min() if "commit_date" in repo_snaps.columns else None
        try:
            events = extract_maintenance_events(
                repo_path=repo_path,
                repo_id=repo_id,
                since=since,
            )
            all_events.extend(events)
            ctx["logger"].info(f"  {repo_id}: {len(events)} maintenance events")
        except Exception as exc:
            ctx["logger"].warning(f"Maintenance mining failed for {repo_id}: {exc}")

    df = pd.DataFrame(all_events)
    df.to_csv(out_csv, index=False)
    ctx["maintenance_events"] = df
    _stage_ok(ctx, 12, "Maintenance event mining complete", events=len(df))


def run_stage_13(ctx: dict[str, Any]) -> None:
    """Deduplication + episode grouping."""
    from src.maintenance.events import deduplicate_events, generate_validation_sample

    output_dir = ctx["output_dir"]
    out_csv = output_dir / "maintenance_events.csv"

    events_df = ctx["maintenance_events"]
    if events_df.empty:
        pd.DataFrame().to_csv(out_csv, index=False)
        _stage_skip(ctx, 13, "No maintenance events to deduplicate")
        return

    try:
        cfg_maint = ctx["cfg"].get("maintenance", {})
        window_hours = int(cfg_maint.get("dedup_window_hours", 4))
        events_list = events_df.to_dict("records")
        deduped = deduplicate_events(events_list, time_window_hours=window_hours)
        df = pd.DataFrame(deduped)
        df.to_csv(out_csv, index=False)
        ctx["episodes"] = df

        # Optional validation sample
        try:
            val_df = generate_validation_sample(deduped, sample_size=min(50, len(deduped)))
            if not val_df.empty:
                val_df.to_csv(output_dir / "maintenance_validation_sample.csv", index=False)
        except Exception:
            pass

        episode_count = int(df["episode_id"].nunique()) if "episode_id" in df.columns else len(df)
        _stage_ok(ctx, 13, "Deduplication complete", events=len(events_list), episodes=episode_count)
    except Exception as exc:
        _stage_error(ctx, 13, exc)


def run_stage_14(ctx: dict[str, Any]) -> None:
    """Divergence-maintenance linkage."""
    from src.longitudinal.linkage import (
        count_linked_observations,
        link_divergences_to_maintenance,
    )

    output_dir = ctx["output_dir"]
    out_csv = output_dir / "linkage.csv"

    divs = ctx["divergences"]
    events = ctx["episodes"] if not ctx["episodes"].empty else ctx["maintenance_events"]

    if divs.empty or events.empty:
        pd.DataFrame().to_csv(out_csv, index=False)
        _stage_skip(ctx, 14, "Missing divergences or events — cannot link")
        return

    if _cached(ctx, "linkage", out_csv):
        ctx["linkage"] = pd.read_csv(out_csv)
        _stage_ok(ctx, 14, "Loaded from cache", links=len(ctx["linkage"]))
        return

    try:
        cfg_link = ctx["cfg"].get("linkage", {})
        window_days = int(cfg_link.get("window_days", 90))
        min_post_days = int(cfg_link.get("min_post_snapshot_days", 30))

        # repositories df for linkage metadata
        repos_df = ctx["repositories"] if not ctx["repositories"].empty else pd.DataFrame()

        linkage_df = link_divergences_to_maintenance(
            divergences=divs,
            maintenance_events=events,
            repositories=repos_df,
            window_days=window_days,
            min_post_snapshot_days=min_post_days,
        )
        linkage_df.to_csv(out_csv, index=False)
        # Re-read the persisted table so the run summary cannot diverge from the CSV.
        persisted = pd.read_csv(out_csv)
        ctx["linkage"] = persisted
        linked = count_linked_observations(persisted)
        _stage_ok(ctx, 14, "Linkage complete", linked_records=len(persisted), with_events=linked)
    except Exception as exc:
        _stage_error(ctx, 14, exc)


def run_stage_15(ctx: dict[str, Any]) -> None:
    """Build analysis dataset (longitudinal panel) and divergence lifecycle."""
    from src.longitudinal.dataset import build_analysis_dataset, build_divergence_lifecycle

    output_dir = ctx["output_dir"]
    out_csv = output_dir / "analysis_dataset.csv"
    lifecycle_csv = output_dir / "lifecycle.csv"

    snaps = ctx["snapshots"]
    divs = ctx["divergences"]
    events = ctx["episodes"] if not ctx["episodes"].empty else ctx["maintenance_events"]
    repos = ctx["repositories"]

    if _cached(ctx, "analysis_dataset", out_csv):
        ctx["analysis_dataset"] = pd.read_csv(out_csv)
        if lifecycle_csv.exists():
            ctx["lifecycle_df"] = pd.read_csv(lifecycle_csv)
        elif not snaps.empty and not divs.empty:
            resolved = ctx["resolved_labels"] if not ctx["resolved_labels"].empty else None
            ctx["lifecycle_df"] = build_divergence_lifecycle(
                snapshots=snaps,
                divergences=divs,
                repositories=repos,
                resolved_annotations=resolved,
            )
            ctx["lifecycle_df"].to_csv(lifecycle_csv, index=False)
        _stage_ok(ctx, 15, "Loaded from cache", rows=len(ctx["analysis_dataset"]))
        return

    if snaps.empty:
        _stage_skip(ctx, 15, "No snapshots — cannot build analysis dataset")
        return

    try:
        cfg_link = ctx["cfg"].get("linkage", {})
        window_days = int(cfg_link.get("window_days", 90))
        min_post_days = int(cfg_link.get("min_post_snapshot_days", 30))
        resolved = ctx["resolved_labels"] if not ctx["resolved_labels"].empty else None
        linkage_df = ctx["linkage"] if not ctx["linkage"].empty else None

        ds = build_analysis_dataset(
            snapshots=snaps,
            divergences=divs,
            maintenance_events=events,
            repositories=repos,
            window_days=window_days,
            min_post_snapshot_days=min_post_days,
            resolved_annotations=resolved,
            linkage_df=linkage_df,
        )
        ds.to_csv(out_csv, index=False)
        ctx["analysis_dataset"] = ds

        lifecycle = build_divergence_lifecycle(
            snapshots=snaps,
            divergences=divs,
            repositories=repos,
            resolved_annotations=resolved,
        )
        lifecycle.to_csv(lifecycle_csv, index=False)
        ctx["lifecycle_df"] = lifecycle

        _stage_ok(ctx, 15, "Analysis dataset built", rows=len(ds), lifecycle_rows=len(lifecycle))
    except Exception as exc:
        _stage_error(ctx, 15, exc)


def run_stage_16(ctx: dict[str, Any]) -> None:
    """Statistical analysis: descriptive + inferential + survival."""
    from src.analysis.descriptive import (
        describe_divergence_distribution,
        describe_density_distribution,
        generate_summary_table,
        test_h4_env_pair_accidental_rate,
    )
    from src.analysis.inferential import (
        evaluate_rq3_hypotheses,
        run_robustness_checks,
        test_association,
    )
    from src.analysis.survival import run_survival_analysis

    output_dir = ctx["output_dir"]
    out_json = output_dir / "statistical_results.json"

    divs = ctx["divergences"]
    dataset = ctx["analysis_dataset"]
    resolved = ctx["resolved_labels"] if not ctx["resolved_labels"].empty else None

    results: dict[str, Any] = {}

    # Descriptive divergence analysis (RQ1)
    try:
        desc = describe_divergence_distribution(divs)
        results["descriptive"] = desc
        ctx["logger"].info(f"  Descriptive: {desc.get('n_divergences', 0)} divergences, {desc.get('n_repositories', 0)} repos")
    except Exception as exc:
        results["descriptive"] = {"error": str(exc)}
        ctx["logger"].warning(f"  Descriptive analysis failed: {exc}")

    # Descriptive density on analysis dataset
    try:
        desc2 = describe_density_distribution(dataset)
        results["descriptive_dataset"] = desc2
    except Exception as exc:
        results["descriptive_dataset"] = {"error": str(exc)}
        ctx["logger"].warning(f"  Dataset descriptive density failed: {exc}")

    # Summary table
    try:
        st = generate_summary_table(divs, group_by="category")
        results["summary_table"] = st.reset_index().to_dict(orient="records")
    except Exception as exc:
        results["summary_table"] = {"error": str(exc)}

    # Hypothesis H4: Env-pair accidental rate
    try:
        results["h4_test"] = test_h4_env_pair_accidental_rate(divs)
    except Exception as exc:
        results["h4_test"] = {"error": str(exc)}

    # Inferential count regression & RQ3 hypotheses evaluation (H1, H2, H3)
    try:
        infer = evaluate_rq3_hypotheses(dataset)
        results["inferential"] = infer
        ctx["logger"].info("  Inferential analysis complete")
    except Exception as exc:
        results["inferential"] = {"error": str(exc)}
        ctx["logger"].warning(f"  Inferential analysis failed: {exc}")

    # Robustness checks
    try:
        results["robustness"] = run_robustness_checks(dataset)
    except Exception as exc:
        results["robustness"] = {"error": str(exc)}

    # Survival (lifecycle dataset)
    lifecycle = ctx["lifecycle_df"]
    try:
        surv = run_survival_analysis(lifecycle)
        results["survival"] = surv
    except Exception as exc:
        results["survival"] = {"error": str(exc)}
        ctx["logger"].warning(f"  Survival analysis failed: {exc}")

    out_json.write_text(json.dumps(results, indent=2, default=str))
    _stage_ok(ctx, 16, "Statistical analysis complete")


def run_stage_17(ctx: dict[str, Any]) -> None:
    """Case studies + save final results JSON + run manifest to DuckDB."""
    from src.casestudies.builder import build_case_studies
    from src.storage.duckdb_store import save_table

    output_dir = ctx["output_dir"]
    logger = ctx["logger"]

    divs = ctx["divergences"]
    events = ctx["episodes"] if not ctx["episodes"].empty else ctx["maintenance_events"]
    repos = ctx["repositories"]
    linkage = ctx["linkage"]

    # Case studies
    case_studies: list[dict] = []
    try:
        cfg_cs = ctx["cfg"].get("case_studies", {})
        case_studies = build_case_studies(
            divergences=divs,
            events=events,
            linkage=linkage if not linkage.empty else None,
            repositories=repos if not repos.empty else None,
            max_repos=int(cfg_cs.get("max_repos", 10)),
        )
        cs_path = output_dir / "case_studies.json"
        cs_path.write_text(json.dumps(case_studies, indent=2, default=str))
        logger.info(f"  Case studies: {len(case_studies)} repos")
    except Exception as exc:
        logger.warning(f"  Case study generation failed: {exc}")

    # Collect all stage results into final JSON
    stage_results = ctx["stage_results"]
    final_results = {
        "run_id": ctx["run_id"],
        "finished_at": datetime.now(timezone.utc).isoformat(),
        "stage_results": {str(k): v for k, v in stage_results.items()},
        "summary": {
            "n_candidates": len(ctx["candidates"]),
            "n_snapshots": len(ctx["snapshots"]),
            "n_divergences": len(divs),
            "n_maintenance_events": len(events),
            "n_case_studies": len(case_studies),
        },
    }
    results_path = output_dir / "final_results.json"
    results_path.write_text(json.dumps(final_results, indent=2, default=str))
    logger.info(f"  Final results saved to {results_path}")

    # Run manifest to DuckDB
    try:
        manifest_df = pd.DataFrame([{
            "run_id": ctx["run_id"],
            "stage": "1-17",
            "dataset_version": ctx["cfg"].get("study", {}).get("version", "0.2.0"),
            "started_at": ctx["run_id"][:15],  # embedded in run_id as YYYYMMDDTHHmmss
            "finished_at": datetime.now(timezone.utc).isoformat(),
            "status": "completed",
            "parameters_json": json.dumps(vars(ctx["args"]), default=str),
            "metrics_json": json.dumps(final_results["summary"], default=str),
            "git_head": "",
        }])
        save_table(manifest_df, schema="derived", table_name="run_manifests", mode="append")
        logger.info("  Run manifest saved to DuckDB")
    except Exception as exc:
        logger.warning(f"  Run manifest DuckDB save failed: {exc}")

    _stage_ok(ctx, 17, "Case studies + manifest saved", case_studies=len(case_studies))


# ---------------------------------------------------------------------------
# Stage registry
# ---------------------------------------------------------------------------

STAGE_FUNCS = {
    1: run_stage_1,
    2: run_stage_2,
    3: run_stage_3,
    4: run_stage_4,
    5: run_stage_5,
    6: run_stage_6,
    7: run_stage_7,
    8: run_stage_8,
    9: run_stage_9,
    10: run_stage_10,
    11: run_stage_11,
    12: run_stage_12,
    13: run_stage_13,
    14: run_stage_14,
    15: run_stage_15,
    16: run_stage_16,
    17: run_stage_17,
}

STAGE_NAMES = {
    1: "GitHub Discovery",
    2: "Eligibility Assessment",
    3: "Repository Cloning",
    4: "Monthly Snapshots",
    5: "Helm Divergence Extraction",
    6: "Kustomize Divergence Extraction",
    7: "Heuristic Classification",
    8: "Save to DuckDB + CSV",
    9: "Generate Annotation Tasks",
    10: "Import Human Annotations",
    11: "Agreement Analysis",
    12: "Maintenance Event Mining",
    13: "Deduplication + Episodes",
    14: "Divergence-Maintenance Linkage",
    15: "Build Analysis Dataset",
    16: "Statistical Analysis",
    17: "Case Studies + Final Results",
}


def _parse_stage_range(stage_str: str) -> list[int]:
    """Parse '5', '1-17', or '4-8,12-15' into a sorted list of stage numbers."""
    stages: set[int] = set()
    for chunk in stage_str.split(","):
        s = chunk.strip()
        if not s:
            continue
        if "-" in s:
            lo_str, hi_str = s.split("-", 1)
            lo, hi = int(lo_str), int(hi_str)
            if lo > hi:
                raise ValueError(f"Invalid descending stage range: {s}")
            stages.update(range(lo, hi + 1))
        else:
            stages.add(int(s))
    return sorted(stages)


# ---------------------------------------------------------------------------
# CLI entry point
# ---------------------------------------------------------------------------

def main() -> int:
    parser = argparse.ArgumentParser(
        description="ConfigDrift 17-Stage Research Pipeline",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=__doc__,
    )
    parser.add_argument(
        "--stage",
        default="1-17",
        help="Stage number or range (e.g. '5', '1-8'). Default: 1-17",
    )
    parser.add_argument(
        "--fixtures",
        action="store_true",
        help="Run against test fixtures instead of real repos",
    )
    parser.add_argument(
        "--repo-path",
        dest="repo_path",
        default=None,
        help="Path to a single repo (bypasses discovery)",
    )
    parser.add_argument(
        "--repo-id",
        dest="repo_id",
        default=None,
        help="Identifier for --repo-path (e.g. owner/repo)",
    )
    parser.add_argument(
        "--output-dir",
        dest="output_dir",
        default="data/outputs",
        help="Root output directory (default: data/outputs)",
    )
    parser.add_argument(
        "--max-candidates",
        dest="max_candidates",
        type=int,
        default=None,
        help="Max candidates for discovery (default: from config, 200)",
    )
    parser.add_argument(
        "--log-level",
        dest="log_level",
        default="INFO",
        choices=["DEBUG", "INFO", "WARNING", "ERROR"],
        help="Logging verbosity (default: INFO)",
    )
    parser.add_argument(
        "--skip-cached",
        dest="skip_cached",
        action="store_true",
        help="Skip stages whose output files already exist",
    )
    parser.add_argument(
        "--annotations-csv",
        dest="annotations_csv",
        default=None,
        help="Path to completed annotations CSV for Stage 10",
    )

    args = parser.parse_args()
    setup_logging(level=args.log_level)
    logger = get_logger("pipeline.main")

    stages_to_run = _parse_stage_range(args.stage)
    # Validate
    invalid = [s for s in stages_to_run if s not in STAGE_FUNCS]
    if invalid:
        logger.error(f"Invalid stage numbers: {invalid}. Valid range: 1-17.")
        return 1

    logger.info("=" * 60)
    logger.info("ConfigDrift Research Pipeline")
    logger.info(f"Stages: {min(stages_to_run)}-{max(stages_to_run)}")
    logger.info(f"Mode: {'fixtures' if args.fixtures else ('single-repo: ' + (args.repo_id or args.repo_path or '?')) if args.repo_path else 'full pipeline'}")
    logger.info("=" * 60)

    ctx = _make_ctx(args)

    for stage_num in stages_to_run:
        stage_name = STAGE_NAMES[stage_num]
        logger.info(f"\n{'─' * 50}")
        logger.info(f"▶  Stage {stage_num}: {stage_name}")
        logger.info(f"{'─' * 50}")
        try:
            STAGE_FUNCS[stage_num](ctx)
        except Exception as exc:
            # Catch-all in case stage function itself raises unexpectedly
            _stage_error(ctx, stage_num, exc)

    # Print summary table
    print("\n" + "=" * 60)
    print(f"{'STAGE':<6} {'NAME':<35} {'STATUS'}")
    print("-" * 60)
    for sn in stages_to_run:
        result = ctx["stage_results"].get(sn, {"status": "not_run"})
        status = result.get("status", "not_run").upper()
        status_icon = {"OK": "✓", "SKIPPED": "⊘", "ERROR": "✗", "NOT_RUN": "?"}.get(status, "?")
        print(f"  {sn:<4} {STAGE_NAMES[sn]:<35} {status_icon} {status}")
    print("=" * 60)
    print(f"\nOutput directory: {ctx['output_dir']}")

    errors = sum(1 for sn in stages_to_run if ctx["stage_results"].get(sn, {}).get("status") == "error")
    if errors:
        print(f"\n⚠  {errors} stage(s) encountered errors — see log for details.")
        return 1
    return 0


def run_pipeline(
    repo_path: Path,
    repo_id: str,
    output_dir: Path,
    commit_sha: str = "HEAD",
    file_list: list[str] | None = None,
    file_reader=None,
) -> dict[str, Any]:
    """
    Programmatic entry-point for analyzing a single repository or fixture directory.
    Maintains backward compatibility with test suites and vertical slice execution.
    """
    from src.parsing.helm import discover_chart_directories, parse_helm_chart
    from src.divergence.extractor import extract_divergences, compute_snapshot_summary
    from src.divergence.metrics import compute_snapshot_metrics, summarize_by_category, summarize_by_env_pair

    repo_path = Path(repo_path)
    output_dir = Path(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)
    run_id = str(uuid.uuid4())[:8]
    run_start = datetime.now(timezone.utc)

    if file_list is None:
        file_list = []
        if repo_path.exists():
            for f in repo_path.rglob("*"):
                if f.is_file():
                    file_list.append(str(f.relative_to(repo_path)).replace("\\", "/"))

    chart_dirs = discover_chart_directories(repo_path, file_list) if repo_path.exists() else []
    if not chart_dirs:
        return {
            "status": "no_charts",
            "charts_found": 0,
            "total_divergences": 0,
            "run_id": run_id,
        }

    all_divergences = []
    chart_summaries = []
    for chart_dir in chart_dirs:
        chart = parse_helm_chart(
            repo_path=repo_path,
            chart_dir=chart_dir,
            file_list=file_list,
            file_reader=file_reader,
            redact_secrets=True,
        )
        if chart is None:
            continue
        divergences = extract_divergences(
            chart=chart,
            repo_id=repo_id,
            commit_sha=commit_sha,
            commit_date=run_start.isoformat(),
        )
        summary = compute_snapshot_summary(divergences)
        summary["chart_name"] = chart.name
        summary["chart_path"] = chart_dir
        summary["environments"] = chart.environments
        chart_summaries.append(summary)
        all_divergences.extend(divergences)

    if not all_divergences:
        return {
            "status": "no_divergences",
            "charts_found": len(chart_dirs),
            "charts_with_envs": len(chart_summaries),
            "total_divergences": 0,
            "run_id": run_id,
        }

    df = pd.DataFrame(all_divergences)
    total_paths = int(df["total_comparable_paths"].max()) if "total_comparable_paths" in df.columns and not df.empty else 0
    metrics = compute_snapshot_metrics(df, total_paths)
    cat_summary = summarize_by_category(df)
    pair_summary = summarize_by_env_pair(df, total_paths)

    csv_path = output_dir / "divergences.csv"
    df.to_csv(csv_path, index=False)
    cat_csv = output_dir / "category_summary.csv"
    cat_summary.to_csv(cat_csv, index=False)
    pair_csv = output_dir / "env_pair_summary.csv"
    pair_summary.to_csv(pair_csv, index=False)
    metrics_path = output_dir / "snapshot_metrics.json"
    with open(metrics_path, "w", encoding="utf-8") as f:
        json.dump(metrics, f, indent=2, default=str)

    run_end = datetime.now(timezone.utc)
    manifest = {
        "run_id": run_id,
        "repo_id": repo_id,
        "repo_path": str(repo_path),
        "commit_sha": commit_sha,
        "run_start": run_start.isoformat(),
        "run_end": run_end.isoformat(),
        "duration_seconds": (run_end - run_start).total_seconds(),
        "charts_found": len(chart_dirs),
        "charts_with_envs": len(chart_summaries),
        "total_divergences": len(df),
        "total_comparable_paths": total_paths,
        "raw_divergence_density": metrics.get("raw_divergence_density", 0.0),
        "categories_found": list(metrics.get("category_counts", {}).keys()),
        "output_files": [
            str(csv_path),
            str(cat_csv),
            str(pair_csv),
            str(metrics_path),
        ],
        "chart_summaries": chart_summaries,
    }
    manifest_path = output_dir / "run_manifest.json"
    with open(manifest_path, "w", encoding="utf-8") as f:
        json.dump(manifest, f, indent=2, default=str)

    return manifest


if __name__ == "__main__":
    sys.exit(main())
