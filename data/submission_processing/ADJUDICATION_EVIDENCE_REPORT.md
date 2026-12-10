# ConfigDrift Phase 3: Adjudication Evidence Report

**Report Date:** 2026-12-10  
**Report Status:** NEUTRAL EVIDENCE COMPILATION (No adjudication decisions made)  
**Disputed Cases:** 5 of 20 annotations  

---

## Executive Summary

Two independent human reviewers (A and B) disagreed on the classification of 5 configuration divergences. This report compiles the complete factual evidence available for each disputed case, identifies missing evidence needed for expert adjudication, and provides reproducible investigation steps.

**Key Finding:** No automatic adjudication applied. All 5 cases require human expert judgment.

---

## Disagreement Pattern

| Pattern | Count | Reviewers | Classification Conflict |
|---------|-------|-----------|-------------------------|
| File located in `/testdata` or `/examples` with "production"/"prod" naming | 5/5 | A vs B | A: "intentional" or "suspicious" / B: "intentional" or "suspicious" |

**Observation:** Both reviewers assigned the same confidence level (3/5) or complementary levels (4/5 vs 2/5), indicating genuine uncertainty rather than careless assessment. The disagreement is about *interpreting* structural context (naming convention vs. directory location).

---

## Case-by-Case Evidence

### CASE 1: argoproj/argo-cd:helm:production:0

**Repository:** argoproj/argo-cd  
**Commit SHA:** a2e21e537948b5091480bce4f76f88b554b00856  
**Config Path:** `applicationset/examples/git-generator-directory/excludes/cluster-addons/exclude-helm-guestbook/values-production.yaml`  
**Config Tool:** Helm  

#### Reviewer Assessments

| Reviewer | Category | Confidence | Rationale |
|----------|----------|------------|-----------|
| **A** | intentional | 4/5 | The file is part of an ApplicationSet example demonstrating Helm guestbook configuration. The production-specific values file uses a LoadBalancer service type, which is a plausible environment-specific configuration rather than evidence of accidental drift. |
| **B** | suspicious_unconfirmed | 2/5 | Example path is named production, but its intended use is unclear from the available context. |

#### Structural Context
- **Path contains:** `/examples/` (suggests example/documentation)
- **Filename contains:** "values-production.yaml" (suggests production environment specialization)
- **Environment label:** "production"

#### Evidence Gaps

1. **FILE_CONTENT** — Actual YAML not examined
   - What specific configuration variations exist in this file?
   - Are the settings typical for production environments (resource limits, autoscaling, networking)?
   - Or are they placeholder/example values?

2. **RELATED_CONFIGS** — Comparison files not examined
   - Are there `values-staging.yaml`, `values-dev.yaml` in the same directory?
   - If so, what are the differences?
   - Does the pattern suggest intentional environment-specific configurations?

3. **COMMIT_HISTORY** — Intent and context unknown
   - When was this file added? As part of example documentation?
   - Commit message: Does it reference example, demo, or production use?
   - Has this file been modified frequently (suggesting active use) or once at creation?

4. **DIRECTORY_STRUCTURE** — Purpose unclear
   - What is the intended purpose of this ApplicationSet example?
   - Is it used in automated tests, documentation, or reference deployments?

5. **USAGE_CONTEXT** — Actual deployment unknown
   - Is this file referenced in test code, CI/CD pipelines, or documentation?
   - Is the example actively maintained?

#### Investigation Steps (Reproducible)

```bash
# Clone/update the repository
cd /tmp/argo-cd
git clone https://github.com/argoproj/argo-cd.git
cd argo-cd

# 1. View the actual file content
git show a2e21e537948b5091480bce4f76f88b554b00856:applicationset/examples/git-generator-directory/excludes/cluster-addons/exclude-helm-guestbook/values-production.yaml

# 2. List all related values files in the same directory
git ls-tree -r a2e21e537948b5091480bce4f76f88b554b00856 -- applicationset/examples/git-generator-directory/excludes/cluster-addons/exclude-helm-guestbook/

# 3. View the entire directory structure
git show a2e21e537948b5091480bce4f76f88b554b00856:applicationset/examples/git-generator-directory/excludes/cluster-addons/

# 4. Check commit history
git log --oneline -n 20 a2e21e537948b5091480bce4f76f88b554b00856 -- applicationset/examples/git-generator-directory/excludes/cluster-addons/exclude-helm-guestbook/values-production.yaml

# 5. Search for usage in tests or docs
git grep -n "values-production" a2e21e537948b5091480bce4f76f88b554b00856
```

