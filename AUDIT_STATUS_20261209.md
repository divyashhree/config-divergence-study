# ConfigDrift Audit Status — 2026-12-09

> **Superseded 2026-12-10 by `AUDIT_STATUS_20261210.md`.** The test count is now 194 passed, 1 skipped. The cohort claim, validation checks, and corrections are recorded there.


This file records only claims checked against repository artifacts. Items that
need human input, external credentials, or more repository clusters are marked
as remaining work, not as completed research.

## Verified artifacts

| Item | Value | Evidence |
|---|---|---|
| Test suite | 147 passed, 1 warning | `python -m pytest -q` |
| Snapshots | 23 | `data/outputs/20261125T195415_924fed/snapshots.csv` |
| Observation span | 858 days | same |
| Unique divergence signatures | 164 | `lifecycle.csv` |
| Persistent signatures | 163 of 164 across 23 snapshots | `lifecycle.csv` (`snapshots_persisted == 23`) |
| Introduced / resolved | 1 introduced (`redis.repository`), 0 resolved | `lifecycle.csv` |
| Divergence observations | 3,762 | `divergences.csv` |
| Panel months used for regression | 21 (2 snapshots censored below 30 days) | `analysis_dataset.csv` |
| Linked observations | 757 of 3,762 (156 high, 601 medium) | `linkage.csv`; `count_linked_observations` |
| Maintenance events | 44 commits, 35 episodes | `maintenance_events.csv` |
| Maintenance commit existence | 44 of 44 SHAs present; 44 of 44 event dates match committer UTC | `data/processed/maintenance_event_audit.csv` |
| Maintenance category conflicts | 3 flagged for review | same |
| Repositories assessed / eligible | 3 / 1 | `data/processed/eligibility_assessment.csv` |
| Human worksheets | 3,762 rows each, 0 labels | `data/annotations/reviewer_{A,B}_worksheet.csv` |
| Human kappa | none computed | worksheets blank; no human-labelled file |
| Significance test | exploratory only, `K=1`, `N=21`, p=0.3909 | `data/results/rq3_association.json` |
| References | 7 manuscript refs and 8 BibTeX keys verified | `paper/REFERENCE_VERIFICATION.md` |

## Corrections made in this session

- Missing repository metadata no longer implies a full 90-day follow-up; the
  latest snapshot commit is used. Regression test added in
  `tests/test_reconciliation.py`.
- Stage 14 now counts linked observations from the persisted `linkage.csv`.
  `final_results.json` was regenerated with `reconcile_counts.py`: `with_events`
  0 → 757, stage 15 rows 23 → 21.
- RQ3 top-level `n_observations` corrected from 23 to 21.
- Simulated reviewer agreement removed from `data/results/rq2_classification.json`,
  the dashboard, README, LIMITATIONS, and threats-to-validity text. Legacy files
  moved to `data/quarantine/simulated_agreement/`.
- `compute_agreement_report` now refuses to compute kappa unless every row is
  `source_type=human` and reviewer IDs are distinct.
- `save_table(..., mode="append")` no longer replaces the Parquet export with
  only the newest rows; the full table is written. Regression test added.
- Four unlocatable manuscript references were replaced with verified works; DOIs
  and verification method are recorded in `paper/REFERENCE_VERIFICATION.md`.
- Evidence traceability updated for 21 panel months, 3,762-row human worksheets,
  and 147 tests.

## Remaining work (not completed)

1. **Human labels.** Both human worksheets are blank. No human kappa exists.
   Two independent reviewers must fill them, then stages 10–11 can run.
2. **Repository cohort.** Only one repository is eligible. Confirmatory models
   need at least 8 independent repository clusters; none were added in this
   session.
3. **SEART discovery.** No SEART artifact or credential is present. Discovery
   still uses the GitHub API (60 requests/hour unauthenticated).
4. **Maintenance validation.** Event categories are heuristic and unvalidated.
   Three of 44 events have an obvious title/file conflict with their assigned
   category; all 44 need independent human review.
5. **Confirmatory inference.** The Negative Binomial model is a pipeline check at
   `K=1`; its p-value is not a finding.

## Reproduce the core checks

```bash
python -m pytest -q
python verify_final.py
python reconcile_counts.py data/outputs/20261125T195415_924fed
```

The reconciled stage replay is in `reconcile_run.py`; it rebuilds stages 14–17
from persisted artifacts without recloning repositories.
