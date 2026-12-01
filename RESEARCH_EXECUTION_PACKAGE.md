# ConfigDrift: Empirical Research Execution Package

**Study Title:** ConfigDrift: Same App, Different Configs – An Empirical Study of Cross-Environment Configuration Divergence and Maintenance in Kubernetes Projects  
**Date:** 2026-11-26  
**Status:** Transitioned to Empirical Research Execution  
**Principal Investigator / Research Team Guide**  

---

## 1. Executive Summary

This package provides the complete operational blueprint and empirical assets to transition ConfigDrift from software development to empirical research execution.

All empirical components, worksheets, scripts, and analytical pipelines are prepared in strict adherence to empirical software engineering standards:
- **No data fabrication:** Worksheets contain genuine cases mined from real Git histories with blank ground-truth fields for independent human reviewers.
- **Strict eligibility enforcement:** All 9 eligibility criteria are evaluated without relaxation.
- **Multi-level evidence ladder ($L_0$ to $L_3$):** Syntactic divergences ($L_0$) and automated heuristics ($L_1$) are strictly segregated from ground-truth human annotations ($L_2$) and longitudinal maintenance corroboration ($L_3$).

---

## 2. Repository Discovery & Eligibility Audit Report

The study criteria were evaluated across cloned candidate repositories using `assess_repos.py`.

### Criteria Applied (Master Config: `config/study_config.yaml`):
1. `not_fork`: Must not be a GitHub fork.
2. `not_archived`: Must be an active repository.
3. `not_template_or_tutorial`: Must not be a tutorial, course demo, or starter template.
4. `min_stars`: Must have $\ge 5$ GitHub stars.
5. `has_k8s_config`: Must contain valid Helm chart(s) or Kustomize overlay(s).
6. `min_environments`: Must have $\ge 2$ distinct deployment environments identified.
7. `min_contributors`: Must have $\ge 3$ distinct commit contributors.
8. `min_config_commits`: Must have $\ge 50$ configuration commits.
9. `min_history_days_post_multi_env`: Must have $\ge 365$ days of commit history following first multi-environment configuration.
10. `min_follow_up_observation_days`: Must have $\ge 90$ days of observation follow-up.

### Assessment Results Summary:

| Repository | GitHub Stars | Environments Detected | Config Commits | Contributors | History Days | Eligibility Status | Exclusion / Inclusion Rationale |
|---|---|---|---|---|---|---|---|
| **`stefanprodan/podinfo`** | 5,500 | 3 (`dev`, `staging`, `prod`) | 94 | 16 | 771 days | **ELIGIBLE** | Meets all 9 criteria. Collaborative, active Kubernetes microservice with Helm & Kustomize. |
| **`argoproj/argocd-example-apps`** | 4,200 | 1 (`production`) | 45 | 23 | 0 days | **EXCLUDED** | Failed: name matches `example` pattern; only 1 environment detected; config commits ($45 < 50$); post-multi-env history ($0 < 365$). |
| **`GoogleCloudPlatform/microservices-demo`** | 16,000 | 0 | 54 | 8 | 0 days | **EXCLUDED** | Failed: name matches `demo` pattern; no cross-environment overlay pairs detected ($0 < 2$). |

*Database Record:* Complete per-criterion evaluations are stored in `data/duckdb/configdrift.duckdb` under table `raw.eligibility_assessments` and in Parquet at `data/processed/parquet/raw/eligibility_assessments.parquet`.

---

## 3. Batch Execution Workflow for Eligible Repositories

To analyze eligible repositories, researchers execute the unified 17-stage CLI runner:

```bash
# 1. Single repository end-to-end execution:
python run_pipeline.py --repo-path data/repos/<repo_dir> --repo-id <owner/repo> --output-dir data/outputs

# 2. Automated batch discovery and execution across candidates:
python run_pipeline.py --stage 1-9 --max-candidates 200
```

### Checkpointing & Cache Management:
Use `--skip-cached` to resume interrupted pipeline runs without recomputing expensive AST diffs or re-cloning repositories:
```bash
python run_pipeline.py --repo-path data/repos/podinfo --repo-id stefanprodan/podinfo --skip-cached
```

---

## 4. Empirical Datasets Generated (`stefanprodan/podinfo`)

The pipeline was executed against the complete Git history of eligible repository `stefanprodan/podinfo` (Run ID: `20261125T195415_924fed`):

1. **Historical Snapshots (Stage 4):**
   - **23 monthly snapshots** generated using true UTC Git commit timestamps (spanning July 2024 to November 2026).
   - Saved to: `data/outputs/20261125T195415_924fed/snapshots.csv`.
2. **Configuration Divergences (Stage 5 & 6):**
   - **3,762 total configuration divergences** extracted across all monthly snapshots.
   - Saved to: `data/outputs/20261125T195415_924fed/divergences.csv`.
3. **Automated Heuristic Indicators (Stage 7):**
   - Applied the 7 rule-based heuristic checks ($L_1$ evidence ladder).
   - Saved to: `data/outputs/20261125T195415_924fed/classified_divergences.csv`.
