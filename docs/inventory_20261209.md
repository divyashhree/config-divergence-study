# Step 1 — Inventory (2026-12-09)

Sources read: `AUDIT_STATUS_20261209.md`; no `docs/status_*.md` files exist.

## Items marked PARTIAL / NOT STARTED / UNVERIFIED

| Item | Current mark | Why |
|---|---|---|
| Pipeline stages 10–11 | PARTIAL | Need a completed human-labelled CSV; no human labels exist. |
| Human annotation | NOT STARTED | Both reviewer worksheets have 3,762 rows and 0 labels. |
| Repository cohort | PARTIAL | 3 candidates assessed, 1 eligible; confirmatory work needs at least 8 eligible clusters. |
| Association / significance | PARTIAL | Only `K=1`, `N=21`; p-values are pipeline checks, not findings. |
| SEART discovery | NOT STARTED | No SEART artifact or credential; discovery uses the GitHub API directly. |
| Maintenance-event validation | PARTIAL | 3 of 44 events conflict with their assigned category; all need human review. |
| Confirmatory inference | NOT STARTED | Blocked by the repository cohort. |

## Requested label files

| File | Status |
|---|---|
| `data/labels/history_labels.csv` | Does not exist. |
| `data/labels/llm_labels.csv` | Does not exist. |
| `data/annotations/reviewer_A_worksheet.csv` | 3,762 rows; `label` is null for all 3,762. |
| `data/annotations/reviewer_B_worksheet.csv` | 3,762 rows; `label` is null for all 3,762. |
| `data/annotations/ai_provisional_labels.csv` | 164 rows; `source_type=ai_provisional`; labels: `suspicious_review_needed` 132, `potentially_accidental` 17, `likely_intentional` 14, `ambiguous_review_needed` 1. |
| `data/quarantine/simulated_agreement/` | Quarantined `ai_simulated` reviewer files; not valid labels. |

No human-labelled or history-mined label file exists. AI-simulated agreement is not
used anywhere in the steps below.

## Note on the divergence table

`data/outputs/20261125T195415_924fed/divergences.csv` has 3,762 rows and 164 unique
`(env_pair, config_path)` signatures. All 3,450 Kustomize rows describe a resource
present under the overlay's own namespace only; the extractor keys resources by
`Kind/namespace/name`, so `ConfigMap/dev/x` and `ConfigMap/production/x` are treated
as different resources. Those rows are measurement artifacts, not configuration
mistakes. The 312 Helm rows compare `charts/podinfo/values.yaml` with
`charts/podinfo/values-prod.yaml` and are the only genuine value divergences in
this run. This is recorded as a measurement-validity finding, not corrected by
editing results.