#### Adjudication Questions for Expert

- Does the `/examples/` path suggest this is intentionally designed as a reference configuration, even if named "production"?
- Or does the lack of accompanying explanation/documentation suggest it's misconfigured drift?
- If the file content shows only typical production settings, is that evidence of *intent* to demonstrate production patterns?

---

### CASE 2: argoproj/argo-cd:helm:production:2

**Repository:** argoproj/argo-cd  
**Commit SHA:** a2e21e537948b5091480bce4f76f88b554b00856  
**Config Path:** `util/helm/testdata/dependency/values-production.yaml`  
**Config Tool:** Helm  

#### Reviewer Assessments

| Reviewer | Category | Confidence | Rationale |
|----------|----------|------------|-----------|
| **A** | suspicious_unconfirmed | 3/5 | The production-named values file is located under testdata/dependency. This suggests test usage, but the exact configuration and its relationship to other files need further verification. |
| **B** | intentional | 3/5 | Helm dependency test fixture; variation may be intentional, but the YAML contents were not verified. |

#### Structural Context
- **Path contains:** `/testdata/` (strongly suggests test/fixture files)
- **Filename contains:** "values-production.yaml" (suggests production environment configuration)
- **Environment label:** "production"
- **Subdirectory:** "dependency" (suggests testing Helm dependency resolution)

#### Evidence Gaps

1. **FILE_CONTENT** — Actual fixture values not examined
   - Are these realistic production values or dummy/minimal test values?
   - If dummy, it's likely intentional test data
   - If realistic, it could be copy-pasted production config

2. **RELATED_CONFIGS** — Test fixture relationships unknown
   - Are there `values-staging.yaml`, `values-dev.yaml`, or base `values.yaml` in the same directory?
   - What is being tested by this fixture?

3. **COMMIT_HISTORY** — Test framework context unknown
   - When was this added?
   - What test does it support?
   - Has it been updated recently or is it static test data?

4. **DIRECTORY_STRUCTURE** — Test purpose unclear
   - What is `util/helm/testdata/dependency/` testing?
   - Are there test files (e.g., `*_test.go`, test assertions) adjacent?

5. **USAGE_CONTEXT** — Fixture deployment unknown
   - Is this loaded by a test suite (`_test.go` files)?
   - Is it used in CI/CD test stages?

#### Investigation Steps (Reproducible)

```bash
cd /tmp/argo-cd
git clone https://github.com/argoproj/argo-cd.git
cd argo-cd

# 1. View the actual fixture file
git show a2e21e537948b5091480bce4f76f88b554b00856:util/helm/testdata/dependency/values-production.yaml

# 2. List all related fixture files
git ls-tree -r a2e21e537948b5091480bce4f76f88b554b00856 -- util/helm/testdata/dependency/

# 3. Find associated test code
git ls-tree -r a2e21e537948b5091480bce4f76f88b554b00856 -- util/helm/testdata/ | grep -E "test|Test"

# 4. Check for test files that reference this
git grep -n "values-production" a2e21e537948b5091480bce4f76f88b554b00856 -- "util/helm/*.go"

# 5. View commit history
git log --oneline -n 20 a2e21e537948b5091480bce4f76f88b554b00856 -- util/helm/testdata/dependency/values-production.yaml
```

#### Adjudication Questions for Expert

- In the context of test fixtures, is naming a file "values-production.yaml" *intentional* (to test production scenarios) or *accidental* (copy-pasted from production without renaming)?
- Does the file content match typical production settings or test placeholder values?
- What does the adjacent test code tell us about the fixture's intended use?

