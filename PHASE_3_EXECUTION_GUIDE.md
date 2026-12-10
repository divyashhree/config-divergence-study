# Phase 3: Quick Execution Guide

**Goal:** Bridge from Phase 2 (annotation infrastructure) to Phase 3 (classifier evaluation)  
**Status:** Infrastructure ready, waiting for real reviewers

---

## Command Reference

### Export Blank Worksheets for Reviewers

```python
from pathlib import Path
from src.classification.reviewer_import import ReviewerSubmissionExporter

# Load divergences from verified v5 dataset
import pandas as pd
divergences_df = pd.read_csv("data/multi_repo_collection_v5/divergences.csv")
divergence_ids = divergences_df["divergence_id"].unique().tolist()

# Export worksheets for 2 reviewers
ReviewerSubmissionExporter.export_blank_worksheets_batch(
    Path("reviewer_packages"),
    divergence_ids,
    ["reviewer_A", "reviewer_B"]
)
```

**Output:**
```
reviewer_packages/
├── reviewer_reviewer_A_worksheet.csv
└── reviewer_reviewer_B_worksheet.csv
```

---

### Validate Reviewer Submission

```python
from pathlib import Path
from src.classification.reviewer_import import ReviewerSubmissionValidator
import pandas as pd

# Get known divergence IDs from verified v5
divergences_df = pd.read_csv("data/multi_repo_collection_v5/divergences.csv")
known_ids = set(divergences_df["divergence_id"].unique())

# Validate submission
validator = ReviewerSubmissionValidator(known_ids)
is_valid, errors = validator.validate_submission_csv(
    Path("path/to/reviewer_A_completed.csv")
)

if not is_valid:
    print("Validation failed:")
    for error in errors:
        print(f"  ❌ {error}")
else:
    print("✅ Submission valid")
```

---

### Import Completed Submissions

```python
from pathlib import Path
from src.classification.reviewer_import import ReviewerSubmissionImporter
from src.annotation.storage import AnnotationStore
from src.annotation.models import AnnotationDataset

# Load or create annotation dataset
store = AnnotationStore(Path("data/annotations"))
dataset = store.load_dataset() or AnnotationDataset()

# Import submissions from both reviewers
importer = ReviewerSubmissionImporter(Path("data/annotations"))

for reviewer_id, csv_file in [
    ("reviewer_A", Path("path/to/reviewer_A_completed.csv")),
    ("reviewer_B", Path("path/to/reviewer_B_completed.csv")),
]:
    count, errors = importer.import_submission(csv_file, reviewer_id, dataset)
    print(f"{reviewer_id}: imported {count} labels")
    if errors:
        for error in errors:
            print(f"  ⚠️  {error}")

# Save dataset with all submissions
store.save_dataset(dataset)
print("✅ Submissions imported and saved")
```

---

### Adjudicate Disagreements

```python
from src.annotation.storage import AnnotationStore
from pathlib import Path

# Load dataset
store = AnnotationStore(Path("data/annotations"))
dataset = store.load_dataset()

# Find and adjudicate disagreements
incomplete = dataset.get_incomplete_records()
print(f"Found {len(incomplete)} records needing adjudication")

for record in incomplete:
    print(f"\n{record.divergence_id}:")
    for label in record.labels:
        print(f"  {label.reviewer_id}: {label.category} (confidence {label.confidence})")
        print(f"    Rationale: {label.rationale[:100]}...")
    
    # YOUR ADJUDICATION DECISION
    final_category = "intentional"  # Choose based on evidence
    record.set_adjudication(
        final_category,
        "Adjudication rationale: ...",
        "phase3_adjudicator"
    )

# Save adjudication
store.save_dataset(dataset)
print("\n✅ Adjudication complete")
```

---

### Build Consensus Dataset

