"""Export pipeline data to JSON for the React dashboard."""
from __future__ import annotations

import json
import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).parent.parent
DATA_DIR = ROOT / "data"
OUTPUTS_DIR = DATA_DIR / "outputs"
RESULTS_DIR = DATA_DIR / "results"
ANNOTATIONS_DIR = DATA_DIR / "annotations"
LABELS_DIR = DATA_DIR / "labels"
OUT = Path(__file__).parent / "web" / "public" / "dashboard_data.json"

PIPELINE_STAGES = [
    {"id": 1, "name": "discovery", "label": "GitHub Discovery", "group": "Discovery"},
    {"id": 2, "name": "eligibility", "label": "Eligibility Check", "group": "Discovery"},
    {"id": 3, "name": "clone", "label": "Repository Clone", "group": "Discovery"},
    {"id": 4, "name": "snapshot", "label": "Snapshot Generation", "group": "Extraction"},
    {"id": 5, "name": "parse_helm", "label": "Helm Extraction", "group": "Extraction"},
    {"id": 6, "name": "parse_kustomize", "label": "Kustomize Extraction", "group": "Extraction"},
    {"id": 7, "name": "diff", "label": "Heuristic Classification", "group": "Analysis"},
    {"id": 8, "name": "categorise", "label": "Save to DuckDB + CSV", "group": "Analysis"},
    {"id": 9, "name": "evidence", "label": "Annotation Tasks", "group": "Annotation"},
    {"id": 10, "name": "annotation_export", "label": "Import Annotations", "group": "Annotation"},
    {"id": 11, "name": "annotation_import", "label": "Agreement Analysis", "group": "Annotation"},
    {"id": 12, "name": "kappa", "label": "Maintenance Mining", "group": "Maintenance"},
    {"id": 13, "name": "maintenance_extract", "label": "Episode Grouping", "group": "Maintenance"},
    {"id": 14, "name": "linkage", "label": "Divergence Linkage", "group": "Linkage"},
    {"id": 15, "name": "rq1", "label": "Analysis Dataset", "group": "Statistics"},
    {"id": 16, "name": "rq2", "label": "Statistical Analysis", "group": "Statistics"},
    {"id": 17, "name": "rq3", "label": "Case Studies + Final", "group": "Statistics"},
]


def latest_run() -> Path | None:
    candidates = sorted(
        (p for p in OUTPUTS_DIR.glob("*") if (p / "final_results.json").exists()),
        key=lambda p: p.name,
    )
    return candidates[-1] if candidates else None


def read_csv(path: Path) -> pd.DataFrame:
    if not path.exists():
        return pd.DataFrame()
    try:
        return pd.read_csv(path)
    except Exception:
        return pd.DataFrame()


def read_json(path: Path):
    if not path.exists():
        return None
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def safe_records(df: pd.DataFrame, limit: int = 500) -> list[dict]:
    if df.empty:
        return []
    out = df.head(limit).copy()
    for col in out.columns:
        if out[col].dtype == object:
            out[col] = out[col].where(out[col].isna(), out[col].astype(str))
    for col in out.select_dtypes(include=["datetime64[ns, UTC]", "datetime64[ns]"]).columns:
        out[col] = out[col].astype(str)
    return out.where(out.notna(), None).to_dict(orient="records")


def build_timeline(panel: pd.DataFrame) -> list[dict]:
    if panel.empty or "snapshot_date" not in panel.columns:
        return []
    panel = panel.copy()
    panel["snapshot_date"] = pd.to_datetime(panel["snapshot_date"], errors="coerce", utc=True)
    panel = panel.dropna(subset=["snapshot_date"]).sort_values("snapshot_date")
    return [
        {
            "date": str(r["snapshot_date"])[:10],
            "divergences": int(r.get("raw_divergence_count", 0)),
            "maintenance": int(r.get("maintenance_event_count", 0)),
        }
        for _, r in panel.iterrows()
    ]


def build_category_dist(div: pd.DataFrame, col: str = "category") -> list[dict]:
    if div.empty or col not in div.columns:
        return []
    counts = div[col].value_counts()
    return [{"name": str(k).replace("_", " ").title(), "value": int(v)} for k, v in counts.items()]


def build_env_pair_dist(div: pd.DataFrame) -> list[dict]:
    if div.empty or "env_pair" not in div.columns:
        return []
    counts = div["env_pair"].value_counts()
    return [{"name": str(k), "value": int(v)} for k, v in counts.items()]


def build_lifecycle_persistence(lc: pd.DataFrame) -> list[dict]:
    if lc.empty or "snapshots_persisted" not in lc.columns:
        return []
    counts = lc["snapshots_persisted"].value_counts().sort_index()
    return [{"snapshots": int(k), "signatures": int(v)} for k, v in counts.items()]


def build_maintenance_categories(maint: pd.DataFrame) -> list[dict]:
    if maint.empty or "category" not in maint.columns:
        return []
    counts = maint["category"].value_counts()
    return [{"name": str(k).replace("_", " ").title(), "value": int(v)} for k, v in counts.items()]


