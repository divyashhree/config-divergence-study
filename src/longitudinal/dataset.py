"""
Longitudinal repository-month panel dataset & divergence lifecycle construction.

Enforces strict temporal ordering:
- Predictors measured at historical snapshot time t (`commit_date` from Git).
- Maintenance episodes counted strictly in `(t, t + window_days]` (unique episodes, not raw commits).
- L3 future corroboration is NEVER allowed into RQ3 predictors.
- Right-censored snapshots (`available_days < min_post_snapshot_days`) are excluded from
  follow-up count modeling and explicitly recorded as censored.
"""
from datetime import datetime, timedelta, timezone
from typing import Any

import numpy as np
import pandas as pd

from src.longitudinal.linkage import CORRECTIVE_CATEGORIES
from src.utils.logging_config import get_logger

logger = get_logger("longitudinal")


def build_analysis_dataset(
    snapshots: pd.DataFrame,
    divergences: pd.DataFrame,
    maintenance_events: pd.DataFrame,
    repositories: pd.DataFrame,
    window_days: int = 90,
    min_post_snapshot_days: int = 30,
    resolved_annotations: pd.DataFrame | None = None,
    linkage_df: pd.DataFrame | None = None,
) -> pd.DataFrame:
    """
    Construct the longitudinal repository-snapshot panel linking snapshot-time
    divergence predictors to subsequent maintenance episode counts.
    """
    if snapshots.empty:
        logger.warning("No snapshots to process")
        return pd.DataFrame()

    # Sort snapshots chronologically within each repository for delta calculations
    snaps = snapshots.copy()
    snaps["_dt"] = snaps["commit_date"].apply(_ensure_datetime)
    snaps = snaps[snaps["_dt"].notna()].sort_values(["repo_id", "_dt"]).reset_index(drop=True)

    # Fallback observation end when repository metadata is missing (e.g. single-repo
    # mode). The latest known snapshot commit is the last date at which follow-up can
    # be observed; treating it as a full window would overstate exposure.
    snapshot_last_dates = snaps.groupby("repo_id")["_dt"].max().to_dict()

    ann_map: dict[str, str] = {}
    if resolved_annotations is not None and not resolved_annotations.empty:
        col = "final_label" if "final_label" in resolved_annotations.columns else "label"
        ann_map = dict(zip(resolved_annotations["divergence_id"].astype(str), resolved_annotations[col].astype(str)))

    records: list[dict[str, Any]] = []
    excluded_count = 0
    prev_by_repo: dict[str, dict[str, float]] = {}

    for _, snapshot in snaps.iterrows():
        snapshot_date = snapshot["_dt"]
        repo_id = str(snapshot["repo_id"])
        window_start = snapshot_date
        window_end = snapshot_date + timedelta(days=window_days)

        repo_info = (
            repositories[repositories["repo_id"] == repo_id]
            if not repositories.empty and "repo_id" in repositories.columns
            else pd.DataFrame()
        )
        last_commit = None
        if not repo_info.empty:
            last_commit = _ensure_datetime(repo_info.iloc[0].get("last_commit_date"))
        if last_commit is None:
            last_commit = snapshot_last_dates.get(repo_id)

        if last_commit is not None:
            available_days = (last_commit - snapshot_date).days
            if available_days < min_post_snapshot_days:
                excluded_count += 1
                continue
            exposure_days = min(window_days, max(available_days, 1))
        else:
            available_days = window_days
            exposure_days = window_days

        # Match divergences belonging to this snapshot
        snap_id = str(snapshot.get("snapshot_id", ""))
        snap_sha = str(snapshot.get("commit_sha", ""))
        snap_divs = pd.DataFrame()
        if not divergences.empty:
            if "snapshot_id" in divergences.columns and snap_id:
                snap_divs = divergences[divergences["snapshot_id"].astype(str) == snap_id]
            if snap_divs.empty and "commit_sha" in divergences.columns and snap_sha:
                snap_divs = divergences[
                    (divergences["repo_id"].astype(str) == repo_id)
                    & (divergences["commit_sha"].astype(str) == snap_sha)
                ]

        total_paths = int(snapshot.get("total_comparable_paths", 0) or 0)
        if total_paths == 0 and not snap_divs.empty and "total_comparable_paths" in snap_divs.columns:
            total_paths = int(snap_divs["total_comparable_paths"].max())

        raw_div_count = len(snap_divs)
        raw_div_density = raw_div_count / max(total_paths, 1)

        # L1 suspicious count/density (automated heuristic, non-leaky)
        if not snap_divs.empty and "evidence_level" in snap_divs.columns:
            suspicious_count = int((snap_divs["evidence_level"] == "L1").sum())
        else:
            suspicious_count = 0
        suspicious_density = suspicious_count / max(total_paths, 1)

        # Genuine human accidental count/density (NaN if no human annotations exist)
        if ann_map and not snap_divs.empty:
            labels = snap_divs["divergence_id"].astype(str).map(ann_map)
            annotated_in_snap = int(labels.notna().sum())
            if annotated_in_snap > 0:
                accidental_count = float((labels == "accidental").sum())
                accidental_density = accidental_count / max(total_paths, 1)
            else:
                accidental_count = np.nan
                accidental_density = np.nan
        else:
            accidental_count = np.nan
            accidental_density = np.nan

        # Within-repo change from prior monthly snapshot
        prev = prev_by_repo.get(repo_id)
        delta_raw_density = (raw_div_density - prev["raw_density"]) if prev else np.nan
        delta_suspicious_density = (suspicious_density - prev["susp_density"]) if prev else np.nan
        delta_accidental_density = (
            (accidental_density - prev["acc_density"])
            if (prev and not pd.isna(accidental_density) and not pd.isna(prev["acc_density"]))
            else np.nan
        )
        prev_by_repo[repo_id] = {
            "raw_density": raw_div_density,
            "susp_density": suspicious_density,
            "acc_density": accidental_density,
        }

        # Maintenance events strictly in (window_start, min(window_end, last_commit)]
        repo_events = (
            maintenance_events[maintenance_events["repo_id"] == repo_id].copy()
            if not maintenance_events.empty and "repo_id" in maintenance_events.columns
            else pd.DataFrame()
        )
        total_episodes = 0
        corrective_episodes = 0
        baseline_rate = 0.0

        if not repo_events.empty and "event_date" in repo_events.columns:
            repo_events["event_dt"] = repo_events["event_date"].apply(_ensure_datetime)
            repo_events = repo_events[repo_events["event_dt"].notna()]
            if "category" in repo_events.columns:
                repo_events = repo_events[repo_events["category"] != "unrelated"]

            effective_end = min(window_end, last_commit) if last_commit else window_end
            window_events = repo_events[
                (repo_events["event_dt"] > window_start)
                & (repo_events["event_dt"] <= effective_end)
            ]

            ep_col = "episode_id" if "episode_id" in window_events.columns else "event_id"
            total_episodes = int(window_events[ep_col].nunique()) if not window_events.empty else 0
            if not window_events.empty and "category" in window_events.columns:
                corr_df = window_events[window_events["category"].isin(CORRECTIVE_CATEGORIES)]
                corrective_episodes = int(corr_df[ep_col].nunique()) if not corr_df.empty else 0

            pre_events = repo_events[repo_events["event_dt"] < window_start]
            if not pre_events.empty:
                earliest = pre_events["event_dt"].min()
                days_before = max((window_start - earliest).days, 1)
                n_pre_eps = int(pre_events[ep_col].nunique())
                baseline_rate = n_pre_eps / days_before * window_days

        # Divergence-linked episodes from auditable linkage table if available
        linked_eps = 0
        linked_corr = 0
        if linkage_df is not None and not linkage_df.empty and snap_id:
            slink = linkage_df[linkage_df["snapshot_id"].astype(str) == snap_id]
            if not slink.empty:
                ep_ids: set[str] = set()
                for val in slink["linked_episode_ids"].dropna():
                    ep_ids.update(x for x in str(val).split("|") if x)
                linked_eps = len(ep_ids)
                linked_corr = int((slink["linked_corrective_count"] > 0).sum())

        cat_counts: dict[str, int] = {}
        if not snap_divs.empty and "category" in snap_divs.columns:
            for cat, cnt in snap_divs["category"].value_counts().items():
                cat_counts[f"div_count_{cat}"] = int(cnt)

        record: dict[str, Any] = {
            "repo_id": repo_id,
            "snapshot_id": snap_id,
            "snapshot_month": snapshot.get("snapshot_month", snapshot_date.strftime("%Y-%m")),
            "snapshot_date": snapshot_date.isoformat(),
            "commit_sha": snap_sha,
            "observation_window_days": window_days,
            "exposure_days": exposure_days,
            "censoring_status": "uncensored" if available_days >= window_days else "partially_censored",
            "raw_divergence_count": raw_div_count,
            "raw_divergence_density": round(raw_div_density, 6),
            "delta_raw_density": round(delta_raw_density, 6) if not pd.isna(delta_raw_density) else np.nan,
            "suspicious_divergence_count": suspicious_count,
            "suspicious_divergence_density": round(suspicious_density, 6),
            "delta_suspicious_density": round(delta_suspicious_density, 6) if not pd.isna(delta_suspicious_density) else np.nan,
            "accidental_divergence_count": accidental_count,
            "accidental_divergence_density": round(accidental_density, 6) if not pd.isna(accidental_density) else np.nan,
            "delta_accidental_density": round(delta_accidental_density, 6) if not pd.isna(delta_accidental_density) else np.nan,
            "total_comparable_paths": total_paths,
            "maintenance_event_count": total_episodes,
            "corrective_event_count": corrective_episodes,
            "linked_maintenance_episodes": linked_eps,
            "linked_corrective_divergences": linked_corr,
            "baseline_maintenance_rate": round(baseline_rate, 4),
        }

        if not repo_info.empty:
            ri = repo_info.iloc[0]
            envs_raw = str(ri.get("environments_detected") or "")
            envs_list = [e for e in envs_raw.split(",") if e.strip()]
            record.update({
                "repo_stars": int(ri.get("stars", 0) or 0),
                "repo_contributors": int(ri.get("contributors", 0) or 0),
                "num_environments": len(envs_list),
            })
            first_commit = _ensure_datetime(ri.get("first_commit_date"))
            if first_commit:
                record["repo_age_days"] = max((snapshot_date - first_commit).days, 0)

        record.update(cat_counts)
        records.append(record)

    logger.info(
        f"Built analysis dataset ({window_days}d window): {len(records)} records "
        f"({excluded_count} excluded for insufficient post-snapshot data)"
    )
    return pd.DataFrame(records)


