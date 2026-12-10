"""
ConfigDrift Research Platform — Streamlit Application (v1.0.0)

Clean 7-page empirical research demonstration platform for Environment Configuration
Divergence in Cloud-Native Projects:
  1. Research Overview
  2. Configuration Divergence Explorer
  3. Intentional vs Accidental Classification
  4. Longitudinal Analysis
  5. Maintenance Impact Analysis
  6. Statistical Results
  7. Case Studies

Reads strictly from real pipeline outputs (data/outputs/<run>/, data/results/,
data/annotations/, config/study_config.yaml). Never fabricates metrics or human labels.
"""
from __future__ import annotations

import html
import io
import json
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd
import streamlit as st

# ─────────────────────────────────────────────────────────────────────────────
# Paths & Imports
# ─────────────────────────────────────────────────────────────────────────────
ROOT = Path(__file__).parent.parent
DATA_DIR = ROOT / "data" / "outputs"
RESULTS_DIR = ROOT / "data" / "results"
ANNOTATIONS_DIR = ROOT / "data" / "annotations"
DUCKDB_PATH = ROOT / "data" / "duckdb" / "configdrift.duckdb"
CONFIG_PATH = ROOT / "config" / "study_config.yaml"
AI_PROVISIONAL_PATH = ANNOTATIONS_DIR / "ai_provisional_labels.csv"

sys.path.insert(0, str(ROOT))

from src.features.drift_detective import assess_drift_risk, filter_divergences_for_comparison
from src.features.time_machine import replay_configuration_evolution, get_commit_evolution_chain
from src.classification.agreement import compute_agreement_report

# ─────────────────────────────────────────────────────────────────────────────
# Page Config & Design System
# ─────────────────────────────────────────────────────────────────────────────
st.set_page_config(
    page_title="ConfigDrift Research Platform",
    layout="wide",
    initial_sidebar_state="expanded",
)

st.markdown(
    """
    <style>
      :root {
        --ink: #0f172a;
        --muted: #64748b;
        --line: #e2e8f0;
        --bg: #f8fafc;
        --surface: #ffffff;
        --accent: #0f766e;
        --accent-soft: #f0fdfa;
      }
      html, body, .stApp {
        font-family: "Inter", "Segoe UI", -apple-system, BlinkMacSystemFont, sans-serif;
        color: #0f172a;
      }
      code, pre {
        font-family: "JetBrains Mono", "SF Mono", "Menlo", monospace !important;
      }
      .stApp {
        background: linear-gradient(180deg, #f8fafc 0%, #f1f5f9 100%);
      }
      [data-testid="stHeader"] {
        background: rgba(248, 250, 252, 0.9);
        backdrop-filter: blur(8px);
      }
      .block-container {
        max-width: 1380px;
        padding-top: 1.5rem;
        padding-bottom: 3rem;
      }
      h1, h2, h3, h4 { color: #0f172a !important; letter-spacing: -0.02em; }
      h1 { font-size: 1.85rem !important; font-weight: 700 !important; }
      h2 { font-size: 1.28rem !important; font-weight: 650 !important; margin-top: 0.35rem !important; }
      h3 { font-size: 1.02rem !important; font-weight: 600 !important; }
      [data-testid="stCaptionContainer"], [data-testid="stCaptionContainer"] p {
        color: #475569 !important;
        font-size: 0.85rem;
      }
      [data-testid="stCodeBlock"] pre, [data-testid="stCodeBlock"] code {
        color: #0f172a !important;
        background-color: #f8fafc !important;
      }

      /* Hero Header */
      .cd-hero {
        background: linear-gradient(135deg, #0f172a 0%, #1e293b 62%, #134e4a 100%);
        color: #f8fafc;
        padding: 1.3rem 1.65rem;
        border-radius: 14px;
        margin-bottom: 1.25rem;
        box-shadow: 0 8px 24px rgba(15, 23, 42, 0.08);
      }
      .cd-hero-title { font-size: 1.5rem; font-weight: 750; margin: 0 0 0.2rem 0; color: #ffffff; }
      .cd-hero-sub { font-size: 0.9rem; color: #cbd5e1; margin: 0 0 0.85rem 0; }
      .cd-hero-meta { display: flex; flex-wrap: wrap; gap: 0.45rem; }
      .cd-meta-pill {
        background: rgba(255, 255, 255, 0.1);
        border: 1px solid rgba(255, 255, 255, 0.16);
        color: #e2e8f0;
        padding: 0.2rem 0.65rem;
        border-radius: 999px;
        font-size: 0.78rem;
      }
      .cd-meta-pill strong { color: #ffffff; font-weight: 650; }

      /* Metric Cards */
      [data-testid="stMetric"] {
        background: var(--surface);
        border: 1px solid var(--line);
        border-top: 3px solid var(--accent);
        border-radius: 12px;
        padding: 0.9rem 1.05rem;
        box-shadow: 0 2px 8px rgba(15, 23, 42, 0.03);
        min-height: 94px;
      }
      [data-testid="stMetricLabel"] {
        color: var(--muted);
        font-size: 0.62rem !important;
        font-weight: 600;
        text-transform: uppercase;
        letter-spacing: 0.02em;
        white-space: normal !important;
        overflow: visible !important;
        text-overflow: clip !important;
        line-height: 1.2 !important;
      }
      [data-testid="stMetricValue"] {
        color: var(--ink);
        font-weight: 700;
        font-variant-numeric: tabular-nums;
        font-size: 1.5rem !important;
        overflow: visible !important;
      }
      [data-testid="stMetricLabel"] p {
        white-space: normal !important;
        overflow: visible !important;
        text-overflow: clip !important;
        word-break: break-word !important;
      }
      [data-testid="stMetricValue"] p {
        white-space: normal !important;
        overflow: visible !important;
        text-overflow: clip !important;
        word-break: break-word !important;
      }
      [data-testid="stToolbar"] {
        display: none;
      }

      /* Sidebar */
      [data-testid="stSidebar"] {
        background: #f1f5f9;
        border-right: 1px solid var(--line);
      }
      [data-testid="stSidebar"] [role="radiogroup"] label {
        padding: 0.44rem 0.65rem;
        border-radius: 8px;
      }
      [data-testid="stSidebar"] [role="radiogroup"] label:hover {
        background: #e2e8f0;
      }

      /* Page Header */
      .cd-page-head {
        padding-bottom: 0.75rem;
        margin-bottom: 1rem;
        border-bottom: 1px solid var(--line);
      }
      .cd-eyebrow {
        font-size: 0.72rem;
        font-weight: 700;
        text-transform: uppercase;
        letter-spacing: 0.08em;
        color: var(--accent);
        margin-bottom: 0.15rem;
      }
      .cd-page-title { font-size: 1.5rem; font-weight: 750; color: #0f172a; margin: 0 0 0.15rem 0; }
      .cd-page-sub { font-size: 0.9rem; color: #475569; margin: 0; }

      /* Cards, Buttons, Pills */
      [data-testid="stVerticalBlockBorderWrapper"] {
        background: var(--surface);
        border: 1px solid var(--line) !important;
        border-radius: 12px !important;
      }
      [data-testid="stExpander"] {
        background: var(--surface);
        border: 1px solid var(--line) !important;
        border-radius: 10px !important;
      }
      .stButton button, .stDownloadButton button {
        border-radius: 8px !important;
        font-weight: 600 !important;
        background-color: #0f766e !important;
        color: #ffffff !important;
        border: 1px solid #0f766e !important;
      }
      .stButton button:hover, .stDownloadButton button:hover {
        background-color: #115e59 !important;
        border-color: #115e59 !important;
      }
      .cd-pill {
        display: inline-block;
        padding: 0.16rem 0.52rem;
        border-radius: 999px;
        font-size: 0.72rem;
        font-weight: 650;
        margin-bottom: 0.3rem;
        font-family: "JetBrains Mono", "SF Mono", monospace;
      }
      .cd-pill-ok { background: #dcfce7; color: #166534; border: 1px solid #bbf7d0; }
      .cd-pill-skip { background: #fef9c3; color: #854d0e; border: 1px solid #fef08a; }
      .cd-pill-err { background: #fee2e2; color: #991b1b; border: 1px solid #fecaca; }
      .cd-pill-pend { background: #f1f5f9; color: #475569; border: 1px solid #cbd5e1; }
      .cd-risk-crit { background: #fee2e2; color: #991b1b; border: 1px solid #fca5a5; }
      .cd-risk-high { background: #ffedd5; color: #9a3412; border: 1px solid #fdba74; }
      .cd-risk-med { background: #fef9c3; color: #854d0e; border: 1px solid #fde047; }
      .cd-risk-low { background: #e0f2fe; color: #075985; border: 1px solid #7dd3fc; }
      .cd-risk-spec { background: #dcfce7; color: #166534; border: 1px solid #86efac; }
      hr { border-color: var(--line); margin: 1.15rem 0; }
    </style>
    """,
    unsafe_allow_html=True,
)

