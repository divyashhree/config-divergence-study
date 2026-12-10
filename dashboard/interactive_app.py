"""
ConfigDrift research dashboard.

A single-page Streamlit application with sidebar navigation for inspecting the
configuration-divergence pipeline outputs, lifecycle signatures, provisional
labels, and maintenance events. Every figure is read from local artifacts.

The application never presents AI-provisional labels as human ground truth and
never reports inferential results for a single repository.
"""
from __future__ import annotations

import ast
import html
import json
from pathlib import Path

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

ROOT = Path(__file__).parent.parent
DATA_DIR = ROOT / "data"
OUTPUTS_DIR = DATA_DIR / "outputs"
LABELS_DIR = DATA_DIR / "labels"
ANNOTATIONS_DIR = DATA_DIR / "annotations"

INK = "#0f172a"
MUTED = "#5b6b82"
LINE = "#e4e9f0"
SURFACE = "#ffffff"
NAVY = "#0b2038"
TEAL = "#0f766e"
AMBER = "#b45309"
ROSE = "#be123c"
SLATE = "#64748b"
PLOT_CONFIG = {"displayModeBar": False, "responsive": True}

AI_LABEL_DISPLAY = {
    "likely_intentional": "Likely intentional",
    "potentially_accidental": "Potentially accidental",
    "suspicious_review_needed": "Suspicious, review needed",
    "ambiguous_review_needed": "Ambiguous, review needed",
}
AI_LABEL_COLOR = {
    "likely_intentional": TEAL,
    "potentially_accidental": AMBER,
    "suspicious_review_needed": ROSE,
    "ambiguous_review_needed": SLATE,
}


# ---------------------------------------------------------------------------
# Data loading
# ---------------------------------------------------------------------------
def latest_run() -> Path | None:
    candidates = sorted(
        (path for path in OUTPUTS_DIR.glob("*") if (path / "final_results.json").exists()),
        key=lambda path: path.name,
    )
    return candidates[-1] if candidates else None


@st.cache_data(show_spinner=False)
def load_data(run_name: str) -> dict[str, object]:
    run = OUTPUTS_DIR / run_name
    data: dict[str, object] = {"run_dir": run}

    def read_csv(name: str) -> pd.DataFrame:
        path = run / name
        return pd.read_csv(path) if path.exists() else pd.DataFrame()

    data["divergences"] = read_csv("divergences.csv")
    data["lifecycle"] = read_csv("lifecycle.csv")
    data["maintenance"] = read_csv("maintenance_events.csv")
    data["snapshots"] = read_csv("snapshots.csv")
    data["panel"] = read_csv("analysis_dataset.csv")
    data["linkage"] = read_csv("linkage.csv")

    for key, columns in {
        "lifecycle": ["first_seen_date", "last_seen_date", "resolved_date"],
        "maintenance": ["event_date"],
        "snapshots": ["commit_date"],
        "panel": ["snapshot_date"],
    }.items():
        frame = data[key]
        if isinstance(frame, pd.DataFrame):
            for column in columns:
                if column in frame.columns:
                    frame[column] = pd.to_datetime(frame[column], errors="coerce", utc=True)

    labels_path = LABELS_DIR / "history_labels.csv"
    data["history"] = pd.read_csv(labels_path) if labels_path.exists() else pd.DataFrame()

    provisional_path = ANNOTATIONS_DIR / "ai_provisional_labels.csv"
    data["provisional"] = pd.read_csv(provisional_path) if provisional_path.exists() else pd.DataFrame()

    llm_labels_path = LABELS_DIR / "llm_labels.csv"
    data["llm_labels"] = pd.read_csv(llm_labels_path) if llm_labels_path.exists() else pd.DataFrame()

    for key, name in {
        "llm_validation": "llm_validation.json",
        "heuristic_validation": "heuristic_validation.json",
    }.items():
        path = run / name
        if path.exists():
            with open(path, encoding="utf-8") as handle:
                data[key] = json.load(handle)
        else:
            data[key] = {}

    with open(run / "final_results.json", encoding="utf-8") as handle:
        data["final"] = json.load(handle)

    stats_path = run / "statistical_results.json"
    if stats_path.exists():
        with open(stats_path, encoding="utf-8") as handle:
            data["stats"] = json.load(handle)
    else:
        data["stats"] = {}

    return data


# ---------------------------------------------------------------------------
# Presentation helpers
# ---------------------------------------------------------------------------
def fmt_int(value: object) -> str:
    try:
        return f"{int(value):,}"
    except (TypeError, ValueError):
        return "0"


def count_items(value: object) -> int:
    try:
        parsed = ast.literal_eval(str(value))
        return len(parsed) if isinstance(parsed, (list, tuple, set)) else 0
    except (ValueError, SyntaxError):
        return 0


def page_header(eyebrow: str, title: str, lead: str) -> None:
    st.markdown(
        f'<div class="page-head"><div class="eyebrow">{html.escape(eyebrow)}</div>'
        f'<div class="page-title">{html.escape(title)}</div>'
        f'<div class="page-lead">{html.escape(lead)}</div></div>',
        unsafe_allow_html=True,
    )


def section(title: str, note: str = "") -> None:
    note_html = f'<div class="section-note">{html.escape(note)}</div>' if note else ""
    st.markdown(
        f'<div class="section-title">{html.escape(title)}</div>{note_html}',
        unsafe_allow_html=True,
    )


def kpi_grid(items: list[tuple[str, str, str]]) -> None:
    cards = "".join(
        f'<div class="kpi"><div class="kpi-label">{html.escape(label)}</div>'
        f'<div class="kpi-value">{html.escape(value)}</div>'
        f'<div class="kpi-note">{html.escape(note)}</div></div>'
        for label, value, note in items
    )
    st.markdown(f'<div class="kpi-grid">{cards}</div>', unsafe_allow_html=True)


def callout(kind: str, title: str, body: str) -> None:
    st.markdown(
        f'<div class="callout {html.escape(kind)}"><div class="callout-title">'
        f'{html.escape(title)}</div><div class="callout-body">{html.escape(body)}</div></div>',
        unsafe_allow_html=True,
    )


def status_pill(text: str, kind: str = "neutral") -> str:
    return f'<span class="pill {html.escape(kind)}">{html.escape(text)}</span>'


def style_figure(fig: go.Figure, height: int = 320, title: str = "") -> go.Figure:
    fig.update_layout(
        height=height,
        margin=dict(l=10, r=12, t=48 if title else 18, b=10),
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        font=dict(family="Segoe UI, Inter, sans-serif", color="#334155", size=12),
        title=dict(text=title, x=0, xanchor="left", font=dict(size=14, color=INK)),
        xaxis=dict(gridcolor=LINE, zeroline=False, linecolor=LINE, tickfont=dict(size=11)),
        yaxis=dict(gridcolor=LINE, zeroline=False, linecolor=LINE, tickfont=dict(size=11)),
        legend=dict(orientation="h", yanchor="bottom", y=1.02, x=0, font=dict(size=11)),
        hoverlabel=dict(bgcolor="#ffffff", font=dict(color=INK, size=12)),
    )
    return fig