4. **Maintenance Events & Episodes (Stage 12 & 13):**
   - **44 configuration maintenance events** mined from Git commit logs.
   - Grouped into **35 deduplicated maintenance episodes**.
   - Saved to: `data/outputs/20261125T195415_924fed/maintenance_events.csv` and `maintenance_episodes.csv`.
5. **Longitudinal Analysis Dataset (Stage 15):**
   - **23 snapshot-level observation records** with exposure offsets, baseline maintenance frequencies, and follow-up window counts.
   - Saved to: `data/outputs/20261125T195415_924fed/analysis_dataset.csv`.

---

## 5. Double-Blind Human Annotation Worksheets

Two independent, blind annotation worksheets have been exported to `data/annotations/`:

- **Reviewer A Worksheet:** `data/annotations/reviewer_A_worksheet.csv`
- **Reviewer B Worksheet:** `data/annotations/reviewer_B_worksheet.csv`

### Structure of Worksheets:
Each row represents a sampled divergence case with complete context:
- `case_number`: Sequential case identifier.
- `divergence_id`: Deterministic UUID5 hash.
- `repo_id`, `commit_sha`, `commit_date`: Provenance tracking.
- `env_pair`: Environments compared (e.g., `defaults::production`, `development::production`).
- `config_path`: Dot-delimited configuration field path (e.g., `hpa.cpu`, `resources.limits.memory`).
- `diff_type`: Value changed, key missing, type changed, null vs value.
- `value_env_a` vs `value_env_b`: Exact compared values.
- `evidence_level`: $L_0$ (structural) or $L_1$ (heuristic indicator).
- `heuristic_flags` & `heuristic_rationale`: Contextual guidance from automated rules.
- **Fields to be completed independently by reviewer:**
  - `label`: `intentional` | `accidental` | `suspicious` | `undetermined`
  - `reviewer_confidence`: `high` | `medium` | `low`
  - `reasoning`: 1–2 sentence justification.
  - `evidence_refs`: Specific key, line number, or commit reference.

---

## 6. Maintenance Event Validation Worksheet (200-Commit Sample)

To validate the precision and recall of the automated commit miner (`src/maintenance/events.py`), a stratified validation sample was generated:

- **Worksheet Location:** `data/annotations/maintenance_validation_worksheet.csv`
- **Candidate Commits:** 44 commits (all available configuration maintenance commits in current repository history).
- **Columns for Researcher Review:**
  - `source_id`: Git commit SHA.
  - `event_date`: Commit timestamp.
  - `category`: Mined category (`corrective_fix`, `sync`, `rework`, `resource_tune`, `version_update`, `routine`).
  - `title`: Git commit message title.
  - `config_files_changed`: Exact files modified.
  - `changed_config_paths`: AST paths changed in commit.
  - **`human_validated_category`:** Blank column for manual researcher verification.
  - **`validation_notes`:** Blank column for reviewer notes.

---

## 7. Reviewer Instruction Package

The complete reviewer instruction guide is available in [REVIEWER_INSTRUCTION_PACKAGE.md](REVIEWER_INSTRUCTION_PACKAGE.md).

It provides:
- Operational definitions for all 12 canonical research taxonomy categories.
- Positive and negative examples of `intentional` vs. `accidental` divergence.
- Guidance on how to treat $L_1$ automated heuristic flags without biasing human judgment.
- Detailed instructions for handling disagreements during the consensus adjudication phase.

---

## 8. Research Progress & Dashboard View

The Streamlit dashboard (`dashboard/app.py`) has been upgraded with a dedicated **Empirical Research Progress Tracker** on Tab 1 (📊 Research Overview):

```bash
streamlit run dashboard/app.py
```

### Live Tracking Components:
1. **Data Collection Progress:** Total monthly snapshots, extracted divergences, and mined maintenance episodes.
2. **Annotation Completion Status:** Count of tasks generated vs completed by Reviewer A and Reviewer B.
3. **Maintenance Validation Progress:** Mined commits vs reviewed sample commits.
4. **Hypothesis Estimability Status:** Live indicators showing whether each hypothesis ($H_1$ to $H_5$) is estimable or awaiting ground-truth data.

---

## 9. Evaluability Matrix: Research Questions & Hypotheses

| RQ / Hypothesis | Focus | Current Evaluability Status | Required Data / Next Step |
|---|---|---|---|
| **RQ1** | Prevalence & Category Typology | **Evaluated on current data** | Full distributions, densities, and bootstrap 95% CIs computed. |
| **RQ2** | Intentional vs. Accidental Ratio | **Pending Human Data** | Automated L1 flags computed; true ground truth requires Reviewer A & B labels. |
| **RQ3** | Maintenance Association | **Partially Evaluated** | GLM count regression models running; see H1–H3 breakdown below. |
| **RQ4** | Divergence Lifecycle Survival | **Partially Evaluated** | Kaplan-Meier curves running; see H5 breakdown below. |
| **H1** | Divergence Density $\to$ Maintenance | **Evaluated (L0/L1)** | Poisson/NegBin GLM with exposure offset and cluster-robust SEs estimable. |
| **H2** | Accidental $>$ Intentional Impact | **Pending L2 Human Data** | Strictly requires `human_label` in analysis dataset. Returns `not_estimable`. |
| **H3** | Corrective Specificity | **Evaluated** | Tests IRR difference between bug fixes vs routine updates. |
| **H4** | Dev-Prod $>$ Staging-Prod Accidental | **Partially Evaluated** | Structural divergence asymmetry estimable; accidental rate requires L2 labels. |
| **H5** | Accidental Hazard $>$ Intentional | **Pending L2 Human Data** | Kaplan-Meier estimable; log-rank test requires $\ge 3$ accidental + $\ge 3$ intentional events. |

