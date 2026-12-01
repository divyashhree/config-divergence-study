# ConfigDrift: Research Presentation

**Title:** Same App, Different Configs: An Empirical Study of Cross-Environment Configuration Divergence and Maintenance in Kubernetes Projects  
**Presenter:** ConfigDrift Research Team  
**Venue:** Empirical Software Engineering / Cloud Engineering Conference  

---

## Slide 1: Title & Motivation

### Same App, Different Configs
*Cross-Environment Configuration Divergence in Cloud-Native Kubernetes Projects*

- **The Problem:** Modern cloud apps deploy across Dev, Staging, and Production.
- **The Tension:**
  - *Intentional divergence* is required (high replicas, secure certs, persistent storage in prod).
  - *Accidental divergence* introduces bugs, outages, and cognitive overhead.
- **The Core Question:** Does configuration divergence correlate with subsequent maintenance fixes and rework?
- **Empirical Scope:** 858-day observation window spanning 29 calendar months (July 2024 to November 2026, 23 recovered snapshots).

---

## Slide 2: Research Questions & Hypotheses

| ID | Focus | Core Question / Hypothesis |
|:---|:------|:---------------------------|
| **RQ1** | **Prevalence** | What types and frequencies of configuration divergence occur? |
| **RQ2** | **Intent vs. Accident** | How reliably can we distinguish intentional choices from accidental errors? |
| **RQ3** | **Maintenance** | Is accidental divergence associated with increased corrective rework? ($H_1: \text{IRR} > 1.0$) |
| **RQ4** | **Lifecycle** | How long do divergences survive before resolution? ($H_5: \text{Survival}_{\text{accidental}} < \text{Survival}_{\text{intentional}}$) |

---

## Slide 3: Multi-Tier Evidence Taxonomy

We avoid the critical pitfall of equating automated static heuristics with developer intent.

```
       [ L3: Maintenance Corroboration ]  <- Corroborated in bug fixes / reverts
                      ^
       [ L2: Human Ground-Truth ]        <- Independent double-blind annotations + Kappa
                      ^
       [ L1: Automated Heuristics ]      <- Keyword & pattern regexes (Indicators ONLY)
                      ^
       [ L0: Syntactic Differences ]     <- Manifest tree diff (Helm & Kustomize)
```

- **Strict Data Safeguard:** $L_3$ maintenance corroboration is strictly excluded as a predictor in regression models to prevent data leakage.

---

## Slide 4: Methodology & Rigor

- **Strict Eligibility Filtering (9 Criteria):**
  - Excluded forks, tutorials, demos, and repos without multi-environment git history ($\ge 365$ days).
- **Longitudinal Reconstruction:**
  - Real UTC Git timestamps (zero synthetic timestamps).
  - Effective configuration extraction at monthly snapshot boundaries (23 snapshots recovered across 29 calendar months).
- **Unit of Analysis Discipline:**
  - Explicit distinction between **Unique Signatures** ($N=164$) and **Repeated Monthly Observations** ($N=3,762$).
  - Negative Binomial GLMs with cluster-robust standard errors.

---

## Slide 5: Empirical Findings — RQ1 (Prevalence & Typology)

**Longitudinal Cohort:** `stefanprodan/podinfo` (858 days, 23 monthly snapshots, 233 commits)

- **Total Snapshot Observations:** 3,762
- **Unique Divergence Configurations:** Exactly **164**

| Category | Unique Signatures | Percentage | Primary Characteristics |
|:---------|:-----------------:|:----------:|:------------------------|
| `unknown` | 133 | 81.1% | Custom structural manifest paths |
| `security` | 15 | 9.1% | SecurityContext, PodSecurityStandards |
| `persistence` | 6 | 3.7% | PVC, Redis storage mount differences |
| `replica_scaling` | 5 | 3.0% | HPA min/max, CPU utilization targets |
| `resource_limits` | 3 | 1.8% | Container CPU/Memory limits |
| `feature_flag` | 1 | 0.6% | Environment runtime toggle |
| `image_version` | 1 | 0.6% | Redis repository image tag |

---

