# ConfigDrift Phase 3: Expert Adjudication Package

**Status:** Evidence compilation complete. Ready for expert human adjudication.  
**Generated:** 2026-12-10 13:04 UTC  
**Research Protocol:** Neutral evidence-based review (no automatic decisions)

---

## Quick Start

**You are here because:** Two independent human reviewers disagreed on 5 configuration divergence classifications. This package contains complete evidence for expert adjudication.

**What to do:**

1. **Read first:** [`ADJUDICATION_EVIDENCE_REPORT.md`](./ADJUDICATION_EVIDENCE_REPORT.md) — 20 KB comprehensive evidence report
2. **Reference:** [`HOW_TO_ADJUDICATE.md`](./HOW_TO_ADJUDICATE.md) — Step-by-step decision guide
3. **Fill in:** [`adjudication_worksheet.csv`](./adjudication_worksheet.csv) — Record your decisions here
4. **Submit:** When complete, notify research team

**Estimated time:** 1–2 hours depending on how deeply you investigate evidence gaps

---

## Documents in This Package

### Primary Evidence Document

**📄 ADJUDICATION_EVIDENCE_REPORT.md** (20 KB)

The main reference for expert adjudication. Contains:

- **Executive Summary** — What you need to know
- **Case-by-Case Analysis** (5 detailed sections):
  - Repository & commit information
  - Exact configuration paths
  - Both reviewers' full assessments and confidence scores
  - Structural context clues
  - **5 evidence gaps per case** with specific investigation steps
  - Reproducible git commands for evidence gathering
  - Adjudication questions tailored to each case
- **Summary Table** — All cases at a glance
- **Pattern Analysis** — Themes and consistency factors
- **Recommendations** — For this adjudication and future work

**Start here.** Read completely before making decisions.

---

### Decision Guide

**📄 HOW_TO_ADJUDICATE.md** (3 KB)

Practical guide for filling the worksheet. Contains:

- **Decision Framework** — 4 categories explained:
  - `intentional` — Deliberate, expected configuration
  - `accidental` — Unintended, misconfigured drift
  - `suspicious_unconfirmed` — Signs of drift, but needs confirmation
  - `undetermined` — Insufficient evidence to decide

- **Step-by-Step Process** (7 steps)
  - Understanding each conflict
  - Identifying high-priority evidence
  - Gathering missing evidence
  - Applying consistent logic
  - Documenting your rationale
  - Filling the worksheet
  - Reviewing for consistency

- **Conflict Resolution Principles** — How to decide when uncertain
- **Examples** — Good vs. bad rationales
- **Checklist** — Before submitting
- **FAQ** — Common questions

**Reference during adjudication.** Covers the "how" for each decision.

---

### Quick Reference

**📄 EVIDENCE_REVIEW_SUMMARY.txt** (2 KB)

Quick reference overview. Contains:

- Overview of all 5 disputed cases
- Key evidence gaps for each
- Research integrity checklist
- Next steps

**Use for quick lookups** while working through evidence.

---

### Data Files

**📋 adjudication_worksheet.csv** (2 KB)

**THIS IS YOUR WORKING FILE.** The form you fill in with decisions.

Structure:
```
divergence_id | reviewer_a_category | reviewer_a_confidence | reviewer_a_rationale 
| reviewer_b_category | reviewer_b_confidence | reviewer_b_rationale 
| adjudicator_category | adjudicator_rationale
```

For each of 5 disputed cases, fill in the two rightmost columns:
- `adjudicator_category` — Your decision (required)
- `adjudicator_rationale` — 1–2 sentence explanation citing evidence (required)

---

**📋 disagreements.csv** (1.5 KB)

Full record of the disagreement for reference. Shows:
- Reviewer A assessment & confidence
- Reviewer B assessment & confidence
- Both rationales

Use for quick comparison of reviewer positions.

---

**📋 adjudication_evidence.json** (16 KB)

Machine-readable export of all evidence data. Contains:
- All metadata (repos, commits, paths)
- Both reviewer assessments
- Evidence gaps with investigation commands
- Structured for integration with annotation system

Use if integrating with automated workflows; otherwise use the markdown report.

---

## Original Reviewer Submissions (Preserved)

Located in: `../reviewer_submissions_backup/`

```
reviewer_A_worksheet_original_2026-12-10T13-04-01.076506.csv
reviewer_B_worksheet_original_2026-12-10T13-04-01.080509.csv
```

These are timestamped backups of the original submissions. **Do not edit.** They are preserved to maintain research integrity.

---

## The 5 Disputed Cases

| # | Repository | File | Reviewer A | Reviewer B | Key Issue |
|---|------------|------|-----------|-----------|-----------|
| 1 | argoproj/argo-cd | `applicationset/examples/.../values-production.yaml` | intentional (4) | suspicious (2) | Example path with production naming |
| 2 | argoproj/argo-cd | `util/helm/testdata/dependency/values-production.yaml` | suspicious (3) | intentional (3) | Test fixture with production naming |
| 3 | argoproj/argo-cd | `util/helm/testdata/redis/values-production.yaml` | suspicious (3) | intentional (3) | Test fixture with production naming |
| 4 | stefanprodan/podinfo | `charts/podinfo/values-prod.yaml` | intentional (4) | suspicious (2) | Demo app with production config |
| 5 | stefanprodan/podinfo | `charts/podinfo/values-prod.yaml` | intentional (4) | suspicious (2) | Duplicate of Case 4 (same file) |

