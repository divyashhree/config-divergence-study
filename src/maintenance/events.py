"""
Multi-signal configuration maintenance event mining engine.

Identifies configuration maintenance events using four complementary signals:
1. Structural YAML diff & changed Kubernetes resource paths per commit
2. Word-boundary commit subject/body + PR title/body + issue text analysis
3. PR-to-issue reference and revert-commit linkage
4. Follow-up rework detection within a configurable 7-day window

Event categories (aligned with methodology):
- corrective_fix: Primary outcome (bug fix, error correction)
- sync: Primary outcome (cross-environment synchronization/alignment)
- rework: Primary outcome (revert, rollback, or <=7-day follow-up rework)
- resource_tune: Secondary outcome (CPU/memory/replica tuning)
- version_update: Control (image/chart version or dependency bumps)
- routine: Denominator (routine feature configuration)
- unrelated: Excluded non-config maintenance
"""
import re
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import pandas as pd
import yaml

from src.parsing.normalizer import structural_diff
from src.utils.config import get_section
from src.utils.git_ops import (
    extract_pr_issue_refs,
    get_changed_files_status,
    get_commit_log,
    get_file_diff,
)
from src.utils.logging_config import get_logger

logger = get_logger("events")

CORRECTIVE_KEYWORDS = [
    "fix", "bug", "hotfix", "patch", "correct", "mismatch", "wrong",
    "missing", "typo", "broken", "error", "fail", "issue", "resolve",
]
SYNC_KEYWORDS = ["sync", "align", "consistent", "parity", "drift"]
REWORK_KEYWORDS = ["revert", "rollback", "rework", "undo"]
RESOURCE_KEYWORDS = [
    "resource", "replica", "memory", "cpu", "limit", "request",
    "scale", "hpa", "autoscal",
]
VERSION_KEYWORDS = [
    "bump", "upgrade", "version", "release", "dependency", "dependencies",
]
ROUTINE_KEYWORDS = [
    "update", "deploy", "add", "feature", "enhance", "improve", "refactor", "clean",
]
EXCLUDE_KEYWORDS = [
    "readme", "changelog", "license", "docs", "documentation",
    "lint", "format", "style", "ci",
]

_DEFAULT_EXCLUDE_FILES = {
    ".goreleaser.yml", ".goreleaser.yaml",
    "cloudbuild.yaml", "cloudbuild.yml",
    "docker-compose.yaml", "docker-compose.yml",
    ".pre-commit-config.yaml", "mkdocs.yml",
    "renovate.yaml", "dependabot.yml", "dependabot.yaml",
}
_DEFAULT_EXCLUDE_DIRS = {"test", "tests", "spec", "docs", "doc", ".github", ".circleci", ".gitlab"}


def _word_match(text: str, keywords: list[str]) -> list[str]:
    """Match keywords using word boundaries so e.g. 'fix' never matches 'prefix'."""
    if not text:
        return []
    low = text.lower()
    matched = []
    for kw in keywords:
        if re.search(rf"\b{re.escape(kw.lower())}\b", low):
            matched.append(kw)
    return matched


def _is_config_file(filepath: str) -> bool:
    """Check if a file path is a Kubernetes/Helm/Kustomize configuration file."""
    norm = filepath.replace("\\", "/")
    lower = norm.lower()
    basename = Path(lower).name

    if not (lower.endswith(".yaml") or lower.endswith(".yml") or basename == "kustomization"):
        return False

    maint_cfg = get_section("maintenance")
    exclude_files = {f.lower() for f in maint_cfg.get("exclude_non_k8s_files", _DEFAULT_EXCLUDE_FILES)}
    if basename in exclude_files:
        return False

    exclude_dirs = {d.lower() for d in maint_cfg.get("exclude_dirs", _DEFAULT_EXCLUDE_DIRS)}
    parts = [p.lower() for p in norm.split("/") if p]
    if any(p in exclude_dirs for p in parts[:-1]):
        return False
    return True


