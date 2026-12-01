"""
Evidence-backed case study generator for RQ4.

Ensures every case study traces back to exact repository URLs, commit SHAs,
snapshot dates, environment pairs, configuration paths, classification evidence,
and linked maintenance events.
"""
from typing import Any

import pandas as pd


def build_case_studies(
    divergences: pd.DataFrame,
    events: pd.DataFrame,
    linkage: pd.DataFrame | None = None,
    repositories: pd.DataFrame | None = None,
    max_repos: int = 10,
) -> list[dict[str, Any]]:
    """Build auditable, evidence-backed case studies per repository."""
    if divergences.empty:
        return []

    repo_urls = {}
    if repositories is not None and not repositories.empty and "repo_id" in repositories.columns:
        for _, r in repositories.iterrows():
            repo_urls[str(r["repo_id"])] = str(r.get("url", ""))

    studies: list[dict[str, Any]] = []
    repo_order = divergences["repo_id"].value_counts().index.tolist()[:max_repos]

    for repo_id in repo_order:
        group = divergences[divergences["repo_id"] == repo_id]
        exemplars = []
        for _, row in group.head(10).iterrows():
            linked_ev = ""
            if linkage is not None and not linkage.empty:
                m = linkage[linkage["divergence_id"] == row["divergence_id"]]
                if not m.empty:
                    linked_ev = str(m.iloc[0].get("linked_event_ids", ""))
            exemplars.append({
                "divergence_id": str(row.get("divergence_id", "")),
                "commit_sha": str(row.get("commit_sha", "")),
                "snapshot_date": str(row.get("commit_date", "")),
                "env_pair": str(row.get("env_pair", "")),
                "config_path": str(row.get("config_path", "")),
                "category": str(row.get("category", "")),
                "research_category": str(row.get("research_category", "")),
                "evidence_level": str(row.get("evidence_level", "L0")),
                "heuristic_rationale": str(row.get("heuristic_rationale", "")),
                "linked_events": linked_ev,
            })

        study: dict[str, Any] = {
            "repo_id": str(repo_id),
            "repo_url": repo_urls.get(str(repo_id), f"https://github.com/{repo_id}"),
            "n_divergences": int(len(group)),
            "n_snapshots": int(group["snapshot_id"].nunique()) if "snapshot_id" in group.columns else 1,
            "categories": group["category"].value_counts().to_dict(),
            "research_categories": group["research_category"].value_counts().to_dict()
            if "research_category" in group.columns else {},
            "env_pairs": group["env_pair"].value_counts().to_dict() if "env_pair" in group.columns else {},
            "evidence_levels": group["evidence_level"].value_counts().to_dict()
            if "evidence_level" in group.columns else {},
            "from_default_rate": round(float(group["is_from_default"].mean()), 4)
            if "is_from_default" in group.columns else None,
            "exemplar_divergences": exemplars,
        }

        if not events.empty and "repo_id" in events.columns:
            revs = events[events["repo_id"] == repo_id]
            if not revs.empty:
                ep_col = "episode_id" if "episode_id" in revs.columns else "event_id"
                study["maintenance_events"] = int(len(revs))
                study["maintenance_episodes"] = int(revs[ep_col].nunique())
                study["maintenance_categories"] = revs["category"].value_counts().to_dict()
                study["corrective_events"] = int(
                    revs["category"].isin(["corrective_fix", "sync", "rework"]).sum()
                )

        studies.append(study)

    return studies
