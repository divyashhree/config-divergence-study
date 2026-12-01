"""
Generate publication-quality vector figures (SVG + PDF) for the ConfigDrift IEEE paper.
All empirical plots read directly from verified project outputs in data/results/ and data/outputs/.
"""
from __future__ import annotations

import json
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
from matplotlib.patches import FancyBboxPatch
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
FIG_DIR = Path(__file__).resolve().parent / "figures"
FIG_DIR.mkdir(parents=True, exist_ok=True)

RUN_DIR = ROOT / "data" / "outputs" / "20261125T195415_924fed"
RESULTS_DIR = ROOT / "data" / "results"

# Restrained academic palette (IEEE-friendly, colorblind-safe)
NAVY = "#1B365D"
TEAL = "#0F766E"
SLATE = "#475569"
LIGHT_BG = "#F8FAFC"
BORDER = "#CBD5E1"
AMBER = "#B45309"
CRIMSON = "#991B1B"
BLUE = "#1D4ED8"
MUTED = "#94A3B8"

plt.rcParams.update({
    "font.family": "DejaVu Serif",
    "font.size": 9,
    "axes.titlesize": 10,
    "axes.labelsize": 9,
    "xtick.labelsize": 8,
    "ytick.labelsize": 8,
    "legend.fontsize": 8,
    "figure.facecolor": "white",
    "axes.facecolor": "white",
    "savefig.bbox": "tight",
    "savefig.pad_inches": 0.08,
})


def _save(fig, name: str) -> None:
    fig.savefig(FIG_DIR / f"{name}.svg", format="svg")
    fig.savefig(FIG_DIR / f"{name}.pdf", format="pdf")
    plt.close(fig)


def _box(ax, x, y, w, h, text, fc="#F8FAFC", ec=NAVY, tc="#0F172A", fontsize=8.2, bold=False, lw=1.1):
    patch = FancyBboxPatch(
        (x, y), w, h,
        boxstyle="round,pad=0.015,rounding_size=0.02",
        facecolor=fc, edgecolor=ec, linewidth=lw,
    )
    ax.add_patch(patch)
    ax.text(
        x + w / 2, y + h / 2, text,
        ha="center", va="center", fontsize=fontsize,
        color=tc, fontweight="bold" if bold else "normal",
        linespacing=1.25,
    )


def _arrow(ax, x1, y1, x2, y2, color=SLATE, lw=1.1):
    ax.annotate(
        "", xy=(x2, y2), xytext=(x1, y1),
        arrowprops=dict(arrowstyle="-|>,head_width=0.22,head_length=0.35", color=color, lw=lw),
    )


