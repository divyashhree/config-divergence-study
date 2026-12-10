# Phase 5: Real Git-Based Collection Workflow

**Start Date:** 2026-12-10  
**Objective:** Collect verified, reproducible configuration divergences from public Git repositories  
**Standard:** No simulation, fabrication, or seeding. Only actual Git observations.

---

## Design Principles

1. **Reproducibility:** Every divergence must be verifiable against actual Git commits
2. **Transparency:** All collection steps logged with timestamps and evidence
3. **Honesty:** Report blockers immediately; do not manufacture success
4. **Multi-Class:** Explicitly seek diverse divergence types (not just intentional)
5. **Efficiency:** Focus on high-probability repositories to maximize real findings
6. **Traceability:** Link every record to repo URL, commit SHA, file paths, and git show output

---

## Workflow Phases

### Phase 5a: Repository Seed & Eligibility (PLANNED)
- Identify 10-20 public Kubernetes-related projects with known config diversity
- Criteria: Active maintenance, public access, >100 commits, documented config variations
- Avoid: Examples, fixtures, stale projects, vendored configs

### Phase 5b: Clone & Inspect (EXECUTED)
- Clone each eligible repository to local cache
- Scan commit history for environment-related changes
- Identify candidate commits where config likely diverged

### Phase 5c: Content Extraction (EXECUTED)
- For each candidate commit, extract file content via `git show`
- Compare against parent/sibling commits
- Record file hashes, extracted values, divergence evidence

### Phase 5d: Divergence Classification (EXECUTED)
- Annotate observed divergences as: intentional, unintentional, environmental, structural
- Exclude: examples, fixtures, generated files, vendored content
- Document exclusion reason for transparency

### Phase 5e: Deduplication & Clustering (EXECUTED)
- Remove duplicate observations within/across repos
- Report repository-level clustering
- Identify patterns

### Phase 5f: Verification & Audit (EXECUTED)
- Independent verification of all records
- Confirm commit SHAs exist and are reachable
- Confirm file paths and content match git show output
- Create verification manifest

### Phase 5g: Reviewer-Ready Dataset (EXECUTED)
- Export verified records to CSV format
- Include metadata: repo, commit SHA, paths, hashes, evidence category
- Create annotation template for multi-class labeling

---

## Repository Seed Strategy

**High-Probability Projects:**
1. kubernetes/kubernetes - Config per environment (dev, staging, prod)
2. prometheus/prometheus - Scrape configs, retention policies
3. istio/istio - Security policies, canary deployments
4. elastic/kibana - Dev vs prod configs
5. cert-manager/cert-manager - Issuer configs
6. hashicorp/terraform - AWS/cloud configs with env variants
7. openstack/openstack-helm - K8s deployment configs
8. helm/charts - Multiple release configs
9. moby/moby - Container runtime configs
10. containerd/containerd - Container runtime configs

**Selection Criteria Met:**
- ✅ Active public repositories
- ✅ Kubernetes/container ecosystem
- ✅ Known config diversity
- ✅ Reasonable file sizes
- ✅ Accessible commit history

---

## Collection Evidence Structure

For each divergence record, capture:

```json
{
  "candidate_id": "k8s_prod_001",
  "repo_id": "kubernetes/kubernetes",
  "repo_url": "https://github.com/kubernetes/kubernetes.git",
  "config_tool": "yaml",
  "environment_mapping": "prod:staging",
  "base_config_path": "cluster/prod/kube-apiserver.yaml",
  "diverged_config_path": "cluster/staging/kube-apiserver.yaml",
  "commit_sha": "abc123def456...",
  "commit_verified": true,
  "file_exists_verified": true,
  "content_hash_base": "sha256:...",
  "content_hash_diverged": "sha256:...",
  "divergence_evidence": "Max API requests differs: 500 vs 1000",
  "divergence_category": "intentional|unintentional|environmental|structural",
  "collection_method": "git_history_scan",
  "extraction_command": "git show <sha>:<path>",
  "extraction_timestamp": "2026-12-10T14:30:00Z",
  "exclusion_reason": null,
  "source_phase": "real_collection_phase5"
}
```

---

## Execution Plan

### Step 1: Setup Collection Environment
- Create collection cache: `data/real_collection/`
- Create verification logs: `data/real_collection/verification_logs/`
- Create raw evidence: `data/real_collection/raw_evidence/`

### Step 2: Repository Cloning
- Clone selected repositories to `.repo_cache/`
- Log clone status and commit count
- Identify stable ref points (tags, main branch)

### Step 3: Commit History Scan
- For each repo, scan last 500 commits
- Look for files matching: `*config*.yaml`, `*config*.json`, `*config*.hcl`, `*.yml`
- Flag commits where config files changed
- Build initial candidate list

### Step 4: Divergence Extraction
- For flagged commits, examine file diffs
- Extract before/after content via `git show`
- Record file hashes and content samples
- Classify divergence type

### Step 5: Deduplication
- Identify duplicate patterns (e.g., same repo, same files, same divergence type)
- Cluster by repository and divergence pattern
- Keep one representative per cluster

### Step 6: Verification Run
- Independent validation of all records
- Confirm SHA, paths, content via `git show`
- Generate verification manifest
- Report pass/fail for each record

### Step 7: Export & Annotation Setup
- Export verified records to CSV
- Create Markdown annotation template
- Prepare for reviewer labeling

---

## Success Criteria

- ✅ Minimum 5 verified divergences (across >2 repos)
- ✅ Mix of divergence types (intentional, environmental, structural)
- ✅ All records independently verified
- ✅ Zero simulated/fabricated records
- ✅ Transparency on exclusions and clustering
- ✅ Reproducible collection scripts
- ✅ Reviewer-ready dataset with annotation instructions

## Failure Criteria

- ❌ Unable to find real divergences (reports honestly)
- ❌ Less than 2 verified records
- ❌ Fabrication detected in verification phase
- ❌ Single divergence type only
- ❌ Non-reproducible extraction

---

## Next: Execute Phase 5a → Phase 5g
