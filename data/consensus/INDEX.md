# ConfigDrift Phase 3: Consensus Dataset Index

**Status:** Final consensus finalized  
**Date:** 2026-12-10  
**Next Phase:** Phase 4 (Classifier Evaluation)

---

## Quick Navigation

### Primary Consensus Output (Use This for Phase 4)

**→ [`consensus_labels_2026-12-10T08-17-14Z.csv`](consensus_labels_2026-12-10T08-17-14Z.csv)**

The finalized consensus dataset with all 20 configuration divergences:
- 15 unanimous cases (both reviewers agreed)
- 4 adjudicated cases (disagreement resolved)
- 1 duplicate case (marked but preserved)
- Full provenance (reviewer IDs, adjudication trail, duplicate mapping)

**Use this file for Phase 4 classifier evaluation.**

---

### Documentation (Read These)

**→ [`FINALIZATION_REPORT.md`](FINALIZATION_REPORT.md)** (14 KB)

Complete finalization report covering:
- All 8 requirements and their completion status
- Detailed statistics and category distributions
- Data integrity assurance
- Duplicate detection and handling
- Validation results (15 tests, 100% pass)
- File inventory and next steps

**Start here for comprehensive overview.**

---

**→ [`CONSENSUS_REPORT_2026-12-10T08-17-14Z.md`](CONSENSUS_REPORT_2026-12-10T08-17-14Z.md)** (2.3 KB)

Executive summary of consensus finalization:
- Overview and statistics
- Category distribution
- Adjudication summary
- Duplicate resolution
- Validation results

---

**→ [`adjudication_record_2026-12-10T08-17-14Z.json`](adjudication_record_2026-12-10T08-17-14Z.json)** (3 KB)

Machine-readable record of all adjudication decisions:
- Timestamp
- Total adjudicated count
- Complete adjudication decisions with rationales
- Duplicate mapping

---

## Original Data (Preserved)

**Location:** `../reviewer_submissions_backup/`

```
reviewer_A_worksheet_original_2026-12-10T13-04-01.076506.csv
reviewer_B_worksheet_original_2026-12-10T13-04-01.080509.csv
```

Timestamped backups of original reviewer submissions, preserved unchanged.

---

## Tests (All Passed)

**Location:** `../../tests/test_consensus_finalization.py`

15 comprehensive tests verifying:
- Original submissions preserved
- Consensus CSV generated correctly
- All labels valid and complete
- Duplicate detected and marked
- Adjudicated cases marked with rationales
- All adjudicated cases set to undetermined
- Evidence-based rationales
- Unanimous cases preserved
- Category distribution accurate
- No data loss
- Adjudication record valid
- Original submission integrity
- Full provenance tracked
- Consensus report generated

**Result:** 15 passed, 0 failed

---

## Evidence & Adjudication Materials (Phase 3)

**Location:** `../submission_processing/`

```
ADJUDICATION_EVIDENCE_REPORT.md  - Detailed evidence for each disputed case
HOW_TO_ADJUDICATE.md             - Decision guide and framework
disagreements.csv                - Record of all 5 disagreements
```

---

## CSV Format Reference

### consensus_labels_2026-12-10T08-17-14Z.csv

| Column | Type | Example | Notes |
|--------|------|---------|-------|
| divergence_id | string | `argoproj/argo-cd:helm:production:0` | Unique identifier |
| consensus_category | string | `intentional` / `undetermined` / `duplicate` | Final consensus label |
| consensus_confidence | int | 3 | Average confidence (1-5) |
| source_type | string | `unanimous` / `adjudicated` / `duplicate` | How consensus was reached |
| reviewer_a_category | string | `intentional` | Reviewer A's assessment |
| reviewer_a_confidence | int | 4 | Reviewer A's confidence (1-5) |
| reviewer_b_category | string | `suspicious_unconfirmed` | Reviewer B's assessment |
| reviewer_b_confidence | int | 2 | Reviewer B's confidence (1-5) |
| adjudicator_category | string | `undetermined` | Expert adjudication (if disputed) |
| adjudicator_rationale | string | Evidence gaps cited | Why expert chose that category |
| consensus_rationale | string | "Expert adjudication: ..." | Summary of consensus decision |
| duplicate_of | string | `stefanprodan/podinfo:helm:prod:0` | References original if duplicate |

### Sample Rows

**Unanimous Case:**
```
argoproj/argo-cd:helm:2:1,intentional,3,unanimous,intentional,4,intentional,3,,,Both reviewers agreed,
```

