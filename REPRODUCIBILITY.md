# ConfigDrift: Reproducibility Guide

This document provides exact, step-by-step instructions for reproducing the entire ConfigDrift empirical research pipeline from a clean environment.

---

## 1. System Requirements

- **Operating System:** macOS (Apple Silicon / Intel) or Linux (Ubuntu 22.04+ / Debian 12+)
- **Python:** Python 3.13 (or 3.11+)
- **Kubernetes Client Tools:**
  - `kubectl` with `kubectl kustomize` support (v5.0+)
  - `helm` (optional; when absent, values-level comparison proceeds with graceful degradation)
- **Git:** Git 2.30+

---

## 2. Environment Setup

```bash
# 1. Clone repository
git clone https://github.com/example/config-divergence-study.git
cd config-divergence-study

# 2. Create and activate virtual environment
python3 -m venv .venv
source .venv/bin/activate

# 3. Install pinned dependencies
pip install --upgrade pip
pip install -r requirements.txt
```

---

## 3. Fast Smoke Test (Using Fixtures)

Verify that the entire 17-stage pipeline executes cleanly without network access:

```bash
# Run end-to-end against Helm chart fixtures
python run_pipeline.py --fixtures

# Or use the convenience script
python run_full_pipeline.py --fixtures
```

Verify that the output directory `data/outputs/<run_id>/` contains:
- `divergences.csv`
- `annotation_tasks.csv`
- `analysis_dataset.csv`
- `statistical_results.json`
- `final_results.json`
- `run_manifest.json`
- DuckDB updated at `data/duckdb/configdrift.duckdb`

---

## 4. Full Empirical Pipeline Execution

### Step 4.1: Configure Authentication (Recommended)

To discover hundreds of real repositories via GitHub Code Search without hitting unauthenticated rate limits (60 req/hr), set a GitHub Personal Access Token:

```bash
export GITHUB_TOKEN="ghp_your_token_here"
```

### Step 4.2: Execute Stages 1 to 9 (Discovery to Annotation Tasks)

```bash
python run_pipeline.py --stage 1-9 --max-candidates 200
```

This will:
1. Search GitHub for Helm and Kustomize repositories with environment configurations.
2. Evaluate all 9 eligibility criteria and log exclusion reasons.
3. Clone eligible repositories into `data/repos/`.
4. Generate monthly historical snapshots based on Git commit timestamps.
5. Extract semantic configuration divergences.
6. Apply automated heuristic checks (L0/L1 evidence).
7. Persist records to DuckDB and Parquet.
8. Generate double-blind human annotation task sheets in `data/outputs/<run_id>/annotation_tasks.csv`.

---

## 5. Human Annotation Workflow (Stages 10–11)

1. Two independent researchers annotate `annotation_tasks.csv`:
   - `reviewer_A` fills `label_A`, `confidence_A`, `notes_A`
   - `reviewer_B` fills `label_B`, `confidence_B`, `notes_B`
2. Save completed sheet as `data/outputs/<run_id>/annotations_complete.csv`.
3. Import annotations, calculate Cohen's Kappa ($\kappa$) with bootstrap confidence intervals, and execute disagreement adjudication:

```bash
python run_pipeline.py --stage 10-11 --annotations-csv data/outputs/<run_id>/annotations_complete.csv
```

---

## 6. Maintenance Mining, Longitudinal Modeling & Analysis (Stages 12–17)

```bash
python run_pipeline.py --stage 12-17
```

This will:
- Mine configuration commits and extract maintenance episodes.
- Link divergences to subsequent fixes and rework across 30, 90, and 180-day follow-up windows.
- Construct the longitudinal regression dataset.
- Fit Poisson and Negative Binomial GLMs with cluster-robust standard errors.
- Run Kaplan-Meier and Cox Proportional Hazards survival analysis.
- Generate evidence-backed case studies.

---

## 7. Interactive Research Dashboard

Launch the Streamlit research dashboard to inspect datasets, criteria distributions, and regression results:

```bash
streamlit run dashboard/app.py
```

Navigate to `http://localhost:8501` to view all 7 tabs:
1. 📊 Research Overview & Run Manifests
2. 🏛️ Repository Explorer & Eligibility Breakdown
3. 🔍 Divergence Explorer & Heuristic Evidence
4. 📝 Annotation Workflow & Cohen's Kappa Reliability
5. 🔧 Maintenance Event Mining & Episodes
6. 📈 Statistical Results & Hypothesis Tests
7. 🛡️ Data Quality & Validity Audit

---

## 8. Automated Test Suite

Run the full 131-test suite to verify parser correctness, normalizer AST transformations, and statistical routines:

```bash
pytest tests/ -v
```
All 131 tests must pass cleanly.