## Slide 6: Empirical Findings — RQ4 (Lifecycle & Stability)

### The Chronic Divergence Phenomenon: Persistence $\neq$ Intentionality

```
Snapshot Months:  2024-07 -----------> 2025-09 ----[2025-10]----> 2026-11
Divergences:            163 active                    +1 (Redis)    164 active
Resolutions:              0                             0             0
```

- **99.4% (163/164) of divergence signatures persisted unchanged** across all 23 snapshots over 858 days.
- **Zero resolutions observed:** Kaplan-Meier survival step function is flat ($S(t) = 1.0$, 100% right-censored).
- **Scientific Guardrail:** Flat survival provides **no empirical estimate of resolution-time distribution** and does not prove permanent unresolvability.
- **Intentionality Guardrail:** Temporal persistence indicates structural stability, but cannot be interpreted as proof of intentionality (93.3% remain ambiguous under automated heuristics).

---

## Slide 7: Empirical Findings — RQ3 (Maintenance Association)

### Negative Binomial Count Regression (Exploratory Case Study)

$$\ln(E[\text{Maintenance Events}]) = \beta_0 + \beta_1 \cdot \text{Divergence Density}$$

| Model Specification | Observations ($N$) | $\beta_1$ (Coeff) | Std. Error | IRR | 95% Conf. Interval | $p$-value |
|:--------------------|:------------------:|:-----------------:|:----------:|:---:|:------------------:|:---------:|
| Base Negative Binomial | 23 | 0.0346 | 0.5898 | 1.035 | [0.326, 3.289] | 0.953 |
| Filtered Panel ($\ge 30$d window) | 21 | -0.4824 | 0.5621 | 0.617 | [0.205, 1.859] | 0.391 |
| Corrective Events (Poisson) | 23 | 0.4194 | 1.3722 | 1.521 | [0.103, 22.396] | 0.760 |

- **Hypothesis $H_1$:** **Not Supported.** No statistically significant association detected in this exploratory single-repository case study ($p > 0.05$).
- **Scientific Caveat:** Lack of statistical significance does not prove the absence of a relationship in general cloud-native systems.

---

## Slide 8: Maintenance Linkage & Human Ground-Truth

- **Multi-Level Linkage Audit:**
  - 1 direct AST path match (`redis.repository`).
  - 156 high-confidence resource-level matches (CronJobs, Deployments, HPAs).
  - 601 medium-confidence file-level matches.
  - Zero direct AST collisions on other paths does not rule out indirect template-mediated impacts.
- **Human Ground-Truth Protocol:**
  - 164 unique cases exported to independent blinded worksheets:
    - `sample_reviewer_A_worksheet.csv`
    - `sample_reviewer_B_worksheet.csv`
  - 94-commit maintenance validation dataset (44 flagged + 50 baseline unflagged).
  - Human validation is **pending**; zero fabricated labels or simulated $\kappa$ reported.

---

## Slide 9: Threats & Methodological Lessons

1. **Denominators Matter:** Reporting 3,762 divergences without de-duplicating over monthly snapshots inflates effective sample size by $23\times$.
2. **Small Cluster Limitations:** Clustered standard errors with $K=1$ cluster cannot resolve longitudinal autocorrelation. Multi-repo studies require $\ge 8$ independent clusters.
3. **Repository Sourcing Realities:** Out of typical candidate pools, over 65% fail multi-environment longitudinal eligibility because tutorials/demos dominate open-source search results.

---

## Slide 10: Conclusion & Artifacts

- **Summary:**
  - First longitudinal study of Kubernetes configuration divergence.
  - Demonstrated chronic stability of architectural environment divergence.
  - Published unified 17-stage open-source research pipeline.
- **Available Artifacts:**
  - Research Paper: `RESEARCH_PAPER.md`
  - Audit Report: `SCIENTIFIC_CONSISTENCY_AUDIT.md`
  - 7-Tab Interactive Dashboard: `streamlit run dashboard/app.py`
  - Automated Tests: 131 passing unit & integration tests
  - Data & Replication Package: Parquet, DuckDB, CSVs, Figures