CLR_ENV_SPEC = "#10b981"
CLR_ATTN = "#f59e0b"
CLR_GREY = "#94a3b8"

PIPELINE_STAGES = [
    "discovery", "eligibility", "clone", "snapshot",
    "parse_helm", "parse_kustomize", "diff",
    "categorise", "evidence", "annotation_export",
    "annotation_import", "kappa", "maintenance_extract",
    "linkage", "rq1", "rq2", "rq3",
]


# ─────────────────────────────────────────────────────────────────────────────
# Data Loaders (cached)
# ─────────────────────────────────────────────────────────────────────────────
@st.cache_data
def list_runs() -> list[str]:
    if not DATA_DIR.exists():
        return []

    def _sort_key(d: Path) -> tuple[int, int, str]:
        has_final = int((d / "final_results.json").exists())
        has_snaps = int((d / "snapshots.csv").exists())
        has_stats = int((d / "statistical_results.json").exists())
        is_ts = int(len(d.name) >= 15 and d.name[:8].isdigit() and "T" in d.name)
        return (has_final * 4 + has_snaps * 2 + has_stats, is_ts, d.name)

    dirs = [d for d in DATA_DIR.iterdir() if d.is_dir()]
    dirs.sort(key=_sort_key, reverse=True)
    return [d.name for d in dirs]


@st.cache_data
def describe_run_label(run_name: str) -> str:
    run_dir = DATA_DIR / run_name
    final_p = run_dir / "final_results.json"
    manifest_p = run_dir / "run_manifest.json"
    if final_p.exists():
        try:
            with open(final_p, encoding="utf-8") as f:
                s = json.load(f).get("summary", {})
            n_snaps, n_divs = s.get("n_snapshots", 0), s.get("n_divergences", 0)
            return f"{run_name} ({n_snaps} snaps · {n_divs:,} divs)" if n_snaps > 1 else f"{run_name} ({n_divs:,} divs)"
        except Exception:
            pass
    if manifest_p.exists():
        try:
            with open(manifest_p, encoding="utf-8") as f:
                mf = json.load(f)
            return f"{run_name} — {mf.get('repo_id', run_name)} ({mf.get('total_divergences', 0):,} divs)"
        except Exception:
            pass
    return run_name


@st.cache_data
def load_run_manifest(run_name: str) -> dict[str, Any]:
    manifest_path = DATA_DIR / run_name / "run_manifest.json"
    if manifest_path.exists():
        with open(manifest_path, encoding="utf-8") as f:
            return json.load(f)
    final_path = DATA_DIR / run_name / "final_results.json"
    if final_path.exists():
        with open(final_path, encoding="utf-8") as f:
            fr = json.load(f)
        summary = fr.get("summary", {})
        stage_results = fr.get("stage_results", {})
        stages_map = {
            stage_name: stage_results[str(idx)]["status"]
            for idx, stage_name in enumerate(PIPELINE_STAGES, start=1)
            if isinstance(stage_results.get(str(idx)), dict) and "status" in stage_results[str(idx)]
        }
        return {
            "run_id": fr.get("run_id", run_name),
            "run_end": fr.get("finished_at"),
            "repos_discovered": summary.get("n_candidates"),
            "repos_eligible": summary.get("n_candidates") if summary.get("n_snapshots", 0) > 0 else None,
            "snapshots_analyzed": summary.get("n_snapshots"),
            "total_divergences": summary.get("n_divergences"),
            "maintenance_events_found": summary.get("n_maintenance_events"),
            "stages": stages_map,
        }
    return {}


@st.cache_data
def _read_csv_safe(path: Path) -> pd.DataFrame:
    if not path.exists():
        return pd.DataFrame()
    try:
        return pd.read_csv(path)
    except pd.errors.EmptyDataError:
        return pd.DataFrame()


