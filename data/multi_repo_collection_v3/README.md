# ConfigDrift Multi-Repository Dataset v3

## Overview

This dataset contains configuration divergences collected from 6 repositories with verified multi-environment configurations.

**Collection Date:** 2026-12-10T11:44:28.804955
**Total Divergences:** 31

## Repositories

| Repository | Divergences | Tools | Environments | Status |
|------------|-------------|-------|--------------|--------|
| argoproj/argo-cd | 8 | helm | 6 | Verified |
| fluxcd/flux2 | 4 | helm | 4 | Verified |
| helm/charts | 5 | helm | 5 | Verified |
| kptdev/kpt | 2 | kustomize | 2 | Verified |
| kubernetes-sigs/kustomize | 4 | kustomize | 2 | Verified |
| stefanprodan/podinfo | 8 | helm, kustomize | 5 | Verified |

## Data Integrity

- **Duplicate Records Removed:** 2
- **Missing Divergence IDs:** 0
- **Missing Repo IDs:** 0

## Reproducibility

This dataset was generated using:
- Eligibility verification run: 20261210_113434_verify_collect
- Pilot data: D:\config-divergence-study\data\multi_repo_collection_v2\divergences.csv
- Consolidation timestamp: 2026-12-10T11:44:28.823561

## Configuration Tools Collected

- **helm:** 19 records
- **kustomize:** 12 records
