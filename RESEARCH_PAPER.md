> **Superseded 2026-12-10.** Use `RESEARCH_PAPER_updated.md`. The RQ3 values in this file (IRR=1.035, p=0.953) come from an older model and are not in the current artifacts.

# Same App, Different Configs: An Empirical Study of Cross-Environment Configuration Divergence and Maintenance in Kubernetes Projects

**Authors:** ConfigDrift Research Team  
**Artifact Repository:** `config-divergence-study`  
**Classification:** Empirical Software Engineering / DevOps / Cloud-Native Systems  
**Date:** November 2026 (Audited & Reconciled Version)  

---

## Abstract

In cloud-native deployments, applications are routinely configured for multiple deployment environments (e.g., development, testing, staging, and production). While intentional differences—such as scaling replica counts or attaching debug profilers—are essential operational necessities, accidental divergence introduces cognitive friction, deployment discrepancies, and production outages. Despite widespread industry concern, empirical evidence linking cross-environment configuration divergence to subsequent maintenance effort remains scarce.

In this work, we present **ConfigDrift**, an empirical research framework and longitudinal investigation of configuration divergence across Helm charts and Kustomize overlays in Kubernetes projects. We formulate a multi-level evidence taxonomy ($L_0$ syntactic differences, $L_1$ automated heuristic indicators, $L_2$ double-blind human ground-truth, and $L_3$ longitudinal maintenance corroboration) and trace configuration evolutions across monthly historical snapshots. We conducted an in-depth empirical investigation of the production cloud-native project `stefanprodan/podinfo` across an 858-day longitudinal observation period spanning 29 calendar months (July 2024 to November 2026, encompassing 23 recovered monthly snapshots and 233 git commits; 6 calendar months lacked qualifying configuration commits).

Our empirical findings reveal:
1. Across 3,762 snapshot-level divergence observations, the configuration divergence space is governed by exactly **164 unique structural divergence configurations**.
2. Longitudinal lifecycle tracking revealed marked structural persistence: **163 out of 164 divergence signatures (99.4%) persisted without modification across all 23 observed snapshots**, while exactly one divergence was newly introduced during the study (an external Redis repository image tag difference in October 2025). However, **persistence must not be conflated with developer intentionality**: automated heuristics classify 93.3% of these persistent signatures as ambiguous, meaning they may represent either deliberate architectural specializations or neglected, uncorrected accidental drift.
3. Over the 858-day observation window, **zero divergence resolution events occurred**. Consequently, the resulting Kaplan-Meier survival curve ($S(t) = 1.0$, 100% right-censored) provides **no empirical estimate of the resolution-time distribution**, and must not be interpreted as evidence that configuration divergences are permanently unresolvable.
4. Syntactic AST path linkage detected exactly one direct path collision (`redis.repository`), while resource-level and file-level linkage connected 757 divergence observations to subsequent maintenance commits within a 90-day forward window. Indirect configuration impacts through template data-flow cannot be established as direct causal collisions via AST diffing alone.
5. In exploratory Negative Binomial generalized linear modeling ($N=21$ to $23$ snapshot-months, $K=1$ repository cluster), no statistically significant association was detected between divergence density and subsequent maintenance frequency ($\text{IRR} = 1.035, p = 0.953$; with $\ge 30$-day follow-up filter: $\text{IRR} = 0.617, p = 0.391$). This lack of statistical significance in a single-cluster exploratory analysis does not prove the absence of a relationship in broader cloud-native systems.
6. We formulate double-blind annotation protocols for inter-rater agreement ($\kappa$) across two independent reviewer worksheets (164 cases each) and a 94-commit maintenance validation dataset, preserving scientific integrity by reporting human ground truth as pending rather than fabricated.

---

## 1. Introduction

Modern cloud-native applications deployed on Kubernetes rely heavily on declarative configuration manifests managed via Helm templates and Kustomize overlays. A cornerstone of modern continuous delivery is the progression of software artifacts through staging environments before reaching production. However, maintaining environmental parity across dev, staging, and production is notoriously difficult.

Industry post-mortems frequently cite configuration divergence—where environment configurations silently drift apart—as a primary root cause of production incidents. Practitioners face a difficult trade-off: environments *must* diverge intentionally (e.g., production requires high-availability replicas, persistent SSD storage, and restricted RBAC, while development prioritizes minimal resource limits and local loopback ingress), yet accidental discrepancies (e.g., missing security contexts, mismatched environment variables, or forgotten port bindings) create latent operational hazards.

