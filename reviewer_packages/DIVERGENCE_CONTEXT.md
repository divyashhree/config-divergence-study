# Divergence Context Reference

## How to Use This Document

For each divergence ID in your worksheet, this document provides:
- **Repository Information**: Link to source code
- **Configuration File**: Path and format
- **Environments**: Which configurations are being compared
- **Suggested Investigation**: What to look for in the repository

## Verified Dataset v5 - 20 Divergences

### 1. `argoproj/argo-cd:helm:production:0`
**Repository:** https://github.com/argoproj/argo-cd  
**Tool:** Helm  
**Environments:** production  
**Config File:** `applicationset/examples/git-generator-directory/excludes/cluster-addons/exclude-helm-guestbook/values-production.yaml`

**Investigation:**
- Check if this is in `examples/` (testing/demo) or production deployment
- Look for environment-specific overrides in helm values
- Compare with other environment values files if they exist
- Check commit history for when this values file was created/modified

---

### 2. `argoproj/argo-cd:helm:2:1`
**Repository:** https://github.com/argoproj/argo-cd  
**Tool:** Helm  
**Environments:** environment "2" (testing environment)  
**Config File:** `reposerver/repository/testdata/in-bounds-values-file-link/values-2.yaml`

**Investigation:**
- Note the `testdata/` path: may indicate test fixture rather than production config
- Compare with values-1.yaml, values-3.yaml if they exist
- Check if this is used in actual deployments or only for testing
- Review directory structure for context

---

### 3. `argoproj/argo-cd:helm:production:2`
**Repository:** https://github.com/argoproj/argo-cd  
**Tool:** Helm  
**Environments:** production  
**Config File:** `util/helm/testdata/dependency/values-production.yaml`

**Investigation:**
- Path contains `testdata/`: likely a test fixture
- If it's truly production, understand why it's in testdata directory
- Compare naming patterns with other values files
- Look for how this file is used in the build/deployment system

---

### 4. `argoproj/argo-cd:helm:production:3`
**Repository:** https://github.com/argoproj/argo-cd  
**Tool:** Helm  
**Environments:** production  
**Config File:** `util/helm/testdata/redis/values-production.yaml`

**Investigation:**
- Another `testdata/` file: determine if truly used in production
- Understand Redis role in Argo CD
- Check if this is template/example vs actual deployment config
- Compare with any dev or staging values files for Redis

---

### 5. `fluxcd/flux2:helm:from.golden:0`
**Repository:** https://github.com/fluxcd/flux2  
**Tool:** Helm  
**Environments:** from.golden (test/reference environment)  
**Config File:** `cmd/flux/testdata/debug_helmrelease/values-from.golden.yaml`

**Investigation:**
- `.golden` naming suggests test fixture (expected output)
- Look at corresponding inline.golden file (next divergence)
- Check if these are used in test suite
- Understand what these test fixtures validate

---

### 6. `fluxcd/flux2:helm:inline.golden:1`
**Repository:** https://github.com/fluxcd/flux2  
**Tool:** Helm  
**Environments:** inline.golden (test/reference environment)  
**Config File:** `cmd/flux/testdata/debug_helmrelease/values-inline.golden.yaml`

**Investigation:**
- Compare with `from.golden` file (previous divergence)
- `.golden` files are typically reference/expected outputs
- Check test code that uses these files
- Understand the difference between "from" and "inline" test cases

---

### 7. `stefanprodan/podinfo:helm:prod:0`
**Repository:** https://github.com/stefanprodan/podinfo  
**Tool:** Helm  
**Environments:** prod (production)  
**Config File:** `charts/podinfo/values-prod.yaml`

**Investigation:**
- podinfo is a demo application; check if `prod` is actual production or demo
- Look for values-dev.yaml, values-staging.yaml for comparison
- Check deployment documentation/README
- Understand what values typically differ across environments

---

### 8-12. `charts:helm:stable\*\values-production.yaml:390ee66`
**Repository:** https://github.com/helm/charts (deprecated/archived)  
**Tool:** Helm  
**Environments:** stable/production (Helm repository examples)  
**Config Files:** Various production values files
  - stable/external-dns/values-production.yaml
  - stable/magento/values-production.yaml
  - stable/mariadb/values-production.yaml
  - stable/mongodb/values-production.yaml
  - stable/nats/values-production.yaml

**Investigation:**
- These are from the official Helm charts repository
- Production values in this context likely mean example/template values
- These are typically provided as reference for users deploying to production
- Look for corresponding dev/staging values if available
- Check if production values follow best practices (high availability, security)

---

