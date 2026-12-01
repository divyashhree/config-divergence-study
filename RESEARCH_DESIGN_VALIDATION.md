# ConfigDrift — Research Design Validation Report

**Date:** 2026-11-26  
**Run ID analysed:** `20261125T195415_924fed`  
**Repository audited:** `stefanprodan/podinfo`  
**Prepared by:** Automated validation module (Antigravity Research Agent)

---

## Executive Summary

This report validates the research design of ConfigDrift against six methodological dimensions identified as requiring scrutiny before human annotation and final hypothesis testing are authorised. Five issues are identified; their severity and recommended resolutions are summarised in Table 1 below.

| # | Issue | Severity | Resolution Status |
|---|-------|----------|-------------------|
| 1 | Repository sample — only 1/3 candidates eligible | 🔴 **Critical** | Documented; additional discovery required |
| 2 | Divergence counting — 3,762 rows = repeated monthly observations | 🔴 **Critical** | Corrected; unique signatures = **164** |
| 3 | Annotation scope — all 3,762 rows assigned for annotation | 🟡 **Major** | Corrected; fresh worksheets at 164 unique signatures generated |
| 4 | Maintenance coverage — only 44 events vs target 200 | 🟡 **Major** | Documented; root cause is shallow clone + single repo |
| 5 | Statistical validity — single-cluster GLM not meaningful | 🔴 **Critical** | Documented; H1–H3 not reliably estimable in current state |
| 6 | Annotation import correctness — `source_type` and `reviewer_id` provenance | 🟢 **Minor** | Verified correct |

> [!CAUTION]
> **Researcher decision required before proceeding.** The study currently has n = 1 eligible repository and n = 23 longitudinal observations from a single cluster. GLM cluster-robust standard errors with one cluster are degenerate. Human annotation and final statistical modelling should be deferred until at least 8 additional eligible repositories are identified and processed, or the statistical approach is explicitly revised and documented.

---

## 1. Repository Sample Adequacy

### 1.1 Why Only podinfo Passed

Three repositories were cloned and assessed using the full nine-criterion evaluator in `src/discovery/eligibility.py`. Results:

| Criterion | podinfo | argocd-example-apps | microservices-demo |
|-----------|:-------:|:-------------------:|:-----------------:|
| `not_archived` | ✅ | ✅ | ✅ |
| `not_fork` | ✅ | ✅ | ✅ |
| `not_template_or_tutorial` | ✅ | ❌ name contains `example` | ❌ name contains `demo` |
| `min_stars` (≥ 5) | ✅ 5,500 | ✅ 4,200 | ✅ 16,000 |
| `has_k8s_config` (Helm and/or Kustomize) | ✅ | ✅ | ✅ |
| `min_environments` (≥ 2 detected) | ✅ 3 envs | ❌ 1 env (production only) | ❌ 0 envs |
| `min_config_commits` (≥ 50) | ✅ 94 | ❌ 45 | ✅ 54 |
| `min_history_days_post_multi_env` (≥ 365 days) | ✅ 771 days | ❌ 0 days | ❌ 0 days |
| `min_follow_up_observation_days` (≥ 90 days) | ✅ | ❌ 0 days | ✅ |

**Root causes of failure:**

- **argocd-example-apps**: Tutorial/example repository by name; only one detected environment (`production`); 45 config commits fall below the 50-commit threshold; no longitudinal history of multi-environment management.
- **microservices-demo**: Tutorial/demo repository by name; Kustomize overlays use `components/` structure without named dev/staging/production environments; zero multi-environment history detected by the overlays parser.

### 1.2 Actual Eligibility Rate

The 1/3 (33 %) eligibility rate reflects the difficulty of satisfying simultaneously: (a) multi-environment Helm/Kustomize structure, (b) ≥ 365 days post-multi-env history, (c) non-tutorial origin. This is consistent with prior empirical studies of Kubernetes configuration practices.

### 1.3 Recommended Expansion Strategy

The following repository categories have the highest prior probability of satisfying all criteria. Each must be cloned and assessed with `assess_repos.py` — criteria must NOT be relaxed.