def _compute_commit_structural_changes(
    repo_path: Path,
    commit_sha: str,
    config_files: list[str],
) -> dict[str, Any]:
    """Inspect YAML structural diffs across changed config files in a commit."""
    changed_paths: set[str] = set()
    changed_resources: set[str] = set()
    diff_summary: list[str] = []

    for fpath in config_files[:15]:  # Bounded per commit for performance
        before_txt, after_txt = get_file_diff(repo_path, commit_sha, fpath)
        try:
            before_docs = [d for d in yaml.safe_load_all(before_txt) if isinstance(d, dict)] if before_txt else []
        except Exception:
            before_docs = []
        try:
            after_docs = [d for d in yaml.safe_load_all(after_txt) if isinstance(d, dict)] if after_txt else []
        except Exception:
            after_docs = []

        if len(before_docs) == 1 and len(after_docs) == 1:
            diffs = structural_diff(before_docs[0], after_docs[0], "before", "after", match_named_lists=True)
            for d in diffs:
                changed_paths.add(d["path"])
            if diffs:
                diff_summary.append(f"{fpath}:{len(diffs)} diffs")
        elif before_docs or after_docs:
            # Record resource identities touched
            for doc in before_docs + after_docs:
                kind = doc.get("kind")
                name = (doc.get("metadata") or {}).get("name")
                if kind:
                    changed_resources.add(f"{kind}/{name or ''}".rstrip("/"))
            if len(before_docs) != len(after_docs):
                diff_summary.append(f"{fpath}:docs {len(before_docs)}->{len(after_docs)}")

    return {
        "changed_config_paths": sorted(changed_paths),
        "changed_resources": sorted(changed_resources),
        "structural_diff_summary": "; ".join(diff_summary),
    }


def _categorize_event(
    message: str,
    config_files: list[str],
    body: str = "",
    pr_meta: dict[str, Any] | None = None,
    issue_texts: list[str] | None = None,
    changed_paths: list[str] | None = None,
) -> str:
    """
    Categorize a maintenance event using multiple signals and word-boundary matching.

    Signature remains compatible with `_categorize_event(message, config_files)`.
    """
    combined = " ".join(
        part for part in [
            message,
            body,
            (pr_meta or {}).get("title", ""),
            (pr_meta or {}).get("body", ""),
            " ".join((pr_meta or {}).get("labels", [])),
            " ".join(issue_texts or []),
        ]
        if part
    )

    rework_hits = _word_match(combined, REWORK_KEYWORDS)
    sync_hits = _word_match(combined, SYNC_KEYWORDS)
    corrective_hits = _word_match(combined, CORRECTIVE_KEYWORDS)
    resource_hits = _word_match(combined, RESOURCE_KEYWORDS)
    version_hits = _word_match(combined, VERSION_KEYWORDS)
    exclude_hits = _word_match(combined, EXCLUDE_KEYWORDS)
    routine_hits = _word_match(combined, ROUTINE_KEYWORDS)

    # 1. Explicit exclusion if purely docs/CI/lint without corrective/sync/rework signals
    if exclude_hits and not (corrective_hits or sync_hits or rework_hits):
        return "unrelated"

    # 2. Rework / revert
    if rework_hits:
        return "rework"

    # 3. Environment synchronization (explicit keywords OR multi-env values touched together with sync intent)
    if sync_hits:
        return "sync"

    # 4. Corrective configuration fix
    if corrective_hits:
        return "corrective_fix"

    # 5. Resource tuning (combine text signal + structural path signal)
    paths_str = " ".join(changed_paths or []).lower()
    if resource_hits or any(k in paths_str for k in ("resources.", "replicacount", "replicas", "autoscaling", "hpa")):
        # Release commits that bump Chart.yaml + values simultaneously shouldn't be misclassified as resource_tune
        if not version_hits:
            return "resource_tune"

    # 6. Version/dependency update (control)
    if version_hits and not any("values-" in f.lower() or "overlays" in f.lower() for f in config_files):
        return "version_update"
    if version_hits and re.search(r"\brelease\b|\bbump\b|\bupgrade\b", combined.lower()):
        return "routine"

    # 7. Routine configuration changes
    if routine_hits:
        return "routine"

    if any(
        k in f.lower()
        for f in config_files
        for k in ("values", "kustomization", "overlay", "chart.yaml", "deploy", "helm")
    ):
        return "routine"

    return "unrelated"