def build_divergence_lifecycle(
    snapshots: pd.DataFrame,
    divergences: pd.DataFrame,
    repositories: pd.DataFrame,
    resolved_annotations: pd.DataFrame | None = None,
) -> pd.DataFrame:
    """
    Track individual divergence items across consecutive monthly snapshots for RQ4
    Kaplan-Meier survival and Cox proportional hazards analysis.

    A divergence key `(repo_id, env_pair, comparison_layer, resource_kind, resource_name, config_path)`
    is observed as `event_observed = 1` (resolved) at the first subsequent snapshot
    where that configuration key is no longer divergent (and the repo still has a snapshot);
    otherwise it is right-censored (`event_observed = 0`) at the final snapshot date.
    """
    cols = [
        "lifecycle_id", "repo_id", "env_pair", "comparison_layer",
        "resource_kind", "resource_name", "config_path",
        "category", "research_category", "evidence_level", "human_label",
        "first_seen_date", "last_seen_date", "resolved_date",
        "duration_days", "event_observed", "snapshots_persisted",
    ]
    if snapshots.empty or divergences.empty:
        return pd.DataFrame(columns=cols)

    snaps = snapshots.copy()
    snaps["_dt"] = snaps["commit_date"].apply(_ensure_datetime)
    snaps = snaps[snaps["_dt"].notna()].sort_values(["repo_id", "_dt"])

    ann_map = {}
    if resolved_annotations is not None and not resolved_annotations.empty:
        lcol = "final_label" if "final_label" in resolved_annotations.columns else "label"
        ann_map = dict(zip(resolved_annotations["divergence_id"].astype(str), resolved_annotations[lcol].astype(str)))

    rows: list[dict[str, Any]] = []
    for repo_id, repo_snaps in snaps.groupby("repo_id"):
        ordered_snaps = repo_snaps.sort_values("_dt").to_dict("records")
        if len(ordered_snaps) < 2:
            # Single-snapshot repos cannot measure persistence/resolution duration
            continue

        snap_dates = {str(s["snapshot_id"]): s["_dt"] for s in ordered_snaps}
        ordered_ids = [str(s["snapshot_id"]) for s in ordered_snaps]
        repo_divs = divergences[divergences["repo_id"].astype(str) == str(repo_id)].copy()
        if repo_divs.empty:
            continue

        # Build canonical key per divergence item
        def _item_key(r) -> tuple[str, str, str, str, str]:
            return (
                str(r.get("env_pair", "")),
                str(r.get("comparison_layer", "helm_values")),
                str(r.get("resource_kind", "")),
                str(r.get("resource_name", "")),
                str(r.get("config_path", "")),
            )

        grouped: dict[tuple[str, str, str, str, str], list[dict[str, Any]]] = {}
        for _, row in repo_divs.iterrows():
            grouped.setdefault(_item_key(row), []).append(row.to_dict())

        for key, items in grouped.items():
            seen_snap_ids = {str(it.get("snapshot_id", "")) for it in items}
            seen_indices = [i for i, sid in enumerate(ordered_ids) if sid in seen_snap_ids]
            if not seen_indices:
                continue

            first_idx = min(seen_indices)
            last_idx = max(seen_indices)
            first_dt = snap_dates[ordered_ids[first_idx]]
            last_dt = snap_dates[ordered_ids[last_idx]]

            # Check if there is a subsequent snapshot after last_idx where divergence disappeared
            if last_idx + 1 < len(ordered_ids):
                resolved_dt = snap_dates[ordered_ids[last_idx + 1]]
                event_observed = 1
                duration_days = max((resolved_dt - first_dt).days, 1)
                resolved_iso = resolved_dt.isoformat()
            else:
                event_observed = 0
                duration_days = max((last_dt - first_dt).days, 1)
                resolved_iso = ""

            rep = items[0]
            h_lbl = ""
            for it in items:
                lbl = ann_map.get(str(it.get("divergence_id", "")))
                if lbl and lbl != "unresolved":
                    h_lbl = lbl
                    break

            rows.append({
                "lifecycle_id": f"{repo_id}:{key[0]}:{key[4]}",
                "repo_id": str(repo_id),
                "env_pair": key[0],
                "comparison_layer": key[1],
                "resource_kind": key[2],
                "resource_name": key[3],
                "config_path": key[4],
                "category": rep.get("category", "unknown"),
                "research_category": rep.get("research_category", "unknown"),
                "evidence_level": rep.get("evidence_level", "L0"),
                "human_label": h_lbl,
                "first_seen_date": first_dt.isoformat(),
                "last_seen_date": last_dt.isoformat(),
                "resolved_date": resolved_iso,
                "duration_days": duration_days,
                "event_observed": event_observed,
                "snapshots_persisted": len(seen_indices),
            })

    return pd.DataFrame(rows, columns=cols)