**Common theme:** Filename suggests production, but directory/repository context suggests test/example/demo use.

---

## Decision Process Overview

### Phase 1: Understand the Conflict (15 min)
Read each case in `ADJUDICATION_EVIDENCE_REPORT.md`:
- What do reviewers agree on?
- Where specifically do they disagree?
- What confidence levels suggest?

### Phase 2: Identify Evidence Gaps (10 min per case)
Each case lists 5 evidence gaps. Note which are **HIGH priority**:
- Cases 1, 4–5: **HIGH** = file content (what settings?)
- Cases 2–3: **HIGH** = test code integration (how is this used?)

### Phase 3: Gather Missing Evidence (20–45 min per case)
Use reproducible git commands from the report:
```bash
git clone <repo>
git show <commit>:<path>
git log <commit> -- <path>
git grep -n "pattern" <commit>
```

### Phase 4: Apply Consistent Logic (5 min per case)
Decision rules provided in `HOW_TO_ADJUDICATE.md`:
- For test fixtures: Is production naming intentional (testing scenarios) or accidental (copied)?
- For examples: Are related variants present (indicating intentional design)?
- For demo apps: Are settings realistic or placeholders?

### Phase 5: Document Rationale (3 min per case)
Write 1–2 sentences citing specific evidence:
- ✓ "File content shows realistic production settings; accompanied by dev/staging variants → intentional design"
- ✗ "It looks intentional" (no evidence cited)

### Phase 6: Fill Worksheet (5 min)
Transfer decisions to `adjudication_worksheet.csv`

### Phase 7: Verify Consistency (10 min)
- Do similar cases get consistent classifications?
- Cases 4 & 5 (podinfo duplicates) = must be identical
- Can another expert follow your reasoning?

**Total estimated time:** 1–2 hours

---

## Research Integrity Standards

This package follows strict research integrity standards:

✓ **No automatic adjudication** — All 5 cases require human judgment  
✓ **No fabrication** — Only documented evidence gaps, no invented data  
✓ **No unfounded inference** — Explicit statement of unknowns  
✓ **Neutral framing** — Both reviewers' positions preserved equally  
✓ **Reproducible investigation** — Specific commands for each gap  
✓ **Expert judgment required** — No algorithmic resolution  
✓ **Preserved originals** — Timestamped backups unchanged  
✓ **Transparent rationale** — Every decision documented

---

## After You Adjudicate

Once you've completed the worksheet:

1. Save: `adjudication_worksheet.csv` with all 5 cases filled in
2. Verify: All cases have both `adjudicator_category` and `adjudicator_rationale`
3. Review: Check consistency using the guide in `HOW_TO_ADJUDICATE.md`
4. Notify: Research team that adjudication is complete

**Next phase (Phase 3 Consensus):**
- Your decisions will be imported
- Reviewer A & B submissions will be combined
- 15 unanimous cases + 5 adjudicated cases = consensus dataset
- Consensus exported with full provenance (reviewer IDs, adjudication trail)

**Phase 4 (Classifier Evaluation):**
- Consensus labels ready for classifier evaluation
- Performance metrics will not be measured until consensus finalized

---

## Questions?

Refer to these sections:

| Question | Location |
|----------|----------|
| How do I understand a specific case? | `ADJUDICATION_EVIDENCE_REPORT.md` → specific case section |
| What are my decision options? | `HOW_TO_ADJUDICATE.md` → Decision Framework |
| How do I gather evidence? | `ADJUDICATION_EVIDENCE_REPORT.md` → Investigation Steps (each case) |
| What makes a good rationale? | `HOW_TO_ADJUDICATE.md` → Examples section |
| When should I use "undetermined"? | `HOW_TO_ADJUDICATE.md` → Conflict Resolution section |
| How do I ensure consistency? | `HOW_TO_ADJUDICATE.md` → Review for Consistency section |

---

## File Checklist

Before starting, verify these files exist:

- [ ] `ADJUDICATION_EVIDENCE_REPORT.md` (primary evidence)
- [ ] `HOW_TO_ADJUDICATE.md` (decision guide)
- [ ] `EVIDENCE_REVIEW_SUMMARY.txt` (quick reference)
- [ ] `adjudication_worksheet.csv` (your working file)
- [ ] `disagreements.csv` (reviewer positions)
- [ ] `adjudication_evidence.json` (machine-readable)
- [ ] `../reviewer_submissions_backup/reviewer_A_worksheet_original_*.csv` (preserved)
- [ ] `../reviewer_submissions_backup/reviewer_B_worksheet_original_*.csv` (preserved)

---

## Ready to Begin?

1. Open `ADJUDICATION_EVIDENCE_REPORT.md`
2. Read the Executive Summary and Case 1 completely
3. When ready to decide, refer to `HOW_TO_ADJUDICATE.md`
4. Fill `adjudication_worksheet.csv` as you go
5. After all 5 cases, review for consistency
6. Save and notify research team

**Estimated time:** 1–2 hours  
**Research priority:** HIGH (blocks Phase 4)

Good luck with your adjudication. This research contributes to understanding configuration drift in real Kubernetes projects.

---

*Generated by ConfigDrift Phase 3 Evidence Review Pipeline*  
*Report Date: 2026-12-10 13:04 UTC*  
*Protocol: Neutral evidence compilation without automatic resolution*
