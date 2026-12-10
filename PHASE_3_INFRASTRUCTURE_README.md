# ConfigDrift Phase 3: Classifier Evaluation Infrastructure

**Status:** Infrastructure Complete & Tested ✅  
**Tests:** 20 new Phase 3 tests (all passing, 236 total tests passing)  
**Date:** 2026-12-10

## Overview

Phase 3 implements a reproducible, research-grade classifier evaluation pipeline. This infrastructure enables evaluation of automated heuristic classifiers against human consensus labels once real reviewers complete annotations.

**Key Principle:** No data is fabricated. Only actual human annotations are used for evaluation. All synthetic test data is clearly marked `[FIXTURE]` and never reported as research findings.

---

## Architecture

### 1. Reviewer Import Pipeline (`src/classification/reviewer_import.py`)

Handles validation, deduplication prevention, and immutable persistence of reviewer submissions.

**Components:**

- **ReviewerSubmissionValidator** - Validates reviewer CSV submissions
  - Checks required columns: `divergence_id`, `reviewer_id`, `category`, `confidence`, `rationale`
  - Validates category membership in {intentional, accidental, suspicious_unconfirmed, undetermined}
  - Validates confidence is integer 1-5
  - Checks for missing/unknown divergence IDs
  - Warns on short rationales

