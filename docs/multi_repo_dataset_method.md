# Multi-Repository Dataset Method

**Status:** implemented 2026-12-10. Execution results are in
`MULTI_REPO_DATASET_REPORT.md` and the versioned dataset directory named in
`data/datasets/LATEST.txt`.

This document describes how ConfigDrift expands beyond the original `podinfo`
pilot. It is a methods record, not a results claim.

## 1. Candidate pool

Two sources feed the screen:

1. The 27 discovery records already in `data/raw_candidates.json` (GitHub topic
   searches recorded by the earlier discovery run).
2. A small purposive set of application repositories returned by public GitHub
   repository searches for README text about Kustomize/Helm production and
   staging environments.

No GitHub token is available in this environment. Code search (the API that can
find repositories by file path) requires authentication, so the pool is not a
complete census. The earlier "24 eligible repositories" label is withdrawn: it
was a repository-name filter, not an environment or history assessment.

## 2. Execution cap

The execution is capped at 15 repositories in this pass. The cap is recorded in
the screen file. Repositories outside the cap remain candidates, not exclusions.
Expanding the cap requires a new run and a new dataset version.

## 3. Deployment-context screen

`scripts/scan_candidate_environments.py` performs a depth-1 clone and inspects
the tree with the study's own parsers. Before environment discovery, it removes
paths containing test, fixture, example, sample, demo, vendor, documentation,
or generated-dependency segments (`src/parsing/filters.py`). This matters: the
earlier scan counted Helm values under `testdata/` and `examples/` as
environments, which inflated the candidate count.

A repository passes the screen only when one Helm chart or one Kustomize root
exposes at least two environments. A repository with values files for unrelated
charts does not pass.

## 4. Full-history clone and eligibility

For every repository that passes the screen,
`scripts/build_multi_repo_dataset.py`:

1. clones the full history into `data/repos/<owner>__<name>/` (resumable; a
   shallow clone is repaired with `git fetch --unshallow`);
2. calls `src.discovery.eligibility.assess_eligibility` with the same thresholds
   in `config/study_config.yaml` (`min_environments=2`, `min_config_commits=50`,
   `min_contributors=3`, `min_history_days=365`, `min_observation_days=90`,
   stars >= 5, no forks/archived/templates);
3. records every criterion with its observed value, threshold, pass/fail, and
   exclusion reason in `eligibility.json` and `eligibility.csv`.

Eligibility is never bypassed. A repository is in the dataset only when every
criterion passes.

## 5. Pipeline stages

Eligible repositories run the existing stage implementations from
`run_pipeline.py`:

| Stage | Purpose |
|---|---|
| 4 | Monthly snapshots at real Git commit timestamps |
| 5 | Helm value divergences per snapshot |
| 6 | Kustomize rendered divergences per snapshot |
| 7 | Automated L0/L1 heuristic signals |
| 8 | Persist divergences to CSV/DuckDB |
| 12 | Maintenance event mining with commit provenance |
| 13 | Event deduplication and episode grouping |
| 14 | Divergence-maintenance linkage |
| 15 | Analysis panel and divergence lifecycle |

Kustomize rendering for a historical snapshot uses a temporary Git worktree at
that snapshot's commit. Without this, every snapshot would render the current
HEAD tree and historical divergences would be duplicated backwards in time.
Helm parsing already reads files at the snapshot commit through a Git file
reader.

Stages 9-11 (annotation task generation, human import, agreement) are excluded
because no human labels exist. Stages 16-17 (inference and case studies) are
downstream analyses, not dataset construction.

## 6. Aggregation and versioning

Each repository writes its own run manifest. The builder aggregates
`snapshots.csv`, `divergences.csv`, `maintenance_events.csv`, `linkage.csv`,
`analysis_dataset.csv`, and `lifecycle.csv` into:

```
data/datasets/configdrift_multirepo_<run_id>/
  manifest.json          # run ID, criteria, stage list, row counts, repo SHAs
  repositories.csv       # every assessment, eligible or not
  candidate_screen.csv   # every screened candidate
  checksums.sha256       # SHA-256 for each dataset file
  *.csv                  # aggregated artifacts
  quality_report.json    # machine-readable checks
  quality_report.md      # human-readable checks
```

`data/datasets/LATEST.txt` points at the newest version. A re-run never
overwrites an earlier version.

## 7. Quality checks

`scripts/check_dataset_quality.py` verifies checksums, schema, duplicate
divergence IDs and observations, full commit SHAs, missing key values,
environment-pair format, orphan snapshot references, snapshot date validity,
monthly coverage and interior gaps, incomplete-history flags, render status,
provenance completeness, per-repository contribution, human-label state, and
stage errors. A failing check makes the overall status `fail`; a limitation is
reported as `warn`, never silently repaired.

## 8. Reproduction

```bash
python scripts/scan_candidate_environments.py --timeout 420
python scripts/build_multi_repo_dataset.py --screen data/cohort_scan/screen.json --timeout 900
python scripts/check_dataset_quality.py "$(cat data/datasets/LATEST.txt)"
python -m pytest -q
```

The candidate list, screen output, assessment JSON, run manifests, Git SHAs, and
checksums preserve provenance. No labels or repository metadata are synthesized.