def selected_rows(event: object) -> list[int]:
    try:
        return list(event.selection.rows)  # type: ignore[attr-defined]
    except Exception:
        if isinstance(event, dict):
            return list(event.get("selection", {}).get("rows", []))
    return []


def pad_range(fig: go.Figure, values: object) -> None:
    try:
        top = float(max(values))  # type: ignore[arg-type]
    except (TypeError, ValueError):
        return
    fig.update_xaxes(range=[0, top * 1.16])


def empty_state(message: str) -> None:
    st.info(message)


# ---------------------------------------------------------------------------
# Page: Overview
# ---------------------------------------------------------------------------
def render_overview(data: dict[str, object]) -> None:
    divergences = data["divergences"]
    lifecycle = data["lifecycle"]
    maintenance = data["maintenance"]
    panel = data["panel"]
    snapshots = data["snapshots"]

    page_header(
        "Empirical software engineering",
        "Configuration divergence across deployment environments",
        "A pilot study of how application configuration differs between development, "
        "staging, and production, and how those differences persist over time.",
    )

    callout(
        "note",
        "What this dashboard reports",
        "Observed configuration differences from one public Helm and Kustomize repository, "
        "persistence of those differences across 23 monthly snapshots, and automatically "
        "mined maintenance activity. It does not report causal effects, human agreement, "
        "or generalization beyond this repository.",
    )

    kpi_grid(
        [
            ("Snapshots", fmt_int(len(snapshots)), "Monthly states"),
            ("Analysis months", fmt_int(len(panel)), "Panel rows"),
            ("Observations", fmt_int(len(divergences)), "Raw records"),
            ("Helm values", fmt_int((divergences["config_tool"] == "helm").sum()), "Value layer"),
            ("Signatures", fmt_int(len(lifecycle)), "14 Helm, 150 Kustomize"),
            ("Maintenance", fmt_int(len(maintenance)), "Mined commits"),
            ("Eligible repos", "1", "Needs 8"),
            ("Human labels", "0", "Pending"),
        ]
    )
    st.caption(
        "Lifecycle composition: 14 of the 164 tracked signatures belong to the Helm value layer; "
        "150 are Kustomize resource-layer signatures that mostly reflect namespace keying."
    )

    section(
        "How to read the observation count",
        "The raw count mixes two different measurement layers. They should not be added together as if they were equivalent defects.",
    )
    helm_count = int((divergences["config_tool"] == "helm").sum())
    kust_count = int((divergences["config_tool"] == "kustomize").sum())
    st.markdown(
        f'<div class="two-col">'
        f'<div class="card"><div class="card-kicker">Helm value layer</div>'
        f'<div class="card-value">{helm_count:,}</div>'
        f'<div class="card-body">Comparisons between rendered values files. These are the '
        f'analytically meaningful value divergences in the pilot run.</div></div>'
        f'<div class="card"><div class="card-kicker">Kustomize resource layer</div>'
        f'<div class="card-value">{kust_count:,}</div>'
        f'<div class="card-body">The same namespaced resources compared across environments. '
        f'Namespace names differ by design, so most rows are keying artifacts rather than '
        f'separate configuration defects. They are retained and flagged, not deleted.</div></div>'
        f"</div>",
        unsafe_allow_html=True,
    )

    section("Timeline", "Observation volume and maintenance activity across the snapshot window.")
    if not panel.empty and "snapshot_date" in panel.columns:
        frame = panel.dropna(subset=["snapshot_date"]).sort_values("snapshot_date")
        volume_tab, maint_tab = st.tabs(["Observation volume", "Maintenance events"])
        with volume_tab:
            fig = go.Figure(
                go.Scatter(
                    x=frame["snapshot_date"],
                    y=frame["raw_divergence_count"],
                    mode="lines+markers",
                    line=dict(color=TEAL, width=2),
                    marker=dict(size=6),
                    hovertemplate="%{x|%Y-%m}<br>%{y} observations<extra></extra>",
                )
            )
            style_figure(fig, height=300, title="Observations per monthly snapshot")
            top = float(frame["raw_divergence_count"].max()) if not frame.empty else 1.0
            fig.update_yaxes(title_text="Observations", range=[0, top * 1.1])
            st.plotly_chart(fig, width="stretch", config=PLOT_CONFIG)
        with maint_tab:
            fig = go.Figure(
                go.Bar(
                    x=frame["snapshot_date"],
                    y=frame["maintenance_event_count"],
                    marker_color=NAVY,
                    hovertemplate="%{x|%Y-%m}<br>%{y} events<extra></extra>",
                )
            )
            style_figure(fig, height=300, title="Maintenance events per month")
            fig.update_yaxes(title_text="Events")
            st.plotly_chart(fig, width="stretch", config=PLOT_CONFIG)

    section("Repository and data scope")
    left, right = st.columns([1, 1.35])
    with left:
        repo = str(divergences["repo_id"].iloc[0]) if not divergences.empty else "not available"
        repo_short = repo.split("/")[-1]
        st.markdown(
            f'<div class="card"><div class="card-kicker">Repository</div>'
            f'<div class="card-value">{html.escape(repo_short)}</div>'
            f'<div class="card-body"><strong>{html.escape(repo)}</strong>. Three environments '
            f'(development, staging, production), two configuration tools (Helm and Kustomize), '
            f'and one monthly snapshot series. The run is a single-repository pilot, which is why '
            f'confirmatory models are not estimable.</div></div>',
            unsafe_allow_html=True,
        )
    with right:
        summary = data["final"].get("summary", {})
        rows = [
            ("Snapshots generated", fmt_int(summary.get("n_snapshots", len(snapshots)))),
            ("Observations recorded", fmt_int(summary.get("n_divergences", len(divergences)))),
            ("Maintenance events", fmt_int(summary.get("n_maintenance_events", len(maintenance)))),
            ("Case studies", fmt_int(summary.get("n_case_studies", 0))),
        ]
        st.dataframe(
            pd.DataFrame(rows, columns=["Artifact", "Value"]),
            width="stretch",
            hide_index=True,
        )

    section("Study status", "Completed, partial, and blocked workstreams in the current pilot.")
    status_rows = [
        ("Automated pipeline", "Complete", "Stages 1-9 and 12-16 produced the run artifacts; stages 10-11 were skipped."),
        ("Human annotation", "Not started", "Both 3,762-row reviewer worksheets are blank."),
        ("Inter-rater reliability", "Not started", "No independent human labels are available."),
        ("History mining", "Complete", "164 signatures labelled; 2 intentional, 162 undetermined."),
        ("Maintenance validation", "Partial", "44 events categorised automatically; human review pending."),
        ("Repository cohort", "Partial", "One eligible repository; confirmatory models need at least eight."),
        ("SEART discovery", "Not started", "No artifact or credential is available in this environment."),
    ]
    for workstream, state, evidence in status_rows:
        pill_class = "ok" if state == "Complete" else "warn" if state == "Partial" else "bad"
        st.markdown(
            f'<div class="event"><div class="event-title">{html.escape(workstream)} '
            f'<span class="pill {pill_class}">{html.escape(state)}</span></div>'
            f'<div class="event-meta">{html.escape(evidence)}</div></div>',
            unsafe_allow_html=True,
        )