def validate_temporal_ordering(dataset: pd.DataFrame) -> dict[str, Any]:
    """Validate strict temporal integrity and non-negativity of the analysis dataset."""
    issues: list[str] = []
    if dataset.empty:
        return {"valid": True, "issues": [], "n_records": 0}

    if "snapshot_date" in dataset.columns:
        null_dates = int(dataset["snapshot_date"].isna().sum())
        if null_dates > 0:
            issues.append(f"{null_dates} records have null snapshot dates")

    if "observation_window_days" in dataset.columns:
        neg_windows = int((dataset["observation_window_days"] <= 0).sum())
        if neg_windows > 0:
            issues.append(f"{neg_windows} records have non-positive observation windows")

    for col in ["raw_divergence_count", "maintenance_event_count", "corrective_event_count"]:
        if col in dataset.columns:
            neg_vals = int((dataset[col] < 0).sum())
            if neg_vals > 0:
                issues.append(f"{neg_vals} records have negative {col}")

    if "raw_divergence_density" in dataset.columns:
        out_of_range = int(((dataset["raw_divergence_density"] < 0) | (dataset["raw_divergence_density"] > 1)).sum())
        if out_of_range > 0:
            issues.append(f"{out_of_range} records have divergence density outside [0, 1]")

    # Ensure no L3 future columns were placed in the predictor dataset
    leaky_cols = [c for c in dataset.columns if "l3_" in c.lower()]
    if leaky_cols:
        issues.append(f"Potential future leakage columns in RQ3 dataset: {leaky_cols}")

    return {
        "valid": len(issues) == 0,
        "issues": issues,
        "n_records": len(dataset),
    }


def _ensure_datetime(value: Any) -> datetime | None:
    if value is None or (isinstance(value, float) and pd.isna(value)):
        return None
    if isinstance(value, datetime):
        return value.replace(tzinfo=timezone.utc) if value.tzinfo is None else value.astimezone(timezone.utc)
    if isinstance(value, str):
        try:
            dt = datetime.fromisoformat(value.replace("Z", "+00:00"))
            return dt.replace(tzinfo=timezone.utc) if dt.tzinfo is None else dt.astimezone(timezone.utc)
        except ValueError:
            return None
    if isinstance(value, pd.Timestamp):
        dt = value.to_pydatetime()
        return dt.replace(tzinfo=timezone.utc) if dt.tzinfo is None else dt.astimezone(timezone.utc)
    return None