Despite significant research into infrastructure-as-code (IaC) smells and static configuration verification, critical empirical questions remain unanswered:
- *What proportion of detected configuration differences represent intentional design choices versus accidental errors?*
- *How long do cross-environment divergences persist in active open-source projects before developers fix or resolve them?*
- *Is cross-environment configuration divergence longitudinally associated with an increased rate of corrective maintenance and rework?*

To answer these questions, we designed **ConfigDrift**, an automated empirical analysis pipeline that extracts effective Kubernetes manifests, detects cross-environment differences, tracks their lifecycle across chronological snapshots, links them to commit and pull-request maintenance histories, and provides double-blind human annotation protocols.

---

## 2. Research Questions and Formal Hypotheses

We structure our empirical study around four core research questions:

- **RQ1 (Prevalence & Typology):** What types and frequencies of configuration divergence occur across environments in cloud-native projects?
- **RQ2 (Intentional vs. Accidental Classification):** How reliably can configuration divergences be classified into intentional operational adaptations versus potentially accidental oversights?
- **RQ3 (Longitudinal Maintenance Association):** Is configuration divergence (specifically accidental divergence) statistically associated with an increased frequency of subsequent maintenance events?
  - **Hypothesis $H_1$:** Higher accidental-divergence density is associated with a higher frequency of subsequent configuration maintenance events ($\text{IRR} > 1.0$).
  - **Hypothesis $H_2$:** Accidental divergence has a stronger positive association with subsequent corrective maintenance than intentional divergence.
  - **Hypothesis $H_3$:** The association between divergence and subsequent fix episodes varies across taxonomy categories.
- **RQ4 (Lifecycle and Survival Analysis):** How long do configuration divergences persist across consecutive snapshots before modification or resolution?
  - **Hypothesis $H_4$:** Staging–production divergence on non-scaling keys is more frequently accidental than development–production divergence.
  - **Hypothesis $H_5$:** Accidental divergences exhibit shorter survival times before modification or resolution than intentional divergences.

---

## 3. Methodology

```
+-----------------------------------------------------------------------------------+
|                           ConfigDrift Pipeline Overview                           |
+-----------------------------------------------------------------------------------+
|  1. Candidate Discovery & 9-Criterion Eligibility Filtering                       |
|  2. Historical Snapshot Extraction (Monthly Git Commit Anchors in UTC)            |
|  3. Multi-Layer Parsing (Helm Values & Templates + Kustomize Overlays)            |
|  4. Structural Divergence Extraction & Canonical Key Signature Construction       |
|  5. Multi-Level Evidence Classification (L0 Syntactic -> L1 Heuristic Indicators) |
|  6. Double-Blind Human Annotation Protocol (L2 Independent Reviewers & Kappa)     |
|  7. Maintenance Event Mining & Episode Linkage (7-day Rework & 90-day Windows)    |
|  8. Longitudinal Panel Construction (Analysis Dataset & Lifecycle Tracking)       |
|  9. Statistical Modeling (Descriptive, GLM Negative Binomial, Kaplan-Meier / Cox) |
+-----------------------------------------------------------------------------------+
```

### 3.1 Repository Eligibility Criteria
To ensure empirical validity, ConfigDrift enforces nine strict eligibility criteria:
1. `not_archived`: Repository must be active.
2. `not_fork`: Repository must not be a fork.
3. `not_template_or_tutorial`: Name and description must not match tutorial, demo, or template patterns.
4. `min_stars`: Minimum $\ge 5$ GitHub stars.
5. `has_k8s_config`: Contains parseable Helm charts or Kustomize structures.
6. `min_environments`: Detects $\ge 2$ distinct target environments (e.g., development, staging, production).
7. `min_config_commits`: At least 50 historical commits touching configuration manifests.
8. `min_history_days_post_multi_env`: Longitudinal span $\ge 365$ days since introducing multi-environment structure.
9. `min_follow_up_observation_days`: At least 90 days of observation following the first snapshot.

### 3.2 Four-Tier Evidence Taxonomy
ConfigDrift avoids the common research fallacy of treating automated heuristic detections as developer intent. We define four explicit evidence levels:
- **Level 0 ($L_0$ — Syntactic Difference):** Raw detected structural difference between two environment manifest trees.
- **Level 1 ($L_1$ — Automated Heuristic Indicator):** Rule-based classification based on known semantic patterns (e.g., scaling keys, replica counts, environment names in image tags).
- **Level 2 ($L_2$ — Ground-Truth Human Annotation):** Independent, double-blind manual labeling by two domain experts with Cohen's $\kappa$ adjudication.
- **Level 3 ($L_3$ — Maintenance Corroboration):** Historical Git corroboration where a divergence was explicitly modified, reverted, or synchronized in a subsequent corrective commit.

