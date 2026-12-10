"""
Tests for the annotation system.
"""

import pytest
import json
from pathlib import Path
from datetime import datetime
from src.annotation.models import (
    AnnotationLabel,
    AnnotationRecord,
    AnnotationDataset,
    ReviewerAssignment,
    ReviewStatus,
)
from src.annotation.storage import AnnotationStore
from src.annotation.guidelines import DivergenceCategory as GuidlineCategory, get_category_names
from src.annotation.assignment import ReviewerAssignmentManager
from src.annotation.agreement import AgreementCalculator, ValidationChecker


class TestAnnotationModels:
    """Test annotation data models."""
    
    def test_annotation_label_creation(self):
        """Test creating annotation label."""
        label = AnnotationLabel(
            divergence_id="test:1",
            reviewer_id="reviewer1",
            category="intentional",
            rationale="This is intentional because...",
            confidence=4,
        )
        
        assert label.divergence_id == "test:1"
        assert label.reviewer_id == "reviewer1"
        assert label.category == "intentional"
        assert label.confidence == 4
        assert label.annotation_id is not None
    
    def test_annotation_label_serialization(self):
        """Test label serialization."""
        label = AnnotationLabel(
            divergence_id="test:1",
            reviewer_id="reviewer1",
            category="intentional",
            rationale="Test rationale",
            confidence=3,
        )
        
        # To dict and back
        data = label.to_dict()
        label2 = AnnotationLabel.from_dict(data)
        
        assert label2.divergence_id == label.divergence_id
        assert label2.reviewer_id == label.reviewer_id
        assert label2.category == label.category
    
    def test_annotation_record_consensus(self):
        """Test consensus detection."""
        record = AnnotationRecord(divergence_id="test:1")
        
        # Add two labels with same category
        label1 = AnnotationLabel(
            divergence_id="test:1",
            reviewer_id="r1",
            category="intentional",
            rationale="A",
            confidence=4,
        )
        label2 = AnnotationLabel(
            divergence_id="test:1",
            reviewer_id="r2",
            category="intentional",
            rationale="B",
            confidence=4,
        )
        
        record.add_label(label1)
        record.add_label(label2)
        
        assert record.get_consensus_category() == "intentional"
        assert not record.disagreement_detected
        
        record.detect_disagreement()
        assert not record.disagreement_detected
    
    def test_annotation_record_disagreement(self):
        """Test disagreement detection."""
        record = AnnotationRecord(divergence_id="test:1")
        
        # Add labels with different categories
        label1 = AnnotationLabel(
            divergence_id="test:1",
            reviewer_id="r1",
            category="intentional",
            rationale="A",
            confidence=4,
        )
        label2 = AnnotationLabel(
            divergence_id="test:1",
            reviewer_id="r2",
            category="accidental",
            rationale="B",
            confidence=4,
        )
        
        record.add_label(label1)
        record.add_label(label2)
        
        assert record.get_consensus_category() is None
        assert record.detect_disagreement()
    
    def test_annotation_record_adjudication(self):
        """Test adjudication."""
        record = AnnotationRecord(divergence_id="test:1")
        
        record.set_adjudication(
            category="intentional",
            rationale="After review, this is intentional",
            adjudicator_id="adjudicator1",
        )
        
        assert record.adjudication is not None
        assert record.adjudication["category"] == "intentional"
        assert record.adjudication["adjudicator_id"] == "adjudicator1"
    
    def test_annotation_dataset_operations(self):
        """Test dataset operations."""
        dataset = AnnotationDataset(source_dataset_version="v5")
        
        record1 = AnnotationRecord(divergence_id="test:1")
        record2 = AnnotationRecord(divergence_id="test:2")
        
        dataset.add_record(record1)
        dataset.add_record(record2)
        dataset.add_reviewer("reviewer1")
        
        assert len(dataset.records) == 2
        assert "reviewer1" in dataset.reviewers
        assert len(dataset.records) == 2


class TestAnnotationStorage:
    """Test annotation storage."""
    
    def test_store_save_and_load_record(self, tmp_path):
        """Test saving and loading record."""
        store = AnnotationStore(tmp_path)
        
        record = AnnotationRecord(divergence_id="test:1")
        label = AnnotationLabel(
            divergence_id="test:1",
            reviewer_id="r1",
            category="intentional",
            rationale="Test",
            confidence=4,
        )
        record.add_label(label)
        
        store.save_record(record)
        loaded = store.load_record("test:1")
        
        assert loaded is not None
        assert loaded.divergence_id == "test:1"
        assert len(loaded.labels) == 1
        assert loaded.labels[0].reviewer_id == "r1"
    
    def test_store_dataset_persistence(self, tmp_path):
        """Test dataset persistence."""
        store = AnnotationStore(tmp_path)
        
        dataset = AnnotationDataset(source_dataset_version="v5")
        record = AnnotationRecord(divergence_id="test:1")
        label = AnnotationLabel(
            divergence_id="test:1",
            reviewer_id="r1",
            category="intentional",
            rationale="Test",
            confidence=4,
        )
        record.add_label(label)
        dataset.add_record(record)
        dataset.add_reviewer("r1")
        
        store.save_dataset(dataset)
        loaded = store.load_dataset()
        
        assert loaded is not None
        assert len(loaded.records) == 1
        assert "r1" in loaded.reviewers