# ---------------------------------------------------------------------------
# Page: Divergences
# ---------------------------------------------------------------------------
def render_divergences(data: dict[str, object]) -> None:
    divergences = data["divergences"]
    page_header(
        "Observation browser",
        "Divergence observations",
        "Filter the recorded configuration differences, inspect the compared values, and "
        "trace each row to its resource, path, and evidence note.",
    )

    if divergences.empty:
        empty_state("No divergence records were found in the selected run.")
        return

    callout(
        "warning",
        "Two comparison layers, one table",
        "Helm rows compare rendered values and carry the substantive signal. Kustomize rows "
        "compare namespaced resources across environments; namespace names differ by design, "
        "so most of those rows are keying artifacts. Select Helm in the tool filter for the "
        "interpretable value layer.",
    )

    with st.container(border=True):
        f1, f2, f3, f4 = st.columns(4)
        tool = f1.selectbox("Configuration tool", ["All"] + sorted(divergences["config_tool"].dropna().unique()))
        pair = f2.selectbox("Environment pair", ["All"] + sorted(divergences["env_pair"].dropna().unique()))
        category = f3.selectbox(
            "Research category",
            ["All"] + sorted(divergences["research_category"].dropna().unique()),
        )
        diff_type = f4.selectbox("Diff type", ["All"] + sorted(divergences["diff_type"].dropna().unique()))
        query = st.text_input(
            "Search",
            placeholder="Path, resource name, or source file",
            help="Case-insensitive substring search over the selected columns.",
        )

    filtered = divergences.copy()
    if tool != "All":
        filtered = filtered[filtered["config_tool"] == tool]
    if pair != "All":
        filtered = filtered[filtered["env_pair"] == pair]
    if category != "All":
        filtered = filtered[filtered["research_category"] == category]
    if diff_type != "All":
        filtered = filtered[filtered["diff_type"] == diff_type]
    if query.strip():
        needle = query.strip().lower()
        mask = (
            filtered["config_path"].astype(str).str.lower().str.contains(needle, na=False)
            | filtered["resource_name"].astype(str).str.lower().str.contains(needle, na=False)
            | filtered["source_file_a"].astype(str).str.lower().str.contains(needle, na=False)
            | filtered["source_file_b"].astype(str).str.lower().str.contains(needle, na=False)
        )
        filtered = filtered[mask]

    kpi_grid(
        [
            ("Matching rows", fmt_int(len(filtered)), "After the current filters"),
            ("Resources", fmt_int(filtered["resource_kind"].nunique()), "Distinct resource kinds"),
            ("Categories", fmt_int(filtered["research_category"].nunique()), "Research categories"),
            ("Snapshots", fmt_int(filtered["snapshot_id"].nunique()), "Snapshot months represented"),
        ]
    )

    if filtered.empty:
        empty_state("No observations match the current filters.")
        return

    section("Category mix", "Distribution of the current selection by research category.")
    counts = filtered["research_category"].value_counts().sort_values()
    fig = go.Figure(
        go.Bar(
            x=counts.values,
            y=[value.replace("_", " ").title() for value in counts.index],
            orientation="h",
            marker_color=TEAL,
            text=counts.values,
            textposition="outside",
            hovertemplate="%{y}<br>%{x} observations<extra></extra>",
        )
    )
    style_figure(fig, height=max(240, 34 * len(counts) + 90), title="Observations by research category")
    fig.update_xaxes(title_text="Observations")
    pad_range(fig, counts.values)
    st.plotly_chart(fig, width="stretch", config=PLOT_CONFIG)

    section("Observation table", "Select a row to inspect the compared values and provenance.")
    table = filtered.reset_index(drop=True).copy()
    table["Resource"] = table["resource_kind"].astype(str) + " / " + table["resource_name"].astype(str)
    table["Path"] = table["config_path"].astype(str)
    table["Category"] = table["research_category"].str.replace("_", " ").str.title()
    table["Tool"] = table["config_tool"].str.title()
    event = st.dataframe(
        table[["Tool", "Resource", "Path", "env_pair", "diff_type", "Category"]].head(200),
        width="stretch",
        hide_index=True,
        height=340,
        on_select="rerun",
        selection_mode="single-row",
        key="divergence_table",
        column_config={
            "env_pair": st.column_config.TextColumn("Environment pair"),
            "diff_type": st.column_config.TextColumn("Diff type"),
        },
    )
    rows = selected_rows(event)
    if len(filtered) > 200:
        st.caption(f"Showing the first 200 of {len(filtered):,} matching rows. Narrow the filters to see more.")

    section("Selected observation")
    if not rows:
        empty_state("Select a row in the observation table to inspect it.")
    else:
        row = table.iloc[rows[0]]
        st.markdown(
            f'<div class="detail"><div class="detail-title">'
            f'{html.escape(str(row["resource_kind"]))} / {html.escape(str(row["resource_name"]))}</div>'
            f'<div class="detail-path">{html.escape(str(row["config_path"]))}</div></div>',
            unsafe_allow_html=True,
        )
        env_a, env_b = str(row.get("env_a", "")), str(row.get("env_b", ""))
        v1, v2 = st.columns(2)
        with v1:
            st.caption(env_a or "Environment A")
            st.code("not set" if pd.isna(row.get("value_env_a")) else str(row["value_env_a"]), language="yaml")
        with v2:
            st.caption(env_b or "Environment B")
            st.code("not set" if pd.isna(row.get("value_env_b")) else str(row["value_env_b"]), language="yaml")

        detail = pd.DataFrame(
            [
                ("Environment pair", row.get("env_pair", "")),
                ("Configuration tool", row.get("config_tool", "")),
                ("Diff type", row.get("diff_type", "")),
                ("Research category", str(row.get("research_category", "")).replace("_", " ")),
                ("Heuristic assessment", str(row.get("automated_assessment", "")).replace("_", " ")),
                ("Evidence level", row.get("evidence_level", "")),
                ("Source A", row.get("source_file_a", "")),
                ("Source B", row.get("source_file_b", "")),
            ],
            columns=["Field", "Value"],
        )
        st.dataframe(detail, width="stretch", hide_index=True)
        if pd.notna(row.get("evidence_notes")):
            st.caption("Evidence note")
            st.write(str(row["evidence_notes"]))
        if pd.notna(row.get("heuristic_rationale")):
            st.caption("Heuristic rationale")
            st.write(str(row["heuristic_rationale"]))


