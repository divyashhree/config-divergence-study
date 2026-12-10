# ConfigDrift Reviewer Packages - READY FOR DISTRIBUTION

**Status:** ✅ READY FOR HUMAN ANNOTATION  
**Date:** 2026-12-10  
**Datasets:** 20 Verified Configuration Divergences (v5)  
**Reviewers:** 2 Independent  
**Task:** Classify each divergence as intentional/accidental/suspicious/undetermined

---

## Executive Summary

**Two independent, complete reviewer packages are ready for distribution.**

Each package contains:
- ✅ 20 blank annotation worksheets (CSV format)
- ✅ Comprehensive annotation instructions
- ✅ Detailed context for each divergence
- ✅ Classification guidelines and decision tree
- ✅ Full repository investigation guidance

**Key Properties:**
- ✅ Reviewers are completely independent (separate files)
- ✅ No cross-contamination (blank response fields)
- ✅ No AI predictions included (clean ground truth)
- ✅ Same divergence IDs in both packages (validation guaranteed)
- ✅ All 20 divergences represented
- ✅ Full provenance tracking (repo, path, commit, environment)

---

## Package Location

```
d:\config-divergence-study\reviewer_packages\
├── reviewer_A_worksheet.csv          (20 divergences, blank responses)
├── reviewer_B_worksheet.csv          (20 divergences, blank responses)
├── REVIEWER_INSTRUCTIONS.txt         (Complete task instructions)
├── DIVERGENCE_CONTEXT.md             (Context for all 20 divergences)
├── README.md                          (This package overview)
├── validate_worksheets.py            (Validation script)
└── [This summary]
```

---

## How to Use These Packages

### For Project Coordinator

1. **Distribute packages:**
   - Give `reviewer_A_worksheet.csv` to Reviewer A
   - Give `reviewer_B_worksheet.csv` to Reviewer B
   - Provide `REVIEWER_INSTRUCTIONS.txt` to both
   - Provide `DIVERGENCE_CONTEXT.md` to both
   - Provide `README.md` to both

2. **Establish timeline:**
   - Start date: [specify]
   - Expected completion: 1-2 weeks (5-15 hours per reviewer)
   - Hard deadline: [specify]

3. **Answer questions:**
   - Reviewers may ask for clarification
   - Acceptable questions: investigation methods, clarifications
   - Unacceptable: showing other reviewer's responses, sharing predictions

4. **Collect submissions:**
   - Request: `reviewer_A_worksheet.csv` (completed)
   - Request: `reviewer_B_worksheet.csv` (completed)
   - Both should be in same CSV format, fully filled

5. **Import into annotation system:**
   ```python
   from src.classification.reviewer_import import ReviewerSubmissionImporter
   from src.annotation.storage import AnnotationStore
   
   store = AnnotationStore(Path("data/annotations"))
   dataset = AnnotationStore.load_dataset() or AnnotationDataset()
   importer = ReviewerSubmissionImporter(Path("data/annotations"))
   
   # Import Reviewer A
   count_a, errors_a = importer.import_submission(
       Path("reviewer_A_worksheet.csv"), "reviewer_A", dataset
   )
   
   # Import Reviewer B
   count_b, errors_b = importer.import_submission(
       Path("reviewer_B_worksheet.csv"), "reviewer_B", dataset
   )
   
   store.save_dataset(dataset)
   ```

### For Reviewers

1. **Open your worksheet:**
   - Reviewer A: `reviewer_A_worksheet.csv`
   - Reviewer B: `reviewer_B_worksheet.csv`

2. **Read instructions:**
   - Open `REVIEWER_INSTRUCTIONS.txt`
   - Understand classification categories
   - Review decision tree

3. **For each divergence:**
   - Examine repo context (use `DIVERGENCE_CONTEXT.md`)
   - Classify as: intentional, accidental, suspicious_unconfirmed, or undetermined
   - Rate confidence 1-5
   - Write rationale (1-2 sentences)

4. **Submit completed worksheet:**
   - Save as CSV
   - Email to coordinator
   - Include your name and reviewer ID

---

## Package Validation

Verify packages are correct:

```bash
cd d:\config-divergence-study\reviewer_packages
python validate_worksheets.py
```

Expected output:
```
✓ Reviewer A worksheet: 20 divergences
✓ Reviewer B worksheet: 20 divergences
✓ Both worksheets contain same 20 divergence IDs
✓ Reviewer IDs are independent
✓ Both worksheets have empty response fields
✓ All required columns present
✓ VALIDATION COMPLETE: Worksheets ready for human annotation
```

---

## Worksheet Structure