```python
from src.annotation.storage import AnnotationStore
from src.classification.consensus_dataset import build_consensus_from_annotation_dataset
from pathlib import Path
import json

# Load annotation dataset
store = AnnotationStore(Path("data/annotations"))
dataset = store.load_dataset()

# Build consensus
consensus_labels, report = build_consensus_from_annotation_dataset(dataset)

print(report)

# Check if ready for evaluation
if report['validation_ready']:
    print("✅ Consensus dataset ready for evaluation")
    print(f"   Consensus records: {report['consensus_records_created']}")
    print(f"   Unanimous: {report['consensus_by_source']['unanimous']}")
    print(f"   Adjudicated: {report['consensus_by_source']['adjudicated']}")
else:
    print("❌ Validation failed:")
    for msg in report['validation_messages']:
        print(f"   {msg}")
    exit(1)

# Export consensus to CSV for analysis
store.export_consensus_to_csv(Path("data/annotations/consensus_labels.csv"))
```

---

### Evaluate Classifier

```python
from src.annotation.storage import AnnotationStore
from src.classification.consensus_dataset import build_consensus_from_annotation_dataset
from src.classification.classifier_evaluation import ClassifierEvaluator, EvaluationValidator
from pathlib import Path
import json

# Load consensus labels
store = AnnotationStore(Path("data/annotations"))
dataset = store.load_dataset()
consensus_labels, report = build_consensus_from_annotation_dataset(dataset)

# Get classifier predictions (from your heuristic/ML model)
# Example: load from classification results
with open("data/divergence_classification/classifications.json") as f:
    classifications = json.load(f)
    classifier_predictions = {
        c["divergence_id"]: c["category"]
        for c in classifications
        if c["divergence_id"] in consensus_labels
    }

# Validate evaluation is ready
is_ready, errors = EvaluationValidator.validate_evaluation_readiness(
    consensus_labels, classifier_predictions
)

if not is_ready:
    print("❌ Evaluation not ready:")
    for error in errors:
        print(f"   {error}")
    exit(1)

# Evaluate
evaluator = ClassifierEvaluator("heuristic_v1")
for divergence_id, label in consensus_labels.items():
    pred = classifier_predictions.get(divergence_id)
    if pred:
        evaluator.add_prediction(divergence_id, label.category, pred)

result = evaluator.evaluate()

# Print results
print(f"\nClassifier Evaluation Results:")
print(f"  Total samples: {result.total_samples}")
print(f"  Accuracy: {result.accuracy:.4f} ({result.accuracy*100:.2f}%)")
print(f"  Macro Precision: {result.macro_precision:.4f}")
print(f"  Macro Recall: {result.macro_recall:.4f}")
print(f"  Macro F1: {result.macro_f1:.4f}")
if result.macro_f1_ci_lower:
    print(f"    95% CI: [{result.macro_f1_ci_lower:.4f}, {result.macro_f1_ci_upper:.4f}]")
print(f"  Weighted F1: {result.weighted_f1:.4f}")

# Per-class metrics
print(f"\nPer-Class Metrics:")
for category, metrics in result.per_class_metrics.items():
    if metrics.support > 0:
        print(f"  {category}:")
        print(f"    Precision: {metrics.precision:.4f}")
        print(f"    Recall: {metrics.recall:.4f}")
        print(f"    F1: {metrics.f1:.4f}")
        print(f"    Support: {metrics.support}")

# Export results
evaluator.export_results_to_csv(
    Path("data/results/classifier_evaluation.csv"), result
)
print("\n✅ Evaluation complete, results exported")
```

---

### Report Inter-Rater Agreement

```python
from src.annotation.storage import AnnotationStore
from src.classification.inter_rater_agreement import InterRaterAgreementReporter
from pathlib import Path

# Load annotation dataset
store = AnnotationStore(Path("data/annotations"))
dataset = store.load_dataset()

# Generate agreement report
report = InterRaterAgreementReporter.generate_report(dataset)

# Print report
print(f"Inter-Rater Agreement Report")
print(f"  Dataset size: {report.dataset_size} divergences")
print(f"  Reviewers: {', '.join(report.rater_ids)}")
print(f"  Percent agreement: {report.agreement_percent*100:.2f}%")
print(f"  Cohen's κ: {report.cohens_kappa:.4f}")

if report.kappa_ci_lower:
    print(f"    95% CI: [{report.kappa_ci_lower:.4f}, {report.kappa_ci_upper:.4f}]")
else:
    print(f"    CI: not computed (conditions not met)")

print(f"\nLimitations:")
for limitation in report.limitations:
    print(f"  ⚠️  {limitation}")

# Export report
InterRaterAgreementReporter.export_report_to_csv(
    report, Path("data/results/inter_rater_agreement.csv")
)
print("\n✅ Agreement report generated and exported")
```

