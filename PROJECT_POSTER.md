# ConfigDrift Conference Poster

```
========================================================================================================================
|                                                      CONFIGDRIFT                                                     |
|                  Same App, Different Configs: An Empirical Study of Cross-Environment                                 |
|                       Configuration Divergence and Maintenance in Kubernetes Projects                                 |
|                                                                                                                      |
|   Authors: ConfigDrift Research Team                     Artifact: github.com/example/config-divergence-study         |
========================================================================================================================

+-----------------------------------------+-----------------------------------------+----------------------------------+
| 1. MOTIVATION & PROBLEM                 | 3. EMPIRICAL FINDINGS (RQ1 & RQ4)       | 5. STATISTICAL REGRESSION (RQ3)  |
+-----------------------------------------+-----------------------------------------+----------------------------------+
| * Modern microservices require distinct | Longitudinal Cohort: podinfo            | Negative Binomial GLM (K=1):     |
|   configs for Dev, Staging, & Prod.     | 858 days (2024-07 -> 2026-11), 23 snaps | ln(E[Y]) = b0 + b1 * Div_Density |
|                                         | across 29 calendar months (6 missing).  |                                  |
| * Intentional differences (scaling,     |                                         | * Base NegBin Model (N=23):      |
|   storage) are essential.               | Key Findings:                           |   IRR = 1.035 (p = 0.953)        |
|                                         | * Total snapshot rows: 3,762            |   95% CI: [0.326, 3.289]         |
| * Accidental differences create silent  | * UNIQUE Signatures: 164                |                                  |
|   outages, bugs, and rework.            | * 163 of 164 (99.4%) persisted across   | * Filtered Panel (N=21, >=30d):  |
|                                         |   ALL 23 snapshots without modification |   IRR = 0.617 (p = 0.391)        |
| * Research Question: Does divergence    | * Exactly 1 new divergence introduced   |                                  |
|   statistically correlate with future   |   (Redis repository tag, Oct 2025)      | * Conclusion: H1 is NOT supported|
|   maintenance fixes?                    | * Zero resolutions observed (E=0).      |   No statistically significant   |
|                                         |   KM S(t)=1.0 (uninformative for        |   association detected. Does not |
|                                         |   resolution-time distribution).        |   prove absence of relationship. |
+-----------------------------------------+-----------------------------------------+----------------------------------+
| 2. RIGOROUS METHODOLOGY                 | 4. DIVERGENCE TYPOLOGY (N=164)          | 6. HUMAN VALIDATION PROTOCOL     |
+-----------------------------------------+-----------------------------------------+----------------------------------+
| * Multi-Tier Evidence Hierarchy:        | Category Breakdown (Unique Signatures): | Double-Blind Human Annotation:   |
|   L0: Syntactic AST Tree Diff           | +--------------------+-----+----------+ | * 164 unique cases exported      |
|   L1: Static Heuristic Regexes          | | Category           | N   | %        | | * Reviewer A & B worksheets      |
|   L2: Double-Blind Human Ground-Truth   | +--------------------+-----+----------+ | * Human validation PENDING       |
|   L3: Longitudinal Git Corroboration    | | unknown structural | 133 | 81.1%    | | * ZERO fabricated labels       |
|                                         | | security           |  15 |  9.1%    |                                  |
| * Strict 9-Criterion Eligibility Gate:  | | persistence        |   6 |  3.7%    | Maintenance Ground-Truth:        |
|   - Real repos only (no tutorials)      | | replica_scaling    |   5 |  3.0%    | * 94 commits (44 flagged events  |
|   - Multi-environment history >= 365 d  | | resource_limits    |   3 |  1.8%    |   + 50 baseline unflagged commits|
|   - Real UTC timestamps (no synthetic)  | | feature_flag       |   1 |  0.6%    |   to measure precision & recall) |
|                                         | | image_version      |   1 |  0.6%    |                                  |
| * Critical Caveat: Persistence !=       | +--------------------+-----+----------+ | Multi-Level Maintenance Linkage: |
|   Intentionality. 93.3% ambiguous.      |                                         | * 1 direct path, 156 resource,   |
|   Intentionality remains undetermined.  |                                         |   601 file matches (757 linked). |
+-----------------------------------------+-----------------------------------------+----------------------------------+

========================================================================================================================
| 7. SYSTEM ARCHITECTURE & ARTIFACT DELIVERY                                                                            |
|                                                                                                                      |
|   [Git History] ---> [Snapshot Reconstructor] ---> [Helm/Kustomize Parser] ---> [Structural Divergence Extractor]   |
|                                                                                                  |                   |
|   [Interactive Dashboard] <--- [DuckDB / Parquet Store] <--- [Negative Binomial GLM] <--- [Episode Linkage Miner]    |
|                                                                                                                      |
|   * 131 Passing Automated Tests         * 7-Tab Interactive Streamlit Dashboard    * Complete Replication Package    |
========================================================================================================================
```