---

### CASE 3: argoproj/argo-cd:helm:production:3

**Repository:** argoproj/argo-cd  
**Commit SHA:** a2e21e537948b5091480bce4f76f88b554b00856  
**Config Path:** `util/helm/testdata/redis/values-production.yaml`  
**Config Tool:** Helm  

#### Reviewer Assessments

| Reviewer | Category | Confidence | Rationale |
|----------|----------|------------|-----------|
| **A** | suspicious_unconfirmed | 3/5 | The production-named Redis values file is under testdata, suggesting a test fixture. Without examining the corresponding Redis configurations, the purpose of its differences remains uncertain. |
| **B** | intentional | 3/5 | Redis Helm test fixture; variation may be intentional, but the YAML contents were not verified. |

#### Structural Context
- **Path contains:** `/testdata/` (strongly suggests test/fixture files)
- **Filename contains:** "values-production.yaml" (suggests production environment configuration)
- **Subdirectory:** "redis" (suggests testing Redis Helm chart configuration)
- **Environment label:** "production"

#### Evidence Gaps

1. **FILE_CONTENT** — Actual Redis fixture not examined
   - What Redis configuration is being tested?
   - Are these realistic production settings (replicas, persistence, resource limits)?
   - Or are they test/mock values?

2. **RELATED_CONFIGS** — Test scenario relationships unknown
   - Are there other Redis configuration files (dev, staging)?
   - Is there a base Redis values file?
   - Pattern tells us about fixture design intent

3. **COMMIT_HISTORY** — Test framework context unknown
   - When was Redis support added to Helm testing?
   - Has this fixture been modified to reflect real production scenarios?

4. **DIRECTORY_STRUCTURE** — Redis test purpose unclear
   - What is the full structure of `util/helm/testdata/redis/`?
   - Are there supporting test files?

5. **USAGE_CONTEXT** — Test integration unknown
   - Is this loaded by test code (`*_test.go`)?
   - Is it part of CI/CD validation?

#### Investigation Steps (Reproducible)

```bash
cd /tmp/argo-cd
git clone https://github.com/argoproj/argo-cd.git
cd argo-cd

# 1. View the Redis fixture file
git show a2e21e537948b5091480bce4f76f88b554b00856:util/helm/testdata/redis/values-production.yaml

# 2. List all Redis fixture files
git ls-tree -r a2e21e537948b5091480bce4f76f88b554b00856 -- util/helm/testdata/redis/

# 3. Find related Redis configuration files
git ls-tree -r a2e21e537948b5091480bce4f76f88b554b00856 -- util/helm/testdata/ | grep redis

# 4. Find test files that use this fixture
git grep -n "redis\|values-production" a2e21e537948b5091480bce4f76f88b554b00856 -- "util/helm/*.go"

# 5. Check commit history
git log --oneline -n 20 a2e21e537948b5091480bce4f76f88b554b00856 -- util/helm/testdata/redis/
```

#### Adjudication Questions for Expert

- Similar to Case 2: Is "values-production.yaml" in a test fixture intentionally designed to test production Redis scenarios, or accidentally named?
- Does the Redis configuration reflect production-grade settings or test placeholders?
- What test scenario is this fixture supporting?

---

### CASE 4: stefanprodan/podinfo:helm:prod:0

**Repository:** stefanprodan/podinfo  
**Commit SHA:** 1846c91c241ceee4f026ebfd90120ceff269f287  
**Config Path:** `charts/podinfo/values-prod.yaml`  
**Config Tool:** Helm  

#### Reviewer Assessments

| Reviewer | Category | Confidence | Rationale |
|----------|----------|------------|-----------|
| **A** | intentional | 4/5 | The production values file defines deployment-specific settings such as resource limits and autoscaling. These are consistent with deliberate production configuration. |
| **B** | suspicious_unconfirmed | 2/5 | Production values file, but deployment context and actual differences are not established. |