def make_fig1_architecture():
    fig, ax = plt.subplots(figsize=(7.2, 4.3))
    ax.set_xlim(0, 10)
    ax.set_ylim(0, 6.2)
    ax.axis("off")

    # Layer containers
    layers = [
        (0.2, 4.7, 9.6, 1.25, "Layer 1: Discovery & Historical Recovery", "#EFF6FF", "#93C5FD"),
        (0.2, 3.2, 9.6, 1.25, "Layer 2: Configuration Extraction & Divergence Detection", "#F0FDFA", "#5EEAD4"),
        (0.2, 1.7, 9.6, 1.25, "Layer 3: Evidence Classification, Maintenance Mining & Validation", "#FFFBEB", "#FCD34D"),
        (0.2, 0.2, 9.6, 1.25, "Layer 4: Persistence, Statistical Modeling & Interactive Workbench", "#F8FAFC", "#CBD5E1"),
    ]
    for x, y, w, h, title, fc, ec in layers:
        p = FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.02,rounding_size=0.05", facecolor=fc, edgecolor=ec, lw=1.0)
        ax.add_patch(p)
        ax.text(x + 0.15, y + h - 0.16, title, fontsize=8.2, fontweight="bold", color=NAVY, va="top")

    # Layer 1 boxes
    _box(ax, 0.35, 4.85, 2.05, 0.72, "GitHub Repositories\n(Candidate Cohort)", fc="white", ec=BLUE, fontsize=7.2)
    _box(ax, 2.75, 4.85, 2.1, 0.72, "Eligibility Gate\n(9 Strict Criteria)", fc="white", ec=BLUE, fontsize=7.2)
    _box(ax, 5.2, 4.85, 2.05, 0.72, "Git History Mining\n(UTC Commit Log)", fc="white", ec=BLUE, fontsize=7.2)
    _box(ax, 7.6, 4.85, 2.0, 0.72, "Monthly Snapshots\n(23 Checkpoints)", fc="white", ec=BLUE, fontsize=7.2)
    _arrow(ax, 2.4, 5.21, 2.75, 5.21)
    _arrow(ax, 4.85, 5.21, 5.2, 5.21)
    _arrow(ax, 7.25, 5.21, 7.6, 5.21)

    # Layer 2 boxes
    _box(ax, 0.35, 3.35, 2.1, 0.72, "Helm / Kustomize\nRendering & AST", fc="white", ec=TEAL, fontsize=7.2)
    _box(ax, 2.8, 3.35, 2.1, 0.72, "Env Identification\n(dev / staging / prod)", fc="white", ec=TEAL, fontsize=7.2)
    _box(ax, 5.25, 3.35, 2.05, 0.72, "Cross-Env Diff\n(Canonical YAML)", fc="white", ec=TEAL, fontsize=7.2)
    _box(ax, 7.65, 3.35, 1.95, 0.72, "Signature Tracking\n(164 Unique Sigs)", fc="white", ec=TEAL, fontsize=7.2)
    _arrow(ax, 8.6, 4.85, 1.4, 4.07, color=SLATE)
    _arrow(ax, 2.45, 3.71, 2.8, 3.71)
    _arrow(ax, 4.9, 3.71, 5.25, 3.71)
    _arrow(ax, 7.3, 3.71, 7.65, 3.71)

    # Layer 3 boxes
    _box(ax, 0.35, 1.85, 2.1, 0.72, "Taxonomy & Heuristics\n(L0 / L1 Indicators)", fc="white", ec=AMBER, fontsize=7.2)
    _box(ax, 2.8, 1.85, 2.1, 0.72, "Maintenance Mining\n(44 Candidate Commits)", fc="white", ec=AMBER, fontsize=7.2)
    _box(ax, 5.25, 1.85, 2.05, 0.72, "Temporal Linkage\n(AST / Resource / File)", fc="white", ec=AMBER, fontsize=7.2)
    _box(ax, 7.65, 1.85, 1.95, 0.72, "Human Annotation\n(L2: Pending)", fc="#FEF3C7", ec=AMBER, fontsize=7.2)
    _arrow(ax, 8.6, 3.35, 1.4, 2.57, color=SLATE)
    _arrow(ax, 2.45, 2.21, 2.8, 2.21)
    _arrow(ax, 4.9, 2.21, 5.25, 2.21)
    _arrow(ax, 7.3, 2.21, 7.65, 2.21)

    # Layer 4 boxes
    _box(ax, 0.5, 0.35, 2.6, 0.72, "DuckDB & Parquet Store\n(Analytical Tables)", fc="white", ec=NAVY, fontsize=7.2)
    _box(ax, 3.55, 0.35, 2.7, 0.72, "Statistical Engine\n(GLM, Bootstrap, KM)", fc="white", ec=NAVY, fontsize=7.2)
    _box(ax, 6.7, 0.35, 2.8, 0.72, "Streamlit Workbench\n(11 Analytical Views)", fc="white", ec=NAVY, fontsize=7.2)
    _arrow(ax, 1.85, 1.85, 1.85, 1.07, color=SLATE)
    _arrow(ax, 6.4, 1.85, 4.9, 1.07, color=SLATE)
    _arrow(ax, 3.1, 0.71, 3.6, 0.71)
    _arrow(ax, 6.2, 0.71, 6.7, 0.71)

    _save(fig, "fig1_architecture")