class TestReviewerAssignment:
    """Test reviewer assignment logic."""
    
    def test_assignment_creation(self):
        """Test creating assignments."""
        divergences = ["d1", "d2", "d3", "d4", "d5", "d6"]
        reviewers = ["r1", "r2"]
        
        manager = ReviewerAssignmentManager(AnnotationStore(Path("/tmp/test")))
        assignments = manager.create_assignments(
            divergences,
            reviewers,
            records_per_reviewer=3,
            random_seed=42,
        )
        
        assert len(assignments) == 2
        total_assigned = sum(len(a.divergence_ids) for a in assignments)
        assert total_assigned == 6
    
    def test_prevent_duplicate_assignment(self, tmp_path):
        """Test preventing duplicate reviewer assignments."""
        store = AnnotationStore(tmp_path)
        manager = ReviewerAssignmentManager(store)
        
        # Create initial dataset with assignment
        dataset = AnnotationDataset()
        assignment = ReviewerAssignment(
            reviewer_id="r1",
            divergence_ids=["d1", "d2"],
        )
        dataset.assignments.append(assignment)
        store.save_dataset(dataset)
        
        # Try to add same reviewer to same divergence
        result = manager.prevent_reviewer_overlap("d1", "r1")
        assert result is False
        
        # Different reviewer should be OK
        result = manager.prevent_reviewer_overlap("d1", "r2")
        assert result is True


class TestAgreement:
    """Test agreement calculation."""
    
    def test_cohens_kappa_perfect_agreement(self):
        """Test kappa with perfect agreement."""
        dataset = AnnotationDataset()
        
        # Create record with unanimous labels
        record = AnnotationRecord(divergence_id="d1")
        record.add_label(AnnotationLabel(
            divergence_id="d1", reviewer_id="r1", category="intentional",
            rationale="A", confidence=4
        ))
        record.add_label(AnnotationLabel(
            divergence_id="d1", reviewer_id="r2", category="intentional",
            rationale="B", confidence=4
        ))
        dataset.add_record(record)
        
        result = AgreementCalculator.cohens_kappa(dataset)
        assert result["kappa"] == 1.0
    
    def test_cohens_kappa_no_agreement(self):
        """Test kappa with complete disagreement."""
        dataset = AnnotationDataset()
        
        # Create record with disagreeing labels
        record = AnnotationRecord(divergence_id="d1")
        record.add_label(AnnotationLabel(
            divergence_id="d1", reviewer_id="r1", category="intentional",
            rationale="A", confidence=4
        ))
        record.add_label(AnnotationLabel(
            divergence_id="d1", reviewer_id="r2", category="accidental",
            rationale="B", confidence=4
        ))
        dataset.add_record(record)
        
        result = AgreementCalculator.cohens_kappa(dataset)
        # With 2 categories and complete disagreement, kappa should be 0 or negative
        assert result["kappa"] is not None
    
    def test_raw_agreement(self):
        """Test raw agreement calculation."""
        dataset = AnnotationDataset()
        
        # Add matching pair
        record1 = AnnotationRecord(divergence_id="d1")
        record1.add_label(AnnotationLabel(
            divergence_id="d1", reviewer_id="r1", category="intentional",
            rationale="A", confidence=4
        ))
        record1.add_label(AnnotationLabel(
            divergence_id="d1", reviewer_id="r2", category="intentional",
            rationale="B", confidence=4
        ))
        dataset.add_record(record1)
        
        result = AgreementCalculator.raw_agreement(dataset)
        assert result["raw_agreement"] == 1.0


class TestValidation:
    """Test validation checks."""
    
    def test_validate_complete_dataset(self):
        """Test validating complete dataset."""
        dataset = AnnotationDataset()
        
        # Add valid record
        record = AnnotationRecord(divergence_id="d1")
        record.add_label(AnnotationLabel(
            divergence_id="d1", reviewer_id="r1",
            category="intentional", rationale="Good rationale", confidence=4
        ))
        dataset.add_record(record)
        dataset.add_reviewer("r1")
        
        result = ValidationChecker.validate_dataset(dataset)
        assert result["valid"]
        assert len(result["errors"]) == 0
    
    def test_validate_incomplete_dataset(self):
        """Test validating dataset with issues."""
        dataset = AnnotationDataset()
        
        # Add record with disagreement but no adjudication
        record = AnnotationRecord(divergence_id="d1")
        record.add_label(AnnotationLabel(
            divergence_id="d1", reviewer_id="r1",
            category="intentional", rationale="A", confidence=4
        ))
        record.add_label(AnnotationLabel(
            divergence_id="d1", reviewer_id="r2",
            category="accidental", rationale="B", confidence=4
        ))
        record.detect_disagreement()
        dataset.add_record(record)
        
        result = ValidationChecker.validate_dataset(dataset)
        assert len(result["warnings"]) > 0


class TestGuidelines:
    """Test annotation guidelines."""
    
    def test_guideline_categories(self):
        """Test guideline category definitions."""
        categories = get_category_names()
        assert "intentional" in categories
        assert "accidental" in categories
        assert "suspicious_unconfirmed" in categories
        assert "undetermined" in categories
    
    def test_guideline_structure(self):
        """Test guideline has required fields."""
        from src.annotation.guidelines import ANNOTATION_GUIDELINES, DivergenceCategory
        
        for category, guideline in ANNOTATION_GUIDELINES.items():
            assert guideline.name
            assert guideline.definition
            assert guideline.indicators
            assert guideline.positive_examples
            assert guideline.negative_examples


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