**Adjudicated Case:**
```
argoproj/argo-cd:helm:production:0,undetermined,3,adjudicated,intentional,4,suspicious_unconfirmed,2,undetermined,"Reviewer A vs B disagreement... Insufficient evidence...","Expert adjudication: ...",
```

**Duplicate Case:**
```
podinfo:helm:charts\podinfo\values-prod.yaml:1846c91,duplicate,0,duplicate,intentional,4,suspicious_unconfirmed,2,,,Duplicate observation of stefanprodan/podinfo:helm:prod:0,stefanprodan/podinfo:helm:prod:0
```

---

## Key Findings

### Category Distribution
- **intentional:** 15 (78.9% of active cases)
- **undetermined:** 4 (21.1% of active cases)
- **duplicate:** 1 (marked but excluded from active count)

### Adjudication
All 5 disputed/duplicate cases adjudicated as **undetermined** due to:
- File content not examined
- Test code integration unclear
- Commit history unknown
- Insufficient evidence for confident classification

### Duplicate Detection
- **Case 4:** `stefanprodan/podinfo:helm:prod:0`
- **Case 5:** `podinfo:helm:charts\podinfo\values-prod.yaml:1846c91`
- **Status:** DUPLICATE CONFIRMED (same repo, commit, path)
- **Handling:** Marked with duplicate_of reference (not silently deleted)

---

## Data Integrity

✓ No fabrication  
✓ No silent deletion (duplicate preserved with reference)  
✓ Original submissions preserved (timestamped backups)  
✓ Full provenance tracked (reviewers, adjudication, duplicates)  
✓ Evidence-based adjudication (not arbitrary)  
✓ All validations passed (15/15 tests)  

---

## Phase 4 Setup

To use this dataset for classifier evaluation:

1. **Load the CSV:**
   ```python
   import pandas as pd
   consensus = pd.read_csv('consensus_labels_2026-12-10T08-17-14Z.csv')
   ```

2. **Filter active cases (exclude duplicates):**
   ```python
   active = consensus[consensus['source_type'] != 'duplicate']
   ```

3. **Handle undetermined cases per protocol:**
   ```python
   labeled = consensus[consensus['consensus_category'] != 'undetermined']
   undetermined = consensus[consensus['consensus_category'] == 'undetermined']
   ```

4. **Prepare features and labels:**
   ```python
   X = extract_features(active)
   y = active['consensus_category']
   ```

5. **Split and train:**
   ```python
   X_train, X_test, y_train, y_test = train_test_split(X, y)
   classifier.fit(X_train, y_train)
   ```

---

## Timeline

| Date | Phase | Action |
|------|-------|--------|
| 2026-12-09 | Phase 2 | Divergence collection complete |
| 2026-12-09 | Phase 3 | Reviewer packages distributed |
| 2026-12-10 | Phase 3 | Human annotations received |
| 2026-12-10 | Phase 3 | Disagreements identified (5 cases) |
| 2026-12-10 | Phase 3 | Evidence reviewed (5 detailed reports) |
| 2026-12-10 | Phase 3 | Adjudication decisions recorded (all undetermined) |
| 2026-12-10 | Phase 3 | Duplicate detected and marked (1 case) |
| 2026-12-10 | Phase 3 | Consensus finalized (20 cases) |
| 2026-12-10 | Phase 3 | Dataset validated (15 tests passed) |
| 2026-12-10 | Phase 3 | Results exported and documented |
| Today | Phase 4 | Ready for classifier evaluation |

---

## Questions?

Refer to these documents for detailed information:

- **Overview of finalization:** `FINALIZATION_REPORT.md`
- **Executive summary:** `CONSENSUS_REPORT_2026-12-10T08-17-14Z.md`
- **Evidence for adjudication:** `../submission_processing/ADJUDICATION_EVIDENCE_REPORT.md`
- **How adjudication was done:** `../submission_processing/HOW_TO_ADJUDICATE.md`
- **Disagreement details:** `../submission_processing/disagreements.csv`
- **Original reviewer A:** `../reviewer_submissions_backup/reviewer_A_worksheet_original_*.csv`
- **Original reviewer B:** `../reviewer_submissions_backup/reviewer_B_worksheet_original_*.csv`

---

## Next Steps

1. Review this index and `FINALIZATION_REPORT.md`
2. Load `consensus_labels_2026-12-10T08-17-14Z.csv` for Phase 4
3. Begin classifier evaluation with finalized consensus labels
4. Report results with Phase 3 consensus as reference

---

**Status:** Phase 3 Complete, Ready for Phase 4  
**Generated:** 2026-12-10  
**Author:** ConfigDrift Phase 3 Consensus Finalization Pipeline