### 13-14. `flux2:helm:cmd\flux\testdata\debug_helmrelease\*`
**Repository:** https://github.com/fluxcd/flux2  
**Tool:** Helm  
**Environments:** Test fixtures  
**Config Files:**
  - `cmd/flux/testdata/debug_helmrelease/values-from.golden.yaml`
  - `cmd/flux/testdata/debug_helmrelease/values-inline.golden.yaml`

**Investigation:**
- These are test fixtures/reference outputs
- `.golden` files represent expected test outputs
- Check the test code that validates against these files
- Understand what functionality they're testing

---

### 15. `podinfo:helm:charts\podinfo\values-prod.yaml:1846c91`
**Repository:** https://github.com/stefanprodan/podinfo  
**Tool:** Helm  
**Environments:** prod  
**Config File:** `charts/podinfo/values-prod.yaml`

**Investigation:**
- Same as divergence #7 (different commit reference)
- Compare values-prod.yaml with other environment values
- Check what production deployment characteristics are specified

---

### 16-18. `podinfo:kustomize:*:1846c91`
**Repository:** https://github.com/stefanprodan/podinfo  
**Tool:** Kustomize  
**Environments:** dev, production, staging  
**Config Files:**
  - `deploy/overlays/dev/kustomization.yaml`
  - `deploy/overlays/production/kustomization.yaml`
  - `deploy/overlays/staging/kustomization.yaml`

**Investigation:**
- Kustomize uses overlay pattern (base + environment patches)
- Compare the three kustomization files
- Check what patches each environment applies
- Look for base configuration they all reference

---

### 19-20. `kustomize:kustomize:*:046e4a1`
**Repository:** https://github.com/kubernetes-sigs/kustomize  
**Tool:** Kustomize  
**Environments:** production, staging  
**Config Files:**
  - `examples/ldap/overlays/production/kustomization.yaml`
  - `examples/ldap/overlays/staging/kustomization.yaml`

**Investigation:**
- These are examples in the Kustomize project repository
- Compare production and staging overlays
- Check what base configuration they both reference
- Understand typical differences in LDAP deployments across environments

---

## General Investigation Steps

For **any** divergence:

1. **Clone the Repository**
   ```bash
   git clone https://github.com/[repo_id].git
   git checkout [commit_sha]
   ```

2. **Examine the Configuration File**
   - Open the specified config_path
   - Understand the format (YAML structure, keys, values)

3. **Look for Related Configurations**
   - Check same directory for other environment files
   - Look for base/overlay patterns (Kustomize)
   - Check for helm values-dev.yaml, values-staging.yaml, etc.

4. **Check Documentation & Comments**
   - README or deployment documentation
   - Comments in configuration files
   - Architecture documentation

5. **Review Git History**
   ```bash
   git log --follow --oneline [config_path]
   git show [commit_sha]:[config_path]
   ```

6. **Understand the Context**
   - Is this a production system or demo/example?
   - Is this in testdata/examples or actual deployment?
   - What is the application/service doing?

---

## Classification Help by Scenario

### Scenario: Testdata vs Production
- If path contains `testdata/` or `examples/` → May be demo/fixture
- If in github.com/helm/charts or repository examples → Reference/template values
- Ask: Is this config used in actual deployments or only for testing?

### Scenario: Multiple Environment Values
- Look for consistent pattern: values-dev.yaml, values-staging.yaml, values-prod.yaml
- Compare what actually differs
- Ask: Does the difference serve an operational purpose?

### Scenario: Overlay Pattern (Kustomize)
- Base provides common configuration
- Overlays patch specific values per environment
- Ask: Does the patch align with environment requirements (replicas, resources, etc.)?

### Scenario: Explicit Environment Name in Config
- values-production.yaml, values-staging.yaml naming
- Suggests intentional environment separation
- Ask: What values differ and why?

---

## Tips for Efficient Investigation

1. **Start with README.md** - Understanding the project helps context
2. **Check deploy/ or charts/ directory** - Configuration usually organized here
3. **Look at structure** - Multiple values-*.yaml files suggest intentional separation
4. **Review recent commits** - Recent changes might explain divergence
5. **Ask "Why?"** - For every divergence, ask why these values would differ

---

## Note on Test Fixtures and Examples

Many of these divergences come from:
- **Test fixtures** (validate that test cases work correctly)
- **Example values** (show how to deploy to production)
- **Reference implementations** (demonstrate best practices)

These are legitimate configuration divergences even if not used in live deployments.
Your classification should reflect whether the divergence between environments appears
intentional or accidental based on the evidence available.

---

## Questions During Investigation

If you can't determine intent:
- Look for explicit documentation/comments
- Check if pattern repeats in similar configurations
- Ask: Would I expect this difference in production?
- When uncertain → Use SUSPICIOUS_UNCONFIRMED or UNDETERMINED