def _detect_quick_rework(
    events: list[dict[str, Any]],
    rework_window_days: int = 7,
) -> list[dict[str, Any]]:
    """
    Signal 4: Flag follow-up edits within `rework_window_days` touching the same
    configuration path/file (or explicit `This reverts commit <sha>` targets) as
    quick rework candidates.
    """
    by_utc = sorted(events, key=lambda e: _parse_utc(e["event_date"]) or datetime.min.replace(tzinfo=timezone.utc))
    sha_map = {e["source_id"]: e for e in by_utc}

    for i, ev in enumerate(by_utc):
        # Explicit git revert reference
        for target in ev.get("revert_targets", []):
            for full_sha in sha_map:
                if full_sha.startswith(target):
                    ev["category"] = "rework"
                    ev["is_quick_rework"] = True
                    ev.setdefault("linked_events", []).append(full_sha)
                    ev["signals_used"] = sorted(set(ev.get("signals_used", []) + ["git_revert_ref"]))

        ev_dt = _parse_utc(ev["event_date"])
        if ev_dt is None:
            continue
        ev_files = set(ev.get("config_files_changed", []))
        ev_paths = set(ev.get("changed_config_paths", []))

        # Look back up to 7 days for prior commit touching overlapping config path or env file
        for j in range(i - 1, -1, -1):
            prev = by_utc[j]
            prev_dt = _parse_utc(prev["event_date"])
            if prev_dt is None:
                continue
            delta_days = (ev_dt - prev_dt).total_seconds() / 86400.0
            if delta_days > rework_window_days:
                break
            if delta_days <= 0:
                continue

            overlap_paths = ev_paths & set(prev.get("changed_config_paths", []))
            overlap_env_files = {
                f for f in (ev_files & set(prev.get("config_files_changed", [])))
                if "values-" in f.lower() or "overlays" in f.lower()
            }
            if overlap_paths or overlap_env_files:
                ev["followup_within_7d_of"] = prev["source_id"]
                ev["signals_used"] = sorted(set(ev.get("signals_used", []) + ["followup_7d"]))
                # Reclassify routine follow-up on same path within 7 days as rework if corrective/sync/rework
                if ev["category"] in ("corrective_fix", "sync"):
                    ev["is_quick_rework"] = True
                break

    return by_utc


def extract_maintenance_events(
    repo_path,
    repo_id: str,
    since: str | None = None,
    until: str | None = None,
    config_paths: list[str] | None = None,
    max_commits: int | None = None,
    pr_metadata: list[dict[str, Any]] | None = None,
    issues_metadata: list[dict[str, Any]] | None = None,
    inspect_structural_diffs: bool = True,
) -> list[dict[str, Any]]:
    """Extract multi-signal configuration maintenance events from Git (+ optional PR/issue data)."""
    repo_path = Path(repo_path)
    maint_cfg = get_section("maintenance")
    rework_days = int(maint_cfg.get("rework_window_days", 7))

    yaml_globs = config_paths or ["*.yaml", "*.yml", "Kustomization"]
    commits = get_commit_log(
        repo_path,
        max_count=max_commits,
        since=since,
        until=until,
        paths=yaml_globs,
        include_body=True,
    )

    pr_by_sha = {
        pr["merge_commit_sha"]: pr
        for pr in (pr_metadata or [])
        if pr.get("merge_commit_sha")
    }
    pr_by_num = {str(pr["number"]): pr for pr in (pr_metadata or []) if pr.get("number")}
    issue_by_num = {str(iss["number"]): iss for iss in (issues_metadata or []) if iss.get("number")}

    events: list[dict[str, Any]] = []
    for commit in commits:
        status_entries = get_changed_files_status(repo_path, commit["sha"])
        changed_files = [e["path"] for e in status_entries]
        config_files = [f for f in changed_files if _is_config_file(f)]
        if not config_files:
            continue

        full_text = f"{commit['message']}\n{commit.get('body', '')}"
        refs = extract_pr_issue_refs(full_text)
        linked_pr = pr_by_sha.get(commit["sha"])
        if not linked_pr:
            for ref in refs["issue_or_pr_refs"]:
                num = ref.split("#")[-1]
                if num in pr_by_num:
                    linked_pr = pr_by_num[num]
                    break

        pr_refs = extract_pr_issue_refs(
            f"{(linked_pr or {}).get('title', '')}\n{(linked_pr or {}).get('body', '')}"
        )
        all_refs = sorted(set(refs["issue_or_pr_refs"] + pr_refs["issue_or_pr_refs"]))
        issue_texts = []
        for ref in all_refs:
            num = ref.split("#")[-1]
            if num in issue_by_num:
                iss = issue_by_num[num]
                issue_texts.append(f"{iss.get('title', '')} {iss.get('body', '')}")

        struct_info = (
            _compute_commit_structural_changes(repo_path, commit["sha"], config_files)
            if inspect_structural_diffs
            else {"changed_config_paths": [], "changed_resources": [], "structural_diff_summary": ""}
        )

        category = _categorize_event(
            message=commit["message"],
            config_files=config_files,
            body=commit.get("body", ""),
            pr_meta=linked_pr,
            issue_texts=issue_texts,
            changed_paths=struct_info["changed_config_paths"],
        )

        signals = ["commit_text", "file_paths"]
        if struct_info["changed_config_paths"] or struct_info["changed_resources"]:
            signals.append("structural_diff")
        if linked_pr or issue_texts or all_refs:
            signals.append("pr_issue_ref")

        events.append({
            "event_id": f"{repo_id}:{commit['sha'][:12]}",
            "repo_id": repo_id,
            "event_type": "commit",
            "source_id": commit["sha"],
            "event_date": commit["date"],
            "author": commit["author"],
            "category": category,
            "config_files_changed": config_files,
            "changed_config_paths": struct_info["changed_config_paths"],
            "changed_resources": struct_info["changed_resources"],
            "structural_diff_summary": struct_info["structural_diff_summary"],
            "pr_number": (linked_pr or {}).get("number"),
            "pr_issue_refs": all_refs,
            "revert_targets": refs["revert_targets"],
            "is_quick_rework": category == "rework",
            "followup_within_7d_of": None,
            "signals_used": signals,
            "title": commit["message"],
            "description": commit.get("body", "")[:500],
            "validation_status": "auto",
            "linked_events": [],
            "episode_id": None,
        })

    if events:
        events = _detect_quick_rework(events, rework_window_days=rework_days)

    logger.info(
        f"Extracted {len(events)} config-related events for {repo_id} "
        f"({_count_by_category(events)})"
    )
    return events