---

## End-to-End Workflow

### Complete Flow (All Steps)

Create a Python script `run_phase3_evaluation.py`:

```python
#!/usr/bin/env python
"""
Phase 3: Complete evaluation workflow from reviewer submissions to classifier evaluation.
"""

from pathlib import Path
import pandas as pd
import json

from src.annotation.storage import AnnotationStore
from src.annotation.models import AnnotationDataset
from src.classification.reviewer_import import (
    ReviewerSubmissionValidator, ReviewerSubmissionImporter
)
from src.classification.consensus_dataset import build_consensus_from_annotation_dataset
from src.classification.classifier_evaluation import ClassifierEvaluator, EvaluationValidator
from src.classification.inter_rater_agreement import InterRaterAgreementReporter

def main():
    print("=" * 60)
    print("Phase 3: Classifier Evaluation Workflow")
    print("=" * 60)
    
    # Configuration
    store_dir = Path("data/annotations")
    results_dir = Path("data/results")
    results_dir.mkdir(parents=True, exist_ok=True)
    
    # Load known divergence IDs
    divergences_df = pd.read_csv("data/multi_repo_collection_v5/divergences.csv")
    known_ids = set(divergences_df["divergence_id"].unique())
    
    # Step 1: Validate submissions
    print("\n[1/6] Validating reviewer submissions...")
    submissions = {
        "reviewer_A": Path("path/to/reviewer_A_completed.csv"),
        "reviewer_B": Path("path/to/reviewer_B_completed.csv"),
    }
    
    for reviewer_id, csv_file in submissions.items():
        validator = ReviewerSubmissionValidator(known_ids)
        is_valid, errors = validator.validate_submission_csv(csv_file)
        
        if not is_valid:
            print(f"  ❌ {reviewer_id} validation failed:")
            for error in errors:
                print(f"     {error}")
            return 1
        print(f"  ✅ {reviewer_id} valid")
    
    # Step 2: Import submissions
    print("\n[2/6] Importing reviewer submissions...")
    store = AnnotationStore(store_dir)
    dataset = store.load_dataset() or AnnotationDataset()
    importer = ReviewerSubmissionImporter(store_dir)
    
    total_imported = 0
    for reviewer_id, csv_file in submissions.items():
        count, errors = importer.import_submission(csv_file, reviewer_id, dataset)
        total_imported += count
        print(f"  ✅ {reviewer_id}: {count} labels imported")
    
    store.save_dataset(dataset)
    print(f"  Total: {total_imported} labels")
    
    # Step 3: Check for disagreements (manual step)
    incomplete = dataset.get_incomplete_records()
    if incomplete:
        print(f"\n[3/6] ⚠️  Manual adjudication needed for {len(incomplete)} disagreements")
        print("  Please adjudicate and re-run this script")
        return 1
    print("\n[3/6] ✅ No unresolved disagreements")
    
    # Step 4: Build consensus
    print("\n[4/6] Building consensus dataset...")
    consensus_labels, report = build_consensus_from_annotation_dataset(dataset)
    
    if not report['validation_ready']:
        print("  ❌ Validation failed:")
        for msg in report['validation_messages']:
            print(f"     {msg}")
        return 1
    
    print(f"  ✅ Consensus records: {report['consensus_records_created']}")
    print(f"     Unanimous: {report['consensus_by_source']['unanimous']}")
    print(f"     Adjudicated: {report['consensus_by_source']['adjudicated']}")
    
    store.export_consensus_to_csv(results_dir / "consensus_labels.csv")
    
    # Step 5: Evaluate classifier
    print("\n[5/6] Evaluating classifier...")
    
    # Load predictions (example from classifications.json)
    with open("data/divergence_classification/classifications.json") as f:
        classifications = json.load(f)
        classifier_predictions = {
            c["divergence_id"]: c["category"]
            for c in classifications
            if c["divergence_id"] in consensus_labels
        }
    
    is_ready, errors = EvaluationValidator.validate_evaluation_readiness(
        consensus_labels, classifier_predictions
    )
    
    if not is_ready:
        print("  ❌ Evaluation not ready:")
        for error in errors:
            print(f"     {error}")
        return 1
    
    # Run evaluation
    evaluator = ClassifierEvaluator("heuristic_v1")
    for divergence_id, label in consensus_labels.items():
        pred = classifier_predictions.get(divergence_id)
        if pred:
            evaluator.add_prediction(divergence_id, label.category, pred)
    
    result = evaluator.evaluate()
    
    print(f"  ✅ Accuracy: {result.accuracy:.4f}")
    print(f"     Macro F1: {result.macro_f1:.4f}")
    print(f"     Weighted F1: {result.weighted_f1:.4f}")
    
    evaluator.export_results_to_csv(results_dir / "classifier_evaluation.csv", result)
    
    # Step 6: Report agreement
    print("\n[6/6] Calculating inter-rater agreement...")
    
    report = InterRaterAgreementReporter.generate_report(dataset)
    
    print(f"  ✅ Percent agreement: {report.agreement_percent*100:.2f}%")
    if report.cohens_kappa is not None:
        print(f"     Cohen's κ: {report.cohens_kappa:.4f}")
        if report.kappa_ci_lower:
            print(f"       95% CI: [{report.kappa_ci_lower:.4f}, {report.kappa_ci_upper:.4f}]")
    
    InterRaterAgreementReporter.export_report_to_csv(
        report, results_dir / "inter_rater_agreement.csv"
    )
    
    # Summary
    print("\n" + "=" * 60)
    print("✅ Phase 3 Evaluation Complete")
    print("=" * 60)
    print(f"\nResults exported to: {results_dir}")
    print("  - consensus_labels.csv")
    print("  - classifier_evaluation.csv")
    print("  - inter_rater_agreement.csv")
    
    return 0

if __name__ == "__main__":
    exit(main())
```