def make_fig2_methodology_workflow():
    fig, ax = plt.subplots(figsize=(7.2, 3.0))
    ax.set_xlim(0, 10.5)
    ax.set_ylim(0, 3.6)
    ax.axis("off")

    steps = [
        (0.2, 2.1, 1.8, 1.0, "1. Repo Screening\n9 strict gates\n(3 -> 1 eligible)", "#EFF6FF", BLUE),
        (2.3, 2.1, 1.8, 1.0, "2. Snapshot Grid\nMonthly Git\n(23/29 months)", "#EFF6FF", BLUE),
        (4.4, 2.1, 1.9, 1.0, "3. Render & Diff\nHelm/Kustomize\n(3,762 obs.)", "#F0FDFA", TEAL),
        (6.6, 2.1, 1.8, 1.0, "4. Signature Map\nCollapse to\n164 unique sigs", "#F0FDFA", TEAL),
        (8.7, 2.1, 1.6, 1.0, "5. Evidence L0-L1\nHeuristics\n(93.3% ambig.)", "#FFFBEB", AMBER),
    ]
    for x, y, w, h, txt, fc, ec in steps:
        _box(ax, x, y, w, h, txt, fc=fc, ec=ec, fontsize=7.8, bold=False)
    for i in range(len(steps) - 1):
        x1 = steps[i][0] + steps[i][2]
        x2 = steps[i + 1][0]
        _arrow(ax, x1, 2.6, x2, 2.6)

    bottom = [
        (1.0, 0.4, 2.4, 1.0, "6. Maintenance Mining\n44 candidate commits\n(35 episodes)", "#FFFBEB", AMBER),
        (4.1, 0.4, 2.4, 1.0, "7. Human Review (L2)\n164-case worksheets\n(Pending external)", "#FEF2F2", CRIMSON),
        (7.2, 0.4, 2.4, 1.0, "8. Statistical Synthesis\nDescriptive, NB-GLM,\nKaplan-Meier", "#F8FAFC", NAVY),
    ]
    for x, y, w, h, txt, fc, ec in bottom:
        _box(ax, x, y, w, h, txt, fc=fc, ec=ec, fontsize=7.8)
    _arrow(ax, 9.5, 2.1, 2.2, 1.4, color=SLATE)
    _arrow(ax, 3.4, 0.9, 4.1, 0.9)
    _arrow(ax, 6.5, 0.9, 7.2, 0.9)

    _save(fig, "fig2_methodology_workflow")


def make_fig3_multi_env_example():
    fig, ax = plt.subplots(figsize=(7.2, 2.8))
    ax.set_xlim(0, 10)
    ax.set_ylim(0, 3.4)
    ax.axis("off")

    ax.text(5.0, 3.22, "[ILLUSTRATIVE EXAMPLE] Cross-Environment Configuration Differences", ha="center", va="center",
            fontsize=9.5, fontweight="bold", color=NAVY)

    cols = [
        (0.15, "Dev (values-dev.yaml)",
         "replicaCount: 1\nimage:\n  tag: \"latest\"\nresources:\n  limits:\n    memory: 128Mi\nsecurityContext:\n  runAsNonRoot: false",
         "#F8FAFC", SLATE),
        (3.55, "Staging (values-stg.yaml)",
         "replicaCount: 2\nimage:\n  tag: \"6.7.0\"\nresources:\n  limits:\n    memory: 256Mi\nsecurityContext:\n  runAsNonRoot: true",
         "#F0FDFA", TEAL),
        (6.95, "Prod (values-prod.yaml)",
         "replicaCount: 4\nimage:\n  tag: \"6.7.0\"\nresources:\n  limits:\n    # omitted!\nsecurityContext:\n  runAsNonRoot: true",
         "#FEF2F2", CRIMSON),
    ]
    for x, title, code, fc, ec in cols:
        p = FancyBboxPatch((x, 0.25), 2.9, 2.7, boxstyle="round,pad=0.02,rounding_size=0.04", facecolor=fc, edgecolor=ec, lw=1.1)
        ax.add_patch(p)
        ax.text(x + 1.45, 2.75, title, ha="center", va="center", fontsize=7.4, fontweight="bold", color=ec)
        ax.text(x + 0.14, 2.45, code, ha="left", va="top", fontsize=7.2, family="monospace", color="#0F172A", linespacing=1.35)

    _save(fig, "fig3_multi_env_example")


