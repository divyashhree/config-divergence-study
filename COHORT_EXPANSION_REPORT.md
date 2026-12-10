# ConfigDrift Cohort Expansion Report (Corrected)

**Date:** 2026-12-10
**Status:** Discovery candidates collected; eligibility **not** established
**Supersedes:** the earlier version of this file that reported "24 eligible repositories"

---

## Correction

The earlier report counted any repository returned by a GitHub topic search and
not matching a tutorial-name pattern as "eligible". That is not the eligibility
definition in the protocol. The script `assess_eligibility_full.py` only checks
the repository name and description against tutorial words and records stars.
It does **not** verify:

- two or more deployment environments,
- Helm values files or Kustomize overlays,
- configuration commits,
- contributors, or
- history length.

Consequently the "24 eligible" figure is withdrawn. The 23 non-pilot candidates
are **candidates**, not eligible repositories.

## Verified status

| Item | Value | Evidence |
|---|---|---|
| Candidates discovered | 27 | `data/raw_candidates.json` |
| Candidates excluded by name filter | 3 | `data/eligibility_assessment_full.csv` |
| Candidates marked eligible by name filter only | 24 | same file |
| Candidates with verified multi-environment config | 0 of 23 new | no per-repository check was run |
| Verified eligible repositories | 1 (`stefanprodan/podinfo`) | full pipeline run `20261125T195415_924fed` |
| Inferential gate (>= 8 clusters) | NOT MET | 1 verified cluster |

The candidate list includes repositories such as `helm/helm`,
`kubernetes-sigs/kustomize`, and `mikel-brostrom/boxmot`. Their presence is
evidence that the name-based filter is not an environment assessment.

## Credential finding

A GitHub personal access token was hard-coded in `run_github_discovery_v2.py`
and `run_step5_cohort.py`. It has been removed from both working-tree files and
the scripts now require `GITHUB_TOKEN`. The token remains in Git history and
**must be revoked and rotated** before any further discovery run.

The earlier claim that discovery was "authenticated (user: divyashhree)" cannot
be verified from the artifacts. Treat it as UNVERIFIED.

## What would make a candidate eligible

For each of the 23 candidates, the pipeline still needs to:

1. clone the repository,
2. detect at least two environments from overlays or values files,
3. count configuration commits and contributors,
4. recover monthly snapshots, and
5. run divergence mining and the downstream stages.

Until then, only `podinfo` supports descriptive statements, and no confirmatory
model is estimable.

## Output files

- `data/raw_candidates.json` — discovery records (metadata, not eligibility).
- `data/eligibility_assessment_full.csv` — name/description filter results only.
- `data/outputs/20261226_step5/eligibility_log.csv` — same limited assessment.
- `data/outputs/20261226_step5/inferential_gate_status.json` — gate not met.
