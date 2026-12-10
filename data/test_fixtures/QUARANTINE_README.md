# Quarantine Notice: Simulated Expansion Candidates

**Date:** 2026-12-10  
**Reason:** Research integrity gate failure  
**Status:** BLOCKED from annotation and production analysis

## Summary

All 12 candidates in `expansion_v1_simulated_candidates_QUARANTINED.csv` have been marked with `source_phase="expansion_v1_simulation"` and classified as **SIMULATED** during verification audit.

These records were created as test fixtures during Phase 2 (collection simulation) of the controlled dataset expansion workflow. They represent hypothetical divergences based on repository structure analysis and documentation, not verified Git observations.

## Verification Audit Result

**Gate Status:** FAILED ❌

| Classification | Count |
|---|---|
| Verified | 0 |
| Unverified | 0 |
| Simulated | 12 |
| Synthetic | 0 |

**Critical Finding:** All 12 candidates are marked `expansion_v1_simulation` and lack Git validation. No commit SHAs have been verified against actual repositories.

## Quarantine Details

**Records Quarantined:**
- k8s_001, k8s_002 (kubernetes/kubernetes)
- prom_001, prom_002 (prometheus/prometheus)
- istio_001, istio_002 (istio/istio)
- kibana_001, kibana_002 (elastic/kibana)
- certmgr_001, certmgr_002 (jetstack/cert-manager)
- tf_001, tf_002 (hashicorp/terraform)

**Original Location:** `data/expansion_candidates/expansion_v1_candidates.csv`  
**Quarantine Location:** `data/test_fixtures/expansion_v1_simulated_candidates_QUARANTINED.csv`  
**Audit Report:** `data/expansion_audit/EXPANSION_VERIFICATION_AUDIT_2026-12-10.json`

## Restrictions

These records **MUST NOT** be:
- Used as ground truth for classifier evaluation
- Presented as "collected real-world divergences"
- Included in reviewer annotation datasets
- Forwarded to Phase 4 classifier evaluation
- Added to publication datasets

## Purpose

These records are retained for:
- **Transparency:** Full audit trail preserved for research documentation
- **Future Reference:** If controlled expansion methodology is validated in future studies
- **Methodology Testing:** Reference for simulation pipeline development
- **Impact Analysis:** Understanding what simulated vs. verified divergences look like

## Restoration Path

To use these candidates in future research:

1. **Verify each record:** Run verification audit with actual Git repo access
2. **Obtain real data:** Collect actual divergence observations from live repository inspection
3. **Document verification:** Provide evidence for each record (commit SHA validation, path existence, content diff)
4. **Re-classify:** Move verified records back to `data/expansion_candidates/` with updated `source_phase`
5. **Gate re-evaluation:** Re-run verification audit before annotation proceeds

## Impact on Phase 4

**Current Status:** Blocked  
**Reason:** Only 15 eligible cases from pilot data remain (all single class: intentional)  
**Next Steps:**
- Acknowledge dataset limitation
- Return to honest collection or analysis of pilot data only
- Document this as a research constraint for publication

---

**Decision:** Do not proceed to annotation with simulated records. Maintain research integrity by preserving audit trail and quarantining unverified data.