Run with:

```bash
python run_phase3_evaluation.py
```

---

## Troubleshooting

### "Validation failed: divergence_id not in known dataset"

**Cause:** Reviewer submitted divergence ID not in verified v5 dataset

**Solution:**
1. Check divergence ID spelling
2. Verify reviewer was assigned this divergence
3. Update known IDs list if dataset changed

### "Disagreement exists but no adjudication"

**Cause:** Reviewers disagreed on a divergence, but no adjudication was provided

**Solution:**
1. Manual review required
2. See "Adjudicate Disagreements" section above
3. Re-run once adjudication complete

### "Only N consensus records, need 10+"

**Cause:** Insufficient consensus labels for evaluation

**Solution:**
1. Collect more annotations
2. Ensure 2+ reviewers per divergence
3. Scale to 100+ divergences for statistical analysis

### "Classifier missing predictions for X divergences"

**Cause:** Classifier predictions don't cover all consensus labels

**Solution:**
1. Ensure classifier runs on all divergences
2. Match divergence IDs exactly
3. Check for whitespace/formatting differences

---

## Status Check

Run this to verify Phase 3 infrastructure is ready:

```bash
python -m pytest tests/test_phase3_infrastructure.py -v
```

Expected: **20/20 tests passing** ✅

---

## Key Files Reference

| File | Purpose |
|------|---------|
| `src/classification/reviewer_import.py` | Validation & import |
| `src/classification/consensus_dataset.py` | Consensus building |
| `src/classification/classifier_evaluation.py` | Evaluation metrics |
| `src/classification/inter_rater_agreement.py` | Agreement reporting |
| `tests/test_phase3_infrastructure.py` | Unit tests |
| `data/annotations/` | Persistent annotation storage |
| `data/results/` | Evaluation outputs |

---

## Next: Phase 4 (Future)

Once Phase 3 evaluation is complete with consensus labels:
- Conduct inferential RQ3 analysis (maintenance association)
- Scale to 100+ divergences
- Statistical modeling (GLM, Kaplan-Meier, etc.)

---

**ConfigDrift Phase 3 Execution Guide**  
Ready for Researcher Deployment

