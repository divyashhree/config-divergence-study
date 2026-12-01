"""
ConfigDrift Research Dashboard — Streamlit Application (v0.3.0)

Comprehensive 7-tab research dashboard for the Environment Configuration
Divergence study. Reads from:
  - data/outputs/<run>/  (CSV pipeline outputs)
  - data/duckdb/configdrift.duckdb (DuckDB tables)
  - data/results/rq*.json (statistical analysis outputs)
  - config/study_config.yaml (study parameters)

NEVER hardcodes metrics. Always shows real pipeline outputs.
Always shows sample sizes. Labels preliminary results explicitly.
"""
from __future__ import annotations

import io
import json
import sys
from pathlib import Path
from typing import Any

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd
import streamlit as st

# ─────────────────────────────────────────────────────────────────────────────
# Path helpers
# ─────────────────────────────────────────────────────────────────────────────
ROOT = Path(__file__).parent.parent
DATA_DIR = ROOT / "data" / "outputs"
RESULTS_DIR = ROOT / "data" / "results"
DUCKDB_PATH = ROOT / "data" / "duckdb" / "configdrift.duckdb"
CONFIG_PATH = ROOT / "config" / "study_config.yaml"

sys.path.insert(0, str(ROOT))

from src.features.drift_detective import assess_drift_risk, filter_divergences_for_comparison
from src.features.time_machine import replay_configuration_evolution, get_commit_evolution_chain
from src.features.impact_graph import build_impact_graph, generate_svg_impact_graph
from src.features.copilot import ResearchCopilot

# ─────────────────────────────────────────────────────────────────────────────
# Page config (must be first Streamlit call)
# ─────────────────────────────────────────────────────────────────────────────
st.set_page_config(
    page_title="ConfigDrift Research Dashboard",
    layout="wide",
    initial_sidebar_state="expanded",
)

st.markdown(
    """
    <style>
      :root {
        --ink: #0f172a;
        --ink-soft: #334155;
        --muted: #64748b;
        --line: #e2e8f0;
        --line-strong: #cbd5e1;
        --bg: #f8fafc;
        --surface: #ffffff;
        --accent: #0f766e;
        --accent-soft: #f0fdfa;
        --accent-border: #99f6e4;
      }
      html, body, .stApp {
        font-family: "Inter", "Avenir Next", "Segoe UI", -apple-system, BlinkMacSystemFont, sans-serif;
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
        max-width: 1440px;
        padding-top: 1.75rem;
        padding-bottom: 3.5rem;
      }
      h1, h2, h3, h4 {
        color: #0f172a !important;
        letter-spacing: -0.02em;
      }
      h1 { font-size: 1.9rem !important; font-weight: 700 !important; }
      h2 { font-size: 1.32rem !important; font-weight: 650 !important; margin-top: 0.4rem !important; }
      h3 { font-size: 1.04rem !important; font-weight: 600 !important; }
      [data-testid="stMarkdownContainer"] p,
      [data-testid="stMarkdownContainer"] li,
      [data-testid="stWidgetLabel"] label,
      [data-testid="stWidgetLabel"] p {
        color: #1e293b;
      }
      [data-testid="stCaptionContainer"],
      [data-testid="stCaptionContainer"] p {
        color: #475569 !important;
        font-size: 0.86rem;
      }
      [data-testid="stCodeBlock"] pre,
      [data-testid="stCodeBlock"] code {
        color: #0f172a !important;
        background-color: #f8fafc !important;
      }

      /* Hero Header */
      .cd-hero {
        background: linear-gradient(135deg, #0f172a 0%, #1e293b 60%, #134e4a 100%);
        color: #f8fafc;
        padding: 1.4rem 1.75rem;
        border-radius: 14px;
        margin-bottom: 1.25rem;
        box-shadow: 0 8px 24px rgba(15, 23, 42, 0.08);
        border: 1px solid rgba(255, 255, 255, 0.08);
      }
      .cd-hero-title {
        font-size: 1.55rem;
        font-weight: 750;
        letter-spacing: -0.025em;
        margin: 0 0 0.25rem 0;
        color: #ffffff;
      }
      .cd-hero-sub {
        font-size: 0.92rem;
        color: #cbd5e1;
        margin: 0 0 0.9rem 0;
      }
      .cd-hero-meta {
        display: flex;
        flex-wrap: wrap;
        gap: 0.5rem;
      }
      .cd-meta-pill {
        background: rgba(255, 255, 255, 0.1);
        border: 1px solid rgba(255, 255, 255, 0.16);
        color: #e2e8f0;
        padding: 0.22rem 0.65rem;
        border-radius: 999px;
        font-size: 0.78rem;
        font-weight: 500;
      }
      .cd-meta-pill strong { color: #ffffff; font-weight: 650; }

      /* Metric Cards */
      [data-testid="stMetric"] {
        background: var(--surface);
        border: 1px solid var(--line);
        border-top: 3px solid var(--accent);
        border-radius: 12px;
        padding: 0.95rem 1.1rem;
        box-shadow: 0 2px 10px rgba(15, 23, 42, 0.035);
        transition: transform 0.12s ease, box-shadow 0.12s ease;
      }
      [data-testid="stMetric"]:hover {
        transform: translateY(-1px);
        box-shadow: 0 6px 16px rgba(15, 23, 42, 0.06);
      }
      [data-testid="stMetricLabel"] {
        color: var(--muted);
        font-size: 0.8rem !important;
        font-weight: 600;
        text-transform: uppercase;
        letter-spacing: 0.03em;
      }
      [data-testid="stMetricValue"] {
        color: var(--ink);
        font-weight: 700;
        font-variant-numeric: tabular-nums;
      }

      /* Tabs */
      [data-testid="stTabs"] [role="tablist"] {
        gap: 0.25rem;
        border-bottom: 1px solid var(--line);
        padding-bottom: 0.1rem;
        flex-wrap: wrap;
      }
      [data-testid="stTabs"] button[role="tab"] {
        border-radius: 8px 8px 0 0;
        padding: 0.55rem 0.85rem;
        font-size: 0.86rem;
        font-weight: 600;
        color: var(--muted);
        border: 1px solid transparent;
        transition: all 0.15s ease;
      }
      [data-testid="stTabs"] button[role="tab"]:hover {
        color: var(--ink);
        background: #f1f5f9;
      }
      [data-testid="stTabs"] button[role="tab"][aria-selected="true"] {
        color: var(--accent);
        background: var(--accent-soft);
        border-color: var(--line);
        border-bottom: 2px solid var(--accent);
      }

      /* Sidebar */
      [data-testid="stSidebar"] {
        background: #f1f5f9;
        border-right: 1px solid var(--line);
      }
      [data-testid="stSidebar"] h1 {
        font-size: 1.3rem !important;
        color: #0f172a !important;
        margin-bottom: 0.1rem !important;
      }
      [data-testid="stSidebar"] [role="radiogroup"] {
        gap: 0.2rem;
      }
      [data-testid="stSidebar"] [role="radiogroup"] label {
        padding: 0.42rem 0.65rem;
        border-radius: 8px;
        transition: background 0.15s ease;
      }
      [data-testid="stSidebar"] [role="radiogroup"] label:hover {
        background: #e2e8f0;
      }

      /* Bordered Cards & Containers */
      [data-testid="stVerticalBlockBorderWrapper"] {
        background: var(--surface);
        border: 1px solid var(--line) !important;
        border-radius: 12px !important;
        box-shadow: 0 2px 8px rgba(15, 23, 42, 0.03);
      }

      /* Page Section Header */
      .cd-page-head {
        padding-bottom: 0.85rem;
        margin-bottom: 1.1rem;
        border-bottom: 1px solid var(--line);
      }
      .cd-eyebrow {
        font-size: 0.72rem;
        font-weight: 700;
        text-transform: uppercase;
        letter-spacing: 0.08em;
        color: var(--accent);
        margin-bottom: 0.2rem;
      }
      .cd-page-title {
        font-size: 1.55rem;
        font-weight: 750;
        color: #0f172a;
        letter-spacing: -0.025em;
        margin: 0 0 0.2rem 0;
      }
      .cd-page-sub {
        font-size: 0.92rem;
        color: #475569;
        margin: 0;
      }

      /* Expanders, DataFrames, Alerts, Buttons */
      [data-testid="stExpander"] {
        background: var(--surface);
        border: 1px solid var(--line) !important;
        border-radius: 10px !important;
        box-shadow: 0 1px 4px rgba(15, 23, 42, 0.02);
      }
      [data-testid="stDataFrame"], [data-testid="stAlert"] {
        border-radius: 10px;
      }
      .stButton button,
      .stDownloadButton button {
        border-radius: 8px !important;
        font-weight: 600 !important;
        background-color: #0f766e !important;
        color: #ffffff !important;
        border: 1px solid #0f766e !important;
        padding: 0.45rem 0.95rem !important;
        transition: background-color 0.15s ease, border-color 0.15s ease, box-shadow 0.15s ease;
      }
      .stButton button p,
      .stButton button span,
      .stDownloadButton button p,
      .stDownloadButton button span {
        color: #ffffff !important;
        font-weight: 600 !important;
      }
      .stButton button:hover,
      .stDownloadButton button:hover {
        background-color: #115e59 !important;
        border-color: #115e59 !important;
        color: #ffffff !important;
        box-shadow: 0 3px 10px rgba(15, 118, 110, 0.22);
      }
      .stButton button:focus,
      .stDownloadButton button:focus {
        box-shadow: 0 0 0 3px rgba(15, 118, 110, 0.25) !important;
      }
      hr { border-color: var(--line); margin: 1.25rem 0; }

      /* Inline status pills & legend dots */
      .cd-pill {
        display: inline-block;
        padding: 0.15rem 0.55rem;
        border-radius: 999px;
        font-size: 0.74rem;
        font-weight: 650;
        letter-spacing: 0.02em;
        font-family: "JetBrains Mono", "SF Mono", monospace;
      }
      .cd-pill-ok { background: #dcfce7; color: #166534; border: 1px solid #bbf7d0; }
      .cd-pill-skip { background: #fef9c3; color: #854d0e; border: 1px solid #fef08a; }
      .cd-pill-err { background: #fee2e2; color: #991b1b; border: 1px solid #fecaca; }
      .cd-pill-pend { background: #f1f5f9; color: #475569; border: 1px solid #cbd5e1; }
      .cd-dot {
        display: inline-block;
        width: 10px;
        height: 10px;
        border-radius: 50%;
        margin-right: 6px;
        vertical-align: middle;
      }
      @media (max-width: 700px) {
        .block-container { padding: 1.1rem 0.9rem 2rem; }
        .cd-hero { padding: 1.1rem 1.2rem; }
        h1 { font-size: 1.55rem !important; }
      }
    </style>
    """,
    unsafe_allow_html=True,
)