def deduplicate_events(
    events: list[dict[str, Any]],
    time_window_hours: int = 4,
) -> list[dict[str, Any]]:
    """
    Group related maintenance events into logical episodes using normalized UTC
    timestamps, repository identity, author/PR overlap, and file/resource overlap.
    """
    if not events:
        return events

    sorted_events = sorted(
        events,
        key=lambda e: _parse_utc(e["event_date"]) or datetime.min.replace(tzinfo=timezone.utc),
    )

    episode_counter = 0
    for i, event in enumerate(sorted_events):
        if event.get("episode_id") is not None:
            continue

        episode_counter += 1
        repo_prefix = event.get("repo_id", "repo").replace("/", "_")
        episode_id = f"{repo_prefix}_ep_{episode_counter:04d}"
        event["episode_id"] = episode_id

        event_dt = _parse_utc(event["event_date"])
        if event_dt is None:
            continue

        for j in range(i + 1, len(sorted_events)):
            other = sorted_events[j]
            if other.get("episode_id") is not None:
                continue
            if other.get("repo_id") != event.get("repo_id"):
                continue

            other_dt = _parse_utc(other["event_date"])
            if other_dt is None:
                continue
            if (other_dt - event_dt).total_seconds() > time_window_hours * 3600:
                break

            same_pr = (
                event.get("pr_number") is not None
                and event.get("pr_number") == other.get("pr_number")
            )
            same_author = other.get("author") == event.get("author")
            files_overlap = bool(
                set(event.get("config_files_changed", []))
                & set(other.get("config_files_changed", []))
            )
            if same_pr or (same_author and files_overlap):
                other["episode_id"] = episode_id
                other.setdefault("linked_events", []).append(event["source_id"])
                event.setdefault("linked_events", []).append(other["source_id"])

    return sorted_events