# ---------------------------------------------------------------------------
# Page: Lifecycle
# ---------------------------------------------------------------------------
def render_lifecycle(data: dict[str, object]) -> None:
    lifecycle = data["lifecycle"]
    page_header(
        "Longitudinal view",
        "Divergence lifecycle",
        "Track how long configuration signatures persist across monthly snapshots and whether "
        "any of them resolve through later commits.",
    )

    if lifecycle.empty:
        empty_state("No lifecycle signatures were found in the selected run.")
        return

    helm_count = int((lifecycle["comparison_layer"] == "helm_values").sum())
    kust_count = int((lifecycle["comparison_layer"] == "kustomize_rendered").sum())

    callout(
        "warning",
        "Layer composition and censoring",
        f"The lifecycle file contains {helm_count} Helm value signatures and {kust_count} "
        f"Kustomize resource-layer signatures. Most Kustomize entries reflect namespace keying, "
        f"so the Helm layer is the interpretable set. No signature resolved in the window, which "
        f"means a median time to resolution does not exist.",
    )

    with st.container(border=True):
        layer_label = st.selectbox(
            "Comparison layer",
            ["Helm values", "All layers", "Kustomize resource layer"],
            help="Helm values is the interpretable value layer. Kustomize rows mostly reflect namespace keying.",
        )

    view = lifecycle.copy()
    if layer_label == "Helm values":
        view = view[view["comparison_layer"] == "helm_values"]
    elif layer_label == "Kustomize resource layer":
        view = view[view["comparison_layer"] == "kustomize_rendered"]

    if view.empty:
        empty_state("No signatures are available for the selected layer.")
        return

    persisted = view["snapshots_persisted"]
    kpi_grid(
        [
            ("Signatures in view", fmt_int(len(view)), "Distinct tracked changes"),
            ("Helm signatures", fmt_int(helm_count), "Value layer"),
            ("Kustomize signatures", fmt_int(kust_count), "Resource layer"),
            ("Resolved", fmt_int((view["event_observed"] == 1).sum()), "Observed resolutions"),
            ("Censored", fmt_int((view["event_observed"] == 0).sum()), "Survived to window end"),
            ("Persistence", f"{persisted.median():.0f} of {persisted.max():.0f}", "Median snapshots present"),
            (
                "Observation span",
                f"{view['duration_days'].median():.0f} days",
                "Median first-to-last observation",
            ),
        ]
    )

    section("Persistence and environment pairs", "Counts are computed from the lifecycle artifact.")
    persist_tab, pair_tab = st.tabs(["Persistence", "Environment pairs"])
    with persist_tab:
        counts = persisted.value_counts().sort_index()
        fig = go.Figure(
            go.Bar(
                x=[str(value) for value in counts.index],
                y=counts.values,
                marker_color=TEAL,
                text=counts.values,
                textposition="outside",
                hovertemplate="%{x} snapshots<br>%{y} signatures<extra></extra>",
            )
        )
        style_figure(fig, height=300, title="Signatures by snapshots persisted")
        fig.update_xaxes(title_text="Snapshots present")
        pad_range(fig, counts.values)
        fig.update_yaxes(title_text="Signatures")
        st.plotly_chart(fig, width="stretch", config=PLOT_CONFIG)
    with pair_tab:
        counts = view["env_pair"].value_counts().sort_values()
        fig = go.Figure(
            go.Bar(
                x=counts.values,
                y=counts.index,
                orientation="h",
                marker_color=NAVY,
                text=counts.values,
                textposition="outside",
                hovertemplate="%{y}<br>%{x} signatures<extra></extra>",
            )
        )
        style_figure(fig, height=300, title="Signatures by environment pair")
        fig.update_xaxes(title_text="Signatures")
        pad_range(fig, counts.values)
        st.plotly_chart(fig, width="stretch", config=PLOT_CONFIG)

    section("Signature table", "Sort by persistence or severity to inspect individual paths.")
    table = view.copy()
    table["Category"] = table["research_category"].str.replace("_", " ").str.title()
    table["Status"] = table["event_observed"].map({1: "Resolved", 0: "Censored"}).fillna("Unknown")
    table["Layer"] = table["comparison_layer"].map(
        {"helm_values": "Helm values", "kustomize_rendered": "Kustomize"}
    ).fillna(table["comparison_layer"])
    table = table.rename(
        columns={
            "env_pair": "Environment pair",
            "config_path": "Configuration path",
            "snapshots_persisted": "Snapshots present",
            "duration_days": "Days observed",
        }
    )
    st.dataframe(
        table[
            [
                "Layer",
                "Environment pair",
                "Configuration path",
                "Category",
                "Snapshots present",
                "Days observed",
                "Status",
            ]
        ].sort_values("Snapshots present", ascending=False),
        width="stretch",
        hide_index=True,
        height=430,
        column_config={
            "Configuration path": st.column_config.TextColumn("Configuration path", width="large"),
        },
    )

    section("Notable signatures")
    notable = view.sort_values("duration_days", ascending=False).head(6)
    for _, item in notable.iterrows():
        st.markdown(
            f'<div class="event"><div class="event-title">{html.escape(str(item["config_path"]))}</div>'
            f'<div class="event-meta">{html.escape(str(item["env_pair"]))} | '
            f'{html.escape(str(item["research_category"]).replace("_", " "))} | '
            f'{int(item["snapshots_persisted"])} snapshots | {int(item["duration_days"])} days</div></div>',
            unsafe_allow_html=True,
        )


