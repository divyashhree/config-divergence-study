# ConfigDrift: Environment Configuration Divergence in Cloud-Native Projects

**An Empirical Study of Cross-Environment Configuration Divergence and Maintenance in Kubernetes Projects**

[![Python 3.13](https://img.shields.io/badge/python-3.13-blue.svg)](https://www.python.org/)
[![Tests Passing](https://img.shields.io/badge/tests-141%20passed-brightgreen.svg)](tests/)
[![Architecture](https://img.shields.io/badge/docs-Architecture-orange.svg)](ARCHITECTURE.md)
[![Methodology](https://img.shields.io/badge/docs-Methodology-purple.svg)](METHODOLOGY.md)
[![Reproducibility](https://img.shields.io/badge/docs-Reproducibility-success.svg)](REPRODUCIBILITY.md)
[![Features](https://img.shields.io/badge/Platform-Demonstration--Ready-blueviolet.svg)](FEATURE_UPGRADE_REPORT.md)

---

## Overview

ConfigDrift is an empirical research pipeline and software system investigating whether cross-environment configuration divergence between development, staging, and production in open-source Kubernetes projects (Helm charts and Kustomize overlays) is associated with subsequent software maintenance problems, bug fixes, synchronization commits, and corrective rework.

The system features an advanced, demonstration-ready platform combining a 17-stage empirical pipeline with 4 flagship interactive tools:
- 🕵️ **Configuration Drift Detective**: Deep environment comparison with explainable risk assessment.
- ⏳ **Configuration Time Machine**: Historical configuration evolution replay & Git mutation tracking.
- 🕸️ **Configuration Impact Graph**: Pure SVG multi-layer dependency graph linking resources and drift.
- 🤖 **AI Research Copilot**: Grounded empirical research assistant with strict hallucination guardrails.

The system emphasizes **methodological validity, transparency, and statistical rigor**:
- Distinguishes syntactic divergence ($L_0$), automated heuristic indicators ($L_1$), double-blind human ground-truth ($L_2$), and subsequent maintenance corroboration ($L_3$).
- Strictly investigates **statistical association without asserting causation**.
- Never fabricates data, simulated annotations, or statistical results.
- Uses real Git commit timestamps in UTC for longitudinal snapshot recovery.
- Employs Negative Binomial and Poisson Generalized Linear Models (GLMs) with exposure offsets and cluster-robust standard errors grouped by repository.
- Provides two Streamlit dashboards: a five-section research dashboard and a seven-page research console.

---

## Research Questions & Formal Hypotheses

- **RQ1 (Prevalence & Typology):** How prevalent is configuration divergence across environments, and what categories diverge most frequently?
- **RQ2 (Intentional vs. Accidental):** What proportion of observed cross-environment divergences represent intentional adaptations versus potentially accidental discrepancies?
- **RQ3 (Maintenance Association):** Is configuration divergence (specifically accidental divergence) associated with an increased frequency of subsequent configuration maintenance events?
  - **H1:** Higher divergence density $\to$ higher subsequent maintenance frequency.
  - **H2:** Accidental divergence has a stronger positive association with subsequent corrective maintenance than intentional divergence.
  - **H3:** Divergence is specifically associated with bug fixes and rework rather than routine updates.
- **RQ4 (Survival & Lifecycle):** How long do configuration divergences persist across consecutive monthly snapshots before modification or resolution?
  - **H4:** Dev–Prod divergence shows higher accidental rates than Staging–Prod divergence.
  - **H5:** Accidental divergences exhibit shorter survival before modification than intentional divergences.

---

## Quick Start

### 1. Installation

```bash
git clone https://github.com/example/config-divergence-study.git
cd config-divergence-study

python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

### 2. Fast Smoke Test (Built-in Fixtures)

Run the unified 17-stage research pipeline against test fixtures:

```bash
# Run all 17 stages on fixtures
python run_pipeline.py --fixtures

# Or use convenience wrapper
python run_full_pipeline.py --fixtures
```

### 3. Run Automated Tests

Execute the full 141-test test suite:

```bash
pytest tests/ -v
# 141 passed in ~1.1s
```

### 4. Launch Interactive Research Dashboard

```bash
streamlit run dashboard/interactive_app.py
```

Open `http://localhost:8501` for the research dashboard:
1. **Overview** — Study scope, verified counts, timeline, and workstream status.
2. **Divergences** — Filterable observations with the Helm/Kustomize layer caveat.
3. **Lifecycle** — Persistent signatures by comparison layer, with censoring stated.
4. **Classification** — Quarantined AI-provisional labels, history labels, and human-annotation blockers.
5. **Maintenance** — Mined events, automatic categories, evidence ledger, and non-estimable hypotheses.

The earlier seven-page research console remains available at `streamlit run dashboard/app.py`.

---

## Project Structure & Architecture

```
config-divergence-study/
├── config/
│   └── study_config.yaml         # Master study configuration (single source of truth)
├── src/
│   ├── analysis/                 # Descriptive, GLM regression, Kaplan-Meier & Cox PH
│   ├── casestudies/              # Evidence-backed case study generator
│   ├── classification/           # Automated heuristics, human worksheets, Cohen's kappa
│   ├── discovery/                # GitHub search and 9-criteria eligibility evaluation
│   ├── divergence/               # AST extractor, canonical taxonomy, metrics
│   ├── longitudinal/             # Git snapshot engine, temporal linkage, dataset builder
│   ├── maintenance/              # Multi-signal commit mining and episode grouping
│   ├── parsing/                  # Helm, Kustomize, AST normalizer, quantity conversions
│   ├── storage/                  # DuckDB + Parquet dual persistence
│   └── utils/                    # Config loader, git ops, secret HMAC hashing, logging
├── dashboard/
│   └── app.py                    # Comprehensive 7-tab Streamlit dashboard
├── tests/                        # 131-test automated suite (all passing)
│   ├── test_normalizer.py        # YAML AST parsing, quantity conversions, diffs
│   ├── test_helm_parser.py       # Helm chart discovery and merge semantics
│   ├── test_divergence.py        # Divergence extraction and taxonomy classification
│   ├── test_agreement.py         # Cohen's kappa, bootstrap CIs, adjudication
│   └── test_stage5_6.py          # Metrics, maintenance events, e2e integration
├── data/
│   ├── duckdb/                   # DuckDB database (configdrift.duckdb)
│   ├── outputs/                  # Execution artifacts per run ID
│   └── results/                  # Serialized RQ analysis JSONs
├── ARCHITECTURE.md               # System architecture and module mapping
├── METHODOLOGY.md                # Research methodology, criteria, and hypotheses
├── DATA_DICTIONARY.md            # Complete schemas for all tables and outputs
├── REPRODUCIBILITY.md            # Step-by-step reproduction guide
├── LIMITATIONS.md                # Threats to validity and engineering constraints
├── ANNOTATION_GUIDE.md           # Instructions for human annotators
├── PIPELINE_GUIDE.md             # Stage-by-stage CLI reference
├── PROJECT_COMPLETION_LOG.md     # Engineering audit and milestone log
├── run_pipeline.py               # Unified 17-stage research pipeline CLI
├── run_full_pipeline.py          # Convenience runner for full pipeline
├── assess_repos.py               # Standalone repository eligibility evaluator
└── requirements.txt              # Pinned dependencies
```

---

## Annotation Workflow (Two-Reviewer Design)

The study implements a two-reviewer annotation protocol over all 3,762 divergence observations (164 unique signatures):

- **Human annotation:** Blank worksheets are prepared for two independent human reviewers. Completing both enables genuine L2 ground truth and a human Cohen's κ via the dashboard upload tool.
- **No simulated agreement is reported.** AI-generated reviewer labels and the old 10-case agreement file were removed from results and quarantined under `data/quarantine/simulated_agreement/`. They are not human labels and are never cited.
- **Status:** Human inter-rater reliability is pending. No κ value is produced unless every input row is `source_type=human` and comes from two distinct reviewers.

---

- [Architecture & Module Dependencies](ARCHITECTURE.md)
- [Research Methodology & Hypotheses](METHODOLOGY.md)
- [Data Dictionary & Dataset Schemas](DATA_DICTIONARY.md)
- [Reproducibility Guide](REPRODUCIBILITY.md)
- [Threats to Validity & Limitations](LIMITATIONS.md)
- [Human Annotation Guide](ANNOTATION_GUIDE.md)
- [Pipeline CLI Reference](PIPELINE_GUIDE.md)
- [Engineering Completion Log](PROJECT_COMPLETION_LOG.md)