#### Structural Context
- **Repository:** `stefanprodan/podinfo` — Podinfo is a well-known demo/sample application
- **Path:** `charts/podinfo/` (Helm chart directory, standard location)
- **Filename:** "values-prod.yaml" (clear production variant naming)
- **Environment label:** "prod"

#### Evidence Gaps

1. **FILE_CONTENT** — Production settings not examined
   - What resource limits, autoscaling, and networking settings are defined?
   - Are these realistic for production use or demo placeholders?

2. **RELATED_CONFIGS** — Configuration hierarchy unknown
   - Are there `values.yaml` (base), `values-dev.yaml`, `values-staging.yaml`?
   - What is the relationship between files?
   - Helps determine if production variant is intentional design pattern

3. **COMMIT_HISTORY** — Intent and usage unknown
   - When was this values file added?
   - Commit message: Does it reference production deployment or demo configuration?
   - Has it been updated based on real production experience?

4. **DIRECTORY_STRUCTURE** — Chart deployment pattern unknown
   - Is this a published Helm chart meant for production use?
   - Or is it a demo application with example configurations?

5. **USAGE_CONTEXT** — Actual deployment unknown
   - Is this chart actively deployed in production scenarios?
   - Is it documented as a production-ready configuration?
   - Are there references in CI/CD, Kubernetes manifests, or deployment automation?

#### Investigation Steps (Reproducible)

```bash
cd /tmp/podinfo
git clone https://github.com/stefanprodan/podinfo.git
cd podinfo

# 1. View the production values file
git show 1846c91c241ceee4f026ebfd90120ceff269f287:charts/podinfo/values-prod.yaml

# 2. List all Helm values variants
git ls-tree -r 1846c91c241ceee4f026ebfd90120ceff269f287 -- charts/podinfo/ | grep values

# 3. View the base values and all variants
git show 1846c91c241ceee4f026ebfd90120ceff269f287:charts/podinfo/values.yaml

# 4. Check commit history
git log --oneline -n 20 1846c91c241ceee4f026ebfd90120ceff269f287 -- charts/podinfo/values-prod.yaml

# 5. Search for usage in deployment docs/examples
git grep -n "values-prod\|values\.prod" 1846c91c241ceee4f026ebfd90120ceff269f287 -- "README\|docs\|deploy"
```

#### Adjudication Questions for Expert

- Is Podinfo's `values-prod.yaml` an intentionally designed production configuration variant, or a placeholder?
- Does the content show production-grade resource management, or demo-level settings?
- Is Podinfo documented as a production-ready application, or a demo/learning tool?

---

### CASE 5: podinfo:helm:charts\podinfo\values-prod.yaml:1846c91

**Repository:** stefanprodan/podinfo  
**Commit SHA:** 1846c91c241ceee4f026ebfd90120ceff269f287  
**Config Path:** `charts/podinfo/values-prod.yaml`  
**Config Tool:** Helm  

#### Reviewer Assessments

| Reviewer | Category | Confidence | Rationale |
|----------|----------|------------|-----------|
| **A** | intentional | 4/5 | The Podinfo production values file specifies production-oriented Helm settings. The configuration is consistent with deliberate deployment customization. |
| **B** | suspicious_unconfirmed | 2/5 | Production values file, but deployment context and actual differences are not established. |

#### Structural Context

**Note:** This is the same file as Case 4 but indexed differently in the divergence collection:
- Case 4: `stefanprodan/podinfo:helm:prod:0`
- Case 5: `podinfo:helm:charts\podinfo\values-prod.yaml:1846c91`

Both refer to the same repository, commit, and configuration file. The different IDs likely reflect different collection/indexing passes.

#### Reviewer Assessments

Same disagreement pattern as Case 4:
- Reviewer A: intentional (4/5)
- Reviewer B: suspicious_unconfirmed (2/5)

#### Evidence Gaps

Same as Case 4 (identical file):

1. File content and production settings details
2. Related configuration files and hierarchy
3. Commit history and intent
4. Chart deployment patterns
5. Actual usage context