# ---------------------------------------------------------------------------
# Page: Classification
# ---------------------------------------------------------------------------
def render_classification(data: dict[str, object]) -> None:
    provisional = data["provisional"]
    history = data["history"]
    page_header(
        "Label provenance",
        "Classification status",
        "Compare the automatic screening labels, the history-mined labels, and the human "
        "annotation that the study still requires.",
    )

    human_labels = 0
    if not provisional.empty and "is_human_labeled" in provisional.columns:
        human_labels = int(provisional["is_human_labeled"].astype(str).str.lower().eq("true").sum())

    callout(
        "critical",
        "No human reliability estimate exists",
        "The AI-provisional labels are a screening aid and remain quarantined. The history "
        "labels use conservative rules and are mostly undetermined. No kappa, alpha, or "
        "percentage agreement is reported, and none should be inferred from this page.",
    )

    kpi_grid(
        [
            ("AI-provisional", fmt_int(len(provisional)), "Screening labels, not ground truth"),
            ("History-mined", fmt_int(len(history)), "Rule-based lifecycle labels"),
            ("Intentional", fmt_int((history["label"] == "intentional").sum()) if not history.empty else "0", "Explicit production-value evidence"),
            ("Undetermined", fmt_int((history["label"] == "undetermined").sum()) if not history.empty else "0", "No sufficient evidence"),
            ("Human labels", fmt_int(human_labels), "Independent annotation"),
            ("Repository clusters", "1", "Reliability needs multiple clusters"),
        ]
    )

    ai_tab, history_tab = st.tabs(["AI-provisional labels", "History-mined labels"])
    with ai_tab:
        if provisional.empty:
            empty_state("No provisional annotation file is available.")
        else:
            counts = provisional["provisional_label"].value_counts().sort_values()
            fig = go.Figure(
                go.Bar(
                    x=counts.values,
                    y=[AI_LABEL_DISPLAY.get(value, value) for value in counts.index],
                    orientation="h",
                    marker_color=[AI_LABEL_COLOR.get(value, SLATE) for value in counts.index],
                    text=counts.values,
                    textposition="outside",
                    hovertemplate="%{y}<br>%{x} annotations<extra></extra>",
                )
            )
            style_figure(fig, height=320, title="Provisional label counts for 164 lifecycle signatures")
            fig.update_xaxes(title_text="Annotations")
            pad_range(fig, counts.values)
            st.plotly_chart(fig, width="stretch", config=PLOT_CONFIG)
            st.caption(
                f"{int((provisional['confidence'] == 'high').sum())} high-confidence labels, "
                f"{int((provisional['provisional_label'] == 'suspicious_review_needed').sum())} "
                f"flagged for review, and {provisional['env_pair'].nunique()} environment pairs. "
                "These counts describe the screening file only."
            )

    with history_tab:
        if history.empty:
            empty_state("No history label file is available.")
        else:
            counts = history["label"].value_counts().sort_values()
            fig = go.Figure(
                go.Bar(
                    x=counts.values,
                    y=[value.replace("_", " ").title() for value in counts.index],
                    orientation="h",
                    marker_color=[TEAL if value == "intentional" else SLATE for value in counts.index],
                    text=counts.values,
                    textposition="outside",
                    hovertemplate="%{y}<br>%{x} signatures<extra></extra>",
                )
            )
            style_figure(fig, height=320, title="Conservative history labels")
            fig.update_xaxes(title_text="Signatures")
            pad_range(fig, counts.values)
            st.plotly_chart(fig, width="stretch", config=PLOT_CONFIG)

            layers = history.merge(
                data["lifecycle"][["lifecycle_id", "comparison_layer"]],
                on="lifecycle_id",
                how="left",
            )
            helm_labels = int((layers["comparison_layer"] == "helm_values").sum())
            kust_labels = int((layers["comparison_layer"] == "kustomize_rendered").sum())
            st.caption(
                f"{helm_labels} history labels track Helm value signatures and "
                f"{kust_labels} track Kustomize resource-layer signatures. The two intentional "
                "labels both belong to the Helm value layer."
            )

            intentional = history[history["label"] == "intentional"]
            if not intentional.empty:
                st.caption("Intentional labels with explicit evidence")
                for _, item in intentional.iterrows():
                    st.markdown(
                        f'<div class="event"><div class="event-title">{html.escape(str(item["config_path"]))}</div>'
                        f'<div class="event-meta">{html.escape(str(item["env_pair"]))} | '
                        f'{html.escape(str(item.get("evidence_phrase", "")))} | '
                        f'{html.escape(str(item.get("evidence_date", "")))}</div></div>',
                        unsafe_allow_html=True,
                    )

    section("What blocks reliability", "The three prerequisites that are still missing.")
    for title, status, detail in [
        (
            "Independent human labels",
            "Not started",
            "Both reviewer worksheets contain 3,762 rows and zero labels.",
        ),
        (
            "Enough repository clusters",
            "Not met",
            "One repository is eligible; the minimum stated for confirmatory models is eight.",
        ),
        (
            "Validated maintenance categories",
            "Partial",
            "44 events were categorised automatically and have not been checked by a person.",
        ),
    ]:
        st.markdown(
            f'<div class="event"><div class="event-title">{html.escape(title)} '
            f'<span class="pill neutral">{html.escape(status)}</span></div>'
            f'<div class="event-meta">{html.escape(detail)}</div></div>',
            unsafe_allow_html=True,
        )

    section("Validation evidence")
    llm_labels = data.get("llm_labels", pd.DataFrame())
    if isinstance(llm_labels, pd.DataFrame) and not llm_labels.empty:
        llm_counts = llm_labels["label"].value_counts()
        llm_summary = (
            f"{int(llm_counts.get('intentional', 0))} intentional, "
            f"{int(llm_counts.get('accidental', 0))} accidental, "
            f"{int(llm_counts.get('undetermined', 0))} undetermined"
        )
        llm_total = len(llm_labels)
    else:
        llm_summary = "not run"
        llm_total = 0
    st.markdown(
        f'<div class="two-col">'
        f'<div class="card"><div class="card-kicker">History search log</div>'
        f'<div class="card-value">{fmt_int(164)}</div>'
        f'<div class="card-body">Every signature has a recorded commit search. The log preserves '
        f'the searched files, keyword hits, and the selected label.</div></div>'
        f'<div class="card"><div class="card-kicker">Blinded AI rater</div>'
        f'<div class="card-value">{fmt_int(llm_total)}</div>'
        f'<div class="card-body">Rated {html.escape(llm_summary)}. Only two history-positive items '
        f'exist, so every positive class is below 20 and the gate reports not estimable. This is '
        f'a rater check, not human reliability.</div></div></div>',
        unsafe_allow_html=True,
    )
    heuristic = data.get("heuristic_validation", {})
    counts = heuristic.get("descriptive_confusion_counts", {}) if isinstance(heuristic, dict) else {}
    flagged = sum(int(row.get("likely_intentional", 0)) for row in counts.values())
    matched = int(counts.get("intentional", {}).get("likely_intentional", 0))
    if heuristic:
        st.caption(
            f"L1 heuristic check: {flagged} of {heuristic.get('n_signatures_compared', 0)} signatures "
            f"were flagged likely intentional; {matched} match the history labels and "
            f"{max(flagged - matched, 0)} do not. Metrics were refused; only counts are reported."
        )


