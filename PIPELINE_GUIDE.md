# ConfigDrift: Pipeline Command Reference

This document provides a comprehensive command reference for running, configuring, and inspecting the 17-stage ConfigDrift empirical research pipeline.

---

## Command Syntax & Options

```bash
python run_pipeline.py [OPTIONS]
```

### Core Execution Options

| Flag | Argument | Description | Default |
|---|---|---|---|
| `--stage` | `N` or `N-M` | Run a specific stage or inclusive stage range (1 to 17) | `1-17` |
| `--fixtures` | *flag* | Run against built-in test fixtures (fast smoke test) | `False` |
| `--repo-path` | `PATH` | Path to a single repository root (bypasses GitHub discovery) | `None` |
| `--repo-id` | `ID` | Name/identifier for single repository mode (`owner/repo`) | `local/repo` |
| `--output-dir` | `PATH` | Root directory for output execution artifacts | `data/outputs` |
| `--max-candidates`| `INT` | Maximum candidate repositories to discover via GitHub API | `200` |
| `--annotations-csv`| `PATH` | Completed annotations CSV file to import in Stage 10 | `None` |
| `--skip-cached` | *flag* | Skip stages whose output files already exist in output directory | `False` |
| `--log-level` | `LEVEL` | Logging level (`DEBUG`, `INFO`, `WARNING`, `ERROR`) | `INFO` |

---

## Detailed Stage Reference

### Stage 1: GitHub Discovery
- **Action:** Queries GitHub Search API for Helm charts and Kustomize overlays.
- **Example:** `python run_pipeline.py --stage 1 --max-candidates 500`
- **Output:** `data/outputs/<run_id>/github_candidates.csv`

### Stage 2: Eligibility Assessment
- **Action:** Evaluates all 9 eligibility criteria (stars, commits, contributors, history days, multi-env configs, etc.).
- **Example:** `python run_pipeline.py --stage 2`
- **Output:** `data/outputs/<run_id>/eligibility_assessments.csv`

### Stage 3: Repository Cloning
- **Action:** Clones eligible repositories into `data/repos/`.
- **Example:** `python run_pipeline.py --stage 3`

### Stage 4: Monthly Historical Snapshots
- **Action:** Traverses Git commit histories using true UTC commit timestamps to identify the last active commit for each calendar month.
- **Example:** `python run_pipeline.py --stage 4`
- **Output:** `data/outputs/<run_id>/snapshots.csv`

### Stage 5: Helm Divergence Extraction
- **Action:** Discovers Helm values files, normalizes ASTs, resolves parent/child duplicate paths, and computes semantic divergences.
- **Example:** `python run_pipeline.py --stage 5`
- **Output:** `data/outputs/<run_id>/helm_divergences.csv`

### Stage 6: Kustomize Divergence Extraction
- **Action:** Evaluates Kustomize overlays using `kubectl kustomize` and structural fallbacks.
- **Example:** `python run_pipeline.py --stage 6`
- **Output:** `data/outputs/<run_id>/kustomize_divergences.csv`

### Stage 7: Heuristic Classification
- **Action:** Applies automated heuristic checks (cross-environment token detection, near-duplicate keys, odd-one-out keys, security weakening flags).
- **Example:** `python run_pipeline.py --stage 7`
- **Output:** `data/outputs/<run_id>/classified_divergences.csv`

### Stage 8: Storage Persistence
- **Action:** Persists raw and derived datasets into DuckDB tables (`data/duckdb/configdrift.duckdb`) and Parquet.
- **Example:** `python run_pipeline.py --stage 8`

### Stage 9: Generate Annotation Tasks
- **Action:** Samples divergences and generates blind review worksheets for two independent researchers.
- **Example:** `python run_pipeline.py --stage 9`
- **Output:** `data/outputs/<run_id>/annotation_tasks.csv`

### Stage 10: Import Human Annotations
- **Action:** Validates human annotations, checks for required fields, and updates ground-truth tables.
- **Example:** `python run_pipeline.py --stage 10 --annotations-csv /path/to/annotations.csv`

### Stage 11: Inter-Rater Agreement Analysis
- **Action:** Computes Cohen's kappa ($\kappa$), percent agreement, and bootstrap 95% confidence intervals.
- **Example:** `python run_pipeline.py --stage 11`
- **Output:** `data/outputs/<run_id>/agreement_report.json`

### Stage 12: Maintenance Event Mining
- **Action:** Mines configuration commit logs using word-boundary regex patterns and AST structural change verification.
- **Example:** `python run_pipeline.py --stage 12`
- **Output:** `data/outputs/<run_id>/maintenance_events.csv`

### Stage 13: Deduplication & Episode Grouping
- **Action:** Groups maintenance events into episodes using temporal proximity and author matching.
- **Example:** `python run_pipeline.py --stage 13`
- **Output:** `data/outputs/<run_id>/maintenance_episodes.csv`

### Stage 14: Divergence-Maintenance Linkage
- **Action:** Links divergences to subsequent maintenance events within strict forward-looking temporal windows.
- **Example:** `python run_pipeline.py --stage 14`
- **Output:** `data/outputs/<run_id>/divergence_maintenance_linkage.csv`

### Stage 15: Longitudinal Dataset Assembly
- **Action:** Aggregates snapshot metrics and subsequent maintenance outcomes with exposure offsets and covariates.
- **Example:** `python run_pipeline.py --stage 15`
- **Output:** `data/outputs/<run_id>/analysis_dataset.csv`

### Stage 16: Statistical Analysis
- **Action:** Executes descriptive distributions, count regressions (Poisson/NegBin GLM with cluster-robust standard errors), robustness checks, and survival analysis.
- **Example:** `python run_pipeline.py --stage 16`
- **Output:** `data/outputs/<run_id>/statistical_results.json`

### Stage 17: Case Studies & Final Manifest
- **Action:** Generates evidence-backed case studies with concrete commit SHAs and records execution manifest in DuckDB.
- **Example:** `python run_pipeline.py --stage 17`
- **Output:** `data/outputs/<run_id>/final_results.json`, `data/outputs/<run_id>/run_manifest.json`
