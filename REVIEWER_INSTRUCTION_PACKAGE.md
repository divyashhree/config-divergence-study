# ConfigDrift: Reviewer Instruction Package

**Version:** 1.0 (Empirical Execution Phase)  
**Study:** Same App, Different Configs – An Empirical Study of Cross-Environment Configuration Divergence and Maintenance in Kubernetes Projects  
**Role:** Independent Annotation Reviewer  

---

## 1. Study Objective & Reviewer Responsibilities

As an independent researcher, your responsibility is to evaluate cross-environment configuration differences extracted from open-source Kubernetes repositories.

Your task is to determine whether each observed divergence between environments (e.g., `development` vs. `production`, or `defaults` vs. `production`) was:
1. **Deliberately intended** by developers to adapt the application to the operational requirements of that specific environment, OR
2. **Potentially accidental**, introduced through omitted synchronization, copy-paste error, stale overrides, or configuration drift.

### Core Scientific Principles:
- **Blind Review:** Complete your annotations independently. Do not confer with the other reviewer or view their worksheet prior to the formal adjudication phase.
- **Judge Intent, Not Impact:** A deliberate difference is `intentional` even if you disagree with the architectural choice. An accidental discrepancy is `accidental` even if it caused no production outage.
- **Evidence-Based:** Base classifications on configuration context, default values, file paths, and Kubernetes best practices.
- **Do Not Guess:** When evidence is insufficient or ambiguous, record `undetermined`.

---

## 2. Multi-Level Evidence Ladder ($L_0$ to $L_3$)

| Evidence Level | Definition | Determination Method | Reviewer Guidance |
|---|---|---|---|
| **$L_0$ (Structural)** | Raw syntactic AST divergence | Automated Normalizer | Present in all cases; provides the exact baseline diff. |
| **$L_1$ (Heuristic Indicator)** | Automated heuristic flag | 7 Static Rules | Look at `heuristic_flags` (e.g., `cross_env_token`, `near_duplicate_key`). Treat flags as prompts for scrutiny, not ground truth. |
| **$L_2$ (Human Ground Truth)** | Reviewer evaluation & adjudication | Independent Human Review | **This is your task.** Your labels constitute the authoritative ground truth. |
| **$L_3$ (Corroborated)** | Future commit fix/revert | Longitudinal Mining | Segregated from predictor features to eliminate circular reasoning. |

---

## 3. Classification Taxonomy (12 Canonical Research Categories)

| Category | Typical Scope | Typically Env-Specific? | Canonical Examples |
|---|---|---|---|
| **`replica_scaling`** | Pod replicas, autoscaling HPA | **Yes** (Expected) | `replicas: 1` (dev) vs. `replicas: 5` (prod); `hpa.enabled: true` |
| **`resource_limits`** | CPU/Memory requests & limits | **Yes** (Expected) | `limits.cpu: 200m` (dev) vs. `limits.cpu: 2000m` (prod) |
| **`image_version`** | Container image tag/digest | **Yes** (Expected) | `tag: latest` (dev) vs. `tag: v6.14.0` (prod) |
| **`networking`** | Ingress, ports, hosts, DNS | **Yes** (Expected) | `host: dev.api.local` vs. `host: api.production.com` |
| **`environment_variables`**| App environment configs | **Yes** (Expected) | `DB_HOST: dev-db` vs. `DB_HOST: prod-cluster.internal` |
| **`security_hardening`** | RunAsNonRoot, capabilities | **No** (Warrants scrutiny)| Dev has `readOnlyRootFilesystem: true`, prod has `false` (suspicious) |
| **`health_checks`** | Liveness/readiness probes | **No** (Expected uniform)| Probe path differs (`/healthz` vs `/ping`) |
| **`persistence`** | Volume claims, storage class | Context-dependent | `storageClass: standard` vs `storageClass: fast-ssd` |
| **`feature_flags`** | Toggles, experimental flags | Context-dependent | Beta feature enabled only in staging/dev |
| **`logging_monitoring`**| Log levels, Prometheus metrics| **Yes** (Expected) | `LOG_LEVEL: debug` (dev) vs. `LOG_LEVEL: warn` (prod) |
| **`missing_extra_keys`**| Field present in one env only| Context-dependent | Config section omitted or unmerged across environments |
| **`unknown`** | Unmapped custom fields | Context-dependent | Custom vendor CRD or proprietary settings |

---

## 4. Annotation Labels

Record one of the four standardized labels in the `label` column:

### A. `intentional`
Clear operational justification for environments to differ.
- *Examples:* Production has higher replicas, larger memory limits, production domain names, or stricter TLS ingress requirements.

### B. `accidental`
Clear evidence of mistake, typo, or synchronization failure.
- *Examples:* 
  - Token leak: `dev.values.yaml` contains `database_url: "postgres://prod-db.internal/app"`.
  - Near-duplicate key: `replicaCount: 3` in base, but overlay defines `replicas: 3` (ignored by chart template).
  - Security inverted: Production runs as root while dev runs as non-root.
  - Stale endpoint: Unmaintained host left in production overlay after a staging migration.

### C. `suspicious`
The configuration divergence is atypical and presents operational risk, but developer intent cannot be proven conclusively from the diff alone.

### D. `undetermined`
Available information does not permit a confident distinction between intentional adaptation and accidental divergence.

---

## 5. Confidence Levels & Reasoning

For each case, fill:
- **`reviewer_confidence`**:
  - `high`: Obvious domain pattern (e.g., standard replica difference or explicit token leak).
  - `medium`: Likely pattern supported by surrounding context, but alternative interpretations exist.
  - `low`: Marginal evidence; judgment call.
- **`reasoning`**: Brief 1–2 sentence rationale explaining *why* the label was chosen.
- **`evidence_refs`**: Reference to specific configuration keys, file paths, or line numbers supporting the decision.

---

## 6. Step-by-Step Reviewer Workflow

```
[Step 1] Open your assigned worksheet:
         data/annotations/reviewer_A_worksheet.csv  (Reviewer A)
         data/annotations/reviewer_B_worksheet.csv  (Reviewer B)

[Step 2] For each case_number:
         - Inspect config_path, diff_type, category
         - Compare value_env_a vs value_env_b
         - Check heuristic_flags and evidence_notes
         - Record label: intentional | accidental | suspicious | undetermined
         - Record reviewer_confidence: high | medium | low
         - Enter reasoning and evidence_refs

[Step 3] Save file with UTF-8 encoding. Do not reorder or delete rows.

[Step 4] Hand off completed file to research coordinator:
         data/annotations/reviewer_A_completed.csv
         data/annotations/reviewer_B_completed.csv
```

---

## 7. Disagreement Adjudication Protocol

Once both reviewers complete their worksheets:
1. The automated agreement engine (`src/classification/agreement.py`) computes:
   - Percentage Raw Agreement
   - Unweighted Cohen's Kappa ($\kappa$)
   - 95% Bootstrap Confidence Intervals (1,000 iterations)
2. Cases where `Reviewer A label != Reviewer B label` are extracted to an adjudication sheet:
   - `adjudications.csv`
3. A joint consensus session is held with a senior third adjudicator.
4. If consensus is reached, `adjudicated_label` is assigned with consensus notes.
5. If genuine ambiguity remains, the adjudicated label defaults to `undetermined`.
6. Original reviewer labels are **permanently preserved** in the database to maintain provenance and auditability.