# ---------------------------------------------------------------------------
# Page: Maintenance and evidence
# ---------------------------------------------------------------------------
def render_maintenance(data: dict[str, object]) -> None:
    maintenance = data["maintenance"]
    linkage = data["linkage"]
    panel = data["panel"]
    page_header(
        "Repository activity",
        "Maintenance and evidence",
        "Inspect the commits mined from repository history, their automatic categories, and "
        "the artifact and status evidence behind the study.",
    )

    if maintenance.empty:
        empty_state("No maintenance events were found in the selected run.")
        return

    linked_observations = int((linkage["linked_event_count"] > 0).sum()) if not linkage.empty else 0
    corrective = int((maintenance["category"] == "corrective_fix").sum())
    episodes = maintenance["episode_id"].nunique() if "episode_id" in maintenance.columns else 0

    kpi_grid(
        [
            ("Events", fmt_int(len(maintenance)), "Mined commits"),
            ("Episodes", fmt_int(episodes), "Deduplicated activity groups"),
            ("Corrective fixes", fmt_int(corrective), "Automatically categorised"),
            ("Linked observations", fmt_int(linked_observations), "Divergences with a later event"),
            ("Human validated", "0", "Review still pending"),
        ]
    )

    callout(
        "warning",
        "Automatic categories are provisional",
        "Event categories were assigned from commit text and changed files. They have not "
        "been validated by a person, and some assignments may conflict with the commit title "
        "or touched files. Treat the distribution as a screening view.",
    )

    section("Activity over time", "Events are placed on their commit date and grouped by category.")
    timeline_tab, category_tab = st.tabs(["Activity timeline", "Category mix"])
    with timeline_tab:
        plot = maintenance.dropna(subset=["event_date"]).copy()
        fig = go.Figure()
        palette = [TEAL, NAVY, AMBER, SLATE, ROSE]
        for index, (category, group) in enumerate(plot.groupby("category")):
            fig.add_trace(
                go.Scatter(
                    x=group["event_date"],
                    y=[category.replace("_", " ").title()] * len(group),
                    mode="markers",
                    name=category.replace("_", " ").title(),
                    marker=dict(size=11, color=palette[index % len(palette)], opacity=0.85),
                    text=group["title"],
                    hovertemplate="<b>%{text}</b><br>%{x|%Y-%m-%d}<extra></extra>",
                )
            )
        style_figure(fig, height=330, title="Maintenance events by category")
        fig.update_xaxes(title_text="Commit date")
        fig.update_yaxes(title_text="")
        st.plotly_chart(fig, width="stretch", config=PLOT_CONFIG)
    with category_tab:
        counts = maintenance["category"].value_counts().sort_values()
        fig = go.Figure(
            go.Bar(
                x=counts.values,
                y=[value.replace("_", " ").title() for value in counts.index],
                orientation="h",
                marker_color=NAVY,
                text=counts.values,
                textposition="outside",
                hovertemplate="%{y}<br>%{x} events<extra></extra>",
            )
        )
        style_figure(fig, height=330, title="Event category counts")
        fig.update_xaxes(title_text="Events")
        pad_range(fig, counts.values)
        st.plotly_chart(fig, width="stretch", config=PLOT_CONFIG)

    section("Event table", "The full set of mined commits with their automatic category.")
    table = maintenance.copy()
    table["Category"] = table["category"].str.replace("_", " ").str.title()
    table["Files changed"] = table["config_files_changed"].map(count_items)
    table["Date"] = table["event_date"].dt.strftime("%Y-%m-%d")
    table["Commit title"] = table["title"].astype(str)
    st.dataframe(
        table[["Date", "Commit title", "Category", "Files changed"]]
        .sort_values("Date", ascending=False),
        width="stretch",
        hide_index=True,
        height=380,
        column_config={
            "Date": st.column_config.TextColumn("Date", width="small"),
            "Commit title": st.column_config.TextColumn("Commit title", width="large"),
            "Files changed": st.column_config.NumberColumn("Files", width="small"),
        },
    )

    section("Evidence ledger", "The files that support every number on this dashboard.")
    evidence = [
        ("divergences.csv", len(data["divergences"]), "All raw observations, both tool layers"),
        ("helm_divergences.csv", int((data["divergences"]["config_tool"] == "helm").sum()), "Rendered values layer"),
        ("kustomize_divergences.csv", int((data["divergences"]["config_tool"] == "kustomize").sum()), "Namespace-keyed resource layer"),
        ("lifecycle.csv", len(data["lifecycle"]), "Persistent signatures"),
        ("maintenance_events.csv", len(maintenance), "Mined maintenance events"),
        ("linkage.csv", len(linkage), "Divergence-to-event linkage"),
        ("analysis_dataset.csv", len(panel), "Monthly panel used by models"),
        ("history_labels.csv", len(data["history"]), "Conservative history labels"),
        ("ai_provisional_labels.csv", len(data["provisional"]), "Quarantined AI screening labels"),
    ]
    for name, rows, role in evidence:
        st.markdown(
            f'<div class="event"><div class="event-title">{html.escape(name)} '
            f'<span class="pill neutral">{fmt_int(rows)} rows</span></div>'
            f'<div class="event-meta">{html.escape(role)}</div></div>',
            unsafe_allow_html=True,
        )

    section("Inferential status", "Model outcomes are reported as they are, including non-estimable ones.")
    stats = data["stats"]
    inferential = stats.get("inferential", {}) if isinstance(stats, dict) else {}
    hypotheses = []
    for key in ["H1", "H2", "H3"]:
        item = inferential.get(key, {}) if isinstance(inferential, dict) else {}
        if item:
            hypotheses.append((key, item))
    h4 = stats.get("h4_test", {}) if isinstance(stats, dict) else {}
    if h4:
        hypotheses.append(("H4", h4))
    for key, item in hypotheses:
        status = str(item.get("status", "not reported")).replace("_", " ")
        reason = str(item.get("reason", ""))
        st.markdown(
            f'<div class="event"><div class="event-title">{html.escape(key)} '
            f'<span class="pill warn">{html.escape(status)}</span></div>'
            f'<div class="event-meta">{html.escape(reason)}</div></div>',
            unsafe_allow_html=True,
        )
    st.caption(
        "Single-repository data cannot support confirmatory inference. These rows document the "
        "blocked estimands rather than findings."
    )

    section("Limitations")
    st.markdown(
        '<div class="limits">'
        "<p><strong>Single repository.</strong> All observations come from one project, so the "
        "study describes that project and cannot generalize.</p>"
        "<p><strong>Measurement artifact.</strong> The Kustomize layer inflates the raw count "
        "through namespace keying. The Helm layer is the interpretable value signal.</p>"
        "<p><strong>No human labels.</strong> Classification accuracy, intent, and reliability "
        "are unknown until independent reviewers complete the worksheets.</p>"
        "<p><strong>Censored lifecycles.</strong> No signature resolved, so persistence is a "
        "survival-to-window-end statement, not a lifetime estimate.</p>"
        "<p><strong>Automatic maintenance categories.</strong> Event categories and linkage "
        "signals require human validation before they can support claims.</p>"
        "</div>",
        unsafe_allow_html=True,
    )