def build_maintenance_timeline(maint: pd.DataFrame) -> list[dict]:
    if maint.empty or "event_date" not in maint.columns:
        return []
    maint = maint.copy()
    maint["event_date"] = pd.to_datetime(maint["event_date"], errors="coerce", utc=True)
    maint = maint.dropna(subset=["event_date"]).sort_values("event_date")
    return [
        {
            "date": str(r["event_date"])[:10],
            "title": str(r.get("title", "")),
            "category": str(r.get("category", "")),
            "files_changed": len(str(r.get("config_files_changed", "")).split(",")) if pd.notna(r.get("config_files_changed")) else 0,
        }
        for _, r in maint.iterrows()
    ]


def build_provisional_labels(prov: pd.DataFrame) -> dict:
    if prov.empty:
        return {"total": 0, "labels": [], "confidence": [], "categories": []}
    label_counts = prov["provisional_label"].value_counts()
    conf_counts = prov["confidence"].value_counts() if "confidence" in prov.columns else pd.Series()
    cat_counts = prov["category"].value_counts().head(10) if "category" in prov.columns else pd.Series()
    return {
        "total": len(prov),
        "labels": [{"name": str(k), "value": int(v)} for k, v in label_counts.items()],
        "confidence": [{"name": str(k), "value": int(v)} for k, v in conf_counts.items()],
        "categories": [{"name": str(k), "value": int(v)} for k, v in cat_counts.items()],
    }


def build_divergence_table(div: pd.DataFrame, limit: int = 300) -> list[dict]:
    if div.empty:
        return []
    cols = [c for c in [
        "config_path", "env_pair", "resource_kind", "resource_name",
        "category", "research_category", "diff_type", "config_tool",
        "value_env_a", "value_env_b", "evidence_level", "snapshot_id",
        "automated_assessment", "evidence_notes", "heuristic_rationale",
    ] if c in div.columns]
    sub = div[cols].head(limit).copy()
    for c in sub.columns:
        sub[c] = sub[c].where(sub[c].notna(), None).astype(str)
    return sub.to_dict(orient="records")


def build_lifecycle_table(lc: pd.DataFrame) -> list[dict]:
    if lc.empty:
        return []
    cols = [c for c in [
        "config_path", "env_pair", "comparison_layer", "research_category",
        "snapshots_persisted", "duration_days", "event_observed",
    ] if c in lc.columns]
    sub = lc[cols].copy()
    for c in sub.select_dtypes(include=["object"]).columns:
        sub[c] = sub[c].astype(str)
    return sub.to_dict(orient="records")


def build_snapshot_list(snaps: pd.DataFrame) -> list[dict]:
    if snaps.empty:
        return []
    snaps = snaps.copy()
    if "commit_date" in snaps.columns:
        snaps["commit_date"] = pd.to_datetime(snaps["commit_date"], errors="coerce", utc=True)
        snaps = snaps.sort_values("commit_date")
    return [
        {
            "id": str(r.get("snapshot_id", "")),
            "month": str(r.get("snapshot_month", "")),
            "sha": str(r.get("commit_sha", ""))[:8],
            "date": str(r.get("commit_date", ""))[:10],
        }
        for _, r in snaps.iterrows()
    ]


