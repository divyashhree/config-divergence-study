# ConfigDrift — Final Project Completion and Delivery Report

> **Superseded 2026-12-09.** Current verified state and remaining work are in
> `AUDIT_STATUS_20261209.md`. The study is not empirically complete: human labels,
> at least 8 repository clusters, and confirmatory inference are still missing.

**Date of Delivery:** November 26, 2026 (Audited & Reconciled Version)  
**Artifact Repository:** `/Users/keerthiv.c/Desktop/config-divergence-study`  
**Execution Context:** Unified 17-Stage Pipeline + In-Depth Empirical Execution  
**Status:** **RESEARCH SYSTEM COMPLETE & SCIENTIFICALLY AUDITED (HUMAN GROUND-TRUTH PENDING)**  

---

## 1. What Was Already Completed Prior to This Finalization

Prior to this finalization phase, the technical and methodological foundations of ConfigDrift had been engineered and verified:
- **Unified 17-Stage Pipeline:** Integrated in `run_pipeline.py` spanning candidate discovery, 9-criterion eligibility assessment, historical snapshot recovery (using real Git commit timestamps in UTC), Helm and Kustomize manifest extraction, AST structural diffing, automated heuristic classification, annotation task generation, maintenance event mining, episode linkage, longitudinal panel construction, count regression modeling, and case study generation.
- **Automated Test Suite:** 131 unit and integration tests passing (`tests/test_stage5_6.py` and unit suites across parsing, normalization, longitudinal dataset, and analysis modules).
- **Storage Subsystems:** DuckDB database initialized at `data/duckdb/configdrift.duckdb` with `annotations`, `derived`, and `raw` schemas, alongside Parquet files at `data/processed/parquet/`.
- **Streamlit Research Dashboard:** Multi-tab application in `dashboard/app.py` covering Research Overview, Repository Explorer, Divergence Explorer, Annotation & Reliability, Maintenance Analysis, Statistical Results, and Data Quality.
- **Preliminary Empirical Run:** Full pipeline execution against `stefanprodan/podinfo` resulting in run `20261125T195415_924fed`.
- **Initial Research-Design Validation:** Completed `RESEARCH_DESIGN_VALIDATION.md` detailing repository eligibility constraints and identifying the divergence repeated-observation denominator challenge.

---

## 2. What Was Completed During This Finalization

During this final delivery and scientific consistency phase, we resolved all open methodological and technical items:
1. **Reconciliation of Observation Window:**
   - Established exact chronology: 858 elapsed days spanning 29 calendar months (July 12, 2024 to November 17, 2026) across 23 recovered monthly snapshots (6 calendar months lacked qualifying configuration commits).
   - Documented that enforcing the 30-day post-snapshot observation window filter results in 21 analysis panel rows, while the unfiltered panel contains 23 rows.
2. **Persistence vs. Intentionality Demarcation:**
   - Proved that 163 of 164 divergence signatures (99.4%) persisted across all 23 snapshots, with 1 addition in October 2025 (`redis.repository`) and 0 resolutions.
   - **Corrected scientific interpretation:** Persistence indicates temporal stability, not proof of developer intentionality. 93.3% of unique signatures are classified as `ambiguous` by automated heuristics; intentionality remains undetermined pending $L_2$ human annotation.
3. **Survival Analysis Clarification:**
   - Documented that with zero resolution events ($E=0$), the Kaplan-Meier survival curve $S(t) = 1.0$ (100% right-censored at $T_{\text{max}} = 858$ days) provides **no empirical estimate of the resolution-time distribution** and must not be presented as proof that divergences are permanently unresolvable.
4. **Maintenance Linkage Audit & Bug Correction:**
   - Fixed CSV list-string parsing defect in `_split_pipe` and added `last_commit_date` fallback in `src/longitudinal/linkage.py`.
   - Discovered that while syntactic diffing detects exactly 1 direct path collision (`redis.repository`), resource-level linkage identifies 156 high-confidence matches and file-level linkage identifies 601 medium-confidence matches (linking 757 divergence observations to subsequent maintenance events).
   - Documented that lack of direct AST path collisions does not establish absence of indirect or template-mediated maintenance impacts.
