> **Superseded 2026-12-10.** The RQ3 numbers (IRR=1.035, p=0.953) are stale; the current artifact reports IRR=0.617, p=0.391 (n=21, K=1). See `AUDIT_STATUS_20261210.md`.

# ConfigDrift — Review 1 Update (4-Slide Deck)

---

## Slide 1: Method

**ConfigDrift: Cross-Environment Configuration Divergence in Kubernetes**

- **Pipeline**: 9-stage eligibility filter → historical Git snapshots → Helm/Kustomize parsing → structural diff → history-mined intent labels → maintenance mining → panel construction
- **Evidence tiers**: L0 (syntactic), L1 (heuristic flags), L2 (human annotation—pending), L3 (maintenance corroboration)
- **Intent rule** (history-mined): Intentional if introducing commit explicitly created environment-specific file and key differs; accidental if later commit explicitly fixes with intent language; else undetermined
- **Pilot cohort**: 1 eligible repository (`stefanprodan/podinfo`); 164 unique divergence signatures across 23 monthly snapshots (858 days)

---

## Slide 2: Validation Status

**Current Blockers (Gating Rules)**

| Gate | Threshold | Current | Status |
|------|-----------|---------|--------|
| **Positive labels** (intentional OR accidental) | ≥20 per class | 2 intentional, 0 accidental | NOT MET |
| **Repository clusters** (for inferential models) | ≥8 independent | 1 | NOT MET |
| **Human annotation** (L2 ground truth) | 2 reviewers complete | 0 labeled / 164 items blank | PENDING |

**Findings reported as pipeline checks only:**
- NegBin GLM (N=1 repo, n=21–23 snapshot-months): IRR = 1.035, p = 0.953
- Survival analysis: 0 resolutions → S(t) = 1.0 (uninformative)

**No p-values or kappa presented as study findings.**

---

## Slide 3: Cohort Status

**Eligibility Assessment (3 candidates, 1 eligible)**

| Repo | Eligible | Reason |
|------|----------|--------|
| `stefanprodan/podinfo` | ✓ | Passes all 9 criteria |
| `argoproj/argocd-example-apps` | ✗ | Tutorial pattern; 1 environment; 45 config commits (<50) |
| `GoogleCloudPlatform/microservices-demo` | ✗ | Tutorial pattern; 0 environments detected |

**Inferential gate not met:** Requires 8+ clusters; have 1.

**Discovery status:** GitHub API queried; SEART deviation documented in `docs/deviations.md`. No additional discoveries beyond the three assessed candidates at this time.

---

## Slide 4: Remaining Plan & Dates

**Critical Path to Publication**

1. **Human annotation** (Jan 2027)
   - Recruit 2 independent domain experts
   - Distribute blinded 164-item worksheets (`data/annotations/`)
   - Compute Cohen's κ with bootstrap CIs
   - Target: ≥20 per positive class

2. **Cohort expansion** (Jan–Feb 2027)
   - GitHub discovery split by file pattern + date range
   - Target: 8 eligible repositories
   - Re-run stages 2–9 on each with unified config

3. **Multi-cluster models** (Feb 2027)
   - Negative Binomial/Poisson GLM with repository random effects
   - Report IRR, 95% CIs, cluster count

4. **Survival analysis** (Feb 2027)
   - Kaplan-Meier if >0 resolution events
   - Cox PH stratified by intent (pending human labels)

5. **Paper submission** (Mar 2027)
   - 10+ references verified ✓
   - All gates documented
   - No unverified claims

**Contingency:** If human annotation or additional repositories cannot be secured, paper remains a pilot/framework contribution with single-repo case study and open-source pipeline.

---

**All protocol deviations documented. All findings gated by sample size and positive label count. Framework and code available at:** `github.com/[org]/config-divergence-study`