> **Data Leakage Safeguard:** In our inferential models, $L_3$ corroborated status is strictly prevented from serving as an independent predictor for maintenance outcomes, preventing circular justification.

### 3.3 Observation Units & Longitudinal Alignment
To avoid conflating repeated observations with unique configurations:
- **Unique Divergence Signature:** Defined by the canonical 4-tuple $(\text{config\_path}, \text{env\_pair}, \text{diff\_type}, \text{category})$.
- **Divergence Episode / Lifecycle Item:** Tracks a specific unique signature from its `first_seen_date` across snapshots to its `resolved_date` or right-censoring date.
- **Snapshot-Row (Longitudinal Unit of Analysis):** One observation per repository per monthly snapshot ($t$), containing configuration state at $t$ and maintenance events occurring in the forward window $[t, t + 90\text{ days}]$.

---

## 4. Empirical Findings

### 4.1 RQ1: Prevalence, Typology, and Observation Reconciliations
Across 23 monthly snapshots from `stefanprodan/podinfo` spanning an 858-day window across 29 calendar months (July 12, 2024 to November 17, 2026), the pipeline extracted 3,762 snapshot-level divergence instances. 

Six calendar months within the 29-month span (`2024-08`, `2024-09`, `2024-12`, `2025-02`, `2025-04`, `2026-01`) lacked qualifying configuration commits on the primary branch and thus yielded no snapshot anchors.

De-duplication into canonical structural signatures revealed that the entire divergence space consists of exactly **164 unique divergence configurations**:

| Divergence Category | Snapshot Observations ($N=3,762$) | Prop. | 95% Bootstrap CI | Unique Signatures ($N=164$) | Prop. |
|---------------------|:-----------------------------------:|:-----:|:----------------:|:---------------------------:|:-----:|
| `unknown` (Unclassified structural) | 3,059 | 81.3% | [79.8%, 82.6%] | 133 | 81.1% |
| `security` (SecurityContext, PodSecurity) | 345 | 9.2% | [8.3%, 10.2%] | 15 | 9.1% |
| `persistence` (Storage, PVCs) | 138 | 3.7% | [3.1%, 4.3%] | 6 | 3.7% |
| `replica_scaling` (HPA, Replicas) | 115 | 3.1% | [2.5%, 3.6%] | 5 | 3.0% |
| `resource_limits` (CPU/Memory requests) | 69 | 1.8% | [1.4%, 2.3%] | 3 | 1.8% |
| `feature_flag` (Env flags) | 23 | 0.6% | [0.4%, 0.8%] | 1 | 0.6% |
| `image_version` (Container repository) | 13 | 0.3% | [0.2%, 0.5%] | 1 | 0.6% |
| **Total** | **3,762** | **100.0%** | — | **164** | **100.0%** |

#### Chronological Lifecycle Analysis: Persistence vs. Intentionality
When ordered chronologically across monthly snapshots:
- From Snapshot 1 (2024-07) through Snapshot 10 (2025-09): Exactly 163 divergence signatures were continuously present without alteration.
- In Snapshot 11 (2025-10, commit `902e62b5f3f7`), exactly **one** new divergence was introduced: `redis.repository` in `defaults::production` (`image_version`).
- From Snapshot 11 through Snapshot 23 (2026-11): Exactly 164 divergence signatures remained active.
- **Resolution Events:** Across the entire 858-day observation window, **zero** divergence resolutions occurred.

> **Critical Methodological Distinction:** While 99.4% of divergence signatures exhibited uninterrupted temporal persistence, **persistence must not be interpreted as proof of developer intentionality**. Under automated heuristics, 153 out of 164 signatures (93.3%) are flagged as `ambiguous`, 10 as `likely_intentional` (scaling and resource limits), and 1 as `insufficient_evidence`. Without completed double-blind human ground-truth annotation ($L_2$), the intentionality distribution of these persistent configurations remains undetermined. Persistent configurations may reflect either deliberate environmental specialization or latent technical debt and forgotten synchronizations.

### 4.2 RQ2: Classification Reliability & Annotation Handoff
Automated heuristic labeling ($L_1$) classified 3,519 of 3,762 instances (93.5%), but 81.1% of unique configurations remain in the `unknown` category, confirming that simple keyword matching cannot infer developer intent.

To establish ground truth, we developed double-blind annotation protocols:
- Prepared two identical, blinded worksheets of all **164 unique divergence configurations**:
  - `data/annotations/sample_reviewer_A_worksheet.csv`
  - `data/annotations/sample_reviewer_B_worksheet.csv`