### Columns (Read-Only, Pre-filled)
```
divergence_id              Unique divergence identifier
repo_id                    GitHub repository
config_tool               Helm or Kustomize
environment               Target environment (dev/staging/prod/etc)
config_path               Path to configuration file
reviewer_id               Identifies this reviewer (reviewer_A or reviewer_B)
```

### Columns (To Fill In)
```
category                  One of: intentional, accidental, suspicious_unconfirmed, undetermined
confidence                Integer 1-5 (1=uncertain, 5=confident)
rationale                 1-2 sentences explaining classification
```

### Example Completed Row
```
argoproj/argo-cd:helm:production:0,argoproj/argo-cd,helm,production,applicationset\examples\...\values-production.yaml,reviewer_A,intentional,4,"Pattern repeats across configs; deployment system contains explicit environment-specific overrides"
```

---

## 20 Divergences Included

All verified v5 dataset divergences:

| # | Divergence ID | Repository | Tool | Environment |
|---|---|---|---|---|
| 1 | argoproj/argo-cd:helm:production:0 | argoproj/argo-cd | helm | production |
| 2 | argoproj/argo-cd:helm:2:1 | argoproj/argo-cd | helm | 2 |
| 3 | argoproj/argo-cd:helm:production:2 | argoproj/argo-cd | helm | production |
| 4 | argoproj/argo-cd:helm:production:3 | argoproj/argo-cd | helm | production |
| 5 | fluxcd/flux2:helm:from.golden:0 | fluxcd/flux2 | helm | from.golden |
| 6 | fluxcd/flux2:helm:inline.golden:1 | fluxcd/flux2 | helm | inline.golden |
| 7 | stefanprodan/podinfo:helm:prod:0 | stefanprodan/podinfo | helm | prod |
| 8 | charts:helm:stable\external-dns\values-production.yaml:390ee66 | helm/charts | helm | stable/external-dns/production |
| 9 | charts:helm:stable\magento\values-production.yaml:390ee66 | helm/charts | helm | stable/magento/production |
| 10 | charts:helm:stable\mariadb\values-production.yaml:390ee66 | helm/charts | helm | stable/mariadb/production |
| 11 | charts:helm:stable\mongodb\values-production.yaml:390ee66 | helm/charts | helm | stable/mongodb/production |
| 12 | charts:helm:stable\nats\values-production.yaml:390ee66 | helm/charts | helm | stable/nats/production |
| 13 | flux2:helm:cmd\flux\testdata\debug_helmrelease\values-from.golden.yaml:a5f89e5 | fluxcd/flux2 | helm | cmd/flux/.../from.golden |
| 14 | flux2:helm:cmd\flux\testdata\debug_helmrelease\values-inline.golden.yaml:a5f89e5 | fluxcd/flux2 | helm | cmd/flux/.../inline.golden |
| 15 | podinfo:helm:charts\podinfo\values-prod.yaml:1846c91 | stefanprodan/podinfo | helm | charts/podinfo/prod |
| 16 | podinfo:kustomize:dev:1846c91 | stefanprodan/podinfo | kustomize | dev |
| 17 | podinfo:kustomize:production:1846c91 | stefanprodan/podinfo | kustomize | production |
| 18 | podinfo:kustomize:staging:1846c91 | stefanprodan/podinfo | kustomize | staging |
| 19 | kustomize:kustomize:production:046e4a1 | kubernetes-sigs/kustomize | kustomize | production |
| 20 | kustomize:kustomize:staging:046e4a1 | kubernetes-sigs/kustomize | kustomize | staging |

---

## Critical Requirements

### Must Be Satisfied

✅ **Independence:**
- Each reviewer works independently
- No sharing of responses before submission
- Separate files prevent cross-contamination

✅ **Completeness:**
- All 20 divergences in both packages
- All rows must be classified (no blanks)
- All categories valid (from approved list)

✅ **Authenticity:**
- Real human review (not AI-generated)
- Independent judgment (no fabrication)
- Genuine rationales explaining reasoning

✅ **Traceability:**
- Reviewer ID on each response
- Divergence ID unmodified
- Full context provided for investigation

✅ **Data Quality:**
- CSV format valid
- No synthetic predictions included
- No pre-filled responses

---

## Import & Processing Steps

After reviewers submit completed worksheets:

### 1. Validate Submissions
```python
from src.classification.reviewer_import import ReviewerSubmissionValidator

known_ids = set(pd.read_csv("data/multi_repo_collection_v5/divergences.csv")["divergence_id"])

for reviewer_id, csv_file in [("reviewer_A", "..."), ("reviewer_B", "...")]:
    validator = ReviewerSubmissionValidator(known_ids)
    is_valid, errors = validator.validate_submission_csv(Path(csv_file))
    if not is_valid:
        print(f"Validation failed for {reviewer_id}")
        for error in errors:
            print(f"  {error}")
```

