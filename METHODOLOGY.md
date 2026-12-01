# ConfigDrift: Research Methodology

## Research Objectives & Focus

ConfigDrift investigates cross-environment configuration divergence in open-source Kubernetes repositories (Helm charts and Kustomize overlays) and assesses whether configuration divergence is associated with subsequent configuration maintenance problems, fixes, rework, and synchronization.

**Crucial Methodological Requirement:** The study evaluates statistical *association*, not causation. 

---

## Research Questions & Hypotheses

### Research Questions
- **RQ1 (Prevalence & Typology):** How prevalent is configuration divergence across environments in open-source Kubernetes projects, and what categories of configuration diverge most frequently?
- **RQ2 (Intentional vs. Accidental):** What proportion of observed cross-environment divergences represent intentional environment adaptations versus potentially accidental discrepancies?
- **RQ3 (Maintenance Association):** Is configuration divergence (specifically accidental divergence) associated with an increased frequency of subsequent configuration maintenance events (bug fixes, synchronization, corrective rework)?
- **RQ4 (Survival & Lifecycle):** How long do configuration divergences persist across consecutive monthly snapshots before being resolved or modified?

### Formal Hypotheses
- **H1 (Divergence vs. Maintenance):** Repositories exhibiting higher cross-environment configuration divergence density experience a higher rate of subsequent configuration-related maintenance events within follow-up observation windows ($H_1: \beta_{\text{density}} > 0$).
- **H2 (Accidental vs. Intentional Impact):** Accidental divergence density shows a stronger positive association with subsequent corrective maintenance events than intentional divergence density.
- **H3 (Corrective Maintenance Specificity):** Divergence density is more strongly associated with bug fixes and rework than with routine version upgrades or dependency maintenance.
- **H4 (Environment-Pair Asymmetry):** Divergence between development and production is more frequent and shows higher accidental rates than divergence between staging and production.
- **H5 (Hazard / Persistence):** Accidental divergences exhibit lower survival (shorter time to modification or removal via rework) than intentional divergences.

---

## Eligibility Criteria (All 9 Evaluated Rigorously)

Eligibility is determined objectively without short-circuiting to record the full exclusion matrix:

1. **`not_fork`**: Exclude forked repositories to eliminate duplicate codebases.
2. **`not_archived`**: Exclude archived repositories to ensure active maintenance history.
3. **`not_template_tutorial`**: Exclude repositories with descriptions or names indicating templates, hello-world tutorials, or course examples.
4. **`min_stars` ($\ge 5$)**: Filter out empty or test projects.
5. **`has_k8s_config`**: Repository must contain at least one valid Helm chart (`Chart.yaml`) or Kustomize overlay structure.
6. **`min_environments` ($\ge 2$)**: Must have at least 2 distinct deployment environments identified via values files (`values-prod.yaml`, `values-dev.yaml`) or overlay directories (`overlays/prod`, `overlays/staging`). *Strictly enforced — never relaxed to 1*.
7. **`min_contributors` ($\ge 3$)**: Ensure collaborative engineering rather than solo projects.
8. **`min_config_commits` ($\ge 50$)**: Substantial configuration commit history to enable longitudinal mining.
9. **`min_history_days` ($\ge 365$)**: At least one full year of commit history.
10. **`min_follow_up_days` ($\ge 90$)**: Follow-up window after first multi-environment snapshot to avoid right-censoring truncation.

---

## Multi-Level Evidence Ladder (L0 to L3)

To ensure methodological soundness and prevent conflating automated heuristics with human ground truth:

- **L0 (Structural Divergence)**: Pure syntactic differences detected via normalized YAML AST traversal. Quantities are normalized (`1000m` = `1.0`, `1Gi` = `1073741824`).
- **L1 (Automated Heuristics)**: Heuristic signals indicating potential error (cross-env token leaks, near-duplicate keys, odd-one-out keys, security weakening in prod). *Strictly defined as automated indicator flags, NEVER as true developer intent*.
- **L2 (Human Ground Truth)**: Double-blind independent review by two human researchers with Cohen's kappa inter-rater reliability analysis and documented adjudication of disagreements.
- **L3 (Subsequent Corroboration)**: Longitudinal evidence where a post-snapshot commit fixes or reverts the divergence. *Strictly excluded from serving as a predictor in regression models to eliminate data leakage*.

---

## Statistical Methods

1. **Inter-Rater Reliability**:
   - Cohen's Kappa ($\kappa$) with 95% bootstrap confidence intervals.
   - Confusion matrix and category-specific agreement reporting.
2. **Descriptive Analysis (RQ1 & RQ2)**:
   - Medians, interquartile ranges (IQR), bootstrap 95% confidence intervals (1,000 resamples).
3. **Inferential Modeling (RQ3)**:
   - Count models: Negative Binomial or Poisson Generalized Linear Models (GLMs).
   - Dispersion diagnostics: Pearson $\chi^2 / \text{df}$ and variance-to-mean ratio.
   - Exposure offset: $\log(\text{exposure\_days} / \text{window\_days})$.
   - Cluster-robust standard errors grouped by repository.
   - Multicollinearity and variance checks on control variables.
   - Multi-window robustness checks: 30-day, 90-day, and 180-day follow-up horizons.
4. **Survival Analysis (RQ4 / H5)**:
   - Kaplan-Meier survival curves for divergence lifecycles.
   - Stratified log-rank tests comparing accidental vs intentional survival distributions.
   - Cox Proportional Hazards regression with Schoenfeld residual diagnostics.