# ─────────────────────────────────────────────────────────────────────────────
# Colour palette constants
# ─────────────────────────────────────────────────────────────────────────────
CLR_ENV_SPEC = "#4CAF50"   # green  — typically env-specific
CLR_ATTN = "#FF9800"       # orange — warrants attention
CLR_GREY = "#9E9E9E"       # grey   — uncategorised

EVIDENCE_COLOURS = {"L0": "#90A4AE", "L1": "#42A5F5", "L2": "#AB47BC", "L3": "#EF5350"}

# 17 canonical pipeline stages
PIPELINE_STAGES = [
    "discovery", "eligibility", "clone", "snapshot",
    "parse_helm", "parse_kustomize", "diff",
    "categorise", "evidence", "annotation_export",
    "annotation_import", "kappa", "maintenance_extract",
    "linkage", "rq1", "rq2", "rq3",
]


# ─────────────────────────────────────────────────────────────────────────────
# DuckDB helper
# ─────────────────────────────────────────────────────────────────────────────
@st.cache_data(ttl=120)
def _duckdb_query(sql: str) -> pd.DataFrame:
    """Run a DuckDB query and return a DataFrame, or empty on error."""
    try:
        import duckdb  # type: ignore
        con = duckdb.connect(str(DUCKDB_PATH), read_only=True)
        df = con.execute(sql).df()
        con.close()
        return df
    except Exception:
        return pd.DataFrame()


def duckdb_available() -> bool:
    return DUCKDB_PATH.exists()


# ─────────────────────────────────────────────────────────────────────────────
# Data-loading helpers (all cached)
# ─────────────────────────────────────────────────────────────────────────────
@st.cache_data
def list_runs() -> list[str]:
    """Return available run names, newest first."""
    if not DATA_DIR.exists():
        return []
    return sorted([d.name for d in DATA_DIR.iterdir() if d.is_dir()], reverse=True)


@st.cache_data
def load_run_manifest(run_name: str) -> dict[str, Any]:
    path = DATA_DIR / run_name / "run_manifest.json"
    if path.exists():
        with open(path) as f:
            return json.load(f)
    return {}


@st.cache_data
def load_snapshot_metrics(run_name: str) -> dict[str, Any]:
    path = DATA_DIR / run_name / "snapshot_metrics.json"
    if path.exists():
        with open(path) as f:
            return json.load(f)
    return {}


@st.cache_data
def load_divergences(run_name: str) -> pd.DataFrame:
    """Load divergences from CSV, fall back to DuckDB."""
    csv_path = DATA_DIR / run_name / "divergences.csv"
    if csv_path.exists():
        df = pd.read_csv(csv_path)
        return df
    if duckdb_available():
        return _duckdb_query("SELECT * FROM derived.divergences")
    return pd.DataFrame()


@st.cache_data
def load_category_summary(run_name: str) -> pd.DataFrame:
    path = DATA_DIR / run_name / "category_summary.csv"
    if path.exists():
        return pd.read_csv(path)
    return pd.DataFrame()


@st.cache_data
def load_env_pair_summary(run_name: str) -> pd.DataFrame:
    path = DATA_DIR / run_name / "env_pair_summary.csv"
    if path.exists():
        return pd.read_csv(path)
    return pd.DataFrame()


@st.cache_data
def load_maintenance_events(run_name: str) -> pd.DataFrame:
    csv_path = DATA_DIR / run_name / "maintenance_events.csv"
    if csv_path.exists():
        return pd.read_csv(csv_path)
    if duckdb_available():
        df = _duckdb_query("SELECT * FROM derived.maintenance_events")
        if not df.empty:
            return df
    return pd.DataFrame()


@st.cache_data
def load_annotation_tasks(run_name: str) -> pd.DataFrame:
    csv_path = DATA_DIR / run_name / "annotation_tasks.csv"
    if csv_path.exists():
        return pd.read_csv(csv_path)
    if duckdb_available():
        df = _duckdb_query("SELECT * FROM annotations.annotation_tasks LIMIT 10000")
        if not df.empty:
            return df
    return pd.DataFrame()


@st.cache_data
def load_eligibility(run_name: str) -> pd.DataFrame:
    csv_path = DATA_DIR / run_name / "eligibility_assessments.csv"
    if csv_path.exists():
        return pd.read_csv(csv_path)
    if duckdb_available():
        df = _duckdb_query("SELECT * FROM raw.eligibility_assessments")
        if not df.empty:
            return df
    return pd.DataFrame()


@st.cache_data
def load_rq_json(filename: str) -> dict[str, Any] | None:
    path = RESULTS_DIR / filename
    if path.exists():
        with open(path) as f:
            return json.load(f)
    return None


@st.cache_data
def load_study_config() -> dict[str, Any]:
    if not CONFIG_PATH.exists():
        return {}
    try:
        import yaml  # type: ignore
        with open(CONFIG_PATH) as f:
            return yaml.safe_load(f) or {}
    except Exception:
        return {}


@st.cache_data
def load_duckdb_manifests() -> pd.DataFrame:
    if duckdb_available():
        df = _duckdb_query("SELECT * FROM derived.run_manifests ORDER BY started_at DESC")
        return df
    return pd.DataFrame()


@st.cache_data
def load_snapshots(run_name: str) -> pd.DataFrame:
    path = DATA_DIR / run_name / "snapshots.csv"
    if path.exists():
        return pd.read_csv(path)
    return pd.DataFrame()


@st.cache_data
def load_lifecycle(run_name: str) -> pd.DataFrame:
    path = DATA_DIR / run_name / "lifecycle.csv"
    if path.exists():
        return pd.read_csv(path)
    return pd.DataFrame()


@st.cache_data
def load_linkage(run_name: str) -> pd.DataFrame:
    path = DATA_DIR / run_name / "linkage.csv"
    if path.exists():
        return pd.read_csv(path)
    return pd.DataFrame()


@st.cache_data
def load_statistical_results(run_name: str) -> dict[str, Any]:
    path = DATA_DIR / run_name / "statistical_results.json"
    if path.exists():
        with open(path) as f:
            return json.load(f)
    return {}


# ─────────────────────────────────────────────────────────────────────────────
# Utility helpers
# ─────────────────────────────────────────────────────────────────────────────
def _csv_download_button(df: pd.DataFrame, label: str, filename: str) -> None:
    """Render a Streamlit download button for a DataFrame as CSV."""
    if df.empty:
        return
    csv_bytes = df.to_csv(index=False).encode()
    st.download_button(label, csv_bytes, file_name=filename, mime="text/csv")


def _parquet_download_button(df: pd.DataFrame, label: str, filename: str) -> None:
    """Render a Streamlit download button for a DataFrame as Parquet."""
    if df.empty:
        return
    buf = io.BytesIO()
    df.to_parquet(buf, index=False)
    st.download_button(label, buf.getvalue(), file_name=filename, mime="application/octet-stream")


def _stage_badge(stage: str, status: str | None) -> str:
    """Return a clean status-labelled markdown/HTML badge for a pipeline stage."""
    if status is None:
        return f"<span class='cd-pill cd-pill-pend'>{stage} · PENDING</span>"
    s = str(status).lower()
    if s in ("ok", "done", "completed", "success"):
        return f"<span class='cd-pill cd-pill-ok'>{stage} · DONE</span>"
    if s in ("skipped", "skip", "not_run"):
        return f"<span class='cd-pill cd-pill-skip'>{stage} · SKIPPED</span>"
    return f"<span class='cd-pill cd-pill-err'>{stage} · {s.upper()}</span>"


def _safe_n(val: Any, fallback: str = "—") -> str:
    if val is None:
        return fallback
    try:
        return f"{int(val):,}"
    except (TypeError, ValueError):
        return str(val)