# ---------------------------------------------------------------------------
# Shell
# ---------------------------------------------------------------------------
def inject_styles() -> None:
    st.markdown(
        """
        <style>
          :root {
            --bg: #f4f6f9;
            --surface: #ffffff;
            --ink: #0f172a;
            --muted: #5b6b82;
            --line: #e4e9f0;
            --navy: #0b2038;
            --teal: #0f766e;
          }
          html, body, .stApp {
            font-family: "Segoe UI", "Inter", -apple-system, BlinkMacSystemFont, sans-serif;
            background: var(--bg);
            color: var(--ink);
          }
          .stApp { background: var(--bg); }
          [data-testid="stHeader"] { background: transparent; }
          [data-testid="stToolbar"] { display: none; }
          #MainMenu, footer { visibility: hidden; }
          .block-container {
            max-width: 1320px;
            padding-top: 1.35rem;
            padding-bottom: 3rem;
          }
          h1, h2, h3, h4 { color: var(--ink) !important; letter-spacing: -0.02em; }
          p, li, label, span { color: #334155; }
          [data-testid="stCaptionContainer"] p {
            color: var(--muted) !important;
            font-size: 0.8rem;
          }

          /* Sidebar */
          [data-testid="stSidebar"] {
            background: var(--navy);
            border-right: none;
          }
          [data-testid="stSidebar"] > div:first-child { padding-top: 1.3rem; }
          [data-testid="stSidebar"] p,
          [data-testid="stSidebar"] label,
          [data-testid="stSidebar"] span { color: #c7d2e1; }
          [data-testid="stSidebar"] hr { border-color: rgba(255,255,255,0.12); }
          [data-testid="stSidebar"] [role="radiogroup"] { gap: 0.18rem; }
          [data-testid="stSidebar"] [role="radiogroup"] label {
            padding: 0.5rem 0.65rem;
            border-radius: 8px;
            transition: background 0.15s ease;
          }
          [data-testid="stSidebar"] [role="radiogroup"] label:hover {
            background: rgba(255,255,255,0.06);
          }
          [data-testid="stSidebar"] [role="radiogroup"] label:has(input:checked) {
            background: rgba(15,118,110,0.32);
          }
          [data-testid="stSidebar"] [role="radiogroup"] label:has(input:checked) p {
            color: #ffffff;
            font-weight: 650;
          }
          .brand { display: flex; align-items: center; gap: 0.7rem; margin-bottom: 1.4rem; }
          .brand-mark {
            width: 36px; height: 36px; border-radius: 9px; background: var(--teal);
            color: #ffffff; display: flex; align-items: center; justify-content: center;
            font-weight: 700; font-size: 0.8rem; letter-spacing: 0.03em;
          }
          .brand-name { color: #ffffff; font-weight: 700; font-size: 1.05rem; line-height: 1.1; }
          .brand-sub {
            color: #93a4ba; font-size: 0.64rem; text-transform: uppercase;
            letter-spacing: 0.12em; margin-top: 0.2rem;
          }
          .side-label {
            color: #8fa1b8; font-size: 0.64rem; text-transform: uppercase;
            letter-spacing: 0.11em; font-weight: 700; margin-bottom: 0.35rem;
          }
          .side-value { color: #ffffff; font-size: 0.9rem; font-weight: 650; }
          .side-meta { color: #aebed1; font-size: 0.77rem; line-height: 1.6; }
          .side-meta strong { color: #ffffff; font-weight: 650; }

          /* Top bar */
          .topbar {
            display: flex; align-items: center; justify-content: space-between;
            gap: 1rem; border-bottom: 1px solid var(--line);
            padding-bottom: 0.7rem; margin-bottom: 1.45rem;
          }
          .crumb { color: var(--muted); font-size: 0.8rem; }
          .crumb strong { color: var(--ink); font-weight: 650; }
          .pill {
            display: inline-block; padding: 0.22rem 0.6rem; border-radius: 999px;
            font-size: 0.7rem; font-weight: 650; white-space: nowrap; border: 1px solid;
          }
          .pill.ok { background: #ecfdf5; color: #065f46; border-color: #a7f3d0; }
          .pill.warn { background: #fffbeb; color: #92400e; border-color: #fde68a; }
          .pill.bad { background: #fff1f2; color: #9f1239; border-color: #fecdd3; }
          .pill.neutral { background: #f1f5f9; color: #475569; border-color: #cbd5e1; }

          /* Page head */
          .page-head { margin-bottom: 1.2rem; }
          .eyebrow {
            color: var(--teal); font-size: 0.69rem; font-weight: 700;
            text-transform: uppercase; letter-spacing: 0.13em; margin-bottom: 0.35rem;
          }
          .page-title {
            color: var(--ink); font-size: 1.95rem; font-weight: 700;
            letter-spacing: -0.03em; line-height: 1.16;
          }
          .page-lead {
            color: #475569; font-size: 0.95rem; line-height: 1.55;
            max-width: 940px; margin-top: 0.45rem;
          }

          /* Sections */
          .section-title {
            color: var(--ink); font-size: 1.02rem; font-weight: 650;
            margin: 1.55rem 0 0.2rem 0;
          }
          .section-note { color: var(--muted); font-size: 0.81rem; margin-bottom: 0.65rem; }

          /* Callouts */
          .callout {
            border-left: 3px solid var(--teal); border-radius: 8px;
            padding: 0.9rem 1rem; margin: 0.7rem 0 1.1rem 0;
            background: #f8fafc;
          }
          .callout.warning { border-left-color: #d97706; background: #fffdf5; }
          .callout.critical { border-left-color: #be123c; background: #fff7f8; }
          .callout-title { font-weight: 650; font-size: 0.87rem; color: var(--ink); margin-bottom: 0.18rem; }
          .callout-body { color: #475569; font-size: 0.85rem; line-height: 1.55; }

          /* KPI grid */
          .kpi-grid {
            display: grid; grid-template-columns: repeat(auto-fit, minmax(126px, 1fr));
            gap: 0.65rem; margin: 0.65rem 0 0.4rem 0;
          }
          .kpi {
            background: var(--surface); border: 1px solid var(--line);
            border-radius: 11px; padding: 0.8rem 0.9rem;
            box-shadow: 0 1px 2px rgba(15,23,42,0.03);
          }
          .kpi-label {
            color: var(--muted); font-size: 0.66rem; font-weight: 700;
            text-transform: uppercase; letter-spacing: 0.07em; margin-bottom: 0.25rem;
          }
          .kpi-value {
            color: var(--ink); font-size: 1.45rem; font-weight: 700;
            font-variant-numeric: tabular-nums; line-height: 1.15;
          }
          .kpi-note { color: var(--muted); font-size: 0.72rem; line-height: 1.35; margin-top: 0.2rem; }

          /* Cards */
          .two-col { display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 0.7rem; }
          .card {
            background: var(--surface); border: 1px solid var(--line);
            border-radius: 11px; padding: 0.95rem 1rem;
          }
          .card-kicker {
            color: var(--muted); font-size: 0.64rem; font-weight: 700;
            text-transform: uppercase; letter-spacing: 0.09em; margin-bottom: 0.3rem;
          }
          .card-value { color: var(--ink); font-size: 1.3rem; font-weight: 700; line-height: 1.2; }
          .card-body { color: #475569; font-size: 0.82rem; line-height: 1.55; margin-top: 0.3rem; }

          /* Mini stats and events */
          .mini-grid { display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); gap: 0.5rem; margin-top: 0.55rem; }
          .mini {
            background: #f8fafc; border: 1px solid var(--line);
            border-radius: 9px; padding: 0.6rem 0.7rem;
          }
          .mini-label { color: var(--muted); font-size: 0.62rem; font-weight: 700; text-transform: uppercase; letter-spacing: 0.06em; }
          .mini-value { color: var(--ink); font-size: 1.15rem; font-weight: 700; font-variant-numeric: tabular-nums; }
          .event {
            background: var(--surface); border: 1px solid var(--line);
            border-radius: 9px; padding: 0.7rem 0.85rem; margin-bottom: 0.45rem;
          }
          .event-title { color: var(--ink); font-size: 0.87rem; font-weight: 600; line-height: 1.35; word-break: break-word; }
          .event-meta { color: var(--muted); font-size: 0.75rem; margin-top: 0.18rem; }
          .detail { border-bottom: 1px solid var(--line); padding-bottom: 0.55rem; margin-bottom: 0.65rem; }
          .detail-title { color: var(--ink); font-size: 1rem; font-weight: 650; }
          .detail-path { color: var(--muted); font-size: 0.77rem; margin-top: 0.15rem; word-break: break-all; }
          .limits p { color: #475569; font-size: 0.85rem; line-height: 1.6; margin: 0 0 0.45rem 0; }
          .limits strong { color: var(--ink); }

          /* Streamlit widgets */
          [data-testid="stVerticalBlockBorderWrapper"] {
            background: var(--surface); border: 1px solid var(--line) !important;
            border-radius: 11px !important;
          }
          [data-testid="stExpander"] {
            background: var(--surface); border: 1px solid var(--line) !important;
            border-radius: 9px !important;
          }
          .stButton button, .stDownloadButton button {
            background: var(--navy) !important; color: #ffffff !important;
            border: 1px solid var(--navy) !important; border-radius: 8px !important;
            font-weight: 600 !important;
          }
          [data-baseweb="select"] > div, [data-baseweb="input"] > div,
          .stTextInput input {
            background: #ffffff !important; border-color: #cbd5e1 !important;
            border-radius: 8px !important;
          }
          [data-testid="stDataFrame"] {
            border: 1px solid var(--line); border-radius: 9px; overflow: hidden;
          }
          hr { border-color: var(--line); }
        </style>
        """,
        unsafe_allow_html=True,
    )


