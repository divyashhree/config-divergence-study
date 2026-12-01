# ConfigDrift: System Architecture

## Overview

ConfigDrift is a multi-stage empirical research pipeline for detecting, classifying, and statistically analyzing environment configuration divergence in Kubernetes-based open-source projects. This document describes the system architecture, module structure, stage-to-module mapping, data flow, and directory layout.

---

## Architecture Diagram

```mermaid
flowchart TD
    subgraph Config["Configuration"]
        SC[config/study_config.yaml]
        UC[src/utils/config.py]
        SC --> UC
    end

    subgraph Utils["Core Utilities"]
        LOG[src/utils/logging_config.py]
        SEC[src/utils/secrets.py]
        GIT[src/utils/git_ops.py]
        UC --> LOG
        UC --> SEC
        UC --> GIT
    end

    subgraph Discovery["Stages 1–3 · Discovery & Acquisition"]
        GHS[src/discovery/github_search.py]
        ELG[src/discovery/eligibility.py]
        AR[assess_repos.py]
        CLONE[src/utils/git_ops.clone_repo]
        UC --> ELG
        GIT --> ELG
        GHS --> AR
        ELG --> AR
        AR --> CLONE
    end

    subgraph Snapshots["Stage 4 · Snapshot Engine"]
        SNAP[src/longitudinal/snapshots.py]
        GIT --> SNAP
    end

    subgraph Parsing["Stages 5–6 · Parsing & Semantic Diff"]
        NORM[src/parsing/normalizer.py]
        HELM[src/parsing/helm.py]
        KUST[src/parsing/kustomize.py]
        EXT[src/divergence/extractor.py]
        MET[src/divergence/metrics.py]
        SEC --> NORM
        NORM --> HELM
        NORM --> KUST
        HELM --> EXT
        KUST --> EXT
        EXT --> MET
    end

    subgraph Classification["Stages 7–11 · Taxonomy, Heuristics & Annotations"]
        TAX[src/divergence/taxonomy.py]
        HEU[src/classification/heuristics.py]
        LAB[src/classification/labeling.py]
        AGR[src/classification/agreement.py]
        TAX --> HEU
        EXT --> HEU
        HEU --> LAB
        LAB --> AGR
    end

    subgraph Maintenance["Stages 12–14 · Maintenance & Linkage"]
        EVT[src/maintenance/events.py]
        LNK[src/longitudinal/linkage.py]
        GIT --> EVT
        EVT --> LNK
        EXT --> LNK
    end

    subgraph Longitudinal["Stage 15 · Longitudinal Dataset"]
        DS[src/longitudinal/dataset.py]
        MET --> DS
        LNK --> DS
        EVT --> DS
    end

    subgraph Analysis["Stages 16–17 · Statistical Analysis & Cases"]
        DESC[src/analysis/descriptive.py]
        INF[src/analysis/inferential.py]
        SURV[src/analysis/survival.py]
        CASE[src/casestudies/builder.py]
        DS --> DESC
        DS --> INF
        DS --> SURV
        EXT --> CASE
        EVT --> CASE
    end

    subgraph Storage["Storage Layer"]
        DUCK[src/storage/duckdb_store.py]
        DB[(data/duckdb/configdrift.duckdb)]
        PARQ[(data/processed/parquet/)]
        DUCK --> DB
        DUCK --> PARQ
    end

    subgraph Dashboard["Interactive Exploration"]
        DASH[dashboard/app.py - 7 Tabs]
        DB --> DASH
        PARQ --> DASH
    end
```

---

## 17-Stage Pipeline Mapping

