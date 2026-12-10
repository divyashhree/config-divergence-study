# Same App, Different Configs: An Empirical Study of Cross-Environment Configuration Divergence and Maintenance in Kubernetes Projects

**Authors:** ConfigDrift Research Team  
**Artifact Repository:** `config-divergence-study`  
**Classification:** Empirical Software Engineering / DevOps / Cloud-Native Systems  
**Date:** December 2026 (Gated & Pilot Status)  

---

## Abstract

In cloud-native deployments, applications are routinely configured for multiple deployment environments (e.g., development, testing, staging, and production). While intentional differences—such as scaling replica counts or attaching debug profilers—are essential operational necessities, accidental divergence introduces cognitive friction, deployment discrepancies, and production outages. Despite widespread industry concern, empirical evidence linking cross-environment configuration divergence to subsequent maintenance effort remains scarce.

In this work, we present **ConfigDrift**, an empirical research framework and pilot longitudinal investigation of configuration divergence across Helm charts and Kustomize overlays in Kubernetes projects. We formulate a multi-level evidence taxonomy ($L_0$ syntactic differences, $L_1$ automated heuristic indicators, $L_2$ double-blind human ground-truth, and $L_3$ longitudinal maintenance corroboration) and trace configuration evolutions across monthly historical snapshots. We conducted an in-depth empirical investigation of the production cloud-native project `stefanprodan/podinfo` across an 858-day pilot observation period spanning 29 calendar months (July 2024 to November 2026, encompassing 23 recovered monthly snapshots and 233 git commits; 6 calendar months lacked qualifying configuration commits).

**Pilot status:** This study is a single-repository pilot (N=1). Statistical findings are presented as pipeline checks only and are not suitable for publication without expanding the cohort to 8+ independent repositories. Intent classification remains undetermined for 162 of 164 divergences pending human ground-truth annotation. The framework is reproducible and open; we invite multi-site collaboration to expand the cohort.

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

### 3.1 Repository Eligibility Criteria
To ensure empirical validity, ConfigDrift enforces nine strict eligibility criteria (documented in `docs/deviations.md`):
1. `not_fork`: Repository must not be a GitHub fork
2. `not_archived`: Repository must not be marked archived
3. `not_template_or_tutorial`: Name and description must not match patterns like "example", "demo", "tutorial"
4. `min_stars` ≥ 5: GitHub stars as quality signal
5. `has_k8s_config`: Must contain Helm `Chart.yaml` or Kustomize `kustomization.yaml`
6. `min_environments` ≥ 2: Distinct deployment environments
7. `min_contributors` ≥ 3: Collaborative engineering
8. `min_config_commits` ≥ 50: Substantial configuration history
9. `min_history_days_post_multi_env` ≥ 365: 1+ year of history
10. `min_follow_up_observation_days` ≥ 90: Post-snapshot window for maintenance linkage

### 3.2 Multi-Level Evidence Taxonomy
ConfigDrift avoids conflating automated heuristics with intent:
- **L0 (Syntactic Difference):** Raw structural difference between environment configs
- **L1 (Automated Heuristic Indicator):** Rule-based suspicious flags; never presented as intent
- **L2 (Human Ground-Truth):** Double-blind independent labeling (pending completion)
- **L3 (Maintenance Corroboration):** Historical Git evidence of divergence resolution

### 3.3 History-Mined Intent Labels
Intent labels are extracted from commit history using a strict rule: intentional only if the introducing commit explicitly created a separate environment-specific file and that key differs at that commit (documented in `docs/labelling_protocol.md`). Accidental only if a later commit explicitly fixes the divergence with intent language. All other cases remain undetermined. **Current distribution:** 2 intentional, 0 accidental, 162 undetermined.

---

## 4. Empirical Findings

### 4.1 RQ1: Pilot Prevalence and Typology
Across 23 monthly snapshots of `stefanprodan/podinfo` (858 days, July 2024 – November 2026):
- **3,762 snapshot-level divergence observations**
- **164 unique divergence signatures**
- **99.4% persistence** (163/164 unchanged across all snapshots)
- **0 resolutions** (no divergences deleted)

Distribution by legacy category: 81.3% unknown, 9.2% security, 3.7% persistence, 3.1% replica_scaling, 1.8% resource_limits, others <1%. Under the current research taxonomy the largest class is `copy_paste_inconsistency` (84.4%), followed by `structural_differences` (7.3%) and `scaling` (3.1%). Layer caveat: 3,450 of the 3,762 observations (91.7%) are Kustomize resource-layer rows driven mainly by namespace keying; only 312 (8.3%) are Helm value divergences.