def make_fig4_historical_lifecycle():
    snaps = pd.read_csv(RUN_DIR / "snapshots.csv")
    snaps["dt"] = pd.to_datetime(snaps["commit_date"])
    snaps = snaps.sort_values("dt")

    divs = pd.read_csv(RUN_DIR / "divergences.csv")
    counts = divs.groupby("snapshot_id").size().to_dict()
    snaps["sig_count"] = snaps["snapshot_id"].map(counts).fillna(0).astype(int)

    fig, ax = plt.subplots(figsize=(7.2, 2.8))
    ax.plot(snaps["dt"], snaps["sig_count"], marker="o", markersize=4.5, color=NAVY, linewidth=1.6, label="Observed divergences per snapshot")

    # Highlight missing months
    all_months = pd.date_range("2024-07-01", "2026-11-01", freq="MS")
    present_ym = set(snaps["snapshot_month"].astype(str))
    for m in all_months:
        ym = m.strftime("%Y-%m")
        if ym not in present_ym:
            ax.axvspan(m, m + pd.Timedelta(days=27), color="#FEE2E2", alpha=0.55)

    # Annotate October 2025 addition
    oct_row = snaps[snaps["snapshot_month"] == "2025-10"]
    if not oct_row.empty:
        dt_oct = oct_row["dt"].iloc[0]
        cnt_oct = oct_row["sig_count"].iloc[0]
        ax.annotate(
            "Oct 2025: +1 signature\n(redis.repository)\n0 resolutions",
            xy=(dt_oct, cnt_oct), xytext=(dt_oct - pd.Timedelta(days=150), cnt_oct - 22),
            fontsize=7.6, color=CRIMSON, fontweight="bold",
            arrowprops=dict(arrowstyle="->", color=CRIMSON, lw=1.0),
            bbox=dict(boxstyle="round,pad=0.25", fc="#FEF2F2", ec=CRIMSON, lw=0.8),
        )

    ax.set_ylim(120, 180)
    ax.set_ylabel("Unique Signatures")
    ax.set_xlabel("Snapshot Date (UTC, Jul 2024 – Nov 2026; 23 Recovered / 6 Missing Months)")
    ax.set_title("Longitudinal Divergence Stability in stefanprodan/podinfo (858 Days)", fontweight="bold", color=NAVY)
    ax.grid(True, linestyle="--", alpha=0.35, color=MUTED)

    miss_patch = mpatches.Patch(color="#FEE2E2", alpha=0.7, label="Missing calendar months (6)")
    ax.legend(loc="lower right", frameon=True, facecolor="white", edgecolor=BORDER)
    handles, labels = ax.get_legend_handles_labels()
    handles.append(miss_patch)
    labels.append("Missing months (6 of 29)")
    ax.legend(handles=handles, labels=labels, loc="lower right", frameon=True, facecolor="white", edgecolor=BORDER)

    _save(fig, "fig4_historical_lifecycle")


def make_fig5_detection_pipeline():
    fig, ax = plt.subplots(figsize=(7.2, 2.3))
    ax.set_xlim(0, 10.5)
    ax.set_ylim(0, 2.5)
    ax.axis("off")

    nodes = [
        (0.2, 0.7, 1.7, 1.1, "Raw Artifacts\nHelm values &\nKustomize YAML", "#F8FAFC", SLATE),
        (2.3, 0.7, 1.8, 1.1, "Template Render\nhelm template /\nkubectl kustomize", "#EFF6FF", BLUE),
        (4.5, 0.7, 1.8, 1.1, "Canonicalize\nUnits (1Gi, 1000m)\n& Secret Redact", "#F0FDFA", TEAL),
        (6.7, 0.7, 1.8, 1.1, "AST Traversal\nPairwise Env Diff\n(L0 Structural)", "#F0FDFA", TEAL),
        (8.9, 0.7, 1.4, 1.1, "Signature ID\nUUID5 Hash +\nTaxonomy", "#FFFBEB", AMBER),
    ]
    for x, y, w, h, txt, fc, ec in nodes:
        _box(ax, x, y, w, h, txt, fc=fc, ec=ec, fontsize=7.6)
    for i in range(len(nodes) - 1):
        _arrow(ax, nodes[i][0] + nodes[i][2], 1.25, nodes[i + 1][0], 1.25)

    _save(fig, "fig5_detection_pipeline")