def generate_validation_sample(
    events_df: pd.DataFrame,
    output_path: Path,
    sample_size: int = 200,
    random_seed: int = 42,
) -> pd.DataFrame:
    """
    Generate a manually reviewable stratified sample of up to `sample_size`
    candidate maintenance commits for precision/recall validation.
    Leaves `human_validated_category` blank (never fabricates validation labels).
    """
    if events_df.empty:
        return pd.DataFrame()

    n = min(sample_size, len(events_df))
    if "category" in events_df.columns and events_df["category"].nunique() > 0 and n < len(events_df):
        per_stratum = max(1, n // events_df["category"].nunique())
        chunks = [
            grp.sample(n=min(len(grp), per_stratum), random_state=random_seed)
            for _, grp in events_df.groupby("category", sort=True)
        ]
        sample = pd.concat(chunks, ignore_index=True)
        if len(sample) < n:
            rem = events_df[~events_df["event_id"].isin(sample["event_id"])]
            if not rem.empty:
                extra = rem.sample(n=min(n - len(sample), len(rem)), random_state=random_seed)
                sample = pd.concat([sample, extra], ignore_index=True)
        sample = sample.head(n).reset_index(drop=True)
    else:
        sample = events_df.sample(n=n, random_state=random_seed).reset_index(drop=True)

    cols = [c for c in [
        "event_id", "repo_id", "source_id", "event_date", "category",
        "title", "config_files_changed", "changed_config_paths", "signals_used",
    ] if c in sample.columns]
    out = sample[cols].copy()
    out["human_validated_category"] = ""  # To be filled manually by researcher
    out["validation_notes"] = ""
    output_path.parent.mkdir(parents=True, exist_ok=True)
    out.to_csv(output_path, index=False)
    return out


def evaluate_validation_sample(validation_csv: Path) -> dict[str, Any]:
    """
    Compute precision, recall, and F1 ONLY when genuine human validation labels
    have been filled in `human_validated_category`.
    """
    if not Path(validation_csv).exists():
        return {"status": "pending_manual_validation", "n_validated": 0}
    df = pd.read_csv(validation_csv)
    if "human_validated_category" not in df.columns:
        return {"status": "pending_manual_validation", "n_validated": 0}

    labeled = df[df["human_validated_category"].notna() & (df["human_validated_category"].astype(str).str.strip() != "")]
    if labeled.empty:
        return {
            "status": "pending_manual_validation",
            "total_sample": len(df),
            "n_validated": 0,
        }

    y_true = labeled["human_validated_category"].astype(str).str.strip()
    y_pred = labeled["category"].astype(str).str.strip()
    labels = sorted(set(y_true) | set(y_pred))
    per_class = {}
    for lbl in labels:
        tp = int(((y_true == lbl) & (y_pred == lbl)).sum())
        fp = int(((y_true != lbl) & (y_pred == lbl)).sum())
        fn = int(((y_true == lbl) & (y_pred != lbl)).sum())
        prec = tp / (tp + fp) if (tp + fp) > 0 else 0.0
        rec = tp / (tp + fn) if (tp + fn) > 0 else 0.0
        f1 = (2 * prec * rec / (prec + rec)) if (prec + rec) > 0 else 0.0
        per_class[lbl] = {
            "precision": round(prec, 4),
            "recall": round(rec, 4),
            "f1": round(f1, 4),
            "support": int((y_true == lbl).sum()),
        }

    accuracy = float((y_true == y_pred).mean())
    return {
        "status": "completed",
        "total_sample": len(df),
        "n_validated": len(labeled),
        "accuracy": round(accuracy, 4),
        "per_class": per_class,
    }


def _parse_utc(date_str: str) -> datetime | None:
    try:
        dt = datetime.fromisoformat(str(date_str).replace("Z", "+00:00"))
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=timezone.utc)
        return dt.astimezone(timezone.utc)
    except (ValueError, TypeError, AttributeError):
        return None


def _parse_date(date_str: str) -> datetime | None:
    return _parse_utc(date_str)


def _count_by_category(events: list[dict]) -> str:
    counts: dict[str, int] = {}
    for e in events:
        cat = e.get("category", "unknown")
        counts[cat] = counts.get(cat, 0) + 1
    return ", ".join(f"{k}: {v}" for k, v in sorted(counts.items()))


def events_to_dataframe(events: list[dict[str, Any]]) -> pd.DataFrame:
    """Convert events list to a storage-ready DataFrame."""
    if not events:
        return pd.DataFrame()
    df = pd.DataFrame(events)
    for list_col in (
        "config_files_changed",
        "changed_config_paths",
        "changed_resources",
        "pr_issue_refs",
        "revert_targets",
        "signals_used",
        "linked_events",
    ):
        if list_col in df.columns:
            df[list_col] = df[list_col].apply(
                lambda x: "|".join(str(i) for i in x) if isinstance(x, list) else ("" if pd.isna(x) else str(x))
            )
    return df