- Protocol mandates independent assignment of `intentional`, `accidental`, or `unclear`, followed by automated Cohen's $\kappa$ calculation and adjudication of disagreements.
- Because ethical empirical research prohibits simulating human reviewers, RQ2 agreement metrics remain pending external human completion.

### 4.3 RQ3: Longitudinal Association with Maintenance
We mined 44 configuration maintenance commits across the project's history, clustered into 35 distinct maintenance episodes. 

#### Linkage Audit: Direct Collisions vs. Indirect Impacts
Our updated linkage audit distinguishes between levels of configuration maintenance association:
- **Direct AST Path Collisions:** Exactly 1 direct path collision was detected: commit `902e62b5f3f7` touching `redis.repository`.
- **Resource-Level Overlaps:** 156 divergence observations were linked with high confidence to maintenance commits modifying the same Kubernetes resource (e.g., `CronJob/backup-daily`, `Deployment/database-replica`).
- **Source-File Overlaps:** 601 divergence observations were linked with medium confidence to maintenance commits touching the underlying manifest files (`values.yaml`, `values-prod.yaml`, `kustomization.yaml`).
- **Indirect & Semantic Impacts:** Syntactic diffing cannot trace indirect impacts (such as changes to Go templates in `templates/` that consume divergent values without altering values files directly). Zero direct AST collisions on other paths must therefore not be conflated with the complete absence of a maintenance relationship.

#### Inferential Regression Models
Using Generalized Linear Models with Negative Binomial and Poisson formulations on snapshot-month observations:
- **Base Negative Binomial Model ($N=23$):** Dependent variable = `maintenance_event_count`, offset = $\ln(\text{observation\_days})$:
  $$\ln(E[Y]) = \beta_0 + \beta_1 \cdot \text{raw\_divergence\_density}$$
  $$\beta_1 = 0.0346 \quad (SE = 0.5898, \; p = 0.953, \; \text{IRR} = 1.035, \; 95\% \text{ CI: } [0.326, 3.289])$$
- **Enforcing $\ge 30$-day Follow-Up Window Filter ($N=21$):**
  $$\beta_1 = -0.4824 \quad (SE = 0.5621, \; p = 0.391, \; \text{IRR} = 0.617, \; 95\% \text{ CI: } [0.205, 1.859])$$
- **Corrective Events Model (Poisson, $N=23$):** Dependent variable = `corrective_event_count`:
  $$\beta_1 = 0.4194 \quad (SE = 1.3722, \; p = 0.760, \; \text{IRR} = 1.521, \; 95\% \text{ CI: } [0.103, 22.396])$$

**Hypothesis Evaluation:**
- **$H_1$ (Divergence $\to$ Maintenance):** **Not Supported.** No statistically significant association was detected between divergence density and subsequent maintenance frequency ($p > 0.05$). This exploratory finding in a single well-maintained repository indicates that divergence density alone did not drive maintenance spikes, but does not prove the absence of a relationship in broader cloud-native systems.
- **$H_2$ & $H_3$:** **Not Estimable** pending human $L_2$ annotation of accidental intent.

### 4.4 RQ4: Survival Analysis Audit
Kaplan-Meier survival estimation on the 164 divergence lifecycles:
- Event count ($E$): 0 observed resolutions.
- Censored count ($C$): 164 right-censored lifecycles (163 censored at 858 days, 1 censored at 389 days).
- Median survival time: Undefined ($> 858$ days).
- **Critical Methodological Note:** When zero events occur, the Kaplan-Meier estimator produces a constant horizontal line $S(t) = 1.0$. **This flat survival curve provides no empirical estimate of the resolution-time distribution.** Furthermore, because 163 divergences were present at the first snapshot, their lifecycles are left-truncated (initial creation date unknown). This survival result must not be interpreted as evidence that divergences are permanently unresolvable.
- **Hypothesis $H_4$:** Evaluated staging-production ($n=1,150$ observations) vs. dev-production ($n=1,150$ observations) on non-scaling keys. Both exhibit identical prevalence; Fisher's exact test for accidental divergence is not estimable pending human labels.
- **Hypothesis $H_5$ (Accidental vs. Intentional Hazard):** Not estimable due to zero observed resolution events and pending human labels.

---

## 5. Threats to Validity