def make_fig6_annotation_workflow():
    fig, ax = plt.subplots(figsize=(7.2, 2.5))
    ax.set_xlim(0, 10.5)
    ax.set_ylim(0, 2.8)
    ax.axis("off")

    _box(ax, 0.2, 0.9, 1.9, 1.0, "164 Unique Sigs\nExported Worksheets\n(L0 + L1 Context)", fc="#EFF6FF", ec=BLUE, fontsize=7.7)
    _box(ax, 2.7, 1.6, 2.0, 0.9, "Reviewer A (Blind)\nIntent + Confidence\n(0/164 completed)", fc="#FEF3C7", ec=AMBER, fontsize=7.7)
    _box(ax, 2.7, 0.3, 2.0, 0.9, "Reviewer B (Blind)\nIntent + Confidence\n(0/164 completed)", fc="#FEF3C7", ec=AMBER, fontsize=7.7)
    _box(ax, 5.3, 0.9, 2.0, 1.0, "Agreement Check\nCohen's kappa (κ)\n& 95% Bootstrap CI", fc="#F8FAFC", ec=SLATE, fontsize=7.7)
    _box(ax, 7.9, 0.9, 2.3, 1.0, "Adjudication -> L2\nConfirmed Intent Labels\n(Pending External Review)", fc="#FEF2F2", ec=CRIMSON, fontsize=7.7)

    _arrow(ax, 2.1, 1.55, 2.7, 2.05)
    _arrow(ax, 2.1, 1.25, 2.7, 0.75)
    _arrow(ax, 4.7, 2.05, 5.3, 1.55)
    _arrow(ax, 4.7, 0.75, 5.3, 1.25)
    _arrow(ax, 7.3, 1.4, 7.9, 1.4)

    _save(fig, "fig6_annotation_workflow")


def make_fig7_eligibility_results():
    elig = pd.read_csv(ROOT / "data" / "processed" / "eligibility_assessment.csv")
    criteria_order = [
        "not_fork", "not_archived", "not_template_or_tutorial", "min_stars",
        "has_k8s_config", "min_environments", "min_contributors",
        "min_config_commits", "min_history_days_post_multi_env", "min_follow_up_observation_days",
    ]
    short_names = [
        "Not Fork", "Not Archived", "Not Tutorial", "Stars >= 5",
        "Helm/Kustomize", "Envs >= 2", "Contrib >= 3",
        "Commits >= 50", "History >= 365d", "Follow-up >= 90d",
    ]
    repos = elig["repo_id"].tolist()
    mat = np.zeros((len(repos), len(criteria_order)))
    for i, raw_json in enumerate(elig["criteria_results_json"]):
        items = {d["criterion"]: d["passed"] for d in json.loads(raw_json)}
        for j, c in enumerate(criteria_order):
            mat[i, j] = 1.0 if items.get(c, False) else 0.0

    fig, ax = plt.subplots(figsize=(7.2, 2.3))
    cmap = matplotlib.colors.ListedColormap(["#FCA5A5", "#86EFAC"])
    ax.imshow(mat, cmap=cmap, aspect="auto", vmin=0, vmax=1)
    ax.set_xticks(range(len(short_names)))
    ax.set_xticklabels(short_names, rotation=28, ha="right", fontsize=7.5)
    ax.set_yticks(range(len(repos)))
    ax.set_yticklabels(repos, fontsize=8)
    for i in range(len(repos)):
        for j in range(len(criteria_order)):
            lbl = "PASS" if mat[i, j] == 1 else "FAIL"
            clr = "#14532D" if mat[i, j] == 1 else "#7F1D1D"
            ax.text(j, i, lbl, ha="center", va="center", fontsize=7, fontweight="bold", color=clr)
    ax.set_title("Repository Eligibility Screening Matrix (1 of 3 Candidates Eligible)", fontweight="bold", color=NAVY)
    _save(fig, "fig7_eligibility_results")