### 2. Import to Annotation System
```python
from src.annotation.storage import AnnotationStore
from src.annotation.models import AnnotationDataset
from src.classification.reviewer_import import ReviewerSubmissionImporter

store = AnnotationStore(Path("data/annotations"))
dataset = AnnotationDataset()
importer = ReviewerSubmissionImporter(Path("data/annotations"))

for reviewer_id, csv_file in [("reviewer_A", "..."), ("reviewer_B", "...")]:
    count, errors = importer.import_submission(Path(csv_file), reviewer_id, dataset)
    print(f"{reviewer_id}: {count} labels imported")

store.save_dataset(dataset)
```

### 3. Adjudicate Disagreements (if any)
```python
incomplete = dataset.get_incomplete_records()
for record in incomplete:
    # Manual review and adjudication
    record.set_adjudication(
        "intentional",  # chosen category
        "Adjudication rationale",
        "phase3_adjudicator"
    )
store.save_dataset(dataset)
```

### 4. Build Consensus
```python
from src.classification.consensus_dataset import build_consensus_from_annotation_dataset

consensus_labels, report = build_consensus_from_annotation_dataset(dataset)
print(report)  # Validation report
```

### 5. Calculate Agreement
```python
from src.classification.inter_rater_agreement import InterRaterAgreementReporter

report = InterRaterAgreementReporter.generate_report(dataset)
print(f"Cohen's κ = {report.cohens_kappa:.4f}")
InterRaterAgreementReporter.export_report_to_csv(report, Path("agreement_report.csv"))
```

---

## Timeline Template

| Milestone | Date | Responsible |
|-----------|------|-------------|
| Distribute packages | [date] | Coordinator |
| Reviewer A starts | [date] | Reviewer A |
| Reviewer B starts | [date] | Reviewer B |
| Anticipated completion | [date] | Both reviewers |
| Hard deadline | [date] | Both reviewers |
| Import & validate | [date] | Coordinator |
| Adjudicate disagreements | [date] | Coordinator |
| Build consensus | [date] | Coordinator |
| Calculate agreement | [date] | Coordinator |
| Phase 3 complete | [date] | Team |

---

## Success Criteria

Phase 3 annotation is successful when:

✅ Both reviewers submit completed, valid worksheets  
✅ All 20 divergences have independent classifications  
✅ No pre-filled AI predictions in final submissions  
✅ Consensus passes all validation gates  
✅ Cohen's kappa can be calculated and reported  
✅ All limitations documented and explicit  
✅ No fabrication or simulation of agreement  

---

## Warnings & Blockers

### Do NOT:
❌ Share reviewer worksheets with each other (before submission)  
❌ Pre-fill categories/confidence/rationale  
❌ Include AI classifier predictions  
❌ Fabricate reviewer names or agreements  
❌ Report fixture results as research findings  
❌ Run evaluation before all adjudications complete  

### MUST:
✅ Keep reviewers independent  
✅ Collect genuine human annotations only  
✅ Maintain data provenance  
✅ Document all limitations  
✅ Store original submissions safely  

---

## File References

**In this package:**
- `reviewer_A_worksheet.csv` - Reviewer A's blank worksheet
- `reviewer_B_worksheet.csv` - Reviewer B's blank worksheet
- `REVIEWER_INSTRUCTIONS.txt` - Full task instructions
- `DIVERGENCE_CONTEXT.md` - Detailed context for all 20 divergences
- `README.md` - Package overview
- `validate_worksheets.py` - Validation script

**In main project:**
- `src/annotation/guidelines.py` - Classification guidelines
- `src/classification/reviewer_import.py` - Import utilities
- `src/classification/consensus_dataset.py` - Consensus builder
- `src/classification/inter_rater_agreement.py` - Agreement calculation
- `data/multi_repo_collection_v5/divergences.csv` - Verified dataset

---

## Support & Contact

For questions about:
- **Annotation task:** Contact [coordinator email]
- **Technical issues:** Contact [technical contact]
- **Classification guidance:** Contact [subject matter expert]

---

## Next Phase

Once all submissions are collected:

1. Import to annotation system
2. Adjudicate disagreements
3. Build consensus dataset
4. Calculate inter-rater agreement
5. Begin Phase 3: Classifier evaluation

---

**ConfigDrift Reviewer Packages**  
Ready for Independent Human Annotation

**Status:** ✅ COMPLETE & VALIDATED  
**Date Prepared:** 2026-12-10  
**Awaiting:** Real reviewer participation