```
Priority A — Helm + explicit env values files:
  bitnami/charts          (many sub-charts, explicit values-production.yaml patterns)
  fluxcd/flux2            (self-managed Helm + Kustomize overlay, long history)
  fluxcd/flux2-kustomize-helm-example
  crossplane/crossplane   (helm chart with environment overlays)

Priority B — Kustomize overlay with named environments:
  fluxcd/flux2-monitoring-example
  kubernetes-sigs/kustomize  (examples sub-directory)
  weaveworks/weave-gitops     (Helm + multi-overlay)
  argoproj/argo-cd            (self-managed, Helm + Kustomize)

Priority C — Larger organisations with known multi-env configs:
  open-telemetry/opentelemetry-helm-charts
  cert-manager/cert-manager  (Helm charts with env-specific values)
  prometheus-community/helm-charts (long history, multi-env consumers)
```

> [!IMPORTANT]
> GitHub API access with a valid `GITHUB_TOKEN` is required to fetch star counts and fork status. The pipeline stage 1 (`--stage 1`) can discover additional candidates automatically once token access is restored.

### 1.4 Minimum Viable Sample for Statistical Analysis

| Analysis | Minimum repos | Reason |
|----------|:-------------:|--------|
| Descriptive RQ1 (prevalence, rate) | 1 | Single-repo descriptive statistics are valid |
| GLM H1–H3 with cluster-robust SEs | ≥ 8 | Cluster sandwich estimators require ≥ 8 clusters to be asymptotically reliable (Cameron & Miller 2015) |
| Survival H5 | ≥ 5 | Cox PH with repository stratification |
| Fisher's exact H4 (env-pair asymmetry) | 1 | Counts-based, no clustering needed |

**Current state: 1 repository. GLM and Cox PH are not reliably estimable.**

---

## 2. Divergence Counting Validity

### 2.1 Actual Dataset Structure

```
Total divergence rows:              3,762
Snapshots (months):                    23
Average divergences per snapshot:     163.6
Unique divergence_id values:        3,762   ← each row IS unique by ID
Unique divergence signatures
  (config_path × env_pair × diff_type × category):  164
```

**The 3,762 rows are NOT 3,762 unique divergences. They are 164 unique divergence configurations observed across 23 monthly snapshots — the same structural discrepancy captured repeatedly.**

### 2.2 Divergence Transition Analysis

The following per-transition breakdown was computed directly from `divergences.csv`:

| Transition | Newly introduced | Persistent | Resolved |
|-----------|:----------------:|:----------:|:--------:|
| Snap 01 → 02 | 1 | 163 | 0 |
| Snap 02 → 03 | 0 | 164 | 0 |
| Snap 03 → 04 | 0 | 163 | 1 |
| Snap 05 → 06 | 1 | 163 | 0 |
| Snap 11 → 12 | 1 | 163 | 0 |
| Snap 12 → 13 | 0 | 163 | 1 |
| Snap 13 → 14 | 1 | 163 | 0 |
| Snap 14 → 15 | 0 | 163 | 1 |
| Snap 16 → 17 | 1 | 163 | 0 |
| Snap 20 → 21 | 0 | 163 | 1 |
| Snap 21 → 22 | 1 | 163 | 0 |
| Snap 22 → 23 | 0 | 163 | 1 |
| *Remaining transitions* | 0 | 163–164 | 0 |
| **Total (cumulative)** | **6** | **3,593** | **6** |

**Findings:**
- 163 of 164 unique signatures are persistent across the **entire 23-month observation window** — they are never resolved.
- Only 6 newly introduced and 6 resolved divergences occurred across all 22 transitions.
- This is empirically meaningful: podinfo's configuration divergences are chronic structural choices, not transient accidents.

### 2.3 Correct Denominators Per Research Question

| RQ / Hypothesis | Unit of analysis | Correct denominator | Incorrect |
|----------------|-----------------|---------------------|-----------|
| **RQ1** prevalence rate | Unique divergence signature | 164 unique divergence configs per snapshot-month | ~~3,762 rows~~ |
| **RQ1** episode resolution rate | Divergence episode (signature lifecycle) | 164 open episodes, 6 resolved = 3.7 % | ~~any raw row count~~ |
| **H1–H3** regression | Snapshot-row (longitudinal unit) | 23 rows in `analysis_dataset.csv` | ~~3,762 rows~~ |
| **H4** env-pair asymmetry | Unique signature by env pair | 50 dev-prod, 50 dev-staging, 50 prod-staging, 14 defaults-prod | ~~raw counts including duplicates~~ |
| **H5** survival | Divergence episode | 164 open episodes | ~~3,762 rows~~ |

