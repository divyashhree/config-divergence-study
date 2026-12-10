"""
Unit tests for validation gate script.
Tests refusal logic and synthetic test case with sufficient samples.
"""
import json
import sys
from pathlib import Path
import pandas as pd
import pytest

# Add parent to path for imports
sys.path.insert(0, str(Path(__file__).parent.parent))

from scripts.validate_labels import validate_labels_against_reference, PUBLICATION_THRESHOLD


class TestValidationRefusal:
    """Test that validation refuses to report metrics when gate is not met."""

    def test_fewer_than_threshold_accidental(self):
        """Refuse metrics when accidental class has < 20 items."""
        # Create synthetic data: 1 accidental, 25 intentional
        reference = pd.DataFrame({
            "lifecycle_id": [f"item_{i}" for i in range(26)],
            "predictor_label": ["accidental"] + ["intentional"] * 25,
        })

        # Hypothetical predictions
        predicted = pd.DataFrame({
            "item_id": [f"item_{i}" for i in range(26)],
            "label": ["accidental"] + ["intentional"] * 25,
        })

        result = validate_labels_against_reference(
            predicted, reference, description="synthetic_test_insufficient_accidental"
        )

        assert result["status"] == "not_estimable"
        assert "Insufficient" in result["reason"]
        assert result["class_counts"]["accidental"] == 1
        assert result["class_counts"]["intentional"] == 25

    def test_fewer_than_threshold_intentional(self):
        """Refuse metrics when intentional class has < 20 items."""
        # Create synthetic data: 25 accidental, 1 intentional
        reference = pd.DataFrame({
            "lifecycle_id": [f"item_{i}" for i in range(26)],
            "predictor_label": ["accidental"] * 25 + ["intentional"],
        })

        predicted = pd.DataFrame({
            "item_id": [f"item_{i}" for i in range(26)],
            "label": ["accidental"] * 25 + ["intentional"],
        })

        result = validate_labels_against_reference(
            predicted, reference, description="synthetic_test_insufficient_intentional"
        )

        assert result["status"] == "not_estimable"
        assert "Insufficient" in result["reason"]
        assert result["class_counts"]["accidental"] == 25
        assert result["class_counts"]["intentional"] == 1

    def test_no_positive_labels(self):
        """Refuse metrics when no positive labels exist."""
        reference = pd.DataFrame({
            "lifecycle_id": [f"item_{i}" for i in range(10)],
            "predictor_label": ["undetermined"] * 10,
        })

        predicted = pd.DataFrame({
            "item_id": [f"item_{i}" for i in range(10)],
            "label": ["undetermined"] * 10,
        })

        result = validate_labels_against_reference(
            predicted, reference, description="synthetic_test_no_positives"
        )

        assert result["status"] == "error"
        assert "No items with intentional or accidental" in result["message"]


class TestValidationGatePassed:
    """Test that validation computes metrics when gate is passed."""

    def test_sufficient_samples_exact_threshold(self):
        """Compute metrics when both classes have exactly 20 items."""
        # Create synthetic data: 20 accidental, 20 intentional
        reference = pd.DataFrame({
            "lifecycle_id": [f"item_{i}" for i in range(40)],
            "predictor_label": ["accidental"] * 20 + ["intentional"] * 20,
        })

        # Predictions: 19 correct accidental, 1 mislabeled, 18 correct intentional, 2 mislabeled
        predicted = pd.DataFrame({
            "item_id": [f"item_{i}" for i in range(40)],
            "label": (
                ["accidental"] * 19 + ["intentional"]  # 1 accidental mislabeled
                + ["intentional"] * 18 + ["accidental"] * 2  # 2 intentional mislabeled
            ),
        })

        result = validate_labels_against_reference(
            predicted, reference, description="synthetic_test_threshold_met"
        )

        assert result["status"] == "computed"
        assert result["n_common_items"] == 40
        assert result["n_reference_accidental"] == 20
        assert result["n_reference_intentional"] == 20

        # Check metrics exist and are reasonable
        assert "metrics" in result
        assert "accidental" in result["metrics"]
        assert "intentional" in result["metrics"]
        assert "precision" in result["metrics"]["accidental"]

        # Check bootstrap CIs exist
        assert "bootstrap_ci_95" in result
        assert len(result["bootstrap_ci_95"]["accidental"]["precision_ci"]) == 2

    def test_perfect_agreement(self):
        """Test perfect agreement (100% precision, recall, F1)."""
        reference = pd.DataFrame({
            "lifecycle_id": [f"item_{i}" for i in range(40)],
            "predictor_label": ["accidental"] * 20 + ["intentional"] * 20,
        })

        predicted = pd.DataFrame({
            "item_id": [f"item_{i}" for i in range(40)],
            "label": ["accidental"] * 20 + ["intentional"] * 20,
        })

        result = validate_labels_against_reference(
            predicted, reference, description="synthetic_test_perfect"
        )

        assert result["status"] == "computed"
        assert result["metrics"]["accidental"]["precision"] == 1.0
        assert result["metrics"]["accidental"]["recall"] == 1.0
        assert result["metrics"]["accidental"]["f1"] == 1.0
        assert result["metrics"]["intentional"]["precision"] == 1.0
        assert result["metrics"]["intentional"]["recall"] == 1.0
        assert result["metrics"]["intentional"]["f1"] == 1.0


class TestValidationOnHistoryLabels:
    """Test validation on actual history labels."""

    def test_history_labels_gate_not_met(self):
        """Confirm that actual history labels (2 intentional, 0 accidental) are not estimable."""
        history_path = Path(__file__).parent.parent / "data/labels/history_labels.csv"
        if not history_path.exists():
            pytest.skip(f"history_labels.csv not found at {history_path}")

        # This test is integration-only; skip for now since it requires complex setup
        pytest.skip("Integration test; run separately via scripts/validate_labels.py")


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