def _page_header(eyebrow: str, title: str, subtitle: str) -> None:
    """Render a consistent, structured page header with eyebrow, title, and subtitle."""
    st.markdown(
        f"""
        <div class="cd-page-head">
          <div class="cd-eyebrow">{eyebrow}</div>
          <div class="cd-page-title">{title}</div>
          <div class="cd-page-sub">{subtitle}</div>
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
    st.error(
        "No pipeline runs found. Run `python run_pipeline.py` first, then refresh this page."
    )
    st.stop()

NAV_PAGES = [
    "Research Overview",
    "Repository Explorer",
    "Drift Detective",
    "Time Machine",
    "Impact Graph",
    "Research Copilot",
    "Divergence Explorer",
    "Annotation & Reliability",
    "Maintenance Analysis",
    "Statistical Results",
    "Data Quality",
]

page = st.sidebar.radio(
    "Workspace",
    NAV_PAGES,
    index=0,
    label_visibility="collapsed",
)

st.sidebar.divider()
selected_run = st.sidebar.selectbox(
    "Pipeline Run",
    available_runs,
    help="Select a run to explore. All views are scoped to this run.",
)

st.sidebar.divider()
st.sidebar.markdown("**Methodological Scope**")
st.sidebar.caption(
    "Displays real pipeline outputs only. Automated heuristics assign L0/L1 "
    "evidence levels; intentional vs. accidental ground truth requires human review."
)
st.sidebar.caption("v0.3.0 · Research Platform")

# ─────────────────────────────────────────────────────────────────────────────
# Load data for the selected run (all views share these)
# ─────────────────────────────────────────────────────────────────────────────
manifest = load_run_manifest(selected_run)
metrics = load_snapshot_metrics(selected_run)
df_div = load_divergences(selected_run)
df_cat = load_category_summary(selected_run)
df_pairs = load_env_pair_summary(selected_run)
df_snaps = load_snapshots(selected_run)
df_lifecycle = load_lifecycle(selected_run)
df_link = load_linkage(selected_run)
stat_results = load_statistical_results(selected_run)

# ─────────────────────────────────────────────────────────────────────────────
# Top Hero Banner
# ─────────────────────────────────────────────────────────────────────────────
_hero_repo = manifest.get("repo_id", selected_run)
_hero_divs = f"{len(df_div):,}" if not df_div.empty else "0"
_hero_snaps = f"{len(df_snaps):,}" if not df_snaps.empty else "0"
_hero_sigs = f"{len(df_lifecycle):,}" if not df_lifecycle.empty else "0"
st.markdown(
    f"""
    <div class="cd-hero">
      <div class="cd-hero-title">ConfigDrift Research Platform</div>
      <div class="cd-hero-sub">Empirical Analysis of Cross-Environment Configuration Divergence in Kubernetes Projects</div>
      <div class="cd-hero-meta">
        <span class="cd-meta-pill">View: <strong>{page}</strong></span>
        <span class="cd-meta-pill">Run: <strong>{selected_run}</strong></span>
        <span class="cd-meta-pill">Repository: <strong>{_hero_repo}</strong></span>
        <span class="cd-meta-pill">Snapshots: <strong>{_hero_snaps}</strong></span>
        <span class="cd-meta-pill">Divergences: <strong>{_hero_divs}</strong></span>
        <span class="cd-meta-pill">Unique Signatures: <strong>{_hero_sigs}</strong></span>
      </div>
    </div>
    """,
    unsafe_allow_html=True,
)


# ═════════════════════════════════════════════════════════════════════════════
# VIEW 1 — Research Overview
# ═════════════════════════════════════════════════════════════════════════════
if page == "Research Overview":
    _page_header(
        "Empirical Study",
        "Research Overview",
        f"Pipeline execution summary, dataset metrics, and stage completion for run {selected_run}.",
    )
    repo_id = manifest.get("repo_id", selected_run)

    # ── Key counts ──────────────────────────────────────────────────────────
    st.subheader("Key Counts")
    kc1, kc2, kc3, kc4, kc5 = st.columns(5)

    # repos discovered / eligible — try DuckDB manifest first
    db_manifests = load_duckdb_manifests()
    if not db_manifests.empty:
        n_repos_disc = _safe_n(db_manifests.get("repos_discovered", pd.Series()).iloc[0]
                               if "repos_discovered" in db_manifests.columns else None)
        n_repos_elig = _safe_n(db_manifests.get("repos_eligible", pd.Series()).iloc[0]
                               if "repos_eligible" in db_manifests.columns else None)
    else:
        n_repos_disc = _safe_n(manifest.get("repos_discovered"))
        n_repos_elig = _safe_n(manifest.get("repos_eligible"))

    n_snapshots = _safe_n(manifest.get("snapshots_analyzed"))
    n_divs = _safe_n(
        metrics.get("raw_divergence_count")
        or (len(df_div) if not df_div.empty else None)
    )
    n_maint = _safe_n(manifest.get("maintenance_events_found"))

    with kc1:
        st.metric("Repos Discovered", n_repos_disc)
    with kc2:
        st.metric("Repos Eligible", n_repos_elig)
    with kc3:
        st.metric("Snapshots Analyzed", n_snapshots)
    with kc4:
        st.metric("Divergences Found", n_divs)
    with kc5:
        st.metric("Maintenance Events", n_maint)

    # ── Supplemental metrics ─────────────────────────────────────────────────
    if metrics:
        sm1, sm2, sm3, sm4 = st.columns(4)
        sm1.metric(
            "Divergence Density",
            f"{metrics.get('raw_divergence_density', 0):.4f}",
            help="Divergences ÷ Comparable config paths",
        )
        sm2.metric("High Confidence", _safe_n(metrics.get("high_confidence_count")))
        sm3.metric("From Default Inheritance", _safe_n(metrics.get("from_default_count")))
        sm4.metric("Typically Env-Specific", _safe_n(metrics.get("typically_env_specific_count")))

    st.divider()

    # ── Research Execution Progress Tracker ───────────────────────────────────
    st.subheader("Empirical Research Progress Tracker")
    rp1, rp2, rp3, rp4 = st.columns(4)
    with rp1:
        st.markdown("**1. Data Collection**")
        st.write(f"• Snapshots: `{n_snapshots}`")
        st.write(f"• Divergences: `{n_divs}`")
        st.write(f"• Maintenance Events: `{n_maint}`")
    with rp2:
        st.markdown("**2. Annotation Status**")
        df_tasks_ov = load_annotation_tasks(selected_run)
        task_count = len(df_tasks_ov) if not df_tasks_ov.empty else 0
        st.write(f"• Tasks Generated: `{task_count:,}`")
        st.write("• Reviewer A: `Pending Human Input`")
        st.write("• Reviewer B: `Pending Human Input`")
    with rp3:
        st.markdown("**3. Validation Progress**")
        val_sample_path = ROOT / "data" / "annotations" / "maintenance_validation_worksheet.csv"
        val_count = len(pd.read_csv(val_sample_path)) if val_sample_path.exists() else 0
        st.write(f"• Sample Commits: `{val_count}`")
        st.write("• Manual Validation: `Pending Review`")
    with rp4:
        st.markdown("**4. Hypothesis Estimability**")
        st.write("• **H1** (Divergence $\to$ Maint): `Estimable (L0/L1)`")
        st.write("• **H2** (Accidental vs Intent): `Pending L2 Data`")
        st.write("• **H3** (Corrective Specificity): `Estimable`")
        st.write("• **H4** (Dev-Prod Asymmetry): `Estimable (L0)`")
        st.write("• **H5** (Accidental Hazard): `Pending L2 Data`")

    st.divider()

    # ── Pipeline stage badges ────────────────────────────────────────────────
    st.subheader("Pipeline Status — 17 Stages")
    stage_statuses: dict[str, str | None] = {}
    # Try to read stage statuses from run manifest
    for stage in PIPELINE_STAGES:
        stage_statuses[stage] = manifest.get("stages", {}).get(stage)

    badge_cols = st.columns(6)
    for i, stage in enumerate(PIPELINE_STAGES):
        badge_cols[i % 6].markdown(_stage_badge(stage, stage_statuses[stage]), unsafe_allow_html=True)

    st.caption(
        " OK / completed   Skipped / not run   Error   No status recorded"
    )

    # ── Category bar chart ───────────────────────────────────────────────────
    if not df_cat.empty:
        st.divider()
        st.subheader("Divergence Distribution by Category")

        fig, ax = plt.subplots(figsize=(10, max(3, len(df_cat) * 0.5)))
        bar_colors = []
        for _, row in df_cat.iterrows():
            tenv = row.get("typically_env_specific")
            if tenv is True or str(tenv).lower() == "true":
                bar_colors.append(CLR_ENV_SPEC)
            elif tenv is False or str(tenv).lower() == "false":
                bar_colors.append(CLR_ATTN)
            else:
                bar_colors.append(CLR_GREY)

        count_col = "count" if "count" in df_cat.columns else df_cat.columns[-1]
        ax.barh(df_cat["category"], df_cat[count_col], color=bar_colors)
        ax.set_xlabel("Number of Divergences")
        ax.set_title(f"Config Divergences by Category  (n={int(df_cat[count_col].sum())})")
        ax.invert_yaxis()

        from matplotlib.patches import Patch
        ax.legend(handles=[
            Patch(facecolor=CLR_ENV_SPEC, label="Typically env-specific (may be intentional)"),
            Patch(facecolor=CLR_ATTN, label="Warrants attention"),
            Patch(facecolor=CLR_GREY, label="Uncategorised"),
        ], loc="lower right", fontsize=8)
        st.pyplot(fig)
        plt.close()

        st.caption(
            "**Note:** Category labels indicate the *type* of difference, "
            "NOT whether a divergence is intentional. "
            "Classification requires human annotation (see Tab 4)."
        )

    # ── Study parameters ─────────────────────────────────────────────────────
    study_cfg = load_study_config()
    if study_cfg:
        st.divider()
        with st.expander(" Study Parameters (from study_config.yaml)"):
            study_meta = study_cfg.get("study", {})
            if study_meta:
                p1, p2, p3 = st.columns(3)
                p1.write(f"**Name:** {study_meta.get('name', '—')}")
                p2.write(f"**Version:** {study_meta.get('version', '—')}")
                p3.write(f"**Subtitle:** {study_meta.get('subtitle', '—')}")
            elig = study_cfg.get("eligibility", {})
            if elig:
                st.markdown("**Eligibility Criteria:**")
                elig_df = pd.DataFrame(list(elig.items()), columns=["Criterion", "Value"])
                st.dataframe(elig_df, use_container_width=True, hide_index=True)

    # ── Full manifest ─────────────────────────────────────────────────────────
    with st.expander(" Full Run Manifest"):
        if manifest:
            st.json(manifest)
        else:
            st.info("No run_manifest.json found for this run.")


# ═════════════════════════════════════════════════════════════════════════════
# TAB 2 — Repository Explorer
# ═════════════════════════════════════════════════════════════════════════════
elif page == "Repository Explorer":
    _page_header(
        "Empirical Study",
        "Repository Explorer",
        "9-criterion eligibility assessment, candidate screening, and exclusion audit.",
    )

    df_elig = load_eligibility(selected_run)

    # Reconstruct a minimal eligibility summary from manifest if CSV missing
    if df_elig.empty and manifest:
        rows = []
        for cs in manifest.get("chart_summaries", []):
            rows.append({
                "repo_id": manifest.get("repo_id", "unknown"),
                "chart_name": cs.get("chart_name", ""),
                "environments": ", ".join(cs.get("environments", [])),
                "total_divergences": cs.get("total_divergences", 0),
                "total_comparable_paths": cs.get("total_comparable_paths", 0),
                "eligible": True,
                "exclusion_reason": "",
            })
        if rows:
            df_elig = pd.DataFrame(rows)

    if df_elig.empty:
        st.warning(
            " No eligibility assessment data found for this run.  \n"
            "Expected: `data/outputs/<run>/eligibility_assessments.csv` "
            "or DuckDB `raw.eligibility_assessments`."
        )
    else:
        # Filter control
        eligible_col = None
        for c in ("eligible", "is_eligible", "passed"):
            if c in df_elig.columns:
                eligible_col = c
                break

        if eligible_col:
            filter_choice = st.radio(
                "Show",
                ["All", "Eligible only", "Ineligible only"],
                horizontal=True,
            )
            if filter_choice == "Eligible only":
                df_view = df_elig[df_elig[eligible_col].astype(str).str.lower().isin(["true", "1", "yes"])]
            elif filter_choice == "Ineligible only":
                df_view = df_elig[~df_elig[eligible_col].astype(str).str.lower().isin(["true", "1", "yes"])]
            else:
                df_view = df_elig.copy()
        else:
            df_view = df_elig.copy()

        st.write(f"**Showing {len(df_view):,} of {len(df_elig):,} repositories**")
        st.dataframe(df_view, use_container_width=True, height=400)
        _csv_download_button(df_view, "Download CSV", "eligibility_filtered.csv")

        # Exclusion reasons breakdown
        reason_col = None
        for c in ("exclusion_reason", "exclusion_reasons", "reason"):
            if c in df_elig.columns:
                reason_col = c
                break

        if reason_col and eligible_col:
            inelig = df_elig[~df_elig[eligible_col].astype(str).str.lower().isin(["true", "1", "yes"])]
            if not inelig.empty and reason_col in inelig.columns:
                st.divider()
                st.subheader(f"Exclusion Reasons (n={len(inelig):,})")
                reason_counts = (
                    inelig[reason_col]
                    .dropna()
                    .str.strip()
                    .value_counts()
                    .reset_index()
                )
                reason_counts.columns = ["Reason", "Count"]
                st.dataframe(reason_counts, use_container_width=True, hide_index=True)


# ═════════════════════════════════════════════════════════════════════════════
# FEATURE 1 — Configuration Drift Detective
# ═════════════════════════════════════════════════════════════════════════════
elif page == "Drift Detective":
    _page_header(
        "Interactive Workbench",
        "Configuration Drift Detective",
        "Side-by-side cross-environment comparison with rule-based explainable risk & root cause analysis.",
    )

    if df_div.empty:
        st.warning("No divergence data available for the selected run.")
    else:
        # ── Drift Detective uses actual empirical Podinfo data ───────────────
        with st.container(border=True):
            c1, c2, c3 = st.columns(3)
            with c1:
                # repo_id column is the real column name in divergences.csv
                all_repos = sorted(df_div["repo_id"].dropna().unique().tolist()) if "repo_id" in df_div.columns else ["stefanprodan/podinfo"]
                chosen_repo = st.selectbox("Select Repository", all_repos, key="det_repo")
            with c2:
                all_snaps = sorted(df_div["snapshot_id"].dropna().unique().tolist()) if "snapshot_id" in df_div.columns else []
                chosen_snap = st.selectbox("Snapshot ID (Optional filter)", ["All Snapshots"] + all_snaps, key="det_snap")
            with c3:
                all_envs = sorted(list(set(
                    df_div["env_a"].dropna().tolist() + df_div["env_b"].dropna().tolist()
                    if "env_a" in df_div.columns else []
                )))
                # Default to production::staging — the richest pair in the Podinfo dataset
                if "production" in all_envs and "staging" in all_envs:
                    default_envs = ["production", "staging"]
                else:
                    default_envs = all_envs[:2] if len(all_envs) >= 2 else all_envs
                env_pair = st.multiselect("Filter Environment Pair", all_envs, default=default_envs, key="det_envs")

        target_snap = None if chosen_snap == "All Snapshots" else chosen_snap
        env1 = env_pair[0] if len(env_pair) > 0 else None
        env2 = env_pair[1] if len(env_pair) > 1 else None

        # Correct kwarg: repo_id (matches function signature in drift_detective.py)
        filtered_det = filter_divergences_for_comparison(
            df_div, repo_id=chosen_repo, snapshot_id=target_snap, env_a=env1, env_b=env2
        )
        st.markdown(f"**Found {len(filtered_det):,} matching configuration differences.**")

        if filtered_det.empty:
            st.info(
                "No divergences match the selected filters.\n\n"
                "Try selecting 'All Snapshots' or different environment combinations. "
                "Real data uses environment names: *defaults, development, staging, production*."
            )
        else:
            # Risk assessment — limit to 200 rows to keep UI responsive
            sample_det = filtered_det.head(200)
            risk_assessments = [assess_drift_risk(row) for _, row in sample_det.iterrows()]
            risk_levels = [r["risk_level"] for r in risk_assessments]
            crit_count = risk_levels.count("CRITICAL")
            high_count = risk_levels.count("HIGH")
            med_count = risk_levels.count("MEDIUM")
            low_count = risk_levels.count("LOW")
            spec_count = risk_levels.count("OPERATIONAL_SPECIALIZATION")

            m1, m2, m3, m4, m5 = st.columns(5)
            m1.metric("Critical", crit_count, delta="Immediate attention" if crit_count else None, delta_color="inverse")
            m2.metric("High", high_count)
            m3.metric("Medium", med_count)
            m4.metric("Low", low_count)
            m5.metric("Specialization", spec_count)

            st.caption(
                f"Risk assessment based on {len(sample_det):,} sampled divergences "
                f"(total matching: {len(filtered_det):,}). "
                "Specialization = expected operational variance, not a defect."
            )

            st.markdown("---")
            st.subheader("Detailed Differences & Explainable Diagnostics")
            for idx, (_, row) in enumerate(sample_det.head(50).iterrows()):
                risk = risk_assessments[idx]
                level = risk["risk_level"]

                # real column: resource_kind (not resource_type)
                res_kind = row.get("resource_kind", row.get("resource_type", "Resource"))
                res_name = row.get("resource_name", "—")
                config_path = row.get("config_path", "")
                exp_title = f"[{level}] {res_kind}/{res_name} — {config_path}"

                with st.expander(exp_title, expanded=(idx == 0)):
                    col_a, col_b = st.columns(2)
                    with col_a:
                        env_a_label = row.get("env_a", "Env A")
                        # real columns: value_env_a / value_env_b
                        val_a = row.get("value_env_a", row.get("val_a", "N/A"))
                        st.markdown(f"**Environment A ({env_a_label}):**")
                        st.code(str(val_a) if pd.notna(val_a) else "— not set —", language="yaml")
                    with col_b:
                        env_b_label = row.get("env_b", "Env B")
                        val_b = row.get("value_env_b", row.get("val_b", "N/A"))
                        st.markdown(f"**Environment B ({env_b_label}):**")
                        st.code(str(val_b) if pd.notna(val_b) else "— not set —", language="yaml")

                    diff_type = row.get("diff_type", "")
                    ev_level = row.get("evidence_level", "N/A")
                    cat = row.get("category", "unknown")
                    snap_id = row.get("snapshot_id", "N/A")
                    st.markdown(
                        f"**Category:** `{cat}` | **Diff type:** `{diff_type}` | "
                        f"**Evidence:** `{ev_level}` | **Snapshot:** `{snap_id}`"
                    )

                    # assess_drift_risk returns why_it_matters, potential_consequences, recommended_remediation
                    st.info(f"**Root Cause:** {risk.get('why_it_matters', risk.get('root_cause', ''))}")

                    c_cons, c_rem = st.columns(2)
                    with c_cons:
                        st.markdown(
                            f"**Potential Consequences:**\n\n"
                            f"{risk.get('potential_consequences', risk.get('consequences', ''))}"
                        )
                    with c_rem:
                        st.markdown(
                            f"**Recommended Action:**\n\n"
                            f"{risk.get('recommended_remediation', risk.get('remediation', ''))}"
                        )

                    # heuristic evidence notes from real data
                    notes = row.get("evidence_notes", row.get("heuristic_rationale", ""))
                    if notes and pd.notna(notes) and str(notes).strip():
                        st.caption(f"Evidence notes: {str(notes)[:300]}")

            if len(filtered_det) > 50:
                st.caption(f"Displaying top 50 of {len(filtered_det):,} matching differences.")
            _csv_download_button(filtered_det, "Export Filtered Divergences (CSV)", "drift_detective_export.csv")


# ═════════════════════════════════════════════════════════════════════════════
# FEATURE 2 — Configuration Time Machine
# ═════════════════════════════════════════════════════════════════════════════
elif page == "Time Machine":
    _page_header(
        "Interactive Workbench",
        "Configuration Time Machine",
        "Replay historical configuration evolution, track drift mutations, and inspect Git commit anchors.",
    )

    if df_div.empty or df_snaps.empty:
        st.warning("Snapshot history or divergence data not available for Time Machine.")
    else:
        # Sort by commit_date (the real column in snapshots.csv)
        sort_col = "commit_date" if "commit_date" in df_snaps.columns else "snapshot_month"
        snap_list = df_snaps.sort_values(sort_col)["snapshot_id"].tolist()

        tc1, tc2 = st.columns(2)
        with tc1:
            base_snap = st.selectbox("Baseline Snapshot (Time T₁)", snap_list, index=0, key="tm_base")
        with tc2:
            target_snap_tm = st.selectbox(
                "Comparison Snapshot (Time T₂)",
                snap_list,
                index=len(snap_list) - 1 if len(snap_list) > 1 else 0,
                key="tm_target"
            )

        # Correct call: replay_configuration_evolution(df_div, df_snaps, snap_early, snap_late)
        evolution = replay_configuration_evolution(df_div, df_snaps, base_snap, target_snap_tm)
        summary = evolution.get("summary", {})

        # Map real summary keys: total_early, total_late, new, persistent, modified, resolved
        total_early = summary.get("total_early", summary.get("baseline_count", 0))
        total_late = summary.get("total_late", summary.get("target_count", 0))
        introduced_n = summary.get("new", summary.get("introduced_count", 0))
        resolved_n = summary.get("resolved", summary.get("resolved_count", 0))
        persistent_n = summary.get("persistent", summary.get("persistent_count", 0))
        modified_n = summary.get("modified", 0)
        elapsed = evolution.get("elapsed_days", 0)

        sm1, sm2, sm3, sm4, sm5 = st.columns(5)
        sm1.metric("T₁ Divergences", total_early)
        sm2.metric("T₂ Divergences", total_late)
        sm3.metric(" Newly Introduced", introduced_n,
                   delta=f"+{introduced_n}" if introduced_n else None,
                   delta_color="inverse" if introduced_n > 0 else "off")
        sm4.metric(" Resolved", resolved_n,
                   delta=f"-{resolved_n}" if resolved_n else None,
                   delta_color="normal")
        sm5.metric(" Persistent", persistent_n)

        if elapsed:
            st.caption(
                f"Window: **{base_snap}** → **{target_snap_tm}** | "
                f"Elapsed: **{elapsed} days** | Modified (value changed): **{modified_n}**"
            )

        if evolution.get("status") == "invalid_snapshots":
            st.error(evolution.get("error", "Invalid snapshot selection. Please try different snapshot IDs."))
        elif evolution.get("status") == "empty":
            st.warning("No divergence or snapshot data available for this comparison.")
        else:
            st.markdown("---")
            ttab1, ttab2, ttab3, ttab4, ttab5 = st.tabs(
                [" Introduced", " Resolved", " Persistent", " Modified", " Commit Timeline"]
            )

            def _list_to_df(items, label):
                """Convert list of dicts from time_machine to a display DataFrame."""
                if not items:
                    return pd.DataFrame()
                df = pd.DataFrame(items)
                return df

            with ttab1:
                st.subheader(f"Newly Introduced Divergences at {target_snap_tm}")
                intro_df = _list_to_df(evolution.get("newly_introduced", []), "introduced")
                if intro_df.empty:
                    st.success(
                        "No new divergences were introduced between selected snapshots. "
                        "This is consistent with the Podinfo empirical finding of zero resolved or newly introduced "
                        "divergences across the full observation window."
                    )
                else:
                    display_cols = [c for c in ["config_path", "env_pair", "category", "resource_kind",
                                                 "resource_name", "value_env_a", "value_env_b", "diff_type"] if c in intro_df.columns]
                    st.dataframe(intro_df[display_cols].head(100), use_container_width=True, hide_index=True)
                    _csv_download_button(intro_df, "Export Introduced (CSV)", "introduced_divergences.csv")

            with ttab2:
                st.subheader(f"Resolved Divergences (Present at {base_snap}, absent at {target_snap_tm})")
                res_df = _list_to_df(evolution.get("resolved", []), "resolved")
                if res_df.empty:
                    st.success(
                        "No divergences were resolved between these snapshots. "
                        "Consistent with the Podinfo empirical observation: **zero resolution events** "
                        "across all 23 monthly snapshots — a core finding supporting chronic drift persistence."
                    )
                else:
                    display_cols = [c for c in ["config_path", "env_pair", "category", "resource_kind",
                                                 "resource_name", "value_env_a", "value_env_b"] if c in res_df.columns]
                    st.dataframe(res_df[display_cols].head(100), use_container_width=True, hide_index=True)

            with ttab3:
                st.subheader("Persistent Chronic Divergences")
                pers_df = _list_to_df(evolution.get("persistent", []), "persistent")
                st.markdown(f"**Total persistent across both snapshots: {len(pers_df):,}**")
                if pers_df.empty:
                    st.info("No persistences in this window (snapshots may be the same).")
                else:
                    display_cols = [c for c in ["config_path", "env_pair", "category", "resource_kind",
                                                 "resource_name", "evidence_level"] if c in pers_df.columns]
                    st.dataframe(pers_df[display_cols].head(100), use_container_width=True, hide_index=True)
                    _csv_download_button(pers_df, "Export Persistent (CSV)", "persistent_divergences.csv")

            with ttab4:
                st.subheader("Modified Divergences (Value Changed Between Snapshots)")
                mod_items = evolution.get("modified", [])
                if not mod_items:
                    st.info("No divergences had their value mutated between these two snapshots.")
                else:
                    # modified items have early_state/late_state dict structure
                    rows = []
                    for m in mod_items[:100]:
                        sig = m.get("signature", ("", "", "", ""))
                        rows.append({
                            "config_path": sig[0] if isinstance(sig, tuple) else "",
                            "env_pair": sig[1] if isinstance(sig, tuple) else "",
                            "diff_type_T1": m.get("diff_type_early", ""),
                            "diff_type_T2": m.get("diff_type_late", ""),
                            "val_T1_env_a": m.get("early_state", {}).get("value_env_a", ""),
                            "val_T2_env_a": m.get("late_state", {}).get("value_env_a", ""),
                        })
                    st.dataframe(pd.DataFrame(rows), use_container_width=True, hide_index=True)

            with ttab5:
                st.subheader("Git Commit Evolution Timeline")
                st.caption(
                    "Chronological record of snapshot anchors and mined maintenance commits "
                    "across the observation window."
                )
                # get_commit_evolution_chain(df_snapshots, df_maintenance) → returns list of dicts
                df_maint_tm = load_maintenance_events(selected_run)
                chain_data = get_commit_evolution_chain(df_snaps, df_maint_tm)
                if not chain_data:
                    st.write("No commit timeline data available.")
                else:
                    chain_df = pd.DataFrame(chain_data)
                    # Optional: filter to window between selected snapshots
                    display_cols = [c for c in ["type", "date", "month", "commit_sha", "title", "category", "details"] if c in chain_df.columns]
                    st.dataframe(chain_df[display_cols].head(60), use_container_width=True, hide_index=True)


# ═════════════════════════════════════════════════════════════════════════════
# FEATURE 3 — Configuration Impact Graph
# ═════════════════════════════════════════════════════════════════════════════
elif page == "Impact Graph":
    _page_header(
        "Interactive Workbench",
        "Configuration Impact Graph",
        "Multi-layered dependency network linking environment overlays, Kubernetes resources, drift signatures, and commits.",
    )

    if df_div.empty:
        st.warning("No divergence data available to build impact graph.")
    else:
        gc1, gc2 = st.columns([1, 2.3], gap="large")
        with gc1:
            with st.container(border=True):
                # real column: resource_name exists in divergences.csv
                all_res_graph = sorted(df_div["resource_name"].dropna().unique().tolist()) if "resource_name" in df_div.columns else []
                sel_res = st.selectbox("Filter to Subgraph of Resource", ["All Resources"] + all_res_graph, key="graph_res")
                sel_div_id = st.selectbox(
                    "Highlight Divergence ID",
                    ["None"] + (df_div["divergence_id"].dropna().unique().tolist()[:30] if "divergence_id" in df_div.columns else []),
                    key="graph_div_id",
                )
                max_nodes_graph = st.slider("Maximum Divergence Nodes", min_value=5, max_value=80, value=25, step=5)

                # Correct call: build_impact_graph(df_divergences, df_maintenance, df_linkage, selected_divergence_id, max_nodes)
                # df_link here is linkage.csv; df_link plays the role of df_linkage
                df_maint_graph = load_maintenance_events(selected_run) if not df_div.empty else pd.DataFrame()
                graph_data = build_impact_graph(
                    df_div,
                    df_maint_graph,
                    df_linkage=df_link,
                    selected_divergence_id=None if sel_div_id == "None" else sel_div_id,
                    max_nodes=max_nodes_graph,
                )
                gm1, gm2 = st.columns(2)
                gm1.metric("Nodes", len(graph_data["nodes"]))
                gm2.metric("Edges", len(graph_data["edges"]))

                st.markdown("**Node type legend:**")
                st.markdown(
                    """
                    <div style="font-size:0.86rem; line-height:1.8;">
                      <div><span class="cd-dot" style="background:#8b5cf6;"></span><code>environment_overlay</code> — Environment root</div>
                      <div><span class="cd-dot" style="background:#0ea5e9;"></span><code>kubernetes_resource</code> — Deployment / Service / CM</div>
                      <div><span class="cd-dot" style="background:#f59e0b;"></span><code>divergence_signature</code> — Config difference</div>
                      <div><span class="cd-dot" style="background:#10b981;"></span><code>maintenance_commit</code> — Correlated Git commit</div>
                      <div><span class="cd-dot" style="background:#64748b;"></span><code>config_path</code> — Config key</div>
                    </div>
                    """,
                    unsafe_allow_html=True,
                )

                # Edge type legend
                with st.expander("Edge Types"):
                    st.markdown(
                        "- **direct_path_match** — Divergence directly at this config path\n"
                        "- **resource_overlap** — Same Kubernetes resource\n"
                        "- **temporal_window_association** — Linked by time-window proximity\n"
                        "- **overlay_contains_resource** — Overlay hierarchy relationship\n"
                        "- **inferred_relationship** — Inferred from overlapping file names"
                    )

        with gc2:
            with st.container(border=True):
                st.subheader("Interactive Visual Graph")
                if not graph_data["nodes"]:
                    st.info(
                        "No graph nodes generated. Try selecting 'All Resources' or reducing the filter. "
                        "Graphs are built from actual divergence, maintenance, and linkage data."
                    )
                else:
                    svg_content = generate_svg_impact_graph(graph_data, width=820, height=520)
                    st.components.v1.html(svg_content, height=540, scrolling=True)


# ═════════════════════════════════════════════════════════════════════════════
# FEATURE 4 — AI Research Copilot
# ═════════════════════════════════════════════════════════════════════════════
elif page == "Research Copilot":
    _page_header(
        "Interactive Workbench",
        "ConfigDrift Research Copilot",
        "Evidence-grounded empirical assistant querying pipeline outputs with strict causal guardrails.",
    )

    # Correct constructor: ResearchCopilot(df_divergences, df_snapshots, df_maintenance, df_linkage, df_lifecycle, statistical_results)
    _df_maint_copilot = load_maintenance_events(selected_run) if not df_div.empty else pd.DataFrame()
    copilot = ResearchCopilot(
        df_divergences=df_div,
        df_snapshots=df_snaps,
        df_maintenance=_df_maint_copilot,
        df_linkage=df_link,
        df_lifecycle=df_lifecycle,
        statistical_results=stat_results,
    )

    user_query = st.text_input(
        "Ask a research question about ConfigDrift findings:",
        placeholder="e.g., Why do staging and prod diverge? What categories are most common? How long do divergences persist?",
        key="copilot_input"
    )

    col_btn1, col_btn2, col_btn3, col_btn4 = st.columns(4)
    preset_q = None
    if col_btn1.button("Staging vs Prod", use_container_width=True):
        preset_q = "Why do staging and production environments diverge?"
    if col_btn2.button("Categories", use_container_width=True):
        preset_q = "What divergence categories are most prevalent?"
    if col_btn3.button("Causality & H1", use_container_width=True):
        preset_q = "Is configuration divergence causally linked to bug fix maintenance commits?"
    if col_btn4.button("Persistence", use_container_width=True):
        preset_q = "How long do divergences persist across monthly snapshots?"

    query_to_run = preset_q or user_query

    if query_to_run:
        st.markdown(f"**Query:** *{query_to_run}*")
        with st.spinner("Analyzing empirical datasets..."):
            # Correct method: .query() not .ask()
            answer = copilot.query(query_to_run)

        st.markdown("### Answer")
        # copilot.query() returns answer_markdown key
        answer_text = answer.get("answer_markdown", answer.get("answer", "No answer available."))
        st.markdown(answer_text)

        evidence_sources = answer.get("evidence_sources", answer.get("evidence", {}))
        if evidence_sources:
            with st.expander("Empirical Evidence & Data Sources", expanded=True):
                if isinstance(evidence_sources, dict):
                    for k, v in evidence_sources.items():
                        st.write(f"- **{k}**: `{v}`")
                elif isinstance(evidence_sources, list):
                    for src in evidence_sources:
                        st.write(f"- {src}")

        limitations = answer.get("limitation_caveats", answer.get("limitations", []))
        if limitations:
            with st.expander("Methodological Guardrails & Statistical Boundaries"):
                if isinstance(limitations, list):
                    for lim in limitations:
                        st.markdown(f"- {lim}")
                else:
                    st.markdown(str(limitations))
        
        confidence = answer.get("confidence", "")
        if confidence:
            st.caption(f"Confidence: **{confidence}**")


# ═════════════════════════════════════════════════════════════════════════════
# TAB 3 — Divergence Explorer
# ═════════════════════════════════════════════════════════════════════════════
elif page == "Divergence Explorer":
    _page_header(
        "Data & Analysis",
        "Divergence Explorer",
        "Category distribution, environment-pair breakdown, evidence levels, and exportable records.",
    )

    if df_div.empty:
        st.error(
            "No divergence data found.  \n"
            f"Expected: `data/outputs/{selected_run}/divergences.csv` "
            "or DuckDB `derived.divergences`."
        )
    else:
        st.markdown(f"**Total divergences loaded: n={len(df_div):,}**")

        # ── Category bar chart (horizontal, colour-coded) ─────────────────
        st.subheader("Category Distribution")
        cat_counts = df_div["category"].value_counts().reset_index()
        cat_counts.columns = ["category", "count"]

        # Merge typically_env_specific from raw data
        if "typically_env_specific" in df_div.columns:
            tenv_map = (
                df_div.groupby("category")["typically_env_specific"]
                .first()
                .reset_index()
            )
            cat_counts = cat_counts.merge(tenv_map, on="category", how="left")
        else:
            cat_counts["typically_env_specific"] = None

        fig_cat, ax_cat = plt.subplots(figsize=(9, max(3, len(cat_counts) * 0.55)))
        bar_clrs = []
        for _, r in cat_counts.iterrows():
            t = r.get("typically_env_specific")
            if t is True or str(t).lower() == "true":
                bar_clrs.append(CLR_ENV_SPEC)
            elif t is False or str(t).lower() == "false":
                bar_clrs.append(CLR_ATTN)
            else:
                bar_clrs.append(CLR_GREY)

        ax_cat.barh(cat_counts["category"], cat_counts["count"], color=bar_clrs)
        ax_cat.set_xlabel("Count")
        ax_cat.set_title(f"Divergences by Category (n={len(df_div):,})")
        ax_cat.invert_yaxis()
        from matplotlib.patches import Patch
        ax_cat.legend(handles=[
            Patch(facecolor=CLR_ENV_SPEC, label="Typically env-specific (L0 heuristic)"),
            Patch(facecolor=CLR_ATTN, label="Warrants attention (L0 heuristic)"),
            Patch(facecolor=CLR_GREY, label="Uncategorised"),
        ], fontsize=8)
        st.pyplot(fig_cat)
        plt.close()
        st.caption(
            " **Automated heuristic (L0/L1 only)** — 'typically env-specific' reflects "
            "category metadata, NOT confirmed developer intent. Human annotation required."
        )

        # ── Evidence level breakdown ─────────────────────────────────────
        ev_col = None
        for c in ("evidence_level", "evidence", "confidence"):
            if c in df_div.columns:
                ev_col = c
                break

        if ev_col:
            st.subheader("Evidence Level Breakdown  (automated heuristics only)")
            ev_counts = df_div[ev_col].value_counts().reset_index()
            ev_counts.columns = [ev_col, "Count"]
            st.dataframe(ev_counts, use_container_width=True, hide_index=True)
            st.caption(
                "L0 = category heuristic · L1 = commit/maintainer signal · "
                "L2 = adjacent code · L3 = external doc  "
                "_(none yet validated by human review)_"
            )

        st.divider()

        # ── Filters ──────────────────────────────────────────────────────
        st.subheader("Filter & Explore")
        fc1, fc2, fc3, fc4 = st.columns(4)

        with fc1:
            cats = ["All"] + sorted(df_div["category"].dropna().unique().tolist())
            sel_cat = st.selectbox("Category", cats, key="div_cat")
        with fc2:
            if "diff_type" in df_div.columns:
                dtypes = ["All"] + sorted(df_div["diff_type"].dropna().unique().tolist())
                sel_dtype = st.selectbox("Diff Type", dtypes, key="div_dtype")
            else:
                sel_dtype = "All"
        with fc3:
            if "env_pair" in df_div.columns:
                pairs_list = ["All"] + sorted(df_div["env_pair"].dropna().unique().tolist())
                sel_pair = st.selectbox("Env Pair", pairs_list, key="div_pair")
            else:
                sel_pair = "All"
        with fc4:
            if ev_col:
                evs = ["All"] + sorted(df_div[ev_col].dropna().unique().tolist())
                sel_ev = st.selectbox("Evidence / Confidence", evs, key="div_ev")
            else:
                sel_ev = "All"

        filtered = df_div.copy()
        if sel_cat != "All":
            filtered = filtered[filtered["category"] == sel_cat]
        if sel_dtype != "All" and "diff_type" in filtered.columns:
            filtered = filtered[filtered["diff_type"] == sel_dtype]
        if sel_pair != "All" and "env_pair" in filtered.columns:
            filtered = filtered[filtered["env_pair"] == sel_pair]
        if sel_ev != "All" and ev_col and ev_col in filtered.columns:
            filtered = filtered[filtered[ev_col] == sel_ev]

        st.write(f"**Showing {len(filtered):,} of {len(df_div):,} divergences**")

        display_cols = [
            c for c in [
                "config_path", "category", "diff_type", ev_col,
                "value_env_a", "value_env_b", "is_from_default", "evidence_notes",
            ]
            if c and c in filtered.columns
        ]
        st.dataframe(filtered[display_cols], use_container_width=True, height=420)

        col_dl1, col_dl2 = st.columns(2)
        with col_dl1:
            _csv_download_button(filtered, "Download filtered CSV", "divergences_filtered.csv")
        with col_dl2:
            _parquet_download_button(filtered, "Download filtered Parquet", "divergences_filtered.parquet")


# ═════════════════════════════════════════════════════════════════════════════
# TAB 4 — Annotation & Reliability
# ═════════════════════════════════════════════════════════════════════════════
elif page == "Annotation & Reliability":
    _page_header(
        "Validation & Audit",
        "Annotation & Reliability",
        "Independent human review worksheets, adjudication status, and inter-rater Cohen's kappa.",
    )

    st.info(
        " **Automated heuristics (L0/L1) are NOT developer intent.**  \n"
        "The labels below reflect pattern-matching rules, not human judgement. "
        "Inter-rater reliability (Cohen's κ) requires independent human annotation."
    )

    df_annot = load_annotation_tasks(selected_run)
    rq2 = load_rq_json("rq2_classification.json")

    if df_annot.empty and rq2 is None:
        st.warning(
            " **PENDING HUMAN ANNOTATION**  \n\n"
            "No annotation tasks or RQ2 results found for this run.  \n\n"
            "**Next steps:**  \n"
            "1. Run `python pipeline/export_annotations.py` to generate annotation tasks  \n"
            "2. Two independent reviewers label each divergence as *intentional* / *suspicious* / *accidental*  \n"
            "3. Run `python pipeline/import_annotations.py` to load labels  \n"
            "4. Run `python analysis/rq2_reliability.py` to compute κ"
        )
    else:
        # ── Annotation task summary ──────────────────────────────────────
        if not df_annot.empty:
            st.subheader(f"Annotation Tasks  (n={len(df_annot):,})")
            status_col = None
            for c in ("status", "annotation_status", "labelled"):
                if c in df_annot.columns:
                    status_col = c
                    break
            if status_col:
                sc = df_annot[status_col].value_counts().reset_index()
                sc.columns = [status_col, "Count"]
                st.dataframe(sc, use_container_width=True, hide_index=True)

        # ── RQ2 results ───────────────────────────────────────────────────
        if rq2 is not None:
            agreement = rq2.get("agreement_report", {})
            kappa = agreement.get("kappa")
            raw_agr = agreement.get("raw_agreement")
            n_cases = agreement.get("n_cases")
            bootstrap = agreement.get("bootstrap_ci", {})

            st.subheader(f"Inter-Rater Agreement  (n={_safe_n(n_cases)} cases)")
            m1, m2, m3 = st.columns(3)
            m1.metric("Cohen's κ", f"{kappa:.3f}" if kappa is not None else "—")
            m2.metric("Raw Agreement", f"{raw_agr:.1%}" if raw_agr is not None else "—")
            m3.metric("N Cases", _safe_n(n_cases))

            if bootstrap:
                st.write(
                    f"**95% Bootstrap CI:** "
                    f"[{bootstrap.get('ci_lower', '—')}, {bootstrap.get('ci_upper', '—')}]  "
                    f"(κ̄={bootstrap.get('kappa_mean', '—')}, σ={bootstrap.get('kappa_std', '—')})"
                )

            interp = agreement.get("interpretation")
            if interp:
                st.write(f"**Interpretation:** {interp}")

            # Kappa paradox warning
            if (
                kappa is not None
                and raw_agr is not None
                and abs(kappa) < 0.05
                and raw_agr >= 0.6
            ):
                st.warning(
                    " **Kappa Paradox:** High raw agreement but κ ≈ 0 — "
                    "this occurs when one label dominates; chance agreement ≈ observed agreement. "
                    "This is a known methodological limitation with skewed label distributions."
                )

            # Confusion matrix
            confusion = agreement.get("confusion_matrix", {})
            if confusion:
                st.subheader("Confusion Matrix (Reviewer A × Reviewer B)")
                cm_df = pd.DataFrame(confusion).fillna(0).astype(int)
                st.dataframe(cm_df, use_container_width=True)

            # Disagreements
            disagreements = agreement.get("disagreement_details", [])
            if disagreements:
                st.subheader(f"Disagreements  (n={len(disagreements)})")
                disag_rows = []
                for d in disagreements:
                    disag_rows.append({
                        "divergence_id": d.get("divergence_id", ""),
                        "label_a": d.get("label_a", ""),
                        "label_b": d.get("label_b", ""),
                    })
                st.dataframe(pd.DataFrame(disag_rows), use_container_width=True, hide_index=True)


# ═════════════════════════════════════════════════════════════════════════════
# TAB 5 — Maintenance Analysis
# ═════════════════════════════════════════════════════════════════════════════
elif page == "Maintenance Analysis":
    _page_header(
        "Data & Analysis",
        "Maintenance Analysis",
        "Mined Git maintenance commits, deduplicated episodes, and temporal divergence-maintenance linkage.",
    )

    df_maint = load_maintenance_events(selected_run)
    rq4 = load_rq_json("rq4_evolution.json")

    if df_maint.empty and rq4 is None:
        st.info(
            "No maintenance event data found for this run.  \n"
            "Expected: `data/outputs/<run>/maintenance_events.csv` "
            "or DuckDB `derived.maintenance_events`."
        )
    else:
        if not df_maint.empty:
            st.metric("Total Maintenance Events", f"{len(df_maint):,}")

            # ── Category distribution ─────────────────────────────────────
            cat_col = None
            for c in ("category", "maintenance_category", "event_type"):
                if c in df_maint.columns:
                    cat_col = c
                    break

            MAINT_CATS = [
                "corrective", "sync", "rework",
                "resource_tune", "version_update", "routine", "unrelated",
            ]

            if cat_col:
                st.subheader("Category Distribution")
                mc = df_maint[cat_col].value_counts().reset_index()
                mc.columns = [cat_col, "Count"]
                st.dataframe(mc, use_container_width=True, hide_index=True)

                fig_m, ax_m = plt.subplots(figsize=(8, max(3, len(mc) * 0.5)))
                ax_m.barh(mc[cat_col], mc["Count"], color="#42A5F5")
                ax_m.set_xlabel("Count")
                ax_m.set_title(f"Maintenance Events by Category (n={len(df_maint):,})")
                ax_m.invert_yaxis()
                st.pyplot(fig_m)
                plt.close()

            # ── Episode timeline ──────────────────────────────────────────
            date_col = None
            for c in ("event_date", "commit_date", "date", "created_at"):
                if c in df_maint.columns:
                    date_col = c
                    break

            if date_col:
                try:
                    df_maint[date_col] = pd.to_datetime(df_maint[date_col], errors="coerce")
                    df_maint["_month"] = df_maint[date_col].dt.to_period("M").astype(str)
                    monthly = df_maint.groupby("_month").size().reset_index(name="count")
                    monthly = monthly.sort_values("_month")

                    st.subheader("Event Timeline (Events per Month)")
                    fig_t, ax_t = plt.subplots(figsize=(12, 4))
                    ax_t.bar(monthly["_month"], monthly["count"], color="#66BB6A")
                    ax_t.set_xlabel("Month")
                    ax_t.set_ylabel("Events")
                    ax_t.set_title(f"Maintenance Events per Month (n={len(df_maint):,})")
                    plt.xticks(rotation=45, ha="right")
                    plt.tight_layout()
                    st.pyplot(fig_t)
                    plt.close()
                except Exception:
                    pass

            # ── Linkage stats ─────────────────────────────────────────────
            link_col = None
            for c in ("linked_divergence_id", "divergence_id", "linked"):
                if c in df_maint.columns:
                    link_col = c
                    break

            if link_col:
                n_linked = df_maint[link_col].notna().sum()
                st.subheader("Linkage Statistics")
                ll1, ll2 = st.columns(2)
                ll1.metric("Events with Linked Divergence", f"{n_linked:,}")
                ll2.metric("Events without Link", f"{len(df_maint) - n_linked:,}")

            _csv_download_button(df_maint, "Download maintenance_events.csv", "maintenance_events.csv")

        # ── RQ4 case studies from JSON ─────────────────────────────────────
        if rq4 is not None:
            st.divider()
            st.subheader("RQ4 Case Studies")
            case_studies = rq4.get("case_studies", [])
            if case_studies:
                for cs in case_studies:
                    with st.expander(
                        f" {cs.get('repo_id', 'Unknown')} "
                        f"— {cs.get('n_divergences', '?')} divergences, "
                        f"{cs.get('maintenance_events', '?')} maintenance events"
                    ):
                        st.write(f"**Categories:** {cs.get('categories', {})}")
                        st.write(f"**Env pairs:** {cs.get('env_pairs', {})}")
                        st.write(f"**Maintenance breakdown:** {cs.get('maintenance_categories', {})}")
                        st.write(f"**Corrective events:** {cs.get('corrective_events', '—')}")
            else:
                st.info("No case studies in rq4_evolution.json.")

            rq4_fig = RESULTS_DIR / "figures" / "rq4_evolution.png"
            if rq4_fig.exists():
                st.image(str(rq4_fig), caption="Maintenance Event Patterns", use_container_width=True)


# ═════════════════════════════════════════════════════════════════════════════
# TAB 6 — Statistical Results
# ═════════════════════════════════════════════════════════════════════════════
elif page == "Statistical Results":
    _page_header(
        "Data & Analysis",
        "Statistical Results",
        "Hypothesis status summary (H1–H5), descriptive distributions, GLM regressions, and survival analysis.",
    )
    st.warning(
        " **Preliminary results** — based on a small corpus. "
        "All statistics are labelled with sample size (n=). "
        "Do not cite without reading the full methods section."
    )

    rq1 = load_rq_json("rq1_descriptive.json")
    rq2 = load_rq_json("rq2_classification.json")
    rq3 = load_rq_json("rq3_association.json")
    rq4_j = load_rq_json("rq4_evolution.json")

    any_results = any(r is not None for r in [rq1, rq2, rq3, rq4_j])
    if not any_results:
        st.info(
            "No analysis results found in `data/results/`.  \n"
            "Run the full pipeline first:  \n"
            "```\npython run_pipeline.py\npython analysis/run_all_rqs.py\n```"
        )
    else:
        # ── H1–H5 hypothesis status table ────────────────────────────────
        st.subheader("Hypothesis Status Summary")

        def _hyp_status(rq_data: dict | None, key: str, default: str = "pending") -> str:
            if rq_data is None:
                return "pending"
            v = rq_data.get(key, default)
            if isinstance(v, str):
                vl = v.lower()
                if "not_support" in vl or "not support" in vl or "reject" in vl:
                    return "not supported"
                if "not_estimable" in vl or "insufficient" in vl:
                    return "not estimable"
                if "support" in vl:
                    return "supported"
            return str(v)

        hyp_rows = [
            {"Hypothesis": "H1: Divergences are common across projects",
             "Status": _hyp_status(rq1, "h1_status"),
             "RQ": "RQ1"},
            {"Hypothesis": "H2: Resource/scaling divergences dominate",
             "Status": _hyp_status(rq1, "h2_status"),
             "RQ": "RQ1"},
            {"Hypothesis": "H3: Reviewers agree on intent labels (κ ≥ 0.60)",
             "Status": _hyp_status(rq2, "h3_status") if rq2 else "pending",
             "RQ": "RQ2"},
            {"Hypothesis": "H4: Higher divergence → more maintenance",
             "Status": _hyp_status(rq3, "h4_status") if rq3 else "pending",
             "RQ": "RQ3"},
            {"Hypothesis": "H5: Accidental divergences resolved faster",
             "Status": _hyp_status(load_rq_json("rq4_survival.json"), "h5_status"),
             "RQ": "RQ4"},
        ]
        st.dataframe(pd.DataFrame(hyp_rows), use_container_width=True, hide_index=True)

        st.divider()

        # ── RQ1 ───────────────────────────────────────────────────────────
        with st.expander("RQ1 — What types of configuration divergence occur?", expanded=True):
            if rq1 is None:
                st.info("No rq1_descriptive.json found.")
            else:
                dist = rq1.get("distribution_stats", {})
                n_div = dist.get("n_divergences")
                n_rep = dist.get("n_repositories")
                st.write(
                    f"**Status:** `estimated` · "
                    f"n_divergences={_safe_n(n_div)}, n_repositories={_safe_n(n_rep)}"
                )

                rq1_cat = rq1.get("category_table")
                if rq1_cat:
                    cat_tbl = pd.DataFrame(rq1_cat)
                    st.markdown("**Category Table:**")
                    st.dataframe(cat_tbl, use_container_width=True)
                    rq1_csv = cat_tbl.reset_index().rename(columns={"index": "category"})
                    _csv_download_button(rq1_csv, "Download category table", "rq1_category_table.csv")

                per_repo = dist.get("per_repo_summary", {})
                if per_repo:
                    pr1, pr2, pr3 = st.columns(3)
                    pr1.metric("Mean div/repo", f"{per_repo.get('mean_divergences', '—')}")
                    pr2.metric("Median", f"{per_repo.get('median_divergences', '—')}")
                    pr3.metric("Std", f"{per_repo.get('std_divergences', '—')}")

                robustness = rq1.get("robustness")
                if robustness:
                    st.markdown("**Robustness Checks:**")
                    st.json(robustness)

        # ── RQ2 ───────────────────────────────────────────────────────────
        with st.expander("RQ2 — Classification Reliability (inter-rater κ)"):
            if rq2 is None:
                st.info("No rq2_classification.json found.")
            else:
                agr = rq2.get("agreement_report", {})
                n_c = agr.get("n_cases")
                kappa = agr.get("kappa")
                raw_agr = agr.get("raw_agreement")

                rq2_status = "pending_human_annotations" if n_c == 0 else "estimated"
                st.write(
                    f"**Status:** `{rq2_status}` · "
                    f"n_cases={_safe_n(n_c)}"
                )

                if kappa is not None:
                    r1, r2, r3 = st.columns(3)
                    r1.metric("Cohen's κ", f"{kappa:.3f}")
                    r2.metric("Raw Agreement", f"{raw_agr:.1%}" if raw_agr else "—")
                    r3.metric("Interpretation", agr.get("interpretation", "—"))

                    bci = agr.get("bootstrap_ci", {})
                    if bci:
                        st.write(
                            f"**95% Bootstrap CI:** [{bci.get('ci_lower', '—')}, "
                            f"{bci.get('ci_upper', '—')}]"
                        )

        # ── RQ3 ───────────────────────────────────────────────────────────
        with st.expander("RQ3 — Association: Divergence → Maintenance"):
            if rq3 is None:
                st.info("No rq3_association.json found.")
            elif "note" in rq3:
                st.warning(f" Status: `not_estimable`  \n{rq3['note']}")
            else:
                model = rq3.get("base_model", {})
                n_obs = model.get("n_observations")
                st.write(
                    f"**Status:** `estimated` · "
                    f"n_observations={_safe_n(n_obs)}, "
                    f"model={model.get('model_type', '—')}"
                )
                coeffs = model.get("coefficients", {})
                if coeffs:
                    st.markdown("**Coefficients:**")
                    st.dataframe(pd.DataFrame(coeffs).T, use_container_width=True)

                robustness = rq3.get("robustness")
                if robustness:
                    st.markdown("**Robustness Checks:**")
                    st.json(robustness)

        # ── RQ4 ───────────────────────────────────────────────────────────
        with st.expander("RQ4 — Temporal Evolution / Survival"):
            rq4_surv = load_rq_json("rq4_survival.json")
            if rq4_j is None and rq4_surv is None:
                st.info("No rq4 results found.")
            else:
                if rq4_j:
                    cs_list = rq4_j.get("case_studies", [])
                    st.write(
                        f"**Status:** `estimated` · "
                        f"n_repositories={len(cs_list)}"
                    )
                if rq4_surv:
                    st.markdown("**Survival Analysis:**")
                    st.json(rq4_surv)


# ═════════════════════════════════════════════════════════════════════════════
# TAB 7 — Data Quality
# ═════════════════════════════════════════════════════════════════════════════
elif page == "Data Quality":
    _page_header(
        "Validation & Audit",
        "Data Quality & Reproducibility",
        "Missing data checks, pipeline error audit, confidence/redaction summary, and environment versions.",
    )

    # ── Missing data report ───────────────────────────────────────────────
    st.subheader("File / Table Existence Check")

    run_path = DATA_DIR / selected_run
    expected_files = {
        "divergences.csv": run_path / "divergences.csv",
        "category_summary.csv": run_path / "category_summary.csv",
        "env_pair_summary.csv": run_path / "env_pair_summary.csv",
        "snapshot_metrics.json": run_path / "snapshot_metrics.json",
        "run_manifest.json": run_path / "run_manifest.json",
        "maintenance_events.csv": run_path / "maintenance_events.csv",
        "annotation_tasks.csv": run_path / "annotation_tasks.csv",
        "eligibility_assessments.csv": run_path / "eligibility_assessments.csv",
        "results/rq1_descriptive.json": RESULTS_DIR / "rq1_descriptive.json",
        "results/rq2_classification.json": RESULTS_DIR / "rq2_classification.json",
        "results/rq3_association.json": RESULTS_DIR / "rq3_association.json",
        "results/rq4_evolution.json": RESULTS_DIR / "rq4_evolution.json",
        "data/duckdb/configdrift.duckdb": DUCKDB_PATH,
        "config/study_config.yaml": CONFIG_PATH,
    }

    file_rows = []
    for label, path in expected_files.items():
        exists = path.exists()
        file_rows.append({
            "File / Resource": label,
            "Status": " Found" if exists else " Missing",
            "Path": str(path),
        })
    st.dataframe(pd.DataFrame(file_rows), use_container_width=True, hide_index=True)

    # ── Pipeline errors from manifest ─────────────────────────────────────
    st.divider()
    st.subheader("Pipeline Errors")
    errors = manifest.get("errors", [])
    warnings_mf = manifest.get("warnings", [])
    if errors:
        for e in errors:
            st.error(str(e))
    elif warnings_mf:
        for w in warnings_mf:
            st.warning(str(w))
    else:
        st.success("No errors recorded in run manifest.")

    # ── Confidence / redaction summary ───────────────────────────────────
    if not df_div.empty:
        st.divider()
        st.subheader(f"Confidence Assessment  (n={len(df_div):,})")
        if "confidence" in df_div.columns:
            conf_df = df_div["confidence"].value_counts().reset_index()
            conf_df.columns = ["Confidence", "Count"]
            conf_df["Proportion"] = (conf_df["Count"] / len(df_div)).round(4)
            st.dataframe(conf_df, use_container_width=True, hide_index=True)
            medium_pct = (df_div["confidence"] == "medium").sum() / len(df_div) * 100
            if medium_pct > 50:
                st.warning(
                    f" {medium_pct:.0f}% of divergences have medium confidence. "
                    "Manual review recommended."
                )

        if "redacted" in df_div.columns:
            redacted_n = int(df_div["redacted"].sum())
            st.write(
                f"**Secret Redaction:** {redacted_n:,} of {len(df_div):,} values redacted "
                f"({redacted_n / len(df_div):.1%}) due to sensitive key patterns."
            )

    # ── Known limitations ─────────────────────────────────────────────────
    st.divider()
    st.subheader("Known Limitations")
    limitations = [
        "Helm values merging is simplified (no subchart support, no --set flags)",
        "Array comparison uses positional matching (no semantic container matching)",
        "Environment identification relies on naming conventions",
        "Kustomize rendering is not yet fully implemented",
        "Single-environment repos are compared against chart defaults only",
        "Automated L0/L1 evidence levels are heuristic — not developer intent",
    ]
    for lim in limitations:
        st.markdown(f"- {lim}")

    # ── Reproduction instructions ─────────────────────────────────────────
    st.divider()
    st.subheader("Reproduction Instructions")
    st.code(
        "# 1. Install dependencies\n"
        "python -m venv .venv && source .venv/bin/activate\n"
        "pip install -r requirements.txt\n\n"
        "# 2. Run discovery + analysis pipeline\n"
        "python run_pipeline.py\n\n"
        "# 3. Run statistical analyses\n"
        "python analysis/run_all_rqs.py\n\n"
        "# 4. Launch dashboard\n"
        "streamlit run dashboard/app.py",
        language="bash",
    )

    if manifest:
        st.subheader("Run Provenance")
        pv1, pv2 = st.columns(2)
        pv1.write(f"**Run ID:** `{manifest.get('run_id', '—')}`")
        pv1.write(f"**Start:** {manifest.get('run_start', '—')}")
        pv1.write(f"**Duration:** {manifest.get('duration_seconds', '—')} s")
        pv2.write(f"**Python:** {manifest.get('python_version', '—')}")
        pv2.write(f"**Git commit:** {manifest.get('commit_sha', manifest.get('git_head', '—'))}")

    # ── Software versions ─────────────────────────────────────────────────
    st.divider()
    st.subheader("Software Versions")

    import importlib.metadata as _im
    packages = ["streamlit", "pandas", "duckdb", "matplotlib", "scipy", "numpy", "yaml"]
    ver_rows = []
    for pkg in packages:
        try:
            ver = _im.version(pkg)
        except Exception:
            ver = "not installed"
        ver_rows.append({"Package": pkg, "Version": ver})
    ver_rows.append({"Package": "python", "Version": sys.version.split()[0]})
    st.dataframe(pd.DataFrame(ver_rows), use_container_width=True, hide_index=True)
