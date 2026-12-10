"""
Auditable temporal linkage between configuration divergences and subsequent
configuration maintenance events.

Strictly enforces temporal ordering:
- Only maintenance events strictly AFTER `snapshot_date` and within
  `[snapshot_date, snapshot_date + window_days]` are linked.
- Never assigns unrelated repository activity (`category == 'unrelated'`).
- Prevents duplicate event attribution per `(snapshot_id, divergence_id, event_id)`.
- Explicitly tracks right-censoring and distinguishes missing follow-up from zero events.
"""
from datetime import datetime, timedelta, timezone
from typing import Any

import pandas as pd

from src.utils.logging_config import get_logger

logger = get_logger("linkage")

CORRECTIVE_CATEGORIES = {"corrective_fix", "sync", "rework"}


def _to_utc(val: Any) -> datetime | None:
    if val is None or (isinstance(val, float) and pd.isna(val)):
        return None
    if isinstance(val, datetime):
        return val.replace(tzinfo=timezone.utc) if val.tzinfo is None else val.astimezone(timezone.utc)
    try:
        dt = datetime.fromisoformat(str(val).replace("Z", "+00:00"))
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=timezone.utc)
        return dt.astimezone(timezone.utc)
    except (ValueError, TypeError):
        return None


def _split_pipe(val: Any) -> set[str]:
    if val is None or (isinstance(val, float) and pd.isna(val)):
        return set()
    if isinstance(val, (list, set, tuple)):
        return {str(x).strip() for x in val if str(x).strip()}
    s = str(val).strip()
    if s.startswith("[") and s.endswith("]"):
        try:
            import ast
            items = ast.literal_eval(s)
            if isinstance(items, (list, set, tuple)):
                return {str(x).strip() for x in items if str(x).strip()}
        except Exception:
            pass
    return {x.strip() for x in s.split("|") if x.strip()}


def count_linked_observations(linkage_df: pd.DataFrame) -> int:
    """Count rows with at least one linked event, treating null sentinels as empty."""
    if linkage_df.empty or "linked_event_ids" not in linkage_df.columns:
        return 0
    values = linkage_df["linked_event_ids"].fillna("").astype(str).str.strip()
    return int((~values.isin({"", "nan", "None"})).sum())