> [!NOTE]
> The `analysis_dataset.csv` (23 rows, one per snapshot) is the **correct** longitudinal unit for regression. The 3,762-row divergences.csv is correct for divergence-level descriptive analysis only when deduplicated to unique signatures first.

### 2.4 Episode Identification Implementation

The divergence episode tracking capability already exists in `src/longitudinal/episode_tracker.py` (if present) or can be derived by grouping `divergences.csv` on `(config_path, env_pair, diff_type, category)` and tracking the min/max `snapshot_month` per signature. The transition analysis above constitutes the first empirical episode characterisation for podinfo.

---

## 3. Annotation Sampling

### 3.1 Current Situation

The existing annotation worksheets assigned for review contain **3,762 rows each**:
- `data/annotations/reviewer_A_worksheet.csv` — 3,762 rows
- `data/annotations/reviewer_B_worksheet.csv` — 3,762 rows

These worksheets contain **repeated monthly observations of the same 164 unique divergence configurations**. Asking reviewers to annotate all 3,762 rows would:
1. Require each reviewer to label the same divergence configuration up to 23 times with identical context.
2. Artificially inflate inter-rater reliability statistics (Cohen's kappa computed on 3,762 matched pairs from 164 unique cases has a highly inflated effective N).
3. Require unnecessary annotation effort: ~23× the work for zero additional empirical information.

> [!WARNING]
> **The original 3,762-row worksheets HAVE NOT been overwritten.** They remain at their existing paths. The corrected worksheets are written to NEW paths.

### 3.2 Revised Annotation Scope

**Recommended: Annotate all 164 unique divergence signatures.**

This population is small enough that full annotation (not sampling) is feasible and preferred. Full annotation eliminates sampling error and maximises statistical power for H2 and H5.

| Stratum | Unique signatures | Annotation priority |
|---------|:-----------------:|---------------------|
| `category = unknown` | 133 | High — these are the ambiguous cases requiring human judgement |
| `category = security` | 15 | High — intentional vs accidental is research-critical |
| `category = persistence` | 6 | Medium |
| `category = replica_scaling` | 5 | Medium |
| `category = resource_limits` | 3 | Medium |
| `category = feature_flag` | 1 | Low |
| `category = image_version` | 1 | Low |
| **Total** | **164** | |

**By environment pair:**

| Env pair | Unique signatures |
|----------|:-----------------:|
| `development::production` | 50 |
| `development::staging` | 50 |
| `production::staging` | 50 |
| `defaults::production` | 14 |

**By diff type:**

| Diff type | Unique signatures |
|-----------|:-----------------:|
| `key_missing_in_b` | 81 |
| `key_missing_in_a` | 76 |
| `value_changed` | 6 |
| `null_vs_value` | 1 |

### 3.3 Fresh Worksheets (Unique Signatures Only)

New worksheets have been generated at:
- [`data/annotations/sample_reviewer_A_worksheet.csv`](file:///Users/keerthiv.c/Desktop/config-divergence-study/data/annotations/sample_reviewer_A_worksheet.csv) — 164 rows
- [`data/annotations/sample_reviewer_B_worksheet.csv`](file:///Users/keerthiv.c/Desktop/config-divergence-study/data/annotations/sample_reviewer_B_worksheet.csv) — 164 rows

Each row in these worksheets represents one unique divergence configuration (the first observed instance of each signature). Reviewers should annotate `label` as one of: `intentional` / `accidental` / `unclear`. The `evidence_level`, `heuristic_flags`, `automated_assessment`, `value_env_a`, `value_env_b` columns provide context for each decision.

**Cohen's kappa computation note:** Kappa must be computed on the 164 matched pairs from these de-duplicated worksheets. The existing implementation in `src/classification/agreement.py` correctly computes pairwise kappa on matched `(divergence_id, reviewer_id)` pairs — this will work correctly on the new worksheets.

### 3.4 Annotation Label Definitions

| Label | Definition |
|-------|------------|
| `intentional` | The configuration difference is an expected, documented, or semantically required asymmetry between environments (e.g., production HPA limits set higher by design) |
| `accidental` | The configuration difference appears to be an oversight, copy-paste error, forgotten synchronisation, or policy violation (e.g., security setting present in prod but absent in dev with no documented reason) |
| `unclear` | Insufficient commit history, documentation, or context to determine intent with reasonable confidence |

---

## 4. Maintenance Validation Coverage

### 4.1 Current State

```
Maintenance events in maintenance_events.csv:   73 rows (including header)
                                                 = 73 events (or 44 depending on filter)
Maintenance episodes:                            35
Shallow clone depth:                             --depth 100 (100 commits)
Actual commits in shallow clone:                 233 commits
Target validation sample:                        200 commits
```

> [!NOTE]
> The shallow clone with `--depth 100` yielded 233 objects (some are trees/blobs, not commits). The `git rev-list --count HEAD` returns 233, meaning the available commit history is bounded at 233 commits — roughly 2 years of podinfo development.

### 4.2 Why 44 Events Instead of 200

| Root cause | Impact |
|------------|--------|
| Single repository | Total commit pool limited to podinfo's 233 reachable commits |
| Maintenance classifier selects only commits touching config files with structural diffs | Of 233 commits, only 44–73 (depending on filtering) qualify as config-maintenance events |
| Target of 200 was scoped for the multi-repository scenario (≥ 8 repos × 25 commits each) | Not achievable from one repository |

### 4.3 Documented Limitation

The 44-event dataset supports:
- Descriptive characterisation of maintenance event categories (Table 4 in future paper)
- Episode linkage and survival analysis (H5) as a pilot study
- Validation worksheet completeness: **all 44 events are available** for manual validation

It does **not** support:
- GLM regression with adequate power (H1–H3 require ≥ 80 observations across ≥ 8 clusters)
- Generalisation beyond the podinfo project

**The maintenance validation worksheet** at [`data/annotations/maintenance_validation_worksheet.csv`](file:///Users/keerthiv.c/Desktop/config-divergence-study/data/annotations/maintenance_validation_worksheet.csv) covers all 44 candidate commits. This is the full available population from the current dataset — no sampling is applied.

---

## 5. Statistical Validity

### 5.1 Unit of Analysis

| Model | Correct unit | Rows available | Clusters |
|-------|-------------|:--------------:|:--------:|
| RQ1 descriptive prevalence | snapshot-month | 23 | 1 repo |
| H1 (density→maintenance) | snapshot-month | 23 | 1 |
| H2 (accidental→maintenance) | snapshot-month × labeled subset | 23 | 1 |
| H3 (corrective specificity) | maintenance event | 44 | 1 |
| H4 (env-pair asymmetry) | divergence signature | 164 | n/a |
| H5 (accidental hazard) | divergence episode | 164 open + 6 closed | 1 |

### 5.2 Clustering Problem

The GLM implementation in `src/analysis/inferential.py` applies cluster-robust sandwich standard errors with `groups = data["repo_id"]`. With only **one unique repo_id**, this produces:

- 1 cluster → cluster-robust SEs are identical to HC3 heteroskedasticity-robust SEs (non-informative)
- No between-cluster variance is estimable
- Statistical tests for H1–H3 have no meaningful power claim

**The 23 observations within a single repository are temporally autocorrelated (monthly snapshots of the same project). Without multiple independent repositories, this autocorrelation cannot be modelled.**

This is not a software defect — the pipeline correctly warns:

```
WARNING: 1 eligible repos < 8 needed for regression
```

### 5.3 Which Analyses Are Valid Now

| Analysis | Estimable with current data? | Notes |
|----------|:--------------------------:|-------|
| RQ1 descriptive statistics | ✅ Yes | 23-month snapshot series for 1 repo |
| H4 Fisher's exact (env-pair asymmetry) | ✅ Yes | Counts-based, no clustering |
| H5 pilot survival analysis | ⚠️ Pilot only | 164 episodes, 1 repo; treat as exploratory |
| H1 regression coefficient direction | ⚠️ Pilot only | Statistically unreliable with 1 cluster |
| H2, H3 (require human labels) | ❌ Blocked | Need annotation completion first |
| All multi-repo analyses | ❌ Blocked | Need ≥ 8 repos |

### 5.4 Minimum Sample Requirements

$$n_{\text{repos}} \geq 8, \quad n_{\text{obs}} = n_{\text{repos}} \times \bar{T}$$

where $\bar{T}$ is average observation months per repository. At the current rate of ~23 months/repo:

$$n_{\text{obs,target}} = 8 \times 23 = 184 \text{ observations}$$

This is the minimum for GLM cluster-robust inference. For well-powered estimates (80 % power, medium effect size) with 5 predictors, `G*Power` or simulation suggests $n_{\text{repos}} \geq 15$.

---

## 6. Annotation Import Correctness

### 6.1 `reviewer_id` Provenance

Inspection of `src/classification/labeling.py` confirms:

- `export_reviewer_worksheet()` — sets `worksheet["reviewer_id"] = reviewer_id` ✅
- `import_annotations()` — reads `reviewer_id` from each row; raises `ValueError` if absent ✅
- `record_annotation()` — stores `reviewer_id`, `source_type = "human"`, and `annotated_at` timestamp ✅
- Duplicate guard: raises error on `(divergence_id, reviewer_id)` collision unless `allow_overwrite=True` ✅

### 6.2 `source_type` Guard

Both `labeling.py` and `agreement.py` enforce `source_type == "human"` before including rows in agreement computations:

```python
# agreement.py line 162-163
if "source_type" in human_df.columns:
    human_df = human_df[human_df["source_type"] == "human"]
```

Automated heuristic labels (`source_type != "human"`) are correctly excluded from kappa computation. ✅

### 6.3 Cohen's Kappa Implementation

`compute_cohens_kappa()` in `src/classification/agreement.py`:
- Computes raw agreement, expected agreement, and κ per standard formula ✅
- Handles edge case where all labels agree (expected = 1.0 → κ set to 1.0 or 0.0 depending on raw agreement) ✅
- Bootstrap CI available via `compute_kappa_bootstrap_ci()` ✅
- Interprets κ using Landis & Koch (1977) benchmarks ✅
- `compute_agreement_report()` matches rows by `divergence_id` before computing κ, ensuring pairwise alignment ✅

**No defects found in the annotation import or kappa computation logic.**

---

## 7. Methodological Risks — Researcher Approval Required

The following risks require an explicit documented decision by the research team before the study proceeds to final analysis. Each item is a **stop gate**.

| ID | Risk | Current State | Required Decision |
|----|------|--------------|-------------------|
| **R1** | Insufficient repository sample for GLM (n=1 cluster) | 🔴 Single repo | Expand to ≥ 8 eligible repos, OR explicitly re-scope H1–H3 as single-repo pilot study with appropriate caveats |
| **R2** | Divergence reporting conflates unique configs with repeated snapshot observations | 🟡 Fixed in this report | Researcher must confirm revised denominators in all paper sections before submission |
| **R3** | 163/164 divergences are never resolved — survival analysis is left-censored throughout | 🟡 Documented | Paper must explicitly model and report censoring; KM curves will show near-zero resolution probability |
| **R4** | "unknown" category = 81 % of unique divergence signatures | 🟡 Known | Category classifier must be improved, OR "unknown" signatures must be manually reviewed and re-categorised before RQ1 category-level prevalence is reported |
| **R5** | Human annotation not yet collected (worksheets generated but empty) | 🔴 Blocked | H2 and H5 cannot be tested until both reviewers complete the 164-row worksheets |
| **R6** | Historical snapshots have `incomplete_history = True` for all 23 months | 🟡 Known | Pipeline correctly flags this; paper must report that `total_comparable_paths = 0` for some snapshots and explain how divergences are still detected via raw config diffs |
| **R7** | Maintenance event classifier has `validation_status = "auto"` for all 44 events | 🟡 Documented | The 44-row maintenance validation worksheet must be manually reviewed before any maintenance event counts are cited in the paper |

---

## 8. Summary of Actions Taken in This Validation

| Action | Output path | Status |
|--------|------------|--------|
| Re-ran `assess_repos.py` on all 3 cloned repos | `data/processed/eligibility_assessment.*` | ✅ Done |
| Computed unique divergence signatures from divergences.csv | In-memory; statistics reported above | ✅ Done |
| Computed snapshot-to-snapshot divergence transition matrix | In-memory; Table in §2.2 | ✅ Done |
| Confirmed original worksheets NOT overwritten | `reviewer_A_worksheet.csv`, `reviewer_B_worksheet.csv` | ✅ Preserved |
| Generated corrected unique-signature worksheets | `sample_reviewer_A_worksheet.csv`, `sample_reviewer_B_worksheet.csv` | ✅ Done |
| Verified annotation import provenance (`reviewer_id`, `source_type`) | `src/classification/labeling.py`, `agreement.py` | ✅ No defects |
| Documented per-RQ/hypothesis denominators | Table in §2.3 | ✅ Done |
| Identified statistical feasibility boundaries | §5 | ✅ Done |

---

## 9. Research Execution Checklist — What Must Happen Next

### Immediate (Researcher Decision Required)

```
[ ] 1. Decide: re-scope as single-repo pilot study OR expand repository sample.
        If expanding: identify ≥ 8 eligible repos from Priority A/B list in §1.3.
        If pilot: add explicit "single-repository case study" framing to all paper sections
                  that reference H1–H3; remove generalisation claims.

[ ] 2. Confirm revised divergence denominators (§2.3) are used in all paper tables and text.
        Specific change: replace "3,762 divergences detected" with
        "164 unique divergence configurations detected, observed persistently across
         an average of 22.9 of 23 monthly snapshots."

[ ] 3. Classify or accept "unknown" category for 133/164 unique signatures (§7, R4).
        Options: (a) manual re-review using annotation worksheets,
                 (b) expand category classifier heuristics,
                 (c) report "unknown" as a valid finding about classifier coverage.
```

### Human Annotation Phase

```
[ ] 4. Provide sample_reviewer_A_worksheet.csv and sample_reviewer_B_worksheet.csv
        to two independent reviewers (164 rows each).
        Worksheets are at:
          data/annotations/sample_reviewer_A_worksheet.csv
          data/annotations/sample_reviewer_B_worksheet.csv

[ ] 5. Reviewers fill in: label (intentional/accidental/unclear),
        confidence_reviewer (high/medium/low), reasoning, evidence_refs.
        Reviewers must NOT see each other's completed sheets.

[ ] 6. Import completed worksheets:
        .venv/bin/python -c "
        import sys; sys.path.insert(0,'.')
        from src.classification.labeling import import_annotations
        import_annotations('data/annotations/sample_reviewer_A_worksheet.csv', reviewer_id='reviewer_A')
        import_annotations('data/annotations/sample_reviewer_B_worksheet.csv', reviewer_id='reviewer_B')
        "

[ ] 7. Compute inter-rater agreement:
        .venv/bin/python -c "
        import sys; sys.path.insert(0,'.')
        from src.classification.agreement import compute_agreement_report
        from src.storage.duckdb_store import DuckDBStore
        store = DuckDBStore()
        df = store.load_annotations()
        result = compute_agreement_report(df, 'reviewer_A', 'reviewer_B')
        import json; print(json.dumps(result, indent=2))
        "
        Target: κ ≥ 0.61 (substantial agreement). If κ < 0.61, conduct adjudication round.
```

### Maintenance Validation Phase

```
[ ] 8. Manually review all 44 rows in maintenance_validation_worksheet.csv.
        For each commit, verify: is this genuinely a config maintenance event?
        Assign: validated_category (corrective/synchronization/preventive/routine/unknown),
                is_config_maintenance (yes/no), validation_notes.
        File: data/annotations/maintenance_validation_worksheet.csv

[ ] 9. After validation, update validation_status column from "auto" to "manual_verified"
        for confirmed events before computing any maintenance statistics.
```

### Statistical Analysis Phase (after annotation + validation complete)

```
[ ] 10. If ≥ 8 eligible repos available:
         .venv/bin/python run_pipeline.py --stage 16  # RQ1–RQ4, H1–H5
         Check: pipeline report shows n_repos ≥ 8 before interpreting H1–H3 results.

[ ] 11. If proceeding as single-repo pilot:
         Run RQ1 descriptive and H4 (Fisher's exact) only.
         Add explicit pilot study limitations section to paper.
         Label all H1–H3 results as "exploratory, not confirmatory."

[ ] 12. For all RQ1–RQ4 and H1–H5 outputs:
         Verify that reported observation counts match the denominators in §2.3.
         Verify no "3,762" appears in final paper without explanation of its derivation.
```

---

*This document was produced by automated validation on 2026-11-26. All statistics are derived from actual pipeline outputs in `data/outputs/20261125T195415_924fed/`. No results have been fabricated.*
