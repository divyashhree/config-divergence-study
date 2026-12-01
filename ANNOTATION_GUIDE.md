# ConfigDrift: Human Annotation Guide

## Objective

This guide instructs independent researchers on how to classify cross-environment configuration divergences discovered by the automated pipeline. The goal is to determine whether each observed divergence is **Intentional** (deliberate adaptation to target environment) or **Accidental** (unintended discrepancy or mistake).

---

## Core Classification Principles

1. **Classify Developer Intent, Not Severity:** An intentional difference may look drastic; an accidental difference may look minor.
2. **Review Grounded Evidence:** Base decisions on configuration context, default values, environment semantics, and documentation.
3. **Double-Blind Review:** Reviewers must annotate independently without sharing sheets or discussing cases before formal adjudication.
4. **Use "Undetermined" When Genuine Uncertainty Exists:** Do not guess. If available evidence does not permit a defensible classification, label as `undetermined`.

---

## Classification Labels

### 1. `intentional`
The difference represents a deliberate, purposeful operational distinction between environments.

**Common Patterns:**
- **Replicas:** `prod: 5`, `dev: 1`
- **Resource Limits:** `prod: limits.cpu=2000m`, `dev: limits.cpu=250m`
- **Ingress / Domains:** `prod: api.example.com`, `staging: api-stg.example.com`
- **TLS / Security:** TLS termination enabled only in production; dev uses plain HTTP.
- **Log Level:** `prod: INFO`, `dev: DEBUG`
- **Feature Toggles:** Production has experimental features disabled.

### 2. `accidental`
The difference represents an unintentional divergence, omitted synchronization, copy-paste mistake, or oversight.

**Common Patterns:**
- **Token Leakage:** A development value explicitly referencing `staging` or `prod` (e.g., `dev.db_url: postgres://prod-db/app`).
- **Near-Duplicate Keys:** Typo in configuration key name (e.g., `replicaCount` vs `replicas`).
- **Odd-One-Out Missing Overrides:** A critical setting overridden in development and staging, but missing in production due to an omitted merge.
- **Inverted Security Settings:** Production has less secure settings than development (e.g., `prod: runAsNonRoot: false`, `dev: runAsNonRoot: true`).
- **Stale Values Left Behind:** Outdated image tags or unmaintained endpoints left unchanged during partial refactoring.

### 3. `undetermined`
Cannot determine intent with high confidence based on available configuration AST and commit context.

---

## Annotation Procedure

1. **Generate Task Sheets:**
   ```bash
   python run_pipeline.py --stage 9
   ```
   Outputs `data/outputs/<run_id>/annotation_tasks.csv`.
2. **Annotate Blindly:**
   - Reviewer A reviews rows assigned to `reviewer_A` and records `label`, `confidence` (`high`, `medium`, `low`), and `notes`.
   - Reviewer B reviews rows assigned to `reviewer_B` independently.
3. **Adjudication:**
   - Any disagreement (e.g., Reviewer A marked `intentional`, Reviewer B marked `accidental`) is escalated to a consensus adjudication session.
   - The agreed resolution is recorded under `adjudicated_label` with `adjudicator_notes`.
4. **Import & Validate:**
   ```bash
   python run_pipeline.py --stage 10-11 --annotations-csv data/outputs/<run_id>/annotations_complete.csv
   ```
   This automatically verifies that `source_type == 'human'`, computes Cohen's Kappa ($\kappa$) with bootstrap confidence intervals, and updates the ground-truth table.