#### Investigation Steps

**Identical to Case 4.**

#### Adjudication Questions for Expert

**Identical to Case 4.** The two divergence records are duplicates or variants of the same underlying case.

---

## Summary Table

| Case | Repo | File | A Category | B Category | Key Disagreement | Evidence Priority |
|------|------|------|-----------|-----------|-----------------|-------------------|
| 1 | argoproj/argo-cd | ApplicationSet example values-production.yaml | intentional (4) | suspicious_unconfirmed (2) | Example path vs "production" naming | HIGH: file content, usage context |
| 2 | argoproj/argo-cd | testdata Redis values-production.yaml | suspicious_unconfirmed (3) | intentional (3) | testdata location vs fixture design | HIGH: adjacent test code |
| 3 | argoproj/argo-cd | testdata Redis values-production.yaml | suspicious_unconfirmed (3) | intentional (3) | testdata location vs fixture design | HIGH: adjacent test code |
| 4 | stefanprodan/podinfo | Helm values-prod.yaml | intentional (4) | suspicious_unconfirmed (2) | Demo app vs production configuration | MEDIUM: Podinfo's documented purpose |
| 5 | stefanprodan/podinfo | Helm values-prod.yaml (duplicate index) | intentional (4) | suspicious_unconfirmed (2) | Same as Case 4 | DUPLICATE: See Case 4 |

---

## Patterns & Themes

### Pattern 1: Structural Ambiguity
All 5 cases share a common theme: **the filename suggests production environment specialization, but the directory location suggests test/example usage.**

- Cases 1: `/examples/` path with "production" filename
- Cases 2–3: `/testdata/` path with "production" filename
- Cases 4–5: Podinfo demo app with "prod" filename

### Pattern 2: Confidence Mismatch
- When confidence scores are equal (3/5 vs 3/5): Both reviewers acknowledge uncertainty
- When confidence differs (4/5 vs 2/5): Higher-confidence reviewer tends toward "intentional"

### Pattern 3: Missing Technical Evidence
In every case, reviewers were forced to rely on:
- **Structural clues** (directory names, file names)
- **Context hints** (environment labels, tool type)

They explicitly state they did NOT examine:
- Actual file content
- Related configuration files
- Commit history and messages
- Test code integration
- Usage in deployment automation

---

## Recommendations for Adjudication

### For Expert Reviewer

1. **Prioritize HIGH evidence for each case:**
   - Cases 1, 4–5: **File content** — does it contain realistic production settings or placeholder values?
   - Cases 2–3: **Adjacent test code** — how is this fixture used?

2. **Apply consistent decision framework:**
   - Define what constitutes "intentional" for test fixtures with production names
   - Define what constitutes "suspicious" for demo apps with environment-specific configuration

3. **Document decisions with:**
   - Specific evidence examined (e.g., "checked commit message", "reviewed test integration")
   - Decision rationale (not just "I agree with Reviewer A")
   - Flagged for future reference if similar patterns arise

### For Future Classification

- Recommend more explicit fixture naming conventions (e.g., `/testdata/prod-scenario/` instead of `/testdata/values-production.yaml`)
- Track fixtures vs. real configuration more explicitly
- Collect metadata on demo/example applications to establish baseline intent

---

## Files Generated

- **This report:** `ADJUDICATION_EVIDENCE_REPORT.md` (neutral evidence compilation)
- **JSON export:** `adjudication_evidence.json` (machine-readable evidence)
- **Adjudication worksheet:** `adjudication_worksheet.csv` (awaiting expert decisions)
- **Original submissions:** Preserved in `../reviewer_submissions_backup/`

---

## Status

**AWAITING EXPERT ADJUDICATION**

The 5 disputed cases are ready for expert human review. No automatic resolution has been applied. Original reviewer submissions are preserved unchanged.

**Next step:** Expert fills in `adjudicator_category` and `adjudicator_rationale` columns in `adjudication_worksheet.csv`, then Phase 3 consensus-building proceeds.