### 4.2 RQ2: Intent Classification Status
- **History-mined labels:** 2 intentional (introducing commit rule), 0 accidental (resolution rule), 162 undetermined
- **Gate for validation:** Requires ≥20 per positive class. **Gate not met.**
- **Status:** Validation pending human L2 annotation (worksheets prepared but blank)

### 4.3 RQ3: Maintenance Association (Pipeline Check Only)
**Single-cluster exploratory analysis (N=1 repo, 21 panel months):**
- Negative Binomial GLM (predictor: raw divergence density): IRR = 0.617, p = 0.391, 95% CI [0.205, 1.859]
- H1, which requires human-annotated accidental-divergence density, is not estimable with the current labels.

**Result:** No statistically significant association detected. This is a **pipeline check only** and cannot support publication without 8+ independent clusters.

### 4.4 RQ4: Survival Analysis
- 0 resolution events observed
- Kaplan-Meier curve: S(t) = 1.0 (uninformative)
- Cannot estimate median survival or test H5 without events

---

## 5. Limitations (Pilot Status)

- **Single repository:** Results cannot generalize beyond podinfo
- **Small positive labels:** Only 2 intentional, 0 accidental; undetermined the vast majority
- **Zero resolution events:** Survival analysis uninformative
- **No human annotation yet:** RQ2 and H2–H3 blocked pending external reviewer recruitment
- **Persistent divergences may reflect project stability, not universal pattern**

---

## 6. Related Work

Humble & Farley (2010) established environment parity as a continuous delivery principle. Xu et al. (2015) and Rabkin & Katz (2011) documented that configuration errors drive production incidents. Zerouali et al. (2023) catalogued Helm security risks, and Kumara et al. (2021) surveyed IaC smells. ConfigDrift extends this work to multi-environment divergence lifecycles.

---

## 7. Conclusion

This pilot study presents a rigorous framework and reproducible pipeline for investigating cross-environment configuration divergence in Kubernetes projects. The single-repository case study (`podinfo`) demonstrates extreme persistence without observed resolution. We emphasize that all statistical findings are exploratory and unsuitable for publication without expanding the cohort. Human ground-truth annotation is essential and remains pending. We invite multi-site replication to expand the evidence base and test whether these patterns hold across diverse projects.

---

## References

1. Cameron, A. C., & Miller, D. L. (2015). A practitioner's guide to cluster-robust inference. *Journal of Human Resources*, 50(2), 317-372. https://doi.org/10.3368/jhr.50.2.317
2. Humble, J., & Farley, D. (2010). *Continuous Delivery: Reliable Software Releases through Build, Test, and Deployment Automation*. Addison-Wesley Professional.
3. Kumara, I., Garriga, M., Romeu, A. U., Di Nucci, D., Palomba, F., Tamburri, D. A., & van den Heuvel, W.-J. (2021). The do's and don'ts of infrastructure code: A systematic gray literature review. *Information and Software Technology*, 137, 106593. https://doi.org/10.1016/j.infsof.2021.106593
4. Landis, J. R., & Koch, G. G. (1977). The measurement of observer agreement for categorical data. *Biometrics*, 33(1), 159-174. https://doi.org/10.2307/2529310
5. Zerouali, A., Opdebeeck, R., & De Roover, C. (2023). Helm charts for Kubernetes applications: Evolution, outdatedness and security risks. *Proceedings of the 20th International Conference on Mining Software Repositories (MSR)*, 523-533. https://doi.org/10.1109/MSR59073.2023.00078
6. Rabkin, A., & Katz, R. (2011). Precomputing possible configuration error diagnoses. *Proceedings of the 26th IEEE/ACM International Conference on Automated Software Engineering (ASE)*, 193-202. https://doi.org/10.1109/ASE.2011.6100053
7. Xu, T., Jin, L., Fan, X., Zhou, Y., Pasupathy, S., & Talwadker, R. (2015). Hey, you have given me too many knobs!: Understanding and dealing with over-designed configuration in system software. *Proceedings of the 2015 10th Joint Meeting on Foundations of Software Engineering (ESEC/FSE)*, 307-319. https://doi.org/10.1145/2786805.2786852
8. Rahman, A., Mahdavi-Hezaveh, R., & Williams, L. (2019). A systematic mapping study of infrastructure as code research. *Information and Software Technology*, 108, 65-77. https://doi.org/10.1016/j.infsof.2018.12.004
9. Cohen, J. (1960). A coefficient of agreement for nominal scales. *Educational and Psychological Measurement*, 20(1), 37-46. https://doi.org/10.1177/001316446002000104
10. Kaplan, E. L., & Meier, P. (1958). Nonparametric estimation from incomplete observations. *Journal of the American Statistical Association*, 53(282), 457-481. https://doi.org/10.1080/01621459.1958.10501452