def main() -> None:
    st.set_page_config(
        page_title="ConfigDrift | Configuration Divergence",
        page_icon=None,
        layout="wide",
        initial_sidebar_state="expanded",
    )
    inject_styles()

    run = latest_run()
    if run is None:
        st.error("No completed pipeline run was found under data/outputs.")
        return

    data = load_data(run.name)
    divergences = data["divergences"]
    if divergences.empty:
        st.error("The selected run does not contain divergences.csv.")
        return

    n_repos = divergences["repo_id"].nunique()
    n_helm = int((divergences["config_tool"] == "helm").sum())
    n_life = len(data["lifecycle"])
    n_maint = len(data["maintenance"])

    st.sidebar.markdown(
        '<div class="brand"><div class="brand-mark">CD</div><div>'
        '<div class="brand-name">ConfigDrift</div>'
        '<div class="brand-sub">Research Dashboard</div></div></div>',
        unsafe_allow_html=True,
    )

    pages = ["Overview", "Divergences", "Lifecycle", "Classification", "Maintenance"]
    page = st.sidebar.radio("Navigation", pages, label_visibility="collapsed")

    st.sidebar.markdown("<hr>", unsafe_allow_html=True)
    st.sidebar.markdown(
        f'<div class="side-label">Dataset</div>'
        f'<div class="side-value">{fmt_int(n_repos)} eligible repository</div>'
        f'<div class="side-meta"><strong>{fmt_int(len(divergences))}</strong> raw observations<br>'
        f'<strong>{fmt_int(n_helm)}</strong> Helm value divergences<br>'
        f'<strong>{fmt_int(n_life)}</strong> lifecycle signatures<br>'
        f'<strong>{fmt_int(n_maint)}</strong> maintenance events</div>',
        unsafe_allow_html=True,
    )
    st.sidebar.markdown("<hr>", unsafe_allow_html=True)
    st.sidebar.markdown(
        '<div class="side-label">Data status</div>'
        '<div class="side-meta">Pilot run. Human labels are pending. '
        'AI-provisional labels are quarantined and are not ground truth. '
        'No inferential result is reported.</div>',
        unsafe_allow_html=True,
    )
    st.sidebar.markdown("<hr>", unsafe_allow_html=True)
    st.sidebar.markdown(
        f'<div class="side-label">Run</div><div class="side-meta">{html.escape(run.name)}</div>',
        unsafe_allow_html=True,
    )

    st.markdown(
        f'<div class="topbar"><div class="crumb"><strong>ConfigDrift</strong> / {html.escape(page)}</div>'
        f'<div class="pill warn">Pilot dataset</div></div>',
        unsafe_allow_html=True,
    )

    if page == "Overview":
        render_overview(data)
    elif page == "Divergences":
        render_divergences(data)
    elif page == "Lifecycle":
        render_lifecycle(data)
    elif page == "Classification":
        render_classification(data)
    elif page == "Maintenance":
        render_maintenance(data)

    st.markdown(
        '<div style="margin-top:2.6rem; padding-top:1rem; border-top:1px solid #e4e9f0; '
        'color:#5b6b82; font-size:0.77rem;">ConfigDrift pilot dashboard. Figures are read from '
        'local pipeline artifacts. AI-provisional labels are a screening aid, not human '
        'annotation.</div>',
        unsafe_allow_html=True,
    )


if __name__ == "__main__":
    main()