---

## 10. Research Execution Checklist & Team Instructions

### Phase 1: Expand Candidate Repository Pool (Data Collection Team)
- [ ] **Step 1.1:** Obtain a GitHub Personal Access Token to avoid unauthenticated 60 req/hr rate limits:
  ```bash
  export GITHUB_TOKEN="ghp_your_personal_access_token_here"
  ```
- [ ] **Step 1.2:** Run discovery to identify candidate repositories with Helm values or Kustomize overlays:
  ```bash
  python run_pipeline.py --stage 1 --max-candidates 500
  ```
- [ ] **Step 1.3:** Evaluate candidate eligibility against all 9 strict criteria:
  ```bash
  python assess_repos.py --candidates data/outputs/<run_id>/github_candidates.csv
  ```
- [ ] **Step 1.4:** Clone all eligible repositories into `data/repos/`.
- [ ] **Step 1.5:** Run batch snapshot generation, divergence extraction, and maintenance mining:
  ```bash
  python run_pipeline.py --stage 4-9
  ```

---

### Phase 2: Double-Blind Human Annotation (Reviewer Team)
- [ ] **Step 2.1:** Distribute `REVIEWER_INSTRUCTION_PACKAGE.md` to Reviewer A and Reviewer B.
- [ ] **Step 2.2:** Reviewer A independently annotates:
  `data/annotations/reviewer_A_worksheet.csv` $\to$ save as `data/annotations/reviewer_A_completed.csv`.
- [ ] **Step 2.3:** Reviewer B independently annotates:
  `data/annotations/reviewer_B_worksheet.csv` $\to$ save as `data/annotations/reviewer_B_completed.csv`.
- [ ] **Step 2.4:** Combine completed reviewer worksheets into master annotations file:
  ```bash
  python -c "
  import pandas as pd
  ra = pd.read_csv('data/annotations/reviewer_A_completed.csv')
  rb = pd.read_csv('data/annotations/reviewer_B_completed.csv')
  comb = pd.concat([ra, rb], ignore_index=True)
  comb['source_type'] = 'human'
  comb.to_csv('data/annotations/annotations_complete.csv', index=False)
  print('Merged annotations saved to data/annotations/annotations_complete.csv')
  "
  ```
- [ ] **Step 2.5:** Import annotations and run inter-rater reliability analysis:
  ```bash
  python run_pipeline.py --stage 10-11 --annotations-csv data/annotations/annotations_complete.csv
  ```
- [ ] **Step 2.6:** Review Cohen's kappa ($\kappa$), confusion matrix, and extract disagreements for consensus adjudication.

---

### Phase 3: Maintenance-Event Validation (DevOps/SE Expert)
- [ ] **Step 3.1:** Open `data/annotations/maintenance_validation_worksheet.csv`.
- [ ] **Step 3.2:** For each commit SHA, inspect the git commit message and diff.
- [ ] **Step 3.3:** Record `human_validated_category` (`corrective_fix`, `sync`, `rework`, `resource_tune`, `version_update`, `routine`, `unrelated`).
- [ ] **Step 3.4:** Run validation evaluation:
  ```bash
  python -c "
  import pandas as pd
  from src.maintenance.events import evaluate_validation_sample
  df = pd.read_csv('data/annotations/maintenance_validation_worksheet.csv')
  metrics = evaluate_validation_sample(df)
  print('Classifier Precision & Recall:', metrics)
  "
  ```

---

### Phase 4: Final Longitudinal Modeling & Hypothesis Testing
- [ ] **Step 4.1:** Re-run linkage and statistical analysis with ground-truth human annotations unlocked:
  ```bash
  python run_pipeline.py --stage 14-17
  ```
- [ ] **Step 4.2:** Inspect final statistical outputs:
  - `data/outputs/<latest_run>/statistical_results.json`
  - $H_1$, $H_2$, $H_3$ estimated via Negative Binomial GLM with cluster-robust standard errors.
  - $H_4$ Fisher's exact test of environment asymmetry.
  - $H_5$ Kaplan-Meier log-rank test and Cox Proportional Hazards regression.
- [ ] **Step 4.3:** Launch Streamlit dashboard to present interactive research findings:
  ```bash
  streamlit run dashboard/app.py
  ```
- [ ] **Step 4.4:** Compile empirical manuscript figures and tables from `data/outputs/<latest_run>/`.