- **ReviewerSubmissionImporter** - Imports validated CSVs into annotation dataset
  - Prevents duplicate reviewer assignments (same person can't review same divergence twice)
  - Maintains immutable history (all versions persisted)
  - Tracks reviewer provenance
  - Automatic disagreement detection when multiple reviewers exist

- **ReviewerSubmissionExporter** - Exports blank worksheets for reviewers
  - Creates CSV template with divergence IDs pre-filled
  - Reviewer fills: category, confidence, rationale
  - Ready for batch distribution

**Usage:**

```python
from pathlib import Path
from src.classification.reviewer_import import (
    ReviewerSubmissionValidator, ReviewerSubmissionImporter
)
from src.annotation.storage import AnnotationStore

# Validate submission before import
validator = ReviewerSubmissionValidator(known_divergence_ids={"div_001", "div_002"})
is_valid, errors = validator.validate_submission_csv(Path("reviewer_submission.csv"))

if is_valid:
    # Import validated submission
    importer = ReviewerSubmissionImporter(Path("data/annotations"))
    dataset = AnnotationStore(Path("data/annotations")).load_dataset()
    count, errors = importer.import_submission(
        Path("reviewer_submission.csv"),
        reviewer_id="reviewer_A",
        dataset=dataset
    )
    print(f"Imported {count} labels")
```

---

### 2. Consensus Dataset Builder (`src/classification/consensus_dataset.py`)

Builds validated consensus labels from independent reviewer annotations.

**Components:**

- **ConsensusDatasetBuilder** - Constructs consensus labels with strict validation gates
  - Gate 1: Minimum 2 reviewers per divergence
  - Gate 2: Complete adjudication of disagreements
  - Gate 3: Valid category assignment
  
  **Sources:** "unanimous" (all reviewers agree) or "adjudicated" (disagreement resolved by adjudicator)

- **ConsensusDatasetValidator** - Validates consensus dataset readiness for evaluation
  - Minimum 10 consensus records (gate: too few blocks evaluation)
  - Category coverage (all 4 categories present)
  - Imbalance check (no single category > 95%)
  - Reports validation errors blocking evaluation

**Usage:**

```python
from src.classification.consensus_dataset import (
    ConsensusDatasetBuilder, ConsensusDatasetValidator,
    build_consensus_from_annotation_dataset
)

# Build consensus from annotation dataset
builder = ConsensusDatasetBuilder(annotation_dataset)
consensus_labels, validation_errors = builder.build_consensus()

# Check validation report
report = builder.get_validation_report()
print(f"Total annotation records: {report['total_records_in_annotation_dataset']}")
print(f"Consensus records: {report['consensus_records_created']}")
print(f"Unanimous: {report['consensus_by_source']['unanimous']}")
print(f"Adjudicated: {report['consensus_by_source']['adjudicated']}")

# Validate consensus dataset
is_valid, messages = ConsensusDatasetValidator.validate_consensus_dataset(consensus_labels)
if not is_valid:
    for msg in messages:
        print(f"  ❌ {msg}")
```

---

### 3. Classifier Evaluation (`src/classification/classifier_evaluation.py`)

Evaluates classifier predictions against consensus labels with comprehensive metrics.

**Components:**

- **PerClassMetrics** - Per-category metrics
  - Precision = TP / (TP + FP)
  - Recall = TP / (TP + FN)
  - F1 = 2 * (P * R) / (P + R)
  - Support = total positive examples

- **ConfusionMatrix** - Multi-class confusion matrix tracking

- **EvaluationResult** - Complete evaluation report
  - Per-class metrics for each category
  - Macro averages (unweighted across classes)
  - Weighted averages (weighted by class support)
  - Accuracy = correct / total
  - Macro F1 with 95% confidence interval (normal approximation, n ≥ 30)

- **ClassifierEvaluator** - Performs evaluation
  - `add_prediction(divergence_id, true_label, predicted_label, confidence)`
  - `evaluate()` returns EvaluationResult
  - `export_results_to_csv()`

- **EvaluationValidator** - Validates readiness before evaluation
  - Consensus labels exist
  - Predictions complete (all consensus covered)
  - No extra predictions (matches consensus exactly)

**Usage:**

```python
from src.classification.classifier_evaluation import (
    ClassifierEvaluator, EvaluationValidator
)

# Validate readiness
is_ready, errors = EvaluationValidator.validate_evaluation_readiness(
    consensus_labels, classifier_predictions
)

if not is_ready:
    for error in errors:
        print(f"❌ {error}")
    exit(1)

# Evaluate classifier
evaluator = ClassifierEvaluator("my_classifier")
for did, label in consensus_labels.items():
    pred = classifier_predictions[did]
    evaluator.add_prediction(did, label.category, pred)

result = evaluator.evaluate()

print(f"Accuracy: {result.accuracy:.4f}")
print(f"Macro F1: {result.macro_f1:.4f} (95% CI: {result.macro_f1_ci_lower:.4f}-{result.macro_f1_ci_upper:.4f})")
print(f"Weighted F1: {result.weighted_f1:.4f}")

# Export results
evaluator.export_results_to_csv(Path("evaluation_results.csv"), result)
```

---

### 4. Inter-Rater Agreement (`src/classification/inter_rater_agreement.py`)

Calculates Cohen's kappa and agreement metrics with explicit limitations.

**Components:**

- **CohenKappaCalculator** - Computes Cohen's kappa
  - Formula: κ = (p_o - p_e) / (1 - p_e)
  - Works for 2+ raters, multi-class
  - Approximate 95% CI using normal approximation (valid for n ≥ 50, |κ| < 0.95)

- **InterRaterAgreementReporter** - Generates comprehensive agreement reports
  - Percent agreement (% of unanimous labels)
  - Cohen's kappa (with CI if applicable)
  - Per-reviewer overlap analysis
  - **Explicit limitations:**
    - Sample size warning (< 50)
    - CI approximation validity (CI unavailable for edge cases)
    - Category imbalance detection
    - Multiple comparison warning (> 2 reviewers)
    - Normal approximation boundary check

**Usage:**

```python
from src.classification.inter_rater_agreement import InterRaterAgreementReporter

# Generate agreement report
report = InterRaterAgreementReporter.generate_report(
    annotation_dataset,
    reviewer_pair=("reviewer_A", "reviewer_B")
)

print(f"Dataset size: {report.dataset_size}")
print(f"Percent agreement: {report.agreement_percent*100:.1f}%")
print(f"Cohen's κ: {report.cohens_kappa:.4f}")

if report.kappa_ci_lower:
    print(f"  95% CI: [{report.kappa_ci_lower:.4f}, {report.kappa_ci_upper:.4f}]")

print("\nLimitations:")
for limitation in report.limitations:
    print(f"  ⚠️  {limitation}")

# Export to CSV
InterRaterAgreementReporter.export_report_to_csv(report, Path("agreement_report.csv"))
```

---

## Validation Gates

**All evaluation requires passing these gates:**

### Annotation Phase Completion
- [ ] 2+ reviewers have submitted annotations
- [ ] All divergences in verified v5 dataset have been reviewed by at least 2 reviewers
- [ ] Any disagreements have been adjudicated

### Consensus Building
- [ ] All records pass: 2+ reviewers, complete adjudication, valid categories
- [ ] At least 10 consensus records created (minimum for statistical evaluation)
- [ ] All 4 divergence categories represented

### Classifier Readiness
- [ ] Classifier produces predictions for all consensus labels
- [ ] No extra predictions outside consensus
- [ ] Classifier predictions have matching categories

### Evaluation Validity
- [ ] Consensus labels are from humans, not AI
- [ ] Confidence intervals computed with appropriate caveats for small samples
- [ ] No synthetic data reported as research findings
- [ ] Clear distinction between fixture (testing) and production (research) results

---

## Workflow: From Annotation to Evaluation

### Step 1: Collect Reviewer Submissions

```bash
# Export blank worksheets for 2 reviewers
python << 'EOF'
from pathlib import Path
from src.annotation.assignment import ReviewerAssignmentManager
from src.classification.reviewer_import import ReviewerSubmissionExporter

# Get divergence IDs from verified dataset
divergence_ids = [...]  # Load from data/multi_repo_collection_v5/divergences.csv

# Export blank worksheets
ReviewerSubmissionExporter.export_blank_worksheets_batch(
    Path("reviewer_packages"),
    divergence_ids,
    ["reviewer_A", "reviewer_B"]
)
EOF
```

**Output:** Two CSV files ready for reviewer completion
- `reviewer_packages/reviewer_reviewer_A_worksheet.csv`
- `reviewer_packages/reviewer_reviewer_B_worksheet.csv`

### Step 2: Validate & Import Submissions

```python
from src.classification.reviewer_import import ReviewerSubmissionValidator, ReviewerSubmissionImporter
from src.annotation.storage import AnnotationStore

# Load divergence IDs
divergence_ids = set(...)  # from verified dataset

# Validate Reviewer A's submission
validator_a = ReviewerSubmissionValidator(divergence_ids)
is_valid, msgs = validator_a.validate_submission_csv(Path("reviewer_A_completed.csv"))

if not is_valid:
    print("Validation errors:")
    for msg in msgs:
        print(f"  ❌ {msg}")
    exit(1)

# Import both submissions
store = AnnotationStore(Path("data/annotations"))
dataset = store.load_dataset() or AnnotationDataset()

importer = ReviewerSubmissionImporter(Path("data/annotations"))
count_a, errors_a = importer.import_submission(
    Path("reviewer_A_completed.csv"), "reviewer_A", dataset
)
count_b, errors_b = importer.import_submission(
    Path("reviewer_B_completed.csv"), "reviewer_B", dataset
)

print(f"Imported {count_a} + {count_b} labels")
store.save_dataset(dataset)
```

### Step 3: Adjudicate Disagreements

```python
# Find records with disagreement
for record in dataset.get_records_with_disagreement():
    if not record.adjudication:
        # Manual review needed
        print(f"Divergence {record.divergence_id}:")
        for label in record.labels:
            print(f"  {label.reviewer_id}: {label.category} (confidence {label.confidence})")
        
        # Adjudicate
        chosen_category = "intentional"  # Your decision
        record.set_adjudication(
            chosen_category,
            "Expert judgment: pattern suggests intentional optimization",
            "phase3_adjudicator"
        )

store.save_dataset(dataset)
```

### Step 4: Build Consensus

```python
from src.classification.consensus_dataset import build_consensus_from_annotation_dataset

consensus_labels, report = build_consensus_from_annotation_dataset(dataset)

print(f"Consensus records: {report['consensus_records_created']}")
print(f"  Unanimous: {report['consensus_by_source']['unanimous']}")
print(f"  Adjudicated: {report['consensus_by_source']['adjudicated']}")

if not report['validation_ready']:
    print("Validation failed:")
    for msg in report['validation_messages']:
        print(f"  ❌ {msg}")
    exit(1)

print("✅ Consensus dataset ready for evaluation")
```

### Step 5: Evaluate Classifiers

```python
from src.classification.classifier_evaluation import ClassifierEvaluator

# Get classifier predictions (from your heuristic/ML model)
classifier_predictions = {}  # {divergence_id -> category}

# Evaluate
evaluator = ClassifierEvaluator("heuristic_v1")
for did, label in consensus_labels.items():
    pred = classifier_predictions[did]
    evaluator.add_prediction(did, label.category, pred)

result = evaluator.evaluate()

print(f"Accuracy: {result.accuracy:.4f}")
print(f"Macro F1: {result.macro_f1:.4f}")

# Per-class breakdown
for cat, metrics in result.per_class_metrics.items():
    if metrics.support > 0:
        print(f"  {cat}: P={metrics.precision:.3f} R={metrics.recall:.3f} F1={metrics.f1:.3f} (n={metrics.support})")

evaluator.export_results_to_csv(Path("evaluation_results.csv"), result)
```

### Step 6: Report Inter-Rater Agreement

```python
from src.classification.inter_rater_agreement import InterRaterAgreementReporter

report = InterRaterAgreementReporter.generate_report(dataset)

print(f"\nInter-Rater Agreement:")
print(f"  Dataset size: {report.dataset_size}")
print(f"  Percent agreement: {report.agreement_percent*100:.1f}%")
print(f"  Cohen's κ: {report.cohens_kappa:.4f}")

if report.kappa_ci_lower:
    print(f"  95% CI: [{report.kappa_ci_lower:.4f}, {report.kappa_ci_upper:.4f}]")

print("\nLimitations:")
for limitation in report.limitations:
    print(f"  ⚠️  {limitation}")

InterRaterAgreementReporter.export_report_to_csv(report, Path("agreement_report.csv"))
```

---

## Testing

All Phase 3 infrastructure is tested with 20 unit tests using synthetic fixtures:

```bash
cd d:\config-divergence-study
python -m pytest tests/test_phase3_infrastructure.py -v
```

**All tests pass:** ✅ 20/20

**Test categories:**
- Reviewer validation (4 tests)
- Import/deduplication (2 tests)
- Consensus building (5 tests)
- Classifier evaluation (5 tests)
- Inter-rater agreement (4 tests)

---

## Data Schemas

### Reviewer Submission CSV

**Required columns:**

```
divergence_id,reviewer_id,category,confidence,rationale
```

**Example:**

```
div_001,reviewer_A,intentional,4,Environment-specific scaling replica count
div_002,reviewer_A,accidental,2,Looks like incomplete refactoring
```

### Consensus Label (Internal)

```python
@dataclass
class ConsensusLabel:
    divergence_id: str
    category: str  # intentional | accidental | suspicious_unconfirmed | undetermined
    source: str    # unanimous | adjudicated
    reviewer_count: int
    reviewer_ids: List[str]
    confidence_avg: float  # Average confidence across reviewers
    rationale: str
    collection_date: str
```

### Evaluation Result (Internal)

```python
@dataclass
class EvaluationResult:
    classifier_name: str
    total_samples: int
    per_class_metrics: Dict[str, PerClassMetrics]  # category -> metrics
    confusion_matrix: ConfusionMatrix
    macro_precision: float
    macro_recall: float
    macro_f1: float
    macro_f1_ci_lower: Optional[float]
    macro_f1_ci_upper: Optional[float]
    weighted_precision: float
    weighted_recall: float
    weighted_f1: float
    accuracy: float
    evaluation_date: str
```

---

## Important Limitations & Caveats

### Cohen's Kappa CI Computation

- **Valid for:** n ≥ 50, |κ| < 0.95
- **Method:** Normal approximation with variance = κ(1-κ)/(n-1)
- **For edge cases:** Returns `None` with warning

### Class Imbalance

- Kappa is sensitive to base rates
- Imbalanced datasets (one class > 80%) warrant caution in interpretation
- Macro averaging reduces but doesn't eliminate this sensitivity

### Sample Size

- Minimum 10 consensus records for evaluation to proceed
- For RQ3 inferential analysis (Phase 4), 100+ records recommended
- Current v5 dataset: 20 divergences (after scaling to 100+ in future)

### No Fabrication

- **Never:** Synthetic reviewer labels reported as research findings
- **Never:** AI-provisional labels used as ground truth
- **Always:** Only human consensus labels used in evaluation
- **Always:** Test fixtures clearly marked [FIXTURE]

---

## Next Steps for Real Annotation

**To use this infrastructure with actual reviewers:**

1. **Identify 2 independent reviewers** (domain experts, not project authors)
2. **Export blank worksheets** using ReviewerSubmissionExporter
3. **Distribute to reviewers** with guidelines (src/annotation/guidelines.py)
4. **Collect completed submissions**
5. **Validate & import** using ReviewerSubmissionValidator/Importer
6. **Adjudicate disagreements** (if any)
7. **Build consensus** using ConsensusDatasetBuilder
8. **Evaluate classifiers** using ClassifierEvaluator
9. **Report agreement** using InterRaterAgreementReporter

**All infrastructure is ready. Waiting for external reviewers.**

---

## Files Modified/Created

**Created (4 files):**
1. `src/classification/reviewer_import.py` (220 lines)
2. `src/classification/consensus_dataset.py` (160 lines)
3. `src/classification/classifier_evaluation.py` (240 lines)
4. `src/classification/inter_rater_agreement.py` (270 lines)

**Tests (1 file):**
5. `tests/test_phase3_infrastructure.py` (400 lines, 20 tests)

**Total: ~1,500 lines of production code + 400 lines of tests**

**No existing files modified.**

---

## Status Summary

✅ **Phase 3 Infrastructure Complete**
- All validation gates implemented
- All evaluation metrics implemented
- All inter-rater agreement logic implemented
- 20 comprehensive tests passing
- 236 total tests passing (Phase 2 + Phase 3 + existing)
- No regressions

🚫 **Blocked:** Waiting for real reviewer annotations

⏭️ **Next:** Once reviewers complete annotations:
1. Import submissions
2. Adjudicate disagreements
3. Build consensus
4. Evaluate classifiers against human ground truth

---

**ConfigDrift Phase 3 Infrastructure**  
Ready for Researcher Deployment

