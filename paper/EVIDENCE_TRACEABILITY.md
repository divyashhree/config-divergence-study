# Evidence Traceability Matrix

Every quantitative claim in `ConfigDrift_IEEE_Paper.tex` and `ConfigDrift_IEEE_Paper.pdf` is traced below to its exact repository artifact, script, unit of observation, and verification status.

| Claim in Manuscript | Exact Value | Source Artifact | Producing Script / Module | Unit & N | Status |
|---|---|---|---|---|---|
| Initially assessed repositories | 3 (`podinfo`, `argocd-example-apps`, `microservices-demo`) | `data/processed/eligibility_assessment.csv` | `assess_repos.py` / `src/discovery/eligibility.py` | Repository ($N=3$) | Verified |
| Eligible repositories | 1 (`stefanprodan/podinfo`) | `data/processed/eligibility_assessment.csv` | `src/discovery/eligibility.py` | Repository ($N=1$) | Verified |
| Monthly snapshots recovered | 23 (of 29 calendar months, Jul 2024–Nov 2026) | `data/outputs/20261125T195415_924fed/snapshots.csv` | `src/longitudinal/snapshots.py` | Monthly commit ($N=23$) | Verified |
| Panel months used for regression | 21 (2 latest snapshots censored: <30 days follow-up) | `data/outputs/20261125T195415_924fed/analysis_dataset.csv` | `src/longitudinal/dataset.py` | Repository-month ($N=21$) | Verified |
| Observation span | 858 elapsed days (2024-07-12 to 2026-11-17 UTC) | `data/results/rq1_descriptive.json` | `src/longitudinal/snapshots.py` | Calendar span | Verified |
| Missing calendar months | 6 (`2024-08`, `2024-09`, `2024-12`, `2025-02`, `2025-04`, `2026-01`) | `data/results/rq1_descriptive.json` | `src/longitudinal/snapshots.py` | Calendar month | Verified |
| Repeated divergence observations | 3,762 | `data/outputs/20261125T195415_924fed/divergences.csv` | `src/divergence/extractor.py` | Snapshot $\times$ env-pair ($N=3{,}762$) | Verified |
| Unique divergence signatures | 164 | `data/outputs/20261125T195415_924fed/lifecycle.csv` | `src/longitudinal/dataset.py` | Unique path $\times$ env-pair ($N=164$) | Verified |
| Chronic persistent signatures | 163 / 164 (99.4%) across all 23 snapshots | `data/outputs/20261125T195415_924fed/lifecycle.csv` | `src/longitudinal/dataset.py` | Unique signature | Verified |
| New introductions / resolutions | 1 introduced (`redis.repository`), 0 resolved | `data/results/rq1_descriptive.json`, `lifecycle.csv` | `src/longitudinal/dataset.py` | Unique signature | Verified |
| Snapshot-level category counts | `unknown`: 3,059; `security`: 345; `persistence`: 138; `replica_scaling`: 115; `resource_limits`: 69; `feature_flag`: 23; `image_version`: 13 | `data/results/rq1_descriptive.json` | `src/analysis/descriptive.py` | Snapshot obs. ($N=3{,}762$) | Verified |
| Signature-level category counts | `unknown`: 133; `security`: 15; `persistence`: 6; `replica_scaling`: 5; `resource_limits`: 3; `feature_flag`: 1; `image_version`: 1 | `data/outputs/20261125T195415_924fed/lifecycle.csv` | `src/longitudinal/dataset.py` | Unique sig. ($N=164$) | Verified |
| Heuristic evidence levels | Snapshot: `L1`=3,519, `L0`=243; Unique: `L1`=153 (93.3%), `L0`=11 | `rq4_evolution.json`, `lifecycle.csv` | `src/classification/heuristics.py` | Snapshot / Signature | Verified |
| Candidate maintenance events | 44 commits (35 episodes): 39 routine, 2 corrective_fix, 2 unrelated, 1 resource_tune | `data/outputs/20261125T195415_924fed/maintenance_events.csv` | `src/maintenance/events.py` | Git commit ($N=44$) | Candidate (unvalidated) |
| Temporal linkage matches | 757 / 3,762 observations linked (156 high, 601 medium; 1 direct AST match) | `data/outputs/20261125T195415_924fed/linkage.csv` | `src/longitudinal/linkage.py` | Snapshot obs. | Verified |
| Negative Binomial GLM ($N=21$) | $\beta=-0.4824, SE=0.5623, \text{IRR}=0.6173, p=0.3909$, 95% CI $[0.205, 1.858]$ | `data/results/rq3_association.json` | `src/analysis/inferential.py` | Filtered panel ($N=21, K=1$) | Exploratory ($K=1$) |
| Survival analysis ($N=164$) | 0 resolution events, 164 right-censored, $S(t)=1.0$ | `data/results/rq4_survival.json` | `src/analysis/survival.py` | Unique sig. ($N=164$) | Uninformative ($E=0$) |
| Human annotation worksheets | 3,762 rows each for Reviewer A & Reviewer B (0 labels filled) | `data/annotations/reviewer_{A,B}_worksheet.csv` | `src/classification/labeling.py` | Snapshot observation ($N=3{,}762$) | Pending human input |
| Maintenance validation worksheet | 94 rows (44 candidate + 50 baseline, 0 completed) | `data/annotations/maintenance_validation_with_baseline.csv` | `src/maintenance/events.py` | Git commit ($N=94$) | Pending human input |
| LLM rater check (blinded) | 32 rated: 30 intentional, 1 accidental, 1 undetermined; 2 history positives (both intentional) | `data/labels/llm_labels.csv`, `data/outputs/20261125T195415_924fed/llm_validation.json` | `compute_llm_validation.py` | Rated item ($N=32$) | Unreliable (positive classes <20); not human reliability |
| L1 heuristic vs history labels | 164 compared: 10 `likely_intentional` (2 match the 2 history intentional, 8 do not), 154 ambiguous/insufficient | `data/outputs/20261125T195415_924fed/heuristic_validation.json` | `scripts/validate_heuristics.py` | Signature ($N=164$) | Not estimable (gate refused metrics) |
| Discovery candidates / verified eligible | 27 candidates; 1 verified (`podinfo`); 23 not assessed for environments | `data/raw_candidates.json`, `COHORT_EXPANSION_REPORT.md` | `run_github_discovery_v2.py`, `assess_eligibility_full.py` | Repository | Verified candidate count; eligibility unverified |
| Automated test suite | 194 passed, 1 skipped | `tests/` | `pytest -q` | Unit/integration tests | Verified 2026-12-10 |

