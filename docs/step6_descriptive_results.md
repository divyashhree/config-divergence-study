# Step 6: Descriptive Results — Verified Counts

**Run:** `data/outputs/20261125T195415_924fed`
**Cohort:** 1 verified repository (`stefanprodan/podinfo`), 3 environments.
**Status:** descriptive single-repository pilot. No confirmatory inference.

All counts below were recomputed from the run artifacts on 2026-12-10. The
earlier version of this file mixed an older `category` taxonomy with a different
environment-pair table and reported an incorrect RQ3 coefficient; those numbers
are replaced here.

---

## Divergence overview

| Item | Value | Source |
|---|---:|---|
| Monthly snapshots | 23 | `snapshots.csv` |
| Observation span | 858 days | `lifecycle.csv`, `rq1_descriptive.json` |
| Calendar range | 2024-07 to 2026-11 | `rq1_descriptive.json` |
| Raw divergence observations | 3,762 | `divergences.csv` |
| Unique signatures | 164 | `lifecycle.csv` |
| Helm value observations | 312 | `comparison_layer == helm_values` |
| Kustomize observations | 3,450 | `comparison_layer == kustomize_rendered` |
| Panel months used by regression | 21 | `analysis_dataset.csv` |

The 3,450 Kustomize rows are mostly namespace-keying artifacts: the same
resource appears under `dev`, `staging`, and `production` namespaces and is
treated as a missing key in the other overlays. They are not independent value
divergences. The 312 Helm rows are the interpretable value layer.

## Category distribution

Two taxonomies exist in the artifact.

### Current research taxonomy (`research_category`)

| Category | Observations | Share |
|---|---:|---:|
| `copy_paste_inconsistency` | 3,174 | 84.4% |
| `structural_differences` | 276 | 7.3% |
| `scaling` | 115 | 3.1% |
| `resources` | 69 | 1.8% |
| `security` | 69 | 1.8% |
| `missing_extra_keys` | 23 | 0.6% |
| `env_feature_flags` | 23 | 0.6% |
| `image_version` | 13 | 0.3% |

### Legacy taxonomy (`category`)

| Category | Observations | Share | 95% bootstrap CI |
|---|---:|---:|---|
| `unknown` | 3,059 | 81.3% | 80.0%–82.6% |
| `security` | 345 | 9.2% | 8.2%–10.1% |
| `persistence` | 138 | 3.7% | 3.1%–4.3% |
| `replica_scaling` | 115 | 3.1% | 2.5%–3.6% |
| `resource_limits` | 69 | 1.8% | 1.4%–2.3% |
| `feature_flag` | 23 | 0.6% | 0.4%–0.9% |
| `image_version` | 13 | 0.3% | 0.2%–0.5% |

The CIs come from `data/results/rq1_descriptive.json` and describe a single
repository. They are descriptive resampling intervals, not population estimates.

## Environment pairs and diff types

| Environment pair | Observations | Share |
|---|---:|---:|
| `development::production` | 1,150 | 30.6% |
| `development::staging` | 1,150 | 30.6% |
| `production::staging` | 1,150 | 30.6% |
| `defaults::production` | 312 | 8.3% |

| Diff type | Observations | Share |
|---|---:|---:|
| `key_missing_in_b` | 1,863 | 49.5% |
| `key_missing_in_a` | 1,748 | 46.5% |
| `value_changed` | 128 | 3.4% |
| `null_vs_value` | 23 | 0.6% |

## Lifecycle persistence

| Metric | Value |
|---|---:|
| Signatures tracked | 164 |
| Persisted through all 23 snapshots | 163 (99.4%) |
| Introduced inside the window | 1 (`redis.repository`, October 2025) |
| Resolved inside the window | 0 |
| Censored at window end | 164 |
| Median observation duration | 858 days |

Because no signature resolved, a median time to resolution does not exist. The
survival model is a pipeline check only. Persistence describes temporal
stability, not intentionality.

## Maintenance events

| Metric | Value |
|---|---:|
| Mined maintenance commits | 44 |
| Distinct episodes | 35 |
| Corrective-fix events | 2 |
| Linked observations | 757 of 3,762 (20.1%) |
| High-confidence links (resource match) | 156 |
| Medium-confidence links (source-file match) | 601 |
| Unlinked observations | 3,005 |

Linkage is heuristic and time-window based. It does not establish causation.

## Pipeline check (not a finding)

The Negative Binomial count model uses `raw_divergence_density` to predict
`maintenance_event_count` over 21 panel months in one repository.

| Quantity | Value |
|---|---:|
| Clusters | 1 |
| Observations | 21 |
| IRR | 0.617 |
| 95% CI | 0.205–1.858 |
| p-value | 0.391 |

This is a single-cluster pipeline check. It is not evidence for or against the
association and must not be reported as a study finding.

## Limitations

- One verified repository; no multi-cluster variation.
- 91.7% of observations are Kustomize resource-layer rows driven by namespace
  keying, not independent value differences.
- No human labels; intentionality remains undetermined for 162 of 164
  signatures.
- Maintenance categories and linkage are automated and unvalidated.
- History mining only recovers explicit commit evidence.

## Next steps

1. Verify environments and collect data for additional repositories.
2. Obtain two independent human label sets.
3. Re-run validation and confirmatory models only after both gates pass.