def make_fig8_divergence_distribution():
    with open(RESULTS_DIR / "rq1_descriptive.json") as f:
        rq1 = json.load(f)
    life = pd.read_csv(RUN_DIR / "lifecycle.csv")

    cats = list(rq1["distribution_stats"]["category_distribution"].keys())
    snap_counts = [rq1["distribution_stats"]["category_distribution"][c] for c in cats]
    sig_counts_map = life["category"].value_counts().to_dict()
    sig_counts = [sig_counts_map.get(c, 0) for c in cats]

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(7.2, 2.8), sharey=True)
    y = np.arange(len(cats))
    labels = [c.replace("_", " ").title() for c in cats]

    ax1.barh(y, snap_counts, color=NAVY, height=0.62)
    ax1.set_yticks(y)
    ax1.set_yticklabels(labels, fontsize=8)
    ax1.invert_yaxis()
    ax1.set_xlabel("Snapshot Observations (N = 3,762)")
    ax1.set_title("Snapshot-Level Observations", fontsize=9, fontweight="bold", color=NAVY)
    ax1.grid(axis="x", linestyle="--", alpha=0.35)
    for i, v in enumerate(snap_counts):
        ax1.text(v + 45, i, f"{v:,}", va="center", fontsize=7.5)
    ax1.set_xlim(0, max(snap_counts) * 1.18)

    ax2.barh(y, sig_counts, color=TEAL, height=0.62)
    ax2.set_xlabel("Unique Divergence Signatures (N = 164)")
    ax2.set_title("Unique Signatures", fontsize=9, fontweight="bold", color=TEAL)
    ax2.grid(axis="x", linestyle="--", alpha=0.35)
    for i, v in enumerate(sig_counts):
        ax2.text(v + 2.5, i, f"{v}", va="center", fontsize=7.5)
    ax2.set_xlim(0, max(sig_counts) * 1.18)

    _save(fig, "fig8_divergence_distribution")


def make_fig9_maintenance_workflow():
    fig, ax = plt.subplots(figsize=(7.2, 2.4))
    ax.set_xlim(0, 10.5)
    ax.set_ylim(0, 2.6)
    ax.axis("off")

    boxes = [
        (0.2, 0.7, 1.8, 1.1, "Git Commit Log\nWord-Boundary\nRegex + File Filter", "#EFF6FF", BLUE),
        (2.35, 0.7, 1.8, 1.1, "Candidate Events\n44 Commits\n(35 Episodes)", "#FFFBEB", AMBER),
        (4.5, 0.7, 1.9, 1.1, "Temporal Linkage\n1 Direct | 156 Res.\n601 File (757 obs.)", "#F0FDFA", TEAL),
        (6.75, 0.7, 1.8, 1.1, "Manual Validation\n94-Row Worksheet\n(Pending Review)", "#FEF2F2", CRIMSON),
        (8.9, 0.7, 1.4, 1.1, "NB-GLM Model\nIRR = 0.617\n(p = 0.391, N=21)", "#F8FAFC", NAVY),
    ]
    for x, y, w, h, txt, fc, ec in boxes:
        _box(ax, x, y, w, h, txt, fc=fc, ec=ec, fontsize=7.5)
    for i in range(len(boxes) - 1):
        _arrow(ax, boxes[i][0] + boxes[i][2], 1.25, boxes[i + 1][0], 1.25)

    _save(fig, "fig9_maintenance_workflow")


if __name__ == "__main__":
    make_fig1_architecture()
    make_fig2_methodology_workflow()
    make_fig3_multi_env_example()
    make_fig4_historical_lifecycle()
    make_fig5_detection_pipeline()
    make_fig6_annotation_workflow()
    make_fig7_eligibility_results()
    make_fig8_divergence_distribution()
    make_fig9_maintenance_workflow()
    print("Generated 9 vector figures (SVG + PDF) in", FIG_DIR)
