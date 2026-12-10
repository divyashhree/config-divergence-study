# ConfigDrift Audit Status — 2026-12-10

This file supersedes `AUDIT_STATUS_20261209.md` and the optimistic status files
dated 2026-12-26. It records only claims checked against artifacts. Anything
that needs human input, credentials, or more clusters is listed as remaining
work, not as a completed result.

## Verified now

| Item | Value | Evidence |
|---|---|---|
| Test suite | `194 passed, 1 skipped, 1 warning in 11.82s` | `python -m pytest -q` |
| Snapshots | 23 | `data/outputs/20261125T195415_924fed/snapshots.csv` |
| Observation span | 858 days, 2024-07-12 to 2026-11-17 | `rq1_descriptive.json` |
| Raw divergence observations | 3,762 | `divergences.csv` |
| Unique signatures | 164 | `lifecycle.csv` |
| Helm / Kustomize observations | 312 / 3,450 | `comparison_layer` |
| Persistent signatures | 163 of 164 (99.4%); 0 resolved; all censored | `lifecycle.csv` |
| Panel months | 21 | `analysis_dataset.csv` |
| Maintenance events | 44 commits, 35 episodes, 2 corrective fixes | `maintenance_events.csv` |
| Linked observations | 757 of 3,762 (156 high, 601 medium) | `linkage.csv` |
| History labels | 2 intentional, 0 accidental, 162 undetermined | `data/labels/history_labels.csv` |
| LLM rater labels | 32 rated: 30 intentional, 1 accidental, 1 undetermined | `data/labels/llm_labels.csv` |
| LLM validation | not estimable; intentional support 2, accidental support 0 | `data/outputs/20261125T195415_924fed/llm_validation.json` |
| L1 heuristic validation | not estimable; 10 flagged, 2 match, 8 do not | `data/outputs/20261125T195415_924fed/heuristic_validation.json` |
| Candidate repositories | 27 discovered; 1 verified eligible | `data/raw_candidates.json` |
| Human labels | 0 of 3,762 in each worksheet | `data/annotations/reviewer_{A,B}_worksheet.csv` |
| Human kappa | none computed | no human-labelled file |

## Step status

Steps 1–11 in the working plan. "DONE" means the artifact exists and was checked
this session; it does not mean the study is complete.

| Step | Item | Status | Evidence | Missing |
|---|---|---|---|---|
| 1 | Baseline and data inventory | DONE | `docs/inventory_20261209.md`, test run | — |
| 2 | Labelling protocol and history mining | DONE | `docs/labelling_protocol.md`, 164 labels | independent human labels |
| 3 | Validation gate (LLM vs history) | DONE, not estimable | `llm_validation.json` | >=20 positives per class |
| 4 | Heuristic (L1) validation | DONE, not estimable | `heuristic_validation.json` | >=20 positives per class |
| 5 | Cohort discovery and eligibility | PARTIAL / BLOCKED | 27 candidates, 1 verified | 7+ verified clusters |
| 6 | Descriptive results | DONE for pilot | `docs/step6_descriptive_results.md` | multi-repo data |
| 7 | SEART discovery | NOT STARTED | `docs/deviations.md` documents the substitution | SEART artifact/credential |
| 8 | Literature verification | PARTIAL | `paper/REFERENCE_VERIFICATION.md`; 9 DOIs checked via Crossref; ref 8 corrected | reading status UNVERIFIED |
| 9 | Paper and review deck | PARTIAL | `RESEARCH_PAPER_updated.md` | human labels, multi-repo results |
| 10 | Dashboard | DONE | `dashboard/interactive_app.py`, 5 pages, no console errors | — |
| 11 | Final audit status | DONE | this file | — |

## Corrections made this session

1. **"24 eligible repositories" withdrawn.** `assess_eligibility_full.py` only
   filters tutorial names; it never checked environments, contributors,
   configuration commits, or history. Only `podinfo` is verified. Corrected in
   `COHORT_EXPANSION_REPORT.md` and `docs/deviations.md`.
2. **LLM rater check run.** A blinded subagent rated 32 items. It labelled 30
   intentional, 1 accidental, 1 undetermined. Both history-positive classes are
   below 20, so the gate refuses metrics. This is not human reliability and not
   kappa. Intentional precision on the rated set is 0.067 (2 true positives,
   28 false positives), marked unreliable. The exact model ID is recorded from
   the orchestrator configuration and is UNVERIFIED; the rater is an AI
   subagent, not a person.
3. **L1 heuristic validation run.** 10 signatures were flagged
   `likely_intentional`; 2 match the 2 history labels and 8 do not. The gate
   refused precision/recall; only counts are reported.
4. **RQ3 note corrected.** The stale `scientific_note` and paper text said
   IRR=1.035, p=0.953. The current artifact is IRR=0.617, p=0.391, n=21, K=1.
   Original text preserved in `scientific_note_original_stale`.
5. **Reference 8 corrected.** DOI 10.1016/j.infsof.2018.12.004 resolves to
   Rahman, Mahdavi-Hezaveh & Williams (2019), "A systematic mapping study of
   infrastructure as code research", not the previously listed title.
6. **Descriptive table corrected.** Environment pairs are 1,150 / 1,150 / 1,150
   plus 312 `defaults::production`; the old 1,968 / 1,150 / 644 split was wrong.
7. **Credential removed.** A GitHub token was hard-coded in
   `run_github_discovery_v2.py` and `run_step5_cohort.py`. It is removed from the
   working tree and the scripts now require `GITHUB_TOKEN`. The token remains in
   Git history and must be revoked and rotated.

## Remaining blockers

1. **Human labels.** Two independent reviewers must fill the 3,762-row
   worksheets. No kappa can be computed before that.
2. **Cohort.** One verified cluster; confirmatory models need at least 8.
3. **SEART.** No SEART artifact or credential is available.
4. **Maintenance validation.** All 44 event categories are automated and
   unvalidated.
5. **Confirmatory inference.** H1–H4 remain not estimable; the single-cluster
   GLM is a pipeline check.

## Reproduce the checks

```bash
python -m pytest -q
python compute_llm_validation.py
python scripts/validate_heuristics.py
python verify_final.py
```
