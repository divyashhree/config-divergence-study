"""
Phase 3: Classifier Evaluation Infrastructure Tests

Synthetic test fixtures ONLY. Never reported as research findings.
All tests use mock data marked [FIXTURE].
"""

import pytest
import csv
import json
from pathlib import Path
from datetime import datetime

from src.annotation.models import (
    AnnotationLabel, AnnotationRecord, ReviewerAssignment,
    AnnotationDataset, ReviewStatus
)
from src.annotation.guidelines import DivergenceCategory
from src.classification.reviewer_import import (
    ReviewerSubmissionValidator, ReviewerSubmissionImporter, ReviewerSubmissionExporter
)
from src.classification.consensus_dataset import (
    ConsensusLabel, ConsensusDatasetBuilder, ConsensusDatasetValidator,
    build_consensus_from_annotation_dataset
)
from src.classification.classifier_evaluation import (
    PerClassMetrics, ClassifierEvaluator, EvaluationValidator, EvaluationResult
)
from src.classification.inter_rater_agreement import (
    CohenKappaCalculator, InterRaterAgreementReporter
)


class TestReviewerSubmissionValidation:
    """Test reviewer submission validation [FIXTURE]."""
    
    def test_validate_valid_submission(self, tmp_path):
        """[FIXTURE] Valid reviewer submission passes validation."""
        
        # Create test CSV
        csv_file = tmp_path / "valid_submission.csv"
        with open(csv_file, "w", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(
                f, fieldnames=["divergence_id", "reviewer_id", "category", "confidence", "rationale"]
            )
            writer.writeheader()
            writer.writerows([
                {
                    "divergence_id": "div_001",
                    "reviewer_id": "reviewer_A",
                    "category": "intentional",
                    "confidence": "4",
                    "rationale": "This divergence appears intentional based on environment specialization."
                }
            ])
        
        validator = ReviewerSubmissionValidator({"div_001", "div_002"})
        is_valid, messages = validator.validate_submission_csv(csv_file)
        
        assert is_valid, f"Should be valid, got errors: {messages}"
    
    def test_validate_missing_column(self, tmp_path):
        """[FIXTURE] Missing required column fails validation."""
        
        csv_file = tmp_path / "missing_col.csv"
        with open(csv_file, "w", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(f, fieldnames=["divergence_id", "reviewer_id"])
            writer.writeheader()
            writer.writerow({"divergence_id": "div_001", "reviewer_id": "reviewer_A"})
        
        validator = ReviewerSubmissionValidator({"div_001"})
        is_valid, messages = validator.validate_submission_csv(csv_file)
        
        assert not is_valid
        assert any("Missing required columns" in msg for msg in messages)
    
    def test_validate_invalid_category(self, tmp_path):
        """[FIXTURE] Invalid category fails validation."""
        
        csv_file = tmp_path / "invalid_cat.csv"
        with open(csv_file, "w", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(
                f, fieldnames=["divergence_id", "reviewer_id", "category", "confidence", "rationale"]
            )
            writer.writeheader()
            writer.writerow({
                "divergence_id": "div_001",
                "reviewer_id": "reviewer_A",
                "category": "invalid_category",
                "confidence": "3",
                "rationale": "Some rationale"
            })
        
        validator = ReviewerSubmissionValidator({"div_001"})
        is_valid, messages = validator.validate_submission_csv(csv_file)
        
        assert not is_valid
        assert any("invalid category" in msg.lower() for msg in messages)
    
    def test_validate_invalid_confidence(self, tmp_path):
        """[FIXTURE] Invalid confidence fails validation."""
        
        csv_file = tmp_path / "invalid_conf.csv"
        with open(csv_file, "w", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(
                f, fieldnames=["divergence_id", "reviewer_id", "category", "confidence", "rationale"]
            )
            writer.writeheader()
            writer.writerow({
                "divergence_id": "div_001",
                "reviewer_id": "reviewer_A",
                "category": "intentional",
                "confidence": "10",
                "rationale": "Some rationale"
            })
        
        validator = ReviewerSubmissionValidator({"div_001"})
        is_valid, messages = validator.validate_submission_csv(csv_file)
        
        assert not is_valid
        assert any("confidence" in msg.lower() for msg in messages)


class TestReviewerSubmissionImport:
    """Test reviewer submission import [FIXTURE]."""
    
    def test_import_valid_submission(self, tmp_path):
        """[FIXTURE] Valid submission imports successfully."""
        
        # Create submission
        csv_file = tmp_path / "submission.csv"
        with open(csv_file, "w", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(
                f, fieldnames=["divergence_id", "reviewer_id", "category", "confidence", "rationale"]
            )
            writer.writeheader()
            writer.writerows([
                {
                    "divergence_id": "div_001",
                    "reviewer_id": "reviewer_A",
                    "category": "intentional",
                    "confidence": "4",
                    "rationale": "Environment-specific configuration."
                },
                {
                    "divergence_id": "div_002",
                    "reviewer_id": "reviewer_A",
                    "category": "accidental",
                    "confidence": "2",
                    "rationale": "Appears to be an oversight."
                }
            ])
        
        importer = ReviewerSubmissionImporter(tmp_path)
        dataset = AnnotationDataset()
        
        count, errors = importer.import_submission(csv_file, "reviewer_A", dataset)
        
        assert count == 2
        assert len(errors) == 0
        assert len(dataset.records) == 2
        assert "reviewer_A" in dataset.reviewers
    
    def test_import_duplicate_reviewer_blocked(self, tmp_path):
        """[FIXTURE] Duplicate reviewer for same divergence is blocked."""
        
        # Create dataset with one label
        dataset = AnnotationDataset()
        label1 = AnnotationLabel(
            divergence_id="div_001",
            reviewer_id="reviewer_A",
            category="intentional",
            confidence=4,
            rationale="First review"
        )
        record = AnnotationRecord(divergence_id="div_001")
        record.add_label(label1)
        dataset.add_record(record)
        
        # Try to import same reviewer for same divergence
        csv_file = tmp_path / "duplicate.csv"
        with open(csv_file, "w", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(
                f, fieldnames=["divergence_id", "reviewer_id", "category", "confidence", "rationale"]
            )
            writer.writeheader()
            writer.writerow({
                "divergence_id": "div_001",
                "reviewer_id": "reviewer_A",
                "category": "accidental",
                "confidence": "3",
                "rationale": "Second attempt by same reviewer"
            })
        
        importer = ReviewerSubmissionImporter(tmp_path)
        count, errors = importer.import_submission(csv_file, "reviewer_A", dataset)
        
        assert count == 0
        assert len(errors) > 0
        assert any("already reviewed" in e.lower() for e in errors)


class TestConsensusDatasetBuilder:
    """Test consensus dataset building [FIXTURE]."""
    
    def test_build_consensus_unanimous(self, tmp_path):
        """[FIXTURE] Unanimous agreement creates consensus."""
        
        # Create annotation dataset with unanimous agreement
        dataset = AnnotationDataset()
        
        label1 = AnnotationLabel("div_001", "reviewer_A", "intentional", "Looks intentional", 4)
        label2 = AnnotationLabel("div_001", "reviewer_B", "intentional", "Definitely intentional", 5)
        
        record = AnnotationRecord(divergence_id="div_001")
        record.add_label(label1)
        record.add_label(label2)
        record.detect_disagreement()
        dataset.add_record(record)
        
        builder = ConsensusDatasetBuilder(dataset)
        consensus_labels, errors = builder.build_consensus()
        
        assert len(consensus_labels) == 1
        assert consensus_labels["div_001"].category == "intentional"
        assert consensus_labels["div_001"].source == "unanimous"
        assert len(errors) == 0
    
    def test_build_consensus_adjudicated(self, tmp_path):
        """[FIXTURE] Disagreement with adjudication creates consensus."""
        
        dataset = AnnotationDataset()
        
        label1 = AnnotationLabel("div_002", "reviewer_A", "intentional", "Looks intentional", 4)
        label2 = AnnotationLabel("div_002", "reviewer_B", "accidental", "Looks accidental", 3)
        
        record = AnnotationRecord(divergence_id="div_002")
        record.add_label(label1)
        record.add_label(label2)
        record.detect_disagreement()
        record.set_adjudication("intentional", "Adjudicator sided with reviewer_A", "adjudicator_01")
        dataset.add_record(record)
        
        builder = ConsensusDatasetBuilder(dataset)
        consensus_labels, errors = builder.build_consensus()
        
        assert len(consensus_labels) == 1
        assert consensus_labels["div_002"].category == "intentional"
        assert consensus_labels["div_002"].source == "adjudicated"
        assert len(errors) == 0
    
    def test_build_consensus_insufficient_reviewers(self):
        """[FIXTURE] Record with <2 reviewers fails validation."""
        
        dataset = AnnotationDataset()
        
        label1 = AnnotationLabel("div_003", "reviewer_A", "intentional", 4, "Only one review")
        record = AnnotationRecord(divergence_id="div_003")
        record.add_label(label1)
        dataset.add_record(record)
        
        builder = ConsensusDatasetBuilder(dataset)
        consensus_labels, errors = builder.build_consensus()
        
        assert len(consensus_labels) == 0
        assert len(errors) == 1
        assert "1 reviewer" in errors[0]
    
    def test_validate_consensus_dataset_sufficient(self):
        """[FIXTURE] Valid consensus dataset passes validation."""
        
        # Create 15 consensus labels
        consensus = {}
        for i in range(15):
            consensus[f"div_{i:03d}"] = ConsensusLabel(
                divergence_id=f"div_{i:03d}",
                category="intentional" if i % 2 == 0 else "accidental",
                source="unanimous",
                reviewer_count=2,
                reviewer_ids=["A", "B"],
                confidence_avg=4.0,
                rationale="Test rationale",
                collection_date=datetime.utcnow().isoformat()
            )
        
        is_valid, errors = ConsensusDatasetValidator.validate_consensus_dataset(consensus)
        assert is_valid, f"Should be valid, got: {errors}"
    
    def test_validate_consensus_dataset_too_small(self):
        """[FIXTURE] Too few consensus records fails validation."""
        
        consensus = {
            "div_001": ConsensusLabel(
                divergence_id="div_001",
                category="intentional",
                source="unanimous",
                reviewer_count=2,
                reviewer_ids=["A", "B"],
                confidence_avg=4.0,
                rationale="Test",
                collection_date=datetime.utcnow().isoformat()
            )
        }
        
        is_valid, errors = ConsensusDatasetValidator.validate_consensus_dataset(consensus)
        assert not is_valid
        assert any("consensus records" in e.lower() for e in errors)


class TestClassifierEvaluation:
    """Test classifier evaluation [FIXTURE]."""
    
    def test_evaluate_perfect_classifier(self):
        """[FIXTURE] Perfect classifier gets F1=1.0."""
        
        evaluator = ClassifierEvaluator("perfect_classifier")
        
        # Add 5 perfect predictions
        for i in range(5):
            evaluator.add_prediction(
                f"div_{i:03d}",
                true_label="intentional",
                predicted_label="intentional",
                confidence=1.0
            )
        
        result = evaluator.evaluate()
        
        assert result.accuracy == 1.0
        assert result.macro_f1 == 1.0
        assert result.per_class_metrics["intentional"].precision == 1.0
        assert result.per_class_metrics["intentional"].recall == 1.0
    
    def test_evaluate_random_classifier(self):
        """[FIXTURE] Random classifier gets lower F1."""
        
        evaluator = ClassifierEvaluator("random_classifier")
        
        # 50% correct predictions
        evaluator.add_prediction("div_001", "intentional", "intentional")  # Correct
        evaluator.add_prediction("div_002", "intentional", "accidental")   # Incorrect
        evaluator.add_prediction("div_003", "accidental", "accidental")    # Correct
        evaluator.add_prediction("div_004", "accidental", "intentional")   # Incorrect
        
        result = evaluator.evaluate()
        
        assert result.accuracy == 0.5
        assert result.total_samples == 4
    
    def test_evaluate_multiclass(self):
        """[FIXTURE] Multi-class evaluation with 4 categories."""
        
        evaluator = ClassifierEvaluator("multiclass_classifier")
        
        predictions = [
            ("div_001", "intentional", "intentional"),
            ("div_002", "intentional", "accidental"),
            ("div_003", "accidental", "accidental"),
            ("div_004", "suspicious_unconfirmed", "suspicious_unconfirmed"),
            ("div_005", "undetermined", "intentional"),
        ]
        
        for did, true_label, pred_label in predictions:
            evaluator.add_prediction(did, true_label, pred_label)
        
        result = evaluator.evaluate()
        
        assert result.total_samples == 5
        assert result.accuracy == 0.6
        assert len(result.per_class_metrics) == 4
    
    def test_evaluation_validator_ready(self):
        """[FIXTURE] Validator detects ready evaluation."""
        
        consensus = {
            "div_001": ConsensusLabel("div_001", "intentional", "unanimous", 2, ["A", "B"], 4.0, "test", "2026-01-01"),
            "div_002": ConsensusLabel("div_002", "accidental", "unanimous", 2, ["A", "B"], 3.0, "test", "2026-01-01"),
        }
        
        predictions = {
            "div_001": "intentional",
            "div_002": "accidental",
        }
        
        is_ready, errors = EvaluationValidator.validate_evaluation_readiness(consensus, predictions)
        assert is_ready, f"Should be ready: {errors}"
    
    def test_evaluation_validator_missing_predictions(self):
        """[FIXTURE] Validator detects missing predictions."""
        
        consensus = {
            "div_001": ConsensusLabel("div_001", "intentional", "unanimous", 2, ["A", "B"], 4.0, "test", "2026-01-01"),
            "div_002": ConsensusLabel("div_002", "accidental", "unanimous", 2, ["A", "B"], 3.0, "test", "2026-01-01"),
        }
        
        predictions = {
            "div_001": "intentional",
            # Missing div_002
        }
        
        is_ready, errors = EvaluationValidator.validate_evaluation_readiness(consensus, predictions)
        assert not is_ready
        assert any("missing" in e.lower() for e in errors)


class TestInterRaterAgreement:
    """Test inter-rater agreement calculation [FIXTURE]."""
    
    def test_cohens_kappa_perfect_agreement(self):
        """[FIXTURE] Perfect agreement gives kappa=1.0."""
        
        ratings = [
            ("intentional", "intentional"),
            ("accidental", "accidental"),
            ("suspicious_unconfirmed", "suspicious_unconfirmed"),
        ]
        
        kappa = CohenKappaCalculator._compute_kappa(ratings)
        assert kappa == 1.0
    
    def test_cohens_kappa_no_agreement(self):
        """[FIXTURE] No agreement gives low kappa."""
        
        ratings = [
            ("intentional", "accidental"),
            ("accidental", "suspicious_unconfirmed"),
            ("suspicious_unconfirmed", "intentional"),
        ]
        
        kappa = CohenKappaCalculator._compute_kappa(ratings)
        assert kappa < 0.5  # Definitely not good agreement
    
    def test_cohens_kappa_with_dataset(self):
        """[FIXTURE] Calculate kappa from full dataset."""
        
        dataset = AnnotationDataset()
        
        # Create 10 unanimous pairs
        for i in range(10):
            cat = "intentional" if i % 2 == 0 else "accidental"
            label1 = AnnotationLabel(f"div_{i:03d}", "reviewer_A", cat, "test", 4)
            label2 = AnnotationLabel(f"div_{i:03d}", "reviewer_B", cat, "test", 4)
            
            record = AnnotationRecord(divergence_id=f"div_{i:03d}")
            record.add_label(label1)
            record.add_label(label2)
            dataset.add_record(record)
        
        kappa, ci_lower, ci_upper = CohenKappaCalculator.calculate_cohens_kappa(dataset)
        
        assert kappa == 1.0
        # CI should be computed since n=10 is at edge (not >= 50)
        # So CI should be None or narrow
    
    def test_inter_rater_agreement_report(self):
        """[FIXTURE] Generate agreement report."""
        
        dataset = AnnotationDataset()
        
        # 10 pairs with 80% agreement
        for i in range(10):
            cat1 = "intentional" if i % 2 == 0 else "accidental"
            cat2 = cat1 if i < 8 else ("accidental" if i % 2 == 0 else "intentional")
            
            label1 = AnnotationLabel(f"div_{i:03d}", "reviewer_A", cat1, "test", 4)
            label2 = AnnotationLabel(f"div_{i:03d}", "reviewer_B", cat2, "test", 4)
            
            record = AnnotationRecord(divergence_id=f"div_{i:03d}")
            record.add_label(label1)
            record.add_label(label2)
            dataset.add_record(record)
        
        report = InterRaterAgreementReporter.generate_report(dataset)
        
        assert report.dataset_size == 10
        assert report.num_raters == 2
        assert report.agreement_percent == 0.8
        assert report.cohens_kappa is not None
        assert len(report.limitations) > 0  # Should have limitations for small n


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