def link_divergences_to_maintenance(
    divergences: pd.DataFrame,
    maintenance_events: pd.DataFrame,
    repositories: pd.DataFrame,
    window_days: int = 90,
    min_post_snapshot_days: int = 30,
) -> pd.DataFrame:
    """
    Create an auditable linkage table connecting each divergence observation
    to subsequent maintenance events within `(snapshot_date, snapshot_date + window_days]`.
    """
    columns = [
        "divergence_id", "snapshot_id", "repo_id", "env_pair", "config_path",
        "divergence_timestamp", "follow_up_start", "follow_up_end",
        "available_follow_up_days", "censoring_status",
        "linked_event_ids", "linked_episode_ids",
        "linked_event_count", "linked_corrective_count",
        "linkage_evidence", "linkage_confidence",
    ]
    if divergences.empty:
        return pd.DataFrame(columns=columns)

    repo_last_dates: dict[str, datetime] = {}
    if not repositories.empty and "repo_id" in repositories.columns:
        for _, r in repositories.iterrows():
            dt = _to_utc(r.get("last_commit_date"))
            if dt is not None:
                repo_last_dates[str(r["repo_id"])] = dt

    ev_df = maintenance_events.copy() if not maintenance_events.empty else pd.DataFrame()
    if not ev_df.empty and "event_date" in ev_df.columns:
        ev_df["_event_dt"] = ev_df["event_date"].apply(_to_utc)
        ev_df = ev_df[ev_df["_event_dt"].notna()].copy()
        if "category" in ev_df.columns:
            ev_df = ev_df[ev_df["category"] != "unrelated"].copy()

    rows: list[dict[str, Any]] = []
    for _, div in divergences.iterrows():
        repo_id = str(div.get("repo_id", ""))
        div_dt = _to_utc(div.get("commit_date"))
        if div_dt is None:
            continue

        follow_start = div_dt
        follow_end = div_dt + timedelta(days=window_days)
        last_dt = repo_last_dates.get(repo_id)
        if last_dt is None and not ev_df.empty and "_event_dt" in ev_df.columns:
            last_dt = ev_df["_event_dt"].max()

        if last_dt is None:
            avail_days = 0
            censoring = "missing_follow_up_history"
        else:
            avail_days = max((last_dt - div_dt).days, 0)
            if avail_days < min_post_snapshot_days:
                censoring = "right_censored"
            elif avail_days < window_days:
                censoring = "partially_censored"
            else:
                censoring = "uncensored"

        linked_events: list[str] = []
        linked_episodes: set[str] = set()
        linked_corrective = 0
        evidence_parts: list[str] = []
        best_conf = "none"

        if censoring not in ("right_censored", "missing_follow_up_history") and not ev_df.empty:
            effective_end = min(follow_end, last_dt) if last_dt else follow_end
            repo_evs = ev_df[
                (ev_df["repo_id"].astype(str) == repo_id)
                & (ev_df["_event_dt"] > follow_start)
                & (ev_df["_event_dt"] <= effective_end)
            ]

            div_path = str(div.get("config_path", "")).strip()
            res_kind = str(div.get("resource_kind", "")).strip()
            res_name = str(div.get("resource_name", "")).strip()
            res_id = f"{res_kind}/{res_name}" if res_kind and res_name else ""
            src_files = {
                str(div.get("source_file_a", "")).strip(),
                str(div.get("source_file_b", "")).strip(),
            } - {"", "nan", "None"}

            seen_ev_ids: set[str] = set()
            for _, ev in repo_evs.iterrows():
                ev_id = str(ev.get("event_id", ""))
                if not ev_id or ev_id in seen_ev_ids:
                    continue

                ev_paths = _split_pipe(ev.get("changed_config_paths"))
                ev_resources = _split_pipe(ev.get("changed_resources"))
                ev_files = _split_pipe(ev.get("config_files_changed"))

                match_type = None
                if div_path and div_path in ev_paths:
                    match_type = "exact_path"
                    best_conf = "high"
                elif res_id and res_id in ev_resources:
                    match_type = "resource_match"
                    best_conf = "high"
                elif src_files & ev_files:
                    match_type = "source_file_match"
                    if best_conf == "none":
                        best_conf = "medium"

                if match_type:
                    seen_ev_ids.add(ev_id)
                    linked_events.append(ev_id)
                    ep = str(ev.get("episode_id") or ev_id)
                    linked_episodes.add(ep)
                    if str(ev.get("category", "")) in CORRECTIVE_CATEGORIES:
                        linked_corrective += 1
                    evidence_parts.append(f"{ev_id}({match_type}:{ev.get('category', '')})")

        rows.append({
            "divergence_id": str(div.get("divergence_id", "")),
            "snapshot_id": str(div.get("snapshot_id", "")),
            "repo_id": repo_id,
            "env_pair": str(div.get("env_pair", "")),
            "config_path": str(div.get("config_path", "")),
            "divergence_timestamp": div_dt.isoformat(),
            "follow_up_start": follow_start.isoformat(),
            "follow_up_end": follow_end.isoformat(),
            "available_follow_up_days": avail_days,
            "censoring_status": censoring,
            "linked_event_ids": "|".join(linked_events),
            "linked_episode_ids": "|".join(sorted(linked_episodes)),
            "linked_event_count": len(linked_events),
            "linked_corrective_count": linked_corrective,
            "linkage_evidence": "; ".join(evidence_parts),
            "linkage_confidence": best_conf,
        })

    return pd.DataFrame(rows, columns=columns)


def identify_l3_corroborated_divergences(
    linkage_df: pd.DataFrame,
) -> pd.DataFrame:
    """
    Identify L3 (historically corroborated accidental) divergences where subsequent
    high-confidence corrective/sync/rework maintenance touched the same path/resource.

    WARNING: L3 uses post-snapshot future evidence and MUST NEVER be used as an RQ3 predictor.
    """
    if linkage_df.empty:
        return pd.DataFrame(columns=["divergence_id", "evidence_level", "l3_corroborating_events", "l3_future_only"])
    corroborated = linkage_df[
        (linkage_df["linked_corrective_count"] > 0)
        & (linkage_df["linkage_confidence"] == "high")
    ].copy()
    if corroborated.empty:
        return pd.DataFrame(columns=["divergence_id", "evidence_level", "l3_corroborating_events", "l3_future_only"])

    return pd.DataFrame({
        "divergence_id": corroborated["divergence_id"],
        "evidence_level": "L3",
        "l3_corroborating_events": corroborated["linked_event_ids"],
        "l3_future_only": True,
    })