| Stage # | Stage Name | Module(s) | Primary Classes & Functions |
|---|---|---|---|
| **1** | GitHub Discovery | `src/discovery/github_search.py` | `search_github_repos()`, `fetch_pull_requests()`, `fetch_issues()` |
| **2** | Eligibility Assessment | `src/discovery/eligibility.py` | `assess_eligibility()`, `_criterion()`, `_find_first_multi_env_commit()` |
| **3** | Repository Cloning | `src/utils/git_ops.py` | `clone_repo()`, `is_shallow_clone()`, `get_head_sha()` |
| **4** | Monthly Snapshots | `src/longitudinal/snapshots.py` | `generate_monthly_snapshots()`, `_select_monthly_commits()` |
| **5** | Helm Divergence Extraction | `src/parsing/helm.py`<br>`src/divergence/extractor.py` | `parse_helm_chart()`, `extract_divergences()`, `compute_snapshot_summary()` |
| **6** | Kustomize Divergence Extraction | `src/parsing/kustomize.py`<br>`src/divergence/extractor.py` | `discover_kustomize_structures()`, `parse_kustomize_overlay()`, `extract_kustomize_divergences()` |
| **7** | Heuristic Classification | `src/classification/heuristics.py`<br>`src/divergence/taxonomy.py` | `apply_heuristics_batch()`, `classify_path()`, `classify_research_category()` |
| **8** | Persistence (DuckDB + CSV) | `src/storage/duckdb_store.py` | `save_table()`, `load_table()`, `record_run_manifest()` |
| **9** | Annotation Tasks Generation | `src/classification/labeling.py` | `generate_annotation_tasks()`, `export_reviewer_worksheet()` |
| **10** | Import Human Annotations | `src/classification/labeling.py` | `import_annotations_csv()`, `build_final_resolved_labels()` |
| **11** | Inter-Rater Agreement | `src/classification/agreement.py` | `compute_agreement_report()`, `compute_cohens_kappa()`, `compute_kappa_bootstrap_ci()` |
| **12** | Maintenance Event Mining | `src/maintenance/events.py` | `extract_maintenance_events()`, `_compute_commit_structural_changes()` |
| **13** | Deduplication & Episodes | `src/maintenance/events.py` | `deduplicate_events()` |
| **14** | Divergence-Maintenance Linkage | `src/longitudinal/linkage.py` | `link_divergences_to_maintenance()`, `identify_l3_corroborated_divergences()` |
| **15** | Longitudinal Dataset Assembly | `src/longitudinal/dataset.py` | `build_analysis_dataset()`, `build_divergence_lifecycle()` |
| **16** | Statistical Analysis | `src/analysis/descriptive.py`<br>`src/analysis/inferential.py`<br>`src/analysis/survival.py` | `describe_divergence_distribution()`, `evaluate_rq3_hypotheses()`, `run_robustness_checks()`, `run_survival_analysis()` |
| **17** | Case Studies & Reporting | `src/casestudies/builder.py`<br>`run_pipeline.py` | `build_case_studies()`, `record_run_manifest()` |

---

## Data Flow & Evidence Ladder

1. **L0 (Structural Divergence)**: YAML AST normalizer flattens and normalizes Kubernetes quantities (`1000m` -> `1.0`, `1Gi` -> `1073741824`). Parent/child path shadowing resolved.
2. **L1 (Automated Heuristics)**: Cross-environment token detection, near-duplicate key detection, odd-one-out detection, security weakening flags. Strictly labeled as automated heuristic indicators (never developer intent).
3. **L2 (Human Annotation & Adjudication)**: Two-reviewer blind annotation with Cohen's kappa calculation and structured consensus adjudication.
4. **L3 (Subsequent Corroboration)**: Temporal linkage to post-snapshot bug fixes and reverts. Clearly segregated to prevent data leakage in regression predictors.

---

## Directory Layout

```
config-divergence-study/
├── config/
│   └── study_config.yaml         # Master study configuration (single source of truth)
├── src/
│   ├── analysis/                 # Descriptive, inferential (GLM/Poisson/NegBin), survival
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
│   └── app.py                    # 7-tab Streamlit research dashboard
├── tests/                        # 131-test comprehensive test suite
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
├── PROJECT_COMPLETION_LOG.md     # Engineering milestone audit and log
└── README.md                     # Project overview and quick start
```