@st.cache_data
def load_json_safe(path: Path) -> dict[str, Any] | list[Any] | None:
    if not path.exists():
        return None
    try:
        with open(path, encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return None


@st.cache_data
def load_study_config() -> dict[str, Any]:
    if not CONFIG_PATH.exists():
        return {}
    try:
        import yaml  # type: ignore
        with open(CONFIG_PATH, encoding="utf-8") as f:
            return yaml.safe_load(f) or {}
    except Exception:
        return {}


# ─────────────────────────────────────────────────────────────────────────────
# Helpers
# ─────────────────────────────────────────────────────────────────────────────
def _csv_download_button(df: pd.DataFrame, label: str, filename: str, key: str | None = None) -> None:
    if not df.empty:
        st.download_button(label, df.to_csv(index=False).encode("utf-8"), file_name=filename, mime="text/csv", key=key)


def _parquet_download_button(df: pd.DataFrame, label: str, filename: str, key: str | None = None) -> None:
    if not df.empty:
        buf = io.BytesIO()
        df.to_parquet(buf, index=False)
        st.download_button(label, buf.getvalue(), file_name=filename, mime="application/octet-stream", key=key)


def _arrow_safe_df(df: pd.DataFrame) -> pd.DataFrame:
    if df.empty:
        return df
    out = df.copy()
    for col in out.columns:
        if out[col].dtype == object:
            sample_types = {type(v) for v in out[col].dropna().head(50)}
            if len(sample_types) > 1 or (sample_types and bool in sample_types):
                out[col] = out[col].where(out[col].isna(), out[col].astype(str))
    return out


def _style_ax(ax: Any) -> None:
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.spines["left"].set_color("#cbd5e1")
    ax.spines["bottom"].set_color("#cbd5e1")
    ax.tick_params(colors="#334155", labelsize=9)
    ax.grid(axis="x", linestyle="--", alpha=0.35, color="#cbd5e1")
    ax.set_axisbelow(True)


def _stage_badge(stage: str, status: str | None) -> str:
    safe_stage = html.escape(stage)
    if status is None:
        return f"<span class='cd-pill cd-pill-pend'>{safe_stage} · PENDING</span>"
    s = str(status).lower()
    if s in ("ok", "done", "completed", "success"):
        return f"<span class='cd-pill cd-pill-ok'>{safe_stage} · DONE</span>"
    if s in ("skipped", "skip", "not_run"):
        return f"<span class='cd-pill cd-pill-skip'>{safe_stage} · SKIPPED</span>"
    return f"<span class='cd-pill cd-pill-err'>{safe_stage} · {html.escape(s.upper())}</span>"


def _risk_badge(level: str) -> str:
    cls_map = {
        "CRITICAL": "cd-risk-crit",
        "HIGH": "cd-risk-high",
        "MEDIUM": "cd-risk-med",
        "LOW": "cd-risk-low",
        "OPERATIONAL_SPECIALIZATION": "cd-risk-spec",
    }
    return f"<span class='cd-pill {cls_map.get(level, 'cd-pill-pend')}'>{html.escape(level)}</span>"


def _safe_n(val: Any, fallback: str = "—") -> str:
    if val is None or (isinstance(val, float) and pd.isna(val)):
        return fallback
    try:
        return f"{int(val):,}"
    except (TypeError, ValueError):
        return str(val)


def _page_header(eyebrow: str, title: str, subtitle: str) -> None:
    st.markdown(
        f"""
        <div class="cd-page-head">
          <div class="cd-eyebrow">{html.escape(eyebrow)}</div>
          <div class="cd-page-title">{html.escape(title)}</div>
          <div class="cd-page-sub">{html.escape(subtitle)}</div>
        </div>
        """,
        unsafe_allow_html=True,
    )


# ─────────────────────────────────────────────────────────────────────────────
# Sidebar Navigation & Run Selector
# ─────────────────────────────────────────────────────────────────────────────
st.sidebar.title("ConfigDrift")
st.sidebar.caption("Cross-Environment Configuration Divergence Study")
st.sidebar.divider()

available_runs = list_runs()
if not available_runs:
    st.error("No pipeline runs found in `data/outputs/`. Run `python run_pipeline.py --fixtures` first.")
    st.stop()

NAV_PAGES = [
    "Research Overview",
    "Configuration Divergence Explorer",
    "Intentional vs Accidental Classification",
    "Longitudinal Analysis",
    "Maintenance Impact Analysis",
    "Statistical Results",
    "Case Studies",
]

page = st.sidebar.radio("Navigation", NAV_PAGES, index=0, label_visibility="collapsed")

st.sidebar.divider()
selected_run = st.sidebar.selectbox(
    "Pipeline Run",
    available_runs,
    format_func=describe_run_label,
    help="Select a pipeline run. Longitudinal runs appear first.",
)

st.sidebar.divider()
st.sidebar.markdown("**Research Integrity**")
st.sidebar.caption(
    "Displays real pipeline outputs only. AI-assisted provisional labels are clearly marked "
    "as L1_ai_provisional and never substitute for L2 human annotations."
)

# ─────────────────────────────────────────────────────────────────────────────
# Shared Run Data
# ─────────────────────────────────────────────────────────────────────────────
run_dir = DATA_DIR / selected_run
manifest = load_run_manifest(selected_run)
metrics = load_json_safe(run_dir / "snapshot_metrics.json") or {}
df_div = _read_csv_safe(run_dir / "divergences.csv")
df_cat = _read_csv_safe(run_dir / "category_summary.csv")
df_snaps = _read_csv_safe(run_dir / "snapshots.csv")
df_lifecycle = _read_csv_safe(run_dir / "lifecycle.csv")
df_link = _read_csv_safe(run_dir / "linkage.csv")
df_maint = _read_csv_safe(run_dir / "maintenance_events.csv")
df_annot = _read_csv_safe(run_dir / "annotation_tasks.csv")
case_studies_run = load_json_safe(run_dir / "case_studies.json") or []

if not metrics and not df_div.empty:
    total_comp = int(df_div["total_comparable_paths"].max()) if "total_comparable_paths" in df_div.columns else 0
    metrics = {
        "raw_divergence_count": len(df_div),
        "raw_divergence_density": round(len(df_div) / total_comp, 4) if total_comp > 0 else 0.0,
        "high_confidence_count": int((df_div["confidence"] == "high").sum()) if "confidence" in df_div.columns else 0,
        "from_default_count": int(df_div["is_from_default"].sum()) if "is_from_default" in df_div.columns else 0,
        "typically_env_specific_count": int(df_div["typically_env_specific"].sum()) if "typically_env_specific" in df_div.columns else 0,
    }

_hero_repo = manifest.get("repo_id") or (
    str(df_div["repo_id"].dropna().iloc[0]) if not df_div.empty and "repo_id" in df_div.columns else selected_run
)
_hero_snaps = f"{len(df_snaps):,}" if not df_snaps.empty else ("1" if not df_div.empty else "0")
_hero_divs = f"{len(df_div):,}" if not df_div.empty else "0"
_hero_sigs = (
    f"{len(df_lifecycle):,}"
    if not df_lifecycle.empty
    else (
        f"{df_div.drop_duplicates([c for c in ('config_path', 'env_pair', 'diff_type') if c in df_div.columns]).shape[0]:,}"
        if not df_div.empty
        else "0"
    )
)

st.markdown(
    f"""
    <div class="cd-hero">
      <div class="cd-hero-title">ConfigDrift Research Platform</div>
      <div class="cd-hero-sub">Empirical Study of Cross-Environment Configuration Divergence in Cloud-Native Kubernetes Projects</div>
      <div class="cd-hero-meta">
        <span class="cd-meta-pill">View: <strong>{html.escape(page)}</strong></span>
        <span class="cd-meta-pill">Run: <strong>{html.escape(selected_run)}</strong></span>
        <span class="cd-meta-pill">Repository: <strong>{html.escape(str(_hero_repo))}</strong></span>
        <span class="cd-meta-pill">Snapshots: <strong>{_hero_snaps}</strong></span>
        <span class="cd-meta-pill">Divergences: <strong>{_hero_divs}</strong></span>
        <span class="cd-meta-pill">Unique Signatures: <strong>{_hero_sigs}</strong></span>
      </div>
    </div>
    """,
    unsafe_allow_html=True,
)


# ═════════════════════════════════════════════════════════════════════════════
# PAGE 1 — Research Overview
# ═════════════════════════════════════════════════════════════════════════════
if page == "Research Overview":
    _page_header(
        "Empirical Study",
        "Research Overview",
        "Study objective, dataset summary, category distribution, and 17-stage pipeline status.",
    )

    st.markdown(
        "**Objective:** Investigate whether configuration differences across Kubernetes environments "
        "(development, testing, staging, production) in Helm/Kustomize projects are associated with "
        "subsequent configuration maintenance, bug fixes, and rework — distinguishing intentional "
        "operational adaptations from potentially accidental discrepancies."
    )

    kc1, kc2, kc3, kc4, kc5 = st.columns(5)
    kc1.metric("Snapshots Analyzed", _safe_n(manifest.get("snapshots_analyzed") or (len(df_snaps) if not df_snaps.empty else 1)))
    kc2.metric("Divergence Observations", _hero_divs)
    kc3.metric("Unique Signatures", _hero_sigs)
    kc4.metric("Maintenance Commits", _safe_n(manifest.get("maintenance_events_found") if manifest.get("maintenance_events_found") is not None else len(df_maint)))
    kc5.metric("Divergence Density", f"{metrics.get('raw_divergence_density', 0):.4f}")

    st.divider()

    # Category chart (from category_summary.csv or df_div)
    df_cat_plot = df_cat.copy()
    if df_cat_plot.empty and not df_div.empty and "category" in df_div.columns:
        df_cat_plot = df_div["category"].value_counts().reset_index()
        df_cat_plot.columns = ["category", "count"]
        if "typically_env_specific" in df_div.columns:
            tenv_map = df_div.groupby("category")["typically_env_specific"].first().reset_index()
            df_cat_plot = df_cat_plot.merge(tenv_map, on="category", how="left")

    if not df_cat_plot.empty:
        st.subheader("Divergence Distribution by Category")
        fig, ax = plt.subplots(figsize=(10, max(3.0, len(df_cat_plot) * 0.5)))
        bar_colors = [
            CLR_ENV_SPEC if (r.get("typically_env_specific") is True or str(r.get("typically_env_specific")).lower() == "true")
            else (CLR_ATTN if (r.get("typically_env_specific") is False or str(r.get("typically_env_specific")).lower() == "false") else CLR_GREY)
            for _, r in df_cat_plot.iterrows()
        ]
        count_col = "count" if "count" in df_cat_plot.columns else df_cat_plot.columns[-1]
        ax.barh(df_cat_plot["category"], df_cat_plot[count_col], color=bar_colors, height=0.62)
        ax.set_xlabel("Number of Divergence Observations")
        ax.set_title(f"Config Divergences by Category (n={int(df_cat_plot[count_col].sum()):,})")
        ax.invert_yaxis()
        _style_ax(ax)
        from matplotlib.patches import Patch
        ax.legend(handles=[
            Patch(facecolor=CLR_ENV_SPEC, label="Typically env-specific (L0 heuristic)"),
            Patch(facecolor=CLR_ATTN, label="Warrants attention (L0 heuristic)"),
            Patch(facecolor=CLR_GREY, label="Uncategorised"),
        ], loc="lower right", fontsize=8, frameon=True, facecolor="#ffffff", edgecolor="#e2e8f0")
        plt.tight_layout()
        st.pyplot(fig)
        plt.close(fig)

    st.divider()
    st.subheader("17-Stage Research Pipeline Status")
    stage_statuses = {stage: manifest.get("stages", {}).get(stage) for stage in PIPELINE_STAGES}
    badge_cols = st.columns(6)
    for i, stage in enumerate(PIPELINE_STAGES):
        badge_cols[i % 6].markdown(_stage_badge(stage, stage_statuses[stage]), unsafe_allow_html=True)

    study_cfg = load_study_config()
    if study_cfg:
        with st.expander("Methodology & Eligibility Criteria (config/study_config.yaml)"):
            elig = study_cfg.get("eligibility", {})
            if elig:
                elig_rows = [
                    {"Criterion": str(k), "Value": ", ".join(map(str, v)) if isinstance(v, list) else str(v)}
                    for k, v in elig.items()
                ]
                st.dataframe(pd.DataFrame(elig_rows), width="stretch", hide_index=True)


# ═════════════════════════════════════════════════════════════════════════════
# PAGE 2 — Configuration Divergence Explorer
# ═════════════════════════════════════════════════════════════════════════════
elif page == "Configuration Divergence Explorer":
    _page_header(
        "Exploration & Diagnostics",
        "Configuration Divergence Explorer",
        "Filter detected divergences by environment pair, category, diff type, and explainable risk level.",
    )

    if df_div.empty:
        st.warning(f"No divergence data found for run `{selected_run}`.")
    else:
        with st.container(border=True):
            c1, c2, c3, c4 = st.columns(4)
            with c1:
                all_snaps = sorted(df_div["snapshot_id"].dropna().unique().tolist()) if "snapshot_id" in df_div.columns else []
                chosen_snap = st.selectbox("Snapshot", ["All Snapshots"] + all_snaps, key=f"exp_snap_{selected_run}")
            with c2:
                all_envs = sorted(set(
                    (df_div["env_a"].dropna().tolist() if "env_a" in df_div.columns else [])
                    + (df_div["env_b"].dropna().tolist() if "env_b" in df_div.columns else [])
                ))
                default_envs = ["production", "staging"] if ("production" in all_envs and "staging" in all_envs) else all_envs[:2]
                env_pair = st.multiselect("Environment Pair", all_envs, default=default_envs, key=f"exp_envs_{selected_run}")
            with c3:
                cats = ["All"] + sorted(df_div["category"].dropna().unique().tolist()) if "category" in df_div.columns else ["All"]
                sel_cat = st.selectbox("Category", cats, key=f"exp_cat_{selected_run}")
            with c4:
                dtypes = ["All"] + sorted(df_div["diff_type"].dropna().unique().tolist()) if "diff_type" in df_div.columns else ["All"]
                sel_dtype = st.selectbox("Diff Type", dtypes, key=f"exp_dtype_{selected_run}")

            f1, f2, f3 = st.columns([1.6, 1.2, 1.2])
            with f1:
                search_q = st.text_input("Search config path or resource", placeholder="e.g. securityContext, redis, hpa", key=f"exp_q_{selected_run}")
            with f2:
                risk_filter = st.selectbox("Risk Level", ["All", "CRITICAL", "HIGH", "MEDIUM", "LOW", "OPERATIONAL_SPECIALIZATION"], key=f"exp_risk_{selected_run}")
            with f3:
                dedup_snaps = st.checkbox(
                    "Unique signatures only",
                    value=(chosen_snap == "All Snapshots"),
                    help="Deduplicate repeated monthly snapshots to inspect unique configuration discrepancies.",
                    key=f"exp_dedup_{selected_run}",
                )

        target_snap = None if chosen_snap == "All Snapshots" else chosen_snap
        cat_arg = None if sel_cat == "All" else sel_cat
        env1 = env_pair[0] if len(env_pair) > 0 else None
        env2 = env_pair[1] if len(env_pair) > 1 else None

        filtered = filter_divergences_for_comparison(df_div, snapshot_id=target_snap, env_a=env1, env_b=env2, category=cat_arg)
        if len(env_pair) > 2 and "env_a" in filtered.columns and "env_b" in filtered.columns:
            filtered = filter_divergences_for_comparison(df_div, snapshot_id=target_snap, category=cat_arg)
            filtered = filtered[filtered["env_a"].isin(env_pair) & filtered["env_b"].isin(env_pair)]

        if sel_dtype != "All" and "diff_type" in filtered.columns:
            filtered = filtered[filtered["diff_type"] == sel_dtype]

        if search_q.strip() and not filtered.empty:
            ql = search_q.strip().lower()
            mask = filtered["config_path"].astype(str).str.lower().str.contains(ql, na=False)
            if "resource_name" in filtered.columns:
                mask = mask | filtered["resource_name"].astype(str).str.lower().str.contains(ql, na=False)
            filtered = filtered[mask]

        if dedup_snaps and not filtered.empty:
            sig_cols = [c for c in ("config_path", "env_pair", "resource_kind", "resource_name", "diff_type") if c in filtered.columns]
            if sig_cols:
                filtered = filtered.drop_duplicates(subset=sig_cols, keep="last")

        if filtered.empty:
            st.info("No divergences match the selected filters.")
        else:
            eval_df = filtered.head(300).copy()
            risks = [assess_drift_risk(row) for _, row in eval_df.iterrows()]
            if risk_filter != "All":
                keep = [i for i, r in enumerate(risks) if r["risk_level"] == risk_filter]
                eval_df = eval_df.iloc[keep]
                risks = [risks[i] for i in keep]

            levels = [r["risk_level"] for r in risks]
            m1, m2, m3, m4, m5 = st.columns(5)
            m1.metric("Critical", levels.count("CRITICAL"))
            m2.metric("High", levels.count("HIGH"))
            m3.metric("Medium", levels.count("MEDIUM"))
            m4.metric("Low", levels.count("LOW"))
            m5.metric("Specialization", levels.count("OPERATIONAL_SPECIALIZATION"))

            st.write(f"**Showing {len(eval_df):,} divergence(s)** (total matching before risk filter: {len(filtered):,})")

            display_cols = [
                c for c in [
                    "env_pair", "resource_kind", "resource_name", "config_path",
                    "category", "diff_type", "value_env_a", "value_env_b", "evidence_level",
                ]
                if c in eval_df.columns
            ]
            st.dataframe(_arrow_safe_df(eval_df[display_cols]), width="stretch", height=320, hide_index=True)

            dl1, dl2 = st.columns(2)
            with dl1:
                _csv_download_button(eval_df, "Download Filtered CSV", "divergences_filtered.csv", key="dl_exp_csv")
            with dl2:
                _parquet_download_button(eval_df, "Download Filtered Parquet", "divergences_filtered.parquet", key="dl_exp_pq")

            st.subheader("Explainable Risk Diagnostics (Top 25)")
            for idx, (_, row) in enumerate(eval_df.head(25).iterrows()):
                risk = risks[idx]
                lvl = risk["risk_level"]
                title = f"[{lvl}] {row.get('resource_kind', 'Resource')}/{row.get('resource_name', '—')} — {row.get('config_path', '')}"
                with st.expander(title, expanded=(idx == 0)):
                    st.markdown(_risk_badge(lvl), unsafe_allow_html=True)
                    ca, cb = st.columns(2)
                    with ca:
                        st.markdown(f"**{row.get('env_a', 'Env A')}:**")
                        va = row.get("value_env_a")
                        st.code(str(va) if pd.notna(va) else "— not set —", language="yaml")
                    with cb:
                        st.markdown(f"**{row.get('env_b', 'Env B')}:**")
                        vb = row.get("value_env_b")
                        st.code(str(vb) if pd.notna(vb) else "— not set —", language="yaml")
                    st.info(f"**Rationale:** {risk.get('why_it_matters', '')}")
                    st.caption(f"**Recommended Action:** {risk.get('recommended_remediation', '')}")


# ═════════════════════════════════════════════════════════════════════════════
# PAGE 3 — Intentional vs Accidental Classification
# ═════════════════════════════════════════════════════════════════════════════
elif page == "Intentional vs Accidental Classification":
    _page_header(
        "Annotation & Classification",
        "Annotation Workflow & Analysis",
        "Explore divergence annotations, label distributions, and reviewer agreement framework.",
    )

    df_prov = _read_csv_safe(AI_PROVISIONAL_PATH)
    if df_prov.empty:
        st.warning("Annotation dataset not found at `data/annotations/ai_provisional_labels.csv`.")
    else:
        # Annotation dataset overview
        st.subheader(f"Annotation Dataset Overview (n={len(df_prov):,})")
        st.caption("Demonstration dataset showing divergence annotations with provisional labels and confidence assessments.")
        
        # Key metrics
        metric_col1, metric_col2, metric_col3, metric_col4 = st.columns(4)
        lbl_counts = df_prov["provisional_label"].value_counts().to_dict()
        metric_col1.metric("Total Annotations", f"{len(df_prov):,}")
        metric_col2.metric("Annotation Categories", df_prov["category"].nunique())
        metric_col3.metric("Confident Labels (High)", lbl_counts.get("high", 0))
        metric_col4.metric("Repositories Covered", df_prov["config_path"].str.contains("/").sum())
        
        st.divider()
        
        # Label Distribution Analysis
        st.markdown("### Label Distribution")
        col_lbl1, col_lbl2 = st.columns(2)
        
        with col_lbl1:
            st.markdown("**Annotation Label Counts**")
            lbl_counts_sorted = df_prov["provisional_label"].value_counts().sort_values(ascending=True)
            fig_lbl = plt.figure(figsize=(5, 3))
            lbl_counts_sorted.plot(kind='barh', color=['#10B981', '#EF4444', '#F59E0B', '#8B5CF6'])
            plt.xlabel("Count")
            plt.tight_layout()
            st.pyplot(fig_lbl, use_container_width=True)
        
        with col_lbl2:
            st.markdown("**Label Distribution Summary**")
            lbl_summary = df_prov["provisional_label"].value_counts().to_frame("Count")
            lbl_summary["Percentage"] = (lbl_summary["Count"] / len(df_prov) * 100).round(1)
            st.dataframe(lbl_summary, use_container_width=True)
        
        st.divider()
        
        # Confidence Assessment
        st.markdown("### Confidence Assessment")
        col_conf1, col_conf2 = st.columns(2)
        
        with col_conf1:
            st.markdown("**Labeler Confidence Distribution**")
            conf_counts = df_prov["confidence"].value_counts()
            conf_counts = conf_counts.reindex(['high', 'medium', 'low'], fill_value=0)
            fig_conf = plt.figure(figsize=(5, 3))
            colors_conf = ['#10B981', '#F59E0B', '#EF4444']
            conf_counts.plot(kind='bar', color=colors_conf)
            plt.ylabel("Count")
            plt.xlabel("Confidence Level")
            plt.xticks(rotation=45)
            plt.tight_layout()
            st.pyplot(fig_conf, use_container_width=True)
        
        with col_conf2:
            st.markdown("**Confidence Breakdown**")
            conf_summary = df_prov["confidence"].value_counts().to_frame("Count")
            conf_summary["Percentage"] = (conf_summary["Count"] / len(df_prov) * 100).round(1)
            st.dataframe(conf_summary, use_container_width=True)
        
        st.divider()
        
        # Configuration categories
        st.markdown("### Configuration Categories in Annotations")
        cat_counts = df_prov["category"].value_counts().head(10)
        fig_cat = plt.figure(figsize=(10, 4))
        cat_counts.plot(kind='barh', color='#3B82F6')
        plt.xlabel("Count")
        plt.tight_layout()
        st.pyplot(fig_cat, use_container_width=True)
        
        st.divider()
        
        # Annotation Explorer
        st.markdown("### Annotation Explorer")
        st.caption("Browse, filter, and analyze individual divergence annotations.")
        
        f1, f2, f3 = st.columns(3)
        sel_lbl = f1.selectbox("Filter by Label", ["All"] + sorted(df_prov["provisional_label"].unique().tolist()), key="ann_lbl_f")
        sel_conf = f2.selectbox("Filter by Confidence", ["All"] + sorted(df_prov["confidence"].unique().tolist()), key="ann_conf_f")
        sel_cat = f3.selectbox("Filter by Category", ["All"] + sorted(df_prov["category"].unique().tolist()), key="ann_cat_f")

        ann_view = df_prov.copy()
        if sel_lbl != "All":
            ann_view = ann_view[ann_view["provisional_label"] == sel_lbl]
        if sel_conf != "All":
            ann_view = ann_view[ann_view["confidence"] == sel_conf]
        if sel_cat != "All":
            ann_view = ann_view[ann_view["category"] == sel_cat]

        st.caption(f"Showing {len(ann_view):,} of {len(df_prov):,} annotations matching filters")
        
        display_cols = [
            "config_path", "env_pair", "category", "diff_type",
            "provisional_label", "confidence", "rationale",
        ]
        st.dataframe(
            _arrow_safe_df(ann_view[display_cols]),
            use_container_width=True,
            hide_index=True,
            column_config={
                "provisional_label": st.column_config.TextColumn("Label", width=120),
                "confidence": st.column_config.TextColumn("Conf", width=80),
                "config_path": st.column_config.TextColumn("Config Path", width=150),
                "env_pair": st.column_config.TextColumn("Env Pair", width=150),
                "rationale": st.column_config.TextColumn("Rationale", width=300),
            }
        )
        
        st.divider()
        
        # Annotation Details
        st.markdown("### Sample Annotation Details")
        st.caption("Review selected annotations with full context, rationale, and evidence.")
        
        sample_indices = [0, len(df_prov)//3, 2*len(df_prov)//3, min(len(df_prov)-1, len(df_prov)//2)]
        sample_indices = sorted(list(set(sample_indices)))
        
        for idx in sample_indices:
            if idx < len(df_prov):
                row = df_prov.iloc[idx]
                with st.expander(f"Annotation #{idx+1}: {row['provisional_label']} ({row['confidence']})", expanded=False):
                    ec1, ec2 = st.columns(2)
                    
                    with ec1:
                        st.markdown("**Divergence Context**")
                        st.write(f"- **Configuration:** {row['config_path']}")
                        st.write(f"- **Environment Pair:** {row['env_pair']}")
                        st.write(f"- **Resource:** {row['resource_kind']}/{row['resource_name']}")
                        st.write(f"- **Difference Type:** {row['diff_type']}")
                        st.write(f"- **Category:** {row['category']}")
                    
                    with ec2:
                        st.markdown("**Annotation Assessment**")
                        st.write(f"- **Label:** {row['provisional_label']}")
                        st.write(f"- **Confidence:** {row['confidence']}")
                        st.write(f"- **Evidence Tier:** {row['evidence_tier']}")
                        va = row.get('value_env_a')
                        vb = row.get('value_env_b')
                        st.write(f"- **Value A:** {str(va)[:50] if pd.notna(va) else '(not set)'}")
                        st.write(f"- **Value B:** {str(vb)[:50] if pd.notna(vb) else '(not set)'}")
                    
                    st.markdown("**Annotation Rationale**")
                    st.write(row['rationale'])
                    
                    st.markdown("**Supporting Evidence**")
                    st.code(row['supporting_evidence'], language="text")
        
        st.divider()
        
        # Reviewer Agreement Workflow
        st.markdown("### Reviewer Agreement Workflow")
        st.caption("Framework for collecting and comparing human reviewer labels.")
        
        rq2 = load_json_safe(RESULTS_DIR / "rq2_classification.json") or {}
        agr = rq2.get("agreement_report", {})
        n_cases = agr.get("n_cases") or 0

        col_wf1, col_wf2 = st.columns(2)
        
        with col_wf1:
            st.markdown("**Current Status**")
            st.info(
                "**Human Review:** Pending\n\n"
                "Human reviewers will independently label the divergence annotations "
                "using the provided worksheets. Agreement metrics (Cohen's κ) will be "
                "computed once both reviewers complete their assessments."
            )
        
        with col_wf2:
            st.markdown("**Download Review Worksheets**")
            ws_files = [
                ("Reviewer A Worksheet", ANNOTATIONS_DIR / "reviewer_A_worksheet.csv"),
                ("Reviewer B Worksheet", ANNOTATIONS_DIR / "reviewer_B_worksheet.csv"),
            ]
            for ws_name, ws_path in ws_files:
                if ws_path.exists():
                    _csv_download_button(_read_csv_safe(ws_path), ws_name, ws_path.name, key=f"dl_{ws_path.name}")

        st.markdown("**Upload Completed Reviewer Assessments**")
        st.caption("After reviewers complete their labeling, upload their worksheets to compute agreement metrics.")
        
        with st.expander("Compute Agreement Metrics from Reviewer CSVs", expanded=False):
            st.caption(
                "Upload completed reviewer worksheets where the `label` column has been filled "
                "with assessments (`intentional`, `accidental`, `suspicious`)."
            )
            up_a, up_b = st.columns(2)
            fa = up_a.file_uploader("Reviewer A (Completed)", type=["csv"], key="rev_up_a")
            fb = up_b.file_uploader("Reviewer B (Completed)", type=["csv"], key="rev_up_b")
            
            if fa is not None and fb is not None:
                try:
                    df_fa = pd.read_csv(fa)
                    df_fb = pd.read_csv(fb)
                    
                    if "reviewer_id" not in df_fa.columns:
                        df_fa["reviewer_id"] = "Reviewer_A"
                    if "reviewer_id" not in df_fb.columns:
                        df_fb["reviewer_id"] = "Reviewer_B"
                    if "source_type" not in df_fa.columns:
                        df_fa["source_type"] = "human"
                    if "source_type" not in df_fb.columns:
                        df_fb["source_type"] = "human"
                    
                    reviewer_a_id = df_fa["reviewer_id"].iloc[0]
                    reviewer_b_id = df_fb["reviewer_id"].iloc[0]
                    combined = pd.concat([df_fa, df_fb], ignore_index=True)
                    
                    rep = compute_agreement_report(combined, reviewer_a_id, reviewer_b_id)
                    
                    if rep.get("status") == "pending_human_annotation":
                        st.warning(rep.get("error", "Human annotations not found."))
                    elif "kappa" in rep:
                        ka1, ka2, ka3 = st.columns(3)
                        ka1.metric("Cohen's κ", f"{rep['kappa']:.3f}")
                        ka2.metric("Raw Agreement", f"{rep['raw_agreement']:.1%}")
                        ka3.metric("Common Cases", f"{rep['n_cases']:,}")
                        
                        if rep.get("disagreement_details"):
                            st.subheader("Disagreement Summary")
                            st.caption(f"{len(rep['disagreement_details'])} disagreements found")
                            st.dataframe(
                                _arrow_safe_df(pd.DataFrame(rep["disagreement_details"])),
                                hide_index=True,
                                use_container_width=True
                            )
                    else:
                        st.error(rep.get("error", "Unexpected error"))
                except Exception as exc:
                    st.error(f"Error: {exc}")


# ═════════════════════════════════════════════════════════════════════════════
# PAGE 4 — Longitudinal Analysis
# ═════════════════════════════════════════════════════════════════════════════
elif page == "Longitudinal Analysis":
    _page_header(
        "Temporal Evolution",
        "Longitudinal Analysis",
        "Track how configuration divergences are introduced, modified, or resolved across Git snapshots.",
    )

    if df_div.empty or df_snaps.empty:
        st.warning("Snapshot history is not available for this run. Select a longitudinal run (e.g. `20261125T195415_924fed`).")
    else:
        sort_col = "commit_date" if "commit_date" in df_snaps.columns else "snapshot_month"
        snaps_sorted = df_snaps.sort_values(sort_col).reset_index(drop=True)
        snap_list = snaps_sorted["snapshot_id"].tolist()
        snap_labels = {
            str(r["snapshot_id"]): f"{r.get('snapshot_month', '')} · {str(r.get('commit_sha', ''))[:8]}"
            for _, r in snaps_sorted.iterrows()
        }

        tc1, tc2 = st.columns(2)
        base_snap = tc1.selectbox("Baseline Snapshot (T₁)", snap_list, index=0, format_func=lambda x: snap_labels.get(x, x), key=f"tm_t1_{selected_run}")
        target_snap = tc2.selectbox("Comparison Snapshot (T₂)", snap_list, index=len(snap_list) - 1, format_func=lambda x: snap_labels.get(x, x), key=f"tm_t2_{selected_run}")

        evo = replay_configuration_evolution(df_div, df_snaps, base_snap, target_snap)
        s = evo.get("summary", {})

        m1, m2, m3, m4, m5 = st.columns(5)
        m1.metric("T₁ Divergences", s.get("total_early", 0))
        m2.metric("T₂ Divergences", s.get("total_late", 0))
        m3.metric("Newly Introduced", s.get("new", 0))
        m4.metric("Resolved", s.get("resolved", 0))
        m5.metric("Persistent", s.get("persistent", 0))

        st.caption(f"Elapsed window: **{evo.get('elapsed_days', 0)} days** | Modified values: **{s.get('modified', 0)}**")

        t1, t2, t3, t4 = st.tabs(["Persistent", "Newly Introduced", "Resolved", "Commit Timeline"])
        with t1:
            pers = evo.get("persistent", [])
            if pers:
                p_df = pd.DataFrame(pers)
                cols = [c for c in ["config_path", "env_pair", "category", "resource_kind", "resource_name", "evidence_level"] if c in p_df.columns]
                st.dataframe(_arrow_safe_df(p_df[cols].head(150)), width="stretch", hide_index=True)
                _csv_download_button(p_df, "Export Persistent (CSV)", "persistent_divergences.csv", key="dl_tm_pers")
            else:
                st.info("No persistent divergences between selected snapshots.")
        with t2:
            intro = evo.get("newly_introduced", [])
            if intro:
                i_df = pd.DataFrame(intro)
                cols = [c for c in ["config_path", "env_pair", "category", "resource_kind", "value_env_a", "value_env_b"] if c in i_df.columns]
                st.dataframe(_arrow_safe_df(i_df[cols]), width="stretch", hide_index=True)
            else:
                st.info("No new divergences introduced between selected snapshots.")
        with t3:
            res = evo.get("resolved", [])
            if res:
                r_df = pd.DataFrame(res)
                st.dataframe(_arrow_safe_df(r_df), width="stretch", hide_index=True)
            else:
                st.info("Zero divergences resolved between selected snapshots (persistence reflects structural stability, not confirmed intentionality).")
        with t4:
            chain = get_commit_evolution_chain(df_snaps, df_maint)
            if chain:
                c_df = pd.DataFrame(chain)
                cols = [c for c in ["type", "date", "month", "commit_sha", "title", "category"] if c in c_df.columns]
                st.dataframe(_arrow_safe_df(c_df[cols].head(100)), width="stretch", hide_index=True)


# ═════════════════════════════════════════════════════════════════════════════
# PAGE 5 — Maintenance Impact Analysis
# ═════════════════════════════════════════════════════════════════════════════
elif page == "Maintenance Impact Analysis":
    _page_header(
        "Maintenance & Linkage",
        "Maintenance Impact Analysis",
        "Mined Git maintenance commits, deduplicated episodes, and temporal linkage to divergences.",
    )

    if df_maint.empty and df_link.empty:
        st.info("No maintenance event or linkage data found for this run. Select a longitudinal run (e.g. `20261125T195415_924fed`).")
    else:
        if not df_maint.empty:
            mc1, mc2, mc3 = st.columns(3)
            mc1.metric("Maintenance Commits", f"{len(df_maint):,}")
            n_eps = int(df_maint["episode_id"].nunique()) if "episode_id" in df_maint.columns else len(df_maint)
            mc2.metric("Deduplicated Episodes", f"{n_eps:,}")
            n_rew = int(df_maint["is_quick_rework"].sum()) if "is_quick_rework" in df_maint.columns else 0
            mc3.metric("Quick Rework (≤7d)", f"{n_rew:,}")

            if "category" in df_maint.columns:
                st.subheader("Maintenance Event Categories")
                mc = df_maint["category"].value_counts().reset_index()
                mc.columns = ["Category", "Count"]
                c_t, c_p = st.columns([1, 1.6])
                with c_t:
                    st.dataframe(mc, width="stretch", hide_index=True)
                with c_p:
                    fig_m, ax_m = plt.subplots(figsize=(7.5, max(2.6, len(mc) * 0.55)))
                    ax_m.barh(mc["Category"], mc["Count"], color="#0ea5e9", height=0.58)
                    ax_m.set_xlabel("Count")
                    ax_m.invert_yaxis()
                    _style_ax(ax_m)
                    plt.tight_layout()
                    st.pyplot(fig_m)
                    plt.close(fig_m)

            _csv_download_button(df_maint, "Download maintenance_events.csv", "maintenance_events.csv", key="dl_m_csv")

        if not df_link.empty and "linked_event_count" in df_link.columns:
            st.divider()
            st.subheader("Divergence-to-Maintenance Temporal Linkage")
            n_linked = int((df_link["linked_event_count"] > 0).sum())
            n_corr = int((df_link["linked_corrective_count"] > 0).sum()) if "linked_corrective_count" in df_link.columns else 0
            l1, l2, l3 = st.columns(3)
            l1.metric("Linked Observations", f"{n_linked:,}", delta=f"{(n_linked / len(df_link) * 100):.1f}%")
            l2.metric("Unlinked Observations", f"{len(df_link) - n_linked:,}")
            l3.metric("Linked to Corrective Fix", f"{n_corr:,}")

            if "linkage_confidence" in df_link.columns:
                lc = df_link["linkage_confidence"].value_counts().reset_index()
                lc.columns = ["Linkage Confidence", "Observations"]
                st.dataframe(lc, width="stretch", hide_index=True)


# ═════════════════════════════════════════════════════════════════════════════
# PAGE 6 — Statistical Results
# ═════════════════════════════════════════════════════════════════════════════
elif page == "Statistical Results":
    _page_header(
        "Empirical Inference",
        "Statistical Results",
        "Formal hypotheses (H1–H5), descriptive statistics, GLM count regressions, and survival analysis.",
    )
    st.warning(
        "**Exploratory Single-Cluster Results:** Primary cohort is `stefanprodan/podinfo` ($K=1$ cluster). "
        "Observational associations do not establish causation; human-dependent hypotheses remain `not_estimable`."
    )

    rq1 = load_json_safe(RESULTS_DIR / "rq1_descriptive.json") or {}
    rq3 = load_json_safe(RESULTS_DIR / "rq3_association.json") or {}
    rq4_surv = load_json_safe(RESULTS_DIR / "rq4_survival.json") or {}

    if not rq1 and not rq3 and not rq4_surv:
        st.info("No statistical results found in `data/results/`.")
    else:
        st.subheader("Hypothesis Status Summary (H1–H5)")
        inf_blk = rq3.get("inferential", {})
        h4_blk = rq3.get("h4_test", {})
        h5_blk = rq4_surv.get("H5", {})
        hyp_rows = [
            {"Hypothesis": "H1: Higher accidental-divergence density → more fix episodes", "RQ": "RQ3", "Status": inf_blk.get("H1", {}).get("status", "not_estimable"), "Reason": inf_blk.get("H1", {}).get("reason", "Requires L2 human labels")},
            {"Hypothesis": "H2: Increasing accidental divergence (Δ) → higher fix rate", "RQ": "RQ3", "Status": inf_blk.get("H2", {}).get("status", "not_estimable"), "Reason": inf_blk.get("H2", {}).get("reason", "Requires L2 human labels")},
            {"Hypothesis": "H3: Association varies across divergence categories", "RQ": "RQ3", "Status": inf_blk.get("H3", {}).get("status", "not_estimable"), "Reason": inf_blk.get("H3", {}).get("reason", "Requires multi-repo variance")},
            {"Hypothesis": "H4: Staging–Prod non-scaling divergences more accidental than Dev–Prod", "RQ": "RQ1/RQ2", "Status": h4_blk.get("status", "not_estimable"), "Reason": h4_blk.get("reason", "Requires L2 human labels")},
            {"Hypothesis": "H5: Accidental divergences resolved sooner than intentional", "RQ": "RQ4", "Status": h5_blk.get("status", rq4_surv.get("h5_status", "not_estimable")), "Reason": h5_blk.get("reason", "Requires resolution events & L2 labels")},
        ]
        st.dataframe(pd.DataFrame(hyp_rows), width="stretch", hide_index=True)

        if rq1.get("category_table"):
            st.divider()
            st.subheader("RQ1: Category Proportions & 95% Bootstrap CIs")
            cat_tbl = pd.DataFrame(rq1["category_table"]).reset_index().rename(columns={"index": "Category"})
            st.dataframe(_arrow_safe_df(cat_tbl), width="stretch", hide_index=True)

        if rq3.get("robustness"):
            st.divider()
            st.subheader("RQ3: Exploratory GLM Count Regressions")
            rob_rows = []
            for rb in rq3["robustness"]:
                pred = rb.get("predictor", "")
                pc = rb.get("coefficients", {}).get(pred, {})
                rob_rows.append({
                    "Check": rb.get("check_name", "—"),
                    "Model": rb.get("model_type", "—"),
                    "Predictor": pred,
                    "Outcome": rb.get("outcome", "—"),
                    "N": rb.get("n_observations", "—"),
                    "IRR": pc.get("irr", "—"),
                    "95% CI": f"[{pc.get('irr_ci_lower', '—')}, {pc.get('irr_ci_upper', '—')}]" if pc else "—",
                    "p-value": pc.get("p_value", "—"),
                    "AIC": rb.get("aic", "—"),
                })
            st.dataframe(_arrow_safe_df(pd.DataFrame(rob_rows)), width="stretch", hide_index=True)
            if rq3.get("scientific_note"):
                st.caption(rq3["scientific_note"])

        if rq4_surv:
            st.divider()
            st.subheader("RQ4: Survival Analysis (Time to Resolution)")
            s1, s2, s3 = st.columns(3)
            s1.metric("Tracked Lifecycles", rq4_surv.get("n_items", 0))
            s2.metric("Resolved Events", rq4_surv.get("n_resolved_events", 0))
            s3.metric("Right-Censored", rq4_surv.get("n_censored", 0))
            if rq4_surv.get("km_curve"):
                km_df = pd.DataFrame(rq4_surv["km_curve"])
                fig_km, ax_km = plt.subplots(figsize=(8.5, 3.0))
                ax_km.step(km_df["days"], km_df["survival_prob"], where="post", color="#0f766e", linewidth=2)
                ax_km.set_ylim(0, 1.08)
                ax_km.set_xlabel("Days Observed")
                ax_km.set_ylabel("S(t)")
                ax_km.set_title("Kaplan-Meier Survival Curve")
                _style_ax(ax_km)
                plt.tight_layout()
                st.pyplot(fig_km)
                plt.close(fig_km)
            if rq4_surv.get("scientific_note"):
                st.info(rq4_surv["scientific_note"])


# ═════════════════════════════════════════════════════════════════════════════
# PAGE 7 — Case Studies
# ═════════════════════════════════════════════════════════════════════════════
elif page == "Case Studies":
    _page_header(
        "Qualitative Evidence",
        "Case Studies",
        "Real repository examples illustrating why configuration divergences occur and their maintenance context.",
    )

    rq4_evo = load_json_safe(RESULTS_DIR / "rq4_evolution.json") or {}
    cs_list = case_studies_run or rq4_evo.get("case_studies", [])

    if not cs_list:
        st.info("No case studies found for this run. Select a longitudinal run (e.g. `20261125T195415_924fed`).")
    else:
        for cs in cs_list:
            with st.container(border=True):
                st.subheader(f"Repository: {cs.get('repo_id', 'Unknown')}")
                m1, m2, m3, m4 = st.columns(4)
                m1.metric("Snapshots", cs.get("n_snapshots", "—"))
                m2.metric("Divergence Observations", f"{cs.get('n_divergences', 0):,}")
                m3.metric("Maintenance Episodes", cs.get("maintenance_episodes", "—"))
                m4.metric("Corrective Events", cs.get("corrective_events", "—"))

                c1, c2 = st.columns(2)
                if cs.get("categories"):
                    with c1:
                        st.markdown("**Divergence Categories**")
                        st.dataframe(pd.DataFrame(list(cs["categories"].items()), columns=["Category", "Count"]), width="stretch", hide_index=True)
                if cs.get("env_pairs"):
                    with c2:
                        st.markdown("**Environment Pairs**")
                        st.dataframe(pd.DataFrame(list(cs["env_pairs"].items()), columns=["Environment Pair", "Count"]), width="stretch", hide_index=True)

                exemplars = cs.get("exemplar_divergences", [])
                if exemplars:
                    st.markdown("**Exemplar Divergences**")
                    ex_df = pd.DataFrame(exemplars)
                    cols = [c for c in ["env_pair", "config_path", "category", "research_category", "evidence_level", "heuristic_rationale"] if c in ex_df.columns]
                    st.dataframe(_arrow_safe_df(ex_df[cols]), width="stretch", hide_index=True)