5. **Statistical Grounding:**
   - Re-evaluated GLM count models: in this single-cluster exploratory study ($K=1$), no statistically significant association was detected between divergence density and subsequent maintenance ($p > 0.05$). Confirmatory testing requires $\ge 8$ independent clusters.
6. **Human Ground-Truth Protection:**
   - Preserved all reviewer worksheets without fabricating annotations, simulated labels, or artificial Cohen's $\kappa$ values.
7. **Deliverable Deliveries:**
   - Authored formal academic paper (`RESEARCH_PAPER.md`), presentation slides (`PRESENTATION_SLIDES.md`), conference poster (`PROJECT_POSTER.md`), and consistency audit (`SCIENTIFIC_CONSISTENCY_AUDIT.md`).

---

## 3. Empirical Data Actually Collected

| Data Artifact | Format | Row Count | File Path |
|:--------------|:------:|:---------:|:----------|
| Historical Snapshots | CSV | 23 | [`data/outputs/20261125T195415_924fed/snapshots.csv`](file:///Users/keerthiv.c/Desktop/config-divergence-study/data/outputs/20261125T195415_924fed/snapshots.csv) |
| Snapshot Divergence Observations | CSV / Parquet | 3,762 | [`data/outputs/20261125T195415_924fed/divergences.csv`](file:///Users/keerthiv.c/Desktop/config-divergence-study/data/outputs/20261125T195415_924fed/divergences.csv) |
| Helm Divergences | CSV | 312 | [`data/outputs/20261125T195415_924fed/helm_divergences.csv`](file:///Users/keerthiv.c/Desktop/config-divergence-study/data/outputs/20261125T195415_924fed/helm_divergences.csv) |
| Kustomize Divergences | CSV | 3,450 | [`data/outputs/20261125T195415_924fed/kustomize_divergences.csv`](file:///Users/keerthiv.c/Desktop/config-divergence-study/data/outputs/20261125T195415_924fed/kustomize_divergences.csv) |
| Divergence Lifecycle Items | CSV | 164 | [`data/outputs/20261125T195415_924fed/lifecycle.csv`](file:///Users/keerthiv.c/Desktop/config-divergence-study/data/outputs/20261125T195415_924fed/lifecycle.csv) |
| Maintenance Commits | CSV | 44 | [`data/outputs/20261125T195415_924fed/maintenance_events.csv`](file:///Users/keerthiv.c/Desktop/config-divergence-study/data/outputs/20261125T195415_924fed/maintenance_events.csv) |
| Maintenance Episodes | Deduplicated | 35 | [`data/outputs/20261125T195415_924fed/maintenance_events.csv`](file:///Users/keerthiv.c/Desktop/config-divergence-study/data/outputs/20261125T195415_924fed/maintenance_events.csv) |
| Linked Divergence Table | CSV | 3,762 | [`data/outputs/20261125T195415_924fed/linkage.csv`](file:///Users/keerthiv.c/Desktop/config-divergence-study/data/outputs/20261125T195415_924fed/linkage.csv) |
| Longitudinal Analysis Panel | CSV | 21 (or 23) | [`data/outputs/20261125T195415_924fed/analysis_dataset.csv`](file:///Users/keerthiv.c/Desktop/config-divergence-study/data/outputs/20261125T195415_924fed/analysis_dataset.csv) |
| Statistical Results | JSON | — | [`data/outputs/20261125T195415_924fed/statistical_results.json`](file:///Users/keerthiv.c/Desktop/config-divergence-study/data/outputs/20261125T195415_924fed/statistical_results.json) |
| DuckDB Master Store | DuckDB | 4 tables | [`data/duckdb/configdrift.duckdb`](file:///Users/keerthiv.c/Desktop/config-divergence-study/data/duckdb/configdrift.duckdb) |

---

## 4. Final Repository Cohort

### Primary Longitudinal Production Case Study
- **Repository:** `stefanprodan/podinfo`
- **GitHub Stars:** ~5,500
- **Environments Detected:** 3 (`development`, `staging`, `production`)
- **Configuration Technologies:** Helm (Values + Templates) and Kustomize (Bases + Overlays)
- **Observation Window:** July 12, 2024 to November 17, 2026 (858 elapsed days, 29 calendar months, 23 recovered snapshots)
- **Git Commits Scanned:** 233 reachable commits
- **Eligibility Assessment:** **PASSED ALL 9 STRICT CRITERIA**

### Excluded Candidates (Preserving Methodological Integrity)
- **`argoproj/argocd-example-apps`:** Excluded (5 criteria failed: matches tutorial/example naming pattern, only 1 environment detected, 45 config commits $< 50$, zero multi-env history days).
- **`GoogleCloudPlatform/microservices-demo`:** Excluded (4 criteria failed: matches demo naming pattern, zero named environment overlays, zero multi-env history days).

---

## 5. Final Divergence Statistics

Across the 858-day observation window:
- **Total Divergence Records:** 3,762
- **Unique Divergence Configurations:** **164**
- **Persistence Rate:** 163 of 164 (99.4%) persisted across all 23 monthly snapshots.
- **Resolution Rate:** 0.0% (zero divergences resolved; all right-censored at 858 days).
- **New Additions:** 1 (in October 2025: `redis.repository` in `defaults::production`).

### Breakdown by Category

| Category | Unique Signatures ($N=164$) | Prop. | Snapshot Rows ($N=3,762$) | Prop. | 95% Bootstrap CI |
|:---------|:---------------------------:|:-----:|:--------------------------:|:-----:|:----------------:|
| `unknown` | 133 | 81.1% | 3,059 | 81.3% | [79.8%, 82.6%] |
| `security` | 15 | 9.1% | 345 | 9.2% | [8.3%, 10.2%] |
| `persistence` | 6 | 3.7% | 138 | 3.7% | [3.1%, 4.3%] |
| `replica_scaling` | 5 | 3.0% | 115 | 3.1% | [2.5%, 3.6%] |
| `resource_limits` | 3 | 1.8% | 69 | 1.8% | [1.4%, 2.3%] |
| `feature_flag` | 1 | 0.6% | 23 | 0.6% | [0.4%, 0.8%] |
| `image_version` | 1 | 0.6% | 13 | 0.3% | [0.2%, 0.5%] |

---

## 6. Final Maintenance Statistics

- **Total Maintenance Commits Detected:** 44 commits
- **Total Maintenance Episodes:** 35 episodes (using 7-day quick-rework linkage window)
- **Commit Category Breakdown:** `routine` updates: 40 commits; `corrective` bug fixes: 4 commits
- **Divergence-to-Maintenance Linkage:**
  - 1 direct AST path match (`redis.repository`)
  - 156 high-confidence resource-level matches
  - 601 medium-confidence manifest file matches
  - Total linked divergence observations: 757 out of 3,762 (20.1%)

---

## 7. Human Annotation Status

- **Status:** **Worksheets Prepared & Exported; Genuine Human Review Pending**
- **Independent Reviewer Worksheets Delivered:**
  - [`data/annotations/sample_reviewer_A_worksheet.csv`](file:///Users/keerthiv.c/Desktop/config-divergence-study/data/annotations/sample_reviewer_A_worksheet.csv) (164 rows)
  - [`data/annotations/sample_reviewer_B_worksheet.csv`](file:///Users/keerthiv.c/Desktop/config-divergence-study/data/annotations/sample_reviewer_B_worksheet.csv) (164 rows)
- **Maintenance Validation Worksheet Delivered:**
  - [`data/annotations/maintenance_validation_with_baseline.csv`](file:///Users/keerthiv.c/Desktop/config-divergence-study/data/annotations/maintenance_validation_with_baseline.csv) (94 commits: 44 flagged + 50 baseline unflagged)
- **Integrity Safeguard:** Zero human annotations have been fabricated or simulated.

---

## 8. Final Research Question & Hypothesis Outcomes

| RQ / Hypothesis | Formal Description | Empirical Status | Result / Findings |
|:----------------|:-------------------|:----------------:|:------------------|
| **RQ1 (Prevalence)** | Types and frequencies of divergence | **Empirically Completed** | 164 unique signatures across 23 snapshots; 81.1% unclassified structural, 9.1% security, 3.7% persistence, 3.0% scaling. |
| **RQ2 (Reliability)** | Inter-rater agreement on intent | **Pending Human Review** | Protocol and 164-case worksheets ready. Zero simulated labels. |
| **RQ3 (Maintenance)** | Association between divergence & maintenance | **Empirically Completed (Case Study)** | Evaluated via GLM on 21–23 snapshot-months. |
| **$H_1$** | Divergence density $\to$ maintenance frequency | **Not Supported** | No statistically significant association detected ($\text{IRR} = 1.035, p = 0.953$; with 30d window: $\text{IRR} = 0.617, p = 0.391$). |
| **$H_2$** | Accidental vs. intentional fix rate | **Not Estimable** | Requires $L_2$ human ground-truth labels. |
| **$H_3$** | Category-specific maintenance effects | **Not Estimable** | Insufficient category variance across single repository. |
| **RQ4 (Lifecycle)** | Longitudinal persistence & survival | **Empirically Completed** | 99.4% persistent; 0 resolved; flat KM curve ($S(t)=1.0$) uninformative for resolution-time distribution. |
| **$H_4$** | Staging–Prod vs. Dev–Prod accidental rate | **Not Estimable** | Requires $L_2$ human ground-truth labels. |
| **$H_5$** | Accidental divergences resolved sooner | **Not Estimable** | Zero resolutions observed ($n=0$); survival 100% right-censored. |

---

## 9. Statistical Results and Limitations

### Statistical Models Summary
1. **Base Negative Binomial GLM ($N=23$):**
   - Dependent: `maintenance_event_count`, offset: $\ln(\text{observation\_days})$
   - $\beta = 0.0346, SE = 0.5898, z = 0.059, p = 0.953, \text{IRR} = 1.035$ (95% CI: $0.326$–$3.289$).
2. **Filtered Panel Negative Binomial GLM ($N=21$, $\ge 30$d follow-up):**
   - $\beta = -0.4824, SE = 0.5621, z = -0.858, p = 0.391, \text{IRR} = 0.617$ (95% CI: $0.205$–$1.859$).
3. **Kaplan-Meier Survival Analysis:**
   - $N = 164$ lifecycles, 0 events, 164 right-censored, median survival undefined ($> 858$ days).

### Methodological Limitations
- **Single-Cluster Constraint:** With 1 repository cluster, cluster-robust standard errors cannot eliminate longitudinal autocorrelation. Findings are strictly exploratory.
- **Left-Truncation and Right-Censoring:** Divergences were present at study inception and remained active through the latest snapshot.

---

## 10. Direct Links to Final Deliverables
- **Academic Paper:** [`RESEARCH_PAPER.md`](file:///Users/keerthiv.c/Desktop/config-divergence-study/RESEARCH_PAPER.md)
- **Consistency Audit:** [`SCIENTIFIC_CONSISTENCY_AUDIT.md`](file:///Users/keerthiv.c/Desktop/config-divergence-study/SCIENTIFIC_CONSISTENCY_AUDIT.md)
- **Conference Presentation:** [`PRESENTATION_SLIDES.md`](file:///Users/keerthiv.c/Desktop/config-divergence-study/PRESENTATION_SLIDES.md)
- **Conference Poster:** [`PROJECT_POSTER.md`](file:///Users/keerthiv.c/Desktop/config-divergence-study/PROJECT_POSTER.md)
- **Reviewer Instructions:** [`REVIEWER_INSTRUCTION_PACKAGE.md`](file:///Users/keerthiv.c/Desktop/config-divergence-study/REVIEWER_INSTRUCTION_PACKAGE.md)
- **Reviewer A Worksheet:** [`data/annotations/sample_reviewer_A_worksheet.csv`](file:///Users/keerthiv.c/Desktop/config-divergence-study/data/annotations/sample_reviewer_A_worksheet.csv)
- **Reviewer B Worksheet:** [`data/annotations/sample_reviewer_B_worksheet.csv`](file:///Users/keerthiv.c/Desktop/config-divergence-study/data/annotations/sample_reviewer_B_worksheet.csv)
- **Maintenance Validation Worksheet:** [`data/annotations/maintenance_validation_with_baseline.csv`](file:///Users/keerthiv.c/Desktop/config-divergence-study/data/annotations/maintenance_validation_with_baseline.csv)
- **Empirical Figures:** [`data/results/figures/`](file:///Users/keerthiv.c/Desktop/config-divergence-study/data/results/figures/)