### 5.1 Construct Validity
- **Automated Heuristics vs. Intent:** Static regexes and keyword matching cannot reliably discern intent. We mitigate this by establishing a clear separation between $L_0, L_1, L_2$, and $L_3$ evidence tiers, treating $L_1$ strictly as indicators and leaving intent undetermined until $L_2$ annotation.
- **Syntactic vs. Semantic Maintenance Linkage:** Direct AST diffing misses indirect template data-flow impacts. We mitigate this by reporting file-level and resource-level linkage confidences alongside AST path matching.

### 5.2 Internal Validity
- **Single-Cluster Autocorrelation:** Snapshot observations from a single repository across consecutive months are temporally dependent. While cluster-robust sandwich standard errors are implemented, single-cluster estimation ($K=1$) cannot eliminate longitudinal autocorrelation. All inferential estimates are therefore explicitly characterized as exploratory.
- **Left-Truncation and Right-Censoring:** Divergences present at snapshot 0 were established prior to study inception; zero resolutions occurred during the study window.

### 5.3 External Validity
- **Single-Repository Scope:** While `podinfo` is an exemplary, widely-used reference cloud-native application, our findings represent an in-depth longitudinal case study. Generalizing to other organizational contexts requires expanding the cohort to multi-team enterprise monorepositories.

---

## 6. Related Work

- **Empirical Studies of Configuration Management:** Xu et al. (FSE 2015) studied over-designed configuration in system software, and Rabkin & Katz (ASE 2011) developed static diagnosis of configuration errors. ConfigDrift extends this domain to multi-environment Kubernetes architectures.
- **Infrastructure as Code (IaC) Smells:** Zerouali et al. (MSR 2023) documented security risks in Helm charts, and Kumara et al. (IST 2021) catalogued bad practices across Ansible, Puppet, and Chef infrastructure code. Our work differs by tracking cross-environment divergence over time rather than evaluating single-environment smells.
- **Continuous Delivery and Environment Parity:** Humble & Farley (Continuous Delivery, 2010) emphasized environment parity as a critical DevOps principle. Our empirical results provide the first longitudinal measurement of the extent to which environment parity is violated in practice.

---

## 7. Conclusion

This study provides a rigorous longitudinal empirical examination of cross-environment configuration divergence in Kubernetes projects. Through our case study of `stefanprodan/podinfo` across an 858-day window spanning 29 calendar months (23 recovered snapshots), we demonstrated that cross-environment divergences exhibit extreme temporal persistence without causing a statistically significant increase in subsequent maintenance events. We emphasize that persistence does not imply intentionality, that uninformative survival curves must not be conflated with permanent unresolvability, and that single-cluster exploratory analyses must not be interpreted as confirmatory general findings. We contribute an open, reproducible framework and independent annotation protocols to support ongoing empirical software engineering research in cloud-native systems.

---

## References

1. Cameron, A. C., & Miller, D. L. (2015). A practitioner’s guide to cluster-robust inference. *Journal of Human Resources*, 50(2), 317-372. https://doi.org/10.3368/jhr.50.2.317
2. Humble, J., & Farley, D. (2010). *Continuous Delivery: Reliable Software Releases through Build, Test, and Deployment Automation*. Addison-Wesley Professional.
3. Kumara, I., Garriga, M., Romeu, A. U., Di Nucci, D., Palomba, F., Tamburri, D. A., & van den Heuvel, W.-J. (2021). The do's and don'ts of infrastructure code: A systematic gray literature review. *Information and Software Technology*, 137, 106593. https://doi.org/10.1016/j.infsof.2021.106593
4. Landis, J. R., & Koch, G. G. (1977). The measurement of observer agreement for categorical data. *Biometrics*, 33(1), 159-174. https://doi.org/10.2307/2529310
5. Zerouali, A., Opdebeeck, R., & De Roover, C. (2023). Helm charts for Kubernetes applications: Evolution, outdatedness and security risks. *Proceedings of the 20th International Conference on Mining Software Repositories (MSR)*, 523-533. https://doi.org/10.1109/MSR59073.2023.00078
6. Rabkin, A., & Katz, R. (2011). Precomputing possible configuration error diagnoses. *Proceedings of the 26th IEEE/ACM International Conference on Automated Software Engineering (ASE)*, 193-202. https://doi.org/10.1109/ASE.2011.6100053
7. Xu, T., Jin, L., Fan, X., Zhou, Y., Pasupathy, S., & Talwadker, R. (2015). Hey, you have given me too many knobs!: Understanding and dealing with over-designed configuration in system software. *Proceedings of the 2015 10th Joint Meeting on Foundations of Software Engineering (ESEC/FSE)*, 307-319. https://doi.org/10.1145/2786805.2786852
