"""
ConfigDrift — Feature 2: Configuration Time Machine

Provides interactive historical replay, transition analysis, and commit-anchored
configuration evolution tracking across chronological snapshots.
"""

from typing import Any
import pandas as pd


def replay_configuration_evolution(
    df_divergences: pd.DataFrame,
    df_snapshots: pd.DataFrame,
    snapshot_id_early: str,
    snapshot_id_late: str,
) -> dict[str, Any]:
    """
    Compare two historical snapshots to classify configuration lifecycle transitions:
    - newly_introduced: in late snapshot, not in early
    - persistent: in both with identical signature and values
    - modified: in both but values or diff_type changed
    - resolved: in early snapshot, absent in late
    - intermediate_snapshots_count: count of intervening snapshots
    """
    if df_divergences.empty or df_snapshots.empty:
        return {
            "status": "empty",
            "newly_introduced": [],
            "persistent": [],
            "modified": [],
            "resolved": [],
            "summary": {"new": 0, "persistent": 0, "modified": 0, "resolved": 0},
        }

    # Chronological ordering of snapshots
    snaps = df_snapshots.sort_values("commit_date").reset_index(drop=True)
    snap_order = snaps["snapshot_id"].tolist()

    if snapshot_id_early not in snap_order or snapshot_id_late not in snap_order:
        return {
            "status": "invalid_snapshots",
            "error": "One or both selected snapshot IDs were not found.",
            "summary": {"new": 0, "persistent": 0, "modified": 0, "resolved": 0},
        }

    idx_early = snap_order.index(snapshot_id_early)
    idx_late = snap_order.index(snapshot_id_late)

    # Ensure early is chronologically before late
    if idx_early > idx_late:
        idx_early, idx_late = idx_late, idx_early
        snapshot_id_early, snapshot_id_late = snapshot_id_late, snapshot_id_early

    snap_early_meta = snaps.iloc[idx_early].to_dict()
    snap_late_meta = snaps.iloc[idx_late].to_dict()
    intermediate_snaps = snaps.iloc[idx_early:idx_late + 1].to_dict("records")

    # Filter divergences for early and late
    early_divs = df_divergences[df_divergences["snapshot_id"] == snapshot_id_early].copy()
    late_divs = df_divergences[df_divergences["snapshot_id"] == snapshot_id_late].copy()

    def _sig(r: pd.Series | dict[str, Any]) -> tuple[str, str, str, str]:
        return (
            str(r.get("config_path", "")),
            str(r.get("env_pair", "")),
            str(r.get("resource_kind", "")),
            str(r.get("resource_name", "")),
        )

    early_map = {_sig(r): r.to_dict() for _, r in early_divs.iterrows()}
    late_map = {_sig(r): r.to_dict() for _, r in late_divs.iterrows()}

    early_keys = set(early_map.keys())
    late_keys = set(late_map.keys())

    # Newly introduced
    new_keys = late_keys - early_keys
    new_items = [late_map[k] for k in new_keys]

    # Resolved
    resolved_keys = early_keys - late_keys
    resolved_items = [early_map[k] for k in resolved_keys]

    # Shared: check if persistent or modified
    common_keys = early_keys & late_keys
    persistent_items = []
    modified_items = []

    for k in common_keys:
        e_item = early_map[k]
        l_item = late_map[k]
        val_changed = (
            str(e_item.get("value_env_a", "")) != str(l_item.get("value_env_a", ""))
            or str(e_item.get("value_env_b", "")) != str(l_item.get("value_env_b", ""))
            or str(e_item.get("diff_type", "")) != str(l_item.get("diff_type", ""))
        )
        if val_changed:
            modified_items.append({
                "signature": k,
                "early_state": e_item,
                "late_state": l_item,
                "diff_type_early": e_item.get("diff_type"),
                "diff_type_late": l_item.get("diff_type"),
            })
        else:
            persistent_items.append(l_item)

    return {
        "status": "success",
        "early_snapshot": snap_early_meta,
        "late_snapshot": snap_late_meta,
        "intermediate_snapshots": intermediate_snaps,
        "elapsed_days": max((pd.to_datetime(snap_late_meta["commit_date"]) - pd.to_datetime(snap_early_meta["commit_date"])).days, 0),
        "newly_introduced": new_items,
        "persistent": persistent_items,
        "modified": modified_items,
        "resolved": resolved_items,
        "summary": {
            "new": len(new_items),
            "persistent": len(persistent_items),
            "modified": len(modified_items),
            "resolved": len(resolved_items),
            "total_early": len(early_keys),
            "total_late": len(late_keys),
        },
    }


def get_commit_evolution_chain(
    df_snapshots: pd.DataFrame,
    df_maintenance: pd.DataFrame,
    start_date: str | None = None,
    end_date: str | None = None,
) -> list[dict[str, Any]]:
    """
    Build a unified chronological timeline combining snapshot anchor commits
    and mined maintenance commits with provenance details.
    """
    chain: list[dict[str, Any]] = []

    if not df_snapshots.empty:
        for _, s in df_snapshots.iterrows():
            chain.append({
                "type": "snapshot_anchor",
                "commit_sha": str(s.get("commit_sha", ""))[:12],
                "full_sha": str(s.get("commit_sha", "")),
                "date": str(s.get("commit_date", "")),
                "month": str(s.get("snapshot_month", "")),
                "title": f"Snapshot Anchor ({s.get('snapshot_month', '')})",
                "environments": str(s.get("environments", "")),
                "config_files": str(s.get("config_paths", "")),
                "details": f"Config files: {s.get('config_file_count', 0)}, Envs: {s.get('environment_count', 0)}",
            })

    if not df_maintenance.empty:
        for _, m in df_maintenance.iterrows():
            chain.append({
                "type": "maintenance_commit",
                "commit_sha": str(m.get("source_id", ""))[:12],
                "full_sha": str(m.get("source_id", "")),
                "date": str(m.get("event_date", "")),
                "month": pd.to_datetime(m.get("event_date", "")).strftime("%Y-%m") if pd.notna(m.get("event_date")) else "",
                "title": str(m.get("title", "Maintenance Commit")),
                "category": str(m.get("category", "routine")),
                "config_files": str(m.get("config_files_changed", "")),
                "details": f"Category: {m.get('category', 'routine')}, Signals: {m.get('signals_used', '')}",
            })

    chain.sort(key=lambda x: str(x.get("date", "")))

    if start_date:
        chain = [c for c in chain if str(c.get("date", "")) >= start_date]
    if end_date:
        chain = [c for c in chain if str(c.get("date", "")) <= end_date]

    return chain
