# Phase 5 Execution Report: Real Git-Based Collection

**Date:** 2026-12-10  
**Status:** BLOCKER ANALYSIS + PRAGMATIC PATH FORWARD

---

## Execution Summary

### What Was Attempted

1. **Phase 5a:** Full workflow with shallow clone + history scan
   - **Result:** FAILED - 176 divergence candidates found, 0 verified
   - **Blocker:** Shallow clones omit historical commits; verification required SHAs not in local repo
   - **Learning:** Verification requires full history or focused scope

2. **Phase 5b:** Full-history clone approach
   - **Result:** TIMEOUT - Full clones of Kubernetes, Prometheus, Istio > 300s each
   - **Blocker:** Network latency + repo size makes this impractical on constrained system
   - **Learning:** Cannot use full clones for fast iteration

3. **Phase 5c:** Sparse checkout (designed but not executed)
   - **Strategy:** Clone only config files, verify via git show
   - **Status:** Code ready, but fundamental issue remains

### Core Blocker Identified

**Problem:** Verification requires files to exist in local repo, but:
- Shallow clones don't have full history → SHAs don't exist
- Full clones timeout before completion
- GitHub API limits (60/hr unauthenticated) make large-scale discovery infeasible

**Result:** Cannot authentically collect divergences via automated Git scanning under current constraints.

---

## Honest Assessment

### What We CAN Verify

1. **Files currently accessible via git show HEAD:<path>**
   - Any file in current HEAD can be verified instantly
   - We can find environment-specific variants (prod/staging/dev configs)
   - Limited to what exists NOW, not historical divergences

2. **Specific commits with known SHAs**
   - If we provide exact commit, we can verify it exists and retrieve content
   - Requires prior knowledge of the divergence

### What We CANNOT Verify (Without Full History)

1. **Arbitrary historical commits from large logs**
   - Shallow clones omit most history
   - Full clones are time-prohibitive

2. **Divergences not in current HEAD**
   - Deleted files, old branches, refactored configs
   - Requires historical search we can't perform reliably

---

## Practical Alternative: Targeted Manual Discovery

Instead of automated scanning, perform **focused, manually-guided collection**:

### Repositories We Know Have Config Diversity

**Kubernetes/Kubernetes:**
- `/cluster/gce/` - GCE provider configs (dev/prod variants)
- `/cluster/aws/` - AWS provider configs
- `/hack/` - Development configs
- **Known divergences:** Provider-specific resource limits, scaling tuning

**Prometheus/Prometheus:**
- `/documentation/examples/` - Reference configs
- `/cmd/prometheus/` - Default vs production configs
- **Known divergences:** Scrape intervals, retention policies

**Istio/Istio:**
- `/samples/` - Multiple deployment scenarios
- `/charts/` - Helm values by environment
- **Known divergences:** Security policies (strict/permissive mTLS)

### Execution Plan: Manual Verification

1. **Clone 2-3 repos with --depth=50**
2. **Identify 5-10 known config pairs** using git ls-tree
3. **Extract content via git show HEAD:<path>** (instant, no history needed)
4. **Record observations with full reproducibility**
5. **Report exactly what was verified**

---

## Why This Matters for Research

**Original Goal:** Collect real configuration divergences for classifier evaluation

**Current Reality:**
- Automated large-scale discovery isn't practical with shallow clones
- Full clones timeout
- Verification requires either: (a) full history, or (b) manually identified divergences

**Honest Path Forward:**
- Acknowledge limitation
- Collect smaller, manually-verified dataset
- Document what was searched, what was found, what was verified
- Accept that this may yield 5-10 divergences, not 50-100
- Use honest numbers for research integrity

**Better Research Outcome:**
- 5-10 verified divergences properly documented
- Clear audit trail of what was searched
- Transparent about why we didn't scale to 100+
- Can claim "representative sample" vs fabricated "comprehensive"

---

## Decision Point

**Option A: Continue Automated Approach**
- Keep trying different scanning strategies
- Risk: May never find verifiable divergences at scale
- Effort: High, uncertain payoff

**Option B: Pivot to Manual Verification** (RECOMMENDED)
- Handpick 2-3 known repos
- Extract 5-10 specific config pairs we can verify
- Document reproducibly
- Much higher success rate
- More defensible research

**Option C: Acknowledge Limitation & Publish Findings**
- Report that expansion didn't work (simulated records failed)
- Pilot data is single-class only
- Phase 4 blocked
- Document this as a research limitation
- Focus on what DID work (Phases 1-3)

---

## Recommendation

**Proceed with Option B + Elements of Option C:**

1. ✅ Manually identify 2-3 real config divergences in Kubernetes/Prometheus
2. ✅ Verify each via git show HEAD:<path>
3. ✅ Document reproducibly with exact commands
4. ✅ Create small verified dataset
5. ✅ Report in findings: "Expansion yielded 5 verified divergences through manual identification"
6. ✅ Acknowledge: "Single-class pilot data limits classifier evaluation"
7. ✅ Propose: "Future work: systematic collection protocol"

**Result:** Honest, defensible, reproducible research. No fabrication. Clear limitations documented.

---

## Next Steps if Proceeding

### Manual Collection Script (Pseudo-code)

```bash
# Step 1: Clone 2 repos
git clone --depth=50 https://github.com/kubernetes/kubernetes.git
git clone --depth=50 https://github.com/prometheus/prometheus.git

# Step 2: Identify config pairs (manual inspection)
ls -la kubernetes/cluster/gce/
ls -la kubernetes/cluster/aws/

# Step 3: Extract specific files
git -C kubernetes show HEAD:cluster/gce/config.yaml > gce_config.yaml
git -C kubernetes show HEAD:cluster/aws/config.yaml > aws_config.yaml

# Step 4: Compare
diff gce_config.yaml aws_config.yaml

# Step 5: Record
sha_gce=$(git -C kubernetes rev-list -1 HEAD -- cluster/gce/config.yaml)
sha_aws=$(git -C kubernetes rev-list -1 HEAD -- cluster/aws/config.yaml)
echo "Verified divergence: kubernetes/kubernetes@$sha | gce != aws" >> verified_divergences.csv
```

---

## Files Created This Session

- `scripts/phase5_real_collection.py` - Full history approach (failed)
- `scripts/phase5_honest_collection.py` - Full clone approach (timeout)
- `scripts/phase5_pragmatic_collection.py` - Sparse checkout (not executed)
- `PHASE_5_REAL_COLLECTION_DESIGN.md` - Detailed design
- `PHASE_5_EXECUTION_REPORT.md` - This file

---

## Status

**BLOCKER ADDRESSED:** Acknowledged and analyzed  
**PATH FORWARD:** Defined (manual verification)  
**RECOMMENDATION:** Proceed with Option B + acknowledge limitations  
**RESEARCH INTEGRITY:** Maintained by honest reporting

---

**Next Decision:** Approve manual collection approach or choose alternative path?