def main():
    run = latest_run()
    if run is None:
        print("No pipeline run found.")
        sys.exit(1)

    print(f"Exporting from run: {run.name}")

    final = read_json(run / "final_results.json") or {}
    stats = read_json(run / "statistical_results.json") or {}
    rq1 = read_json(RESULTS_DIR / "rq1_descriptive.json") or {}
    rq2 = read_json(RESULTS_DIR / "rq2_classification.json") or {}
    rq3 = read_json(RESULTS_DIR / "rq3_association.json") or {}
    rq4_surv = read_json(RESULTS_DIR / "rq4_survival.json") or {}
    rq4_evo = read_json(RESULTS_DIR / "rq4_evolution.json") or {}
    heuristic_val = read_json(run / "heuristic_validation.json") or {}
    case_studies = read_json(run / "case_studies.json") or rq4_evo.get("case_studies", [])

    div = read_csv(run / "divergences.csv")
    lifecycle = read_csv(run / "lifecycle.csv")
    maint = read_csv(run / "maintenance_events.csv")
    linkage = read_csv(run / "linkage.csv")
    panel = read_csv(run / "analysis_dataset.csv")
    snaps = read_csv(run / "snapshots.csv")
    prov = read_csv(ANNOTATIONS_DIR / "ai_provisional_labels.csv")
    history = read_csv(LABELS_DIR / "history_labels.csv")

    summary = final.get("summary", {})
    stage_results = final.get("stage_results", {})

    stage_names = [
        "discovery", "eligibility", "clone", "snapshot",
        "parse_helm", "parse_kustomize", "diff",
        "categorise", "evidence", "annotation_export",
        "annotation_import", "kappa", "maintenance_extract",
        "linkage", "rq1", "rq2", "rq3",
    ]
    stages_status = {}
    for idx, name in enumerate(stage_names, 1):
        sr = stage_results.get(str(idx), {})
        if isinstance(sr, dict):
            stages_status[name] = sr.get("status", "pending")
        else:
            stages_status[name] = "pending"

    for s in PIPELINE_STAGES:
        s["status"] = stages_status.get(s["name"], "pending")

    helm_count = int((div["config_tool"] == "helm").sum()) if "config_tool" in div.columns else 0
    kust_count = int((div["config_tool"] == "kustomize").sum()) if "config_tool" in div.columns else 0

    repo_id = str(div["repo_id"].iloc[0]) if not div.empty and "repo_id" in div.columns else "unknown"

    linked_count = int((linkage["linked_event_count"] > 0).sum()) if not linkage.empty and "linked_event_count" in linkage.columns else 0

    inferential = rq3.get("inferential", {})
    h4 = rq3.get("h4_test", {})
    h5 = rq4_surv.get("H5", {})
    hypotheses = [
        {"id": "H1", "statement": "Higher accidental-divergence density -> more fix episodes", "rq": "RQ3", "status": inferential.get("H1", {}).get("status", "not_estimable"), "reason": inferential.get("H1", {}).get("reason", "")},
        {"id": "H2", "statement": "Increasing accidental divergence -> higher fix rate", "rq": "RQ3", "status": inferential.get("H2", {}).get("status", "not_estimable"), "reason": inferential.get("H2", {}).get("reason", "")},
        {"id": "H3", "statement": "Association varies across divergence categories", "rq": "RQ3", "status": inferential.get("H3", {}).get("status", "not_estimable"), "reason": inferential.get("H3", {}).get("reason", "")},
        {"id": "H4", "statement": "Staging-Prod non-scaling divergences more accidental than Dev-Prod", "rq": "RQ1/RQ2", "status": h4.get("status", "not_estimable"), "reason": h4.get("reason", "")},
        {"id": "H5", "statement": "Accidental divergences resolved sooner than intentional", "rq": "RQ4", "status": h5.get("status", "not_estimable"), "reason": h5.get("reason", "")},
    ]

    base_model = rq3.get("base_model", {})
    robustness = rq3.get("robustness", [])

    km_curve = rq4_surv.get("km_curve", [])

    data = {
        "run_id": run.name,
        "repo_id": repo_id,
        "finished_at": final.get("finished_at", ""),
        "kpi": {
            "total_divergences": summary.get("n_divergences", len(div)),
            "snapshots": summary.get("n_snapshots", len(snaps)),
            "helm_divergences": helm_count,
            "kustomize_divergences": kust_count,
            "lifecycle_signatures": len(lifecycle),
            "maintenance_events": summary.get("n_maintenance_events", len(maint)),
            "linked_observations": linked_count,
            "case_studies": summary.get("n_case_studies", 0),
            "repositories": 1,
            "human_labels": 0,
        },
        "pipeline_stages": PIPELINE_STAGES,
        "timeline": build_timeline(panel),
        "category_distribution": build_category_dist(div, "category"),
        "research_category_distribution": build_category_dist(div, "research_category"),
        "env_pair_distribution": build_env_pair_dist(div),
        "lifecycle_persistence": build_lifecycle_persistence(lifecycle),
        "maintenance_categories": build_maintenance_categories(maint),
        "maintenance_timeline": build_maintenance_timeline(maint),
        "provisional_labels": build_provisional_labels(prov),
        "divergence_table": build_divergence_table(div),
        "lifecycle_table": build_lifecycle_table(lifecycle),
        "snapshots": build_snapshot_list(snaps),
        "hypotheses": hypotheses,
        "base_model": base_model,
        "robustness": robustness,
        "km_curve": km_curve,
        "survival": {
            "n_items": rq4_surv.get("n_items", 0),
            "n_resolved": rq4_surv.get("n_resolved_events", 0),
            "n_censored": rq4_surv.get("n_censored", 0),
            "scientific_note": rq4_surv.get("scientific_note", ""),
        },
        "rq1": rq1,
        "case_studies": case_studies if isinstance(case_studies, list) else [],
        "diff_type_distribution": build_category_dist(div, "diff_type") if "diff_type" in div.columns else [],
        "tool_distribution": [
            {"name": "Helm", "value": helm_count},
            {"name": "Kustomize", "value": kust_count},
        ],
    }

    OUT.parent.mkdir(parents=True, exist_ok=True)
    with open(OUT, "w", encoding="utf-8") as f:
        json.dump(data, f, default=str)

    size_mb = OUT.stat().st_size / (1024 * 1024)
    print(f"Exported to {OUT} ({size_mb:.2f} MB)")
    print(f"  Divergences: {len(div):,}")
    print(f"  Lifecycle: {len(lifecycle):,}")
    print(f"  Maintenance: {len(maint):,}")
    print(f"  Snapshots: {len(snaps):,}")


if __name__ == "__main__":
    main()
