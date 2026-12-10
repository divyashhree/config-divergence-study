# ConfigDrift: Threats to Validity & Limitations

This document provides a formal evaluation of the threats to validity and technical constraints associated with the ConfigDrift empirical research methodology.

---

## 1. Threats to Construct Validity

- **Automated Heuristics vs. Developer Intent:**
  - *Threat:* Automated heuristics (L1 flags like cross-environment token leakage or near-duplicate keys) might be mistaken for true developer intent.
  - *Mitigation:* The system enforces a strict multi-level evidence ladder ($L_0$ to $L_3$). Heuristics are explicitly categorized as automated indicator flags. Ground-truth classifications of intent require double-blind human annotation ($L_2$).
- **Maintenance Event Categorization:**
  - *Threat:* Keyword-based commit message matching can yield false positives (e.g., matching substring "fix" in "prefix").
  - *Mitigation:* The maintenance mining module enforces word-boundary regex (`\b`), multi-signal verification (commit message + file types touched + AST structural change), and excludes non-configuration files (e.g., CI/CD manifests, Dockerfiles).
- **Temporal Data Leakage:**
  - *Threat:* Corroborating a divergence by observing subsequent bug fixes ($L_3$ evidence) risks creating circular reasoning if used to predict maintenance outcomes.
  - *Mitigation:* $L_3$ corroborated status is strictly excluded from feature sets and covariates in all regression models and hypothesis tests.

---

## 2. Threats to Internal Validity

- **Confounding by Repository Activity:**
  - *Threat:* More active repositories make more commits, thereby naturally experiencing more maintenance events, confounding the relationship between divergence density and maintenance rate.
  - *Mitigation:* The inferential models include repository age, commit volume, and pre-snapshot baseline maintenance frequency as explicit control covariates, accompanied by exposure offsets ($\log(\text{exposure\_days} / \text{window\_days})$).
- **Label Skew (Not Yet Measurable):**
  - *Threat:* In well-curated open-source projects, most divergences may be intentional variations. Extreme class imbalance can depress Cohen's kappa despite high percentage agreement.
  - *Mitigation:* No kappa is reported. Human labels are absent, so label skew and reliability cannot be estimated; the blank two-reviewer worksheets are the only route to these quantities.

---

## 3. Threats to External Validity

- **Ecosystem Focus:**
  - *Threat:* The study analyzes open-source Kubernetes configurations managed via Helm and Kustomize hosted on GitHub. Findings may not generalize to closed-source enterprise infrastructures, GitOps setups utilizing proprietary tooling, or non-Kubernetes architectures.
  - *Mitigation:* We explicitly restrict research claims to open-source Kubernetes projects using Helm and Kustomize.
- **Selection Bias:**
  - *Threat:* Public repositories that meet the 9 eligibility criteria (e.g., $\ge 50$ configuration commits, $\ge 3$ contributors, $\ge 365$ days of history) represent relatively mature projects.
  - *Mitigation:* Documented eligibility criteria provide transparency into the target population of collaborative, actively maintained projects.

---

## 4. Threats to Reliability

- **Inter-Rater Reliability:**
  - *Threat:* Human reviewers may interpret intentionality differently.
  - *Mitigation:* A standardized annotation protocol (`ANNOTATION_GUIDE.md`), worked examples, and an adjudication procedure for disagreements.
- **Reproducibility of Pipelines:**
  - *Threat:* Git commit timestamps, secret redaction, and snapshot selections could vary across runs or platforms.
  - *Mitigation:* The pipeline uses UTC-normalized commit timestamps (never wall-clock dates), deterministic UUID5 identifiers, and fixed random seeds.

---

## 5. Technical & Environmental Constraints

1. **Helm CLI Dependency:** When the `helm` binary is not installed, template rendering degrades gracefully; the pipeline extracts values-level differences directly from YAML ASTs.
2. **Kustomize Tooling:** The pipeline utilizes `kubectl kustomize` (standard with modern Kubernetes client installations) to render overlays.
3. **GitHub API Rate Limits:** Without a `GITHUB_TOKEN`, GitHub Code Search is restricted to 60 requests per hour. Researchers running large discovery batches must provide a GitHub personal access token.

---

## 6. Sample Size, Longitudinal, and Causal Constraints

- **Single-Repository Cluster:** The in-depth longitudinal dataset is derived from `stefanprodan/podinfo` (23 monthly snapshots spanning 29 calendar months and 858 elapsed days, 164 unique divergence signatures, 44 maintenance events; 6 calendar months had no qualifying configuration commits).
- **Cluster Sandwich Asymptotics:** Cluster-robust standard errors with a single cluster ($K=1$) cannot eliminate longitudinal autocorrelation. Consequently, while descriptive findings and lifecycle observations are empirically exact, confirmatory GLM hypothesis tests ($H_1$–$H_3$) are strictly exploratory until the cohort is expanded to $\ge 8$ independent repository clusters.
- **Persistence vs. Intentionality:** Temporal persistence reflects structural stability, not proof of developer intent. 93.3% of persistent signatures remain ambiguous under automated heuristics; true intent cannot be assigned without double-blind human ground-truth annotation ($L_2$).
- **Survival Curve Non-Informativeness:** Because zero resolution events occurred across the 858-day window ($E=0$), the flat Kaplan-Meier curve ($S(t) = 1.0$, 100% right-censored) provides no empirical estimate of the resolution-time distribution and must not be interpreted as evidence that divergences are permanently unresolvable.
- **Syntactic vs. Semantic Maintenance Linkage:** Direct AST path matching only detects literal path collisions. Indirect configuration impacts (such as changes to Go templates that consume divergent values without modifying values files directly) cannot be established as direct causal collisions via AST diffing alone.
- **Pending Human Validation:** Human ground-truth annotations ($L_2$) have not been completed by external human reviewers. Simulated reviewer labels and their agreement values are not results; they were removed from result files and quarantined under `data/quarantine/simulated_agreement/`. Human reviewers can complete the blank worksheets (`reviewer_A_worksheet.csv`, `reviewer_B_worksheet.csv`) to obtain true inter-rater reliability. All human-dependent hypotheses (H1–H5) remain formally `not_estimable`.
