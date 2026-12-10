"""
Classifier evaluation framework against consensus human labels.

Metrics: per-class precision/recall/F1, macro/micro averages, confusion matrix, CIs.
Handles class imbalance and multi-class classification.
"""

import csv
from pathlib import Path
from typing import Dict, List, Optional, Tuple
from dataclasses import dataclass
from collections import defaultdict
import math

from src.classification.consensus_dataset import ConsensusLabel


@dataclass
class PerClassMetrics:
    """Per-class evaluation metrics."""
    
    category: str
    true_positives: int = 0
    false_positives: int = 0
    false_negatives: int = 0
    true_negatives: int = 0
    
    @property
    def precision(self) -> Optional[float]:
        """TP / (TP + FP)"""
        denom = self.true_positives + self.false_positives
        return self.true_positives / denom if denom > 0 else None
    
    @property
    def recall(self) -> Optional[float]:
        """TP / (TP + FN)"""
        denom = self.true_positives + self.false_negatives
        return self.true_positives / denom if denom > 0 else None
    
    @property
    def f1(self) -> Optional[float]:
        """Harmonic mean of precision and recall."""
        if self.precision is None or self.recall is None:
            return None
        
        p = self.precision
        r = self.recall
        denom = p + r
        return (2 * p * r) / denom if denom > 0 else None
    
    @property
    def support(self) -> int:
        """Total positive examples (TP + FN)"""
        return self.true_positives + self.false_negatives


@dataclass
class ConfusionMatrix:
    """Multi-class confusion matrix."""
    
    categories: List[str]
    # matrix[i][j] = predicted i when true is j
    matrix: Dict[Tuple[str, str], int]  # (predicted, true) -> count
    
    def to_dict(self) -> Dict:
        """Export as dict."""
        return {
            "categories": self.categories,
            "matrix": {f"{p}_{t}": count for (p, t), count in self.matrix.items()}
        }


@dataclass
class EvaluationResult:
    """Complete classifier evaluation result."""
    
    classifier_name: str
    total_samples: int
    per_class_metrics: Dict[str, PerClassMetrics]
    confusion_matrix: ConfusionMatrix
    macro_precision: float
    macro_recall: float
    macro_f1: float
    macro_f1_ci_lower: Optional[float] = None
    macro_f1_ci_upper: Optional[float] = None
    weighted_precision: float = 0.0
    weighted_recall: float = 0.0
    weighted_f1: float = 0.0
    accuracy: float = 0.0
    evaluation_date: str = ""
    notes: str = ""
    
    def to_dict(self) -> Dict:
        """Export as dict."""
        return {
            "classifier_name": self.classifier_name,
            "total_samples": self.total_samples,
            "per_class_metrics": {
                cat: {
                    "precision": m.precision,
                    "recall": m.recall,
                    "f1": m.f1,
                    "support": m.support,
                }
                for cat, m in self.per_class_metrics.items()
            },
            "macro_metrics": {
                "precision": self.macro_precision,
                "recall": self.macro_recall,
                "f1": self.macro_f1,
                "f1_ci_lower": self.macro_f1_ci_lower,
                "f1_ci_upper": self.macro_f1_ci_upper,
            },
            "weighted_metrics": {
                "precision": self.weighted_precision,
                "recall": self.weighted_recall,
                "f1": self.weighted_f1,
            },
            "accuracy": self.accuracy,
            "evaluation_date": self.evaluation_date,
            "notes": self.notes,
        }


class ClassifierEvaluator:
    """Evaluate classifier predictions against consensus human labels."""
    
    def __init__(self, classifier_name: str = "unnamed"):
        """Initialize evaluator."""
        self.classifier_name = classifier_name
        self.true_labels: Dict[str, str] = {}
        self.predictions: Dict[str, str] = {}
        self.confidences: Dict[str, float] = {}
    
    def add_prediction(
        self,
        divergence_id: str,
        true_label: str,
        predicted_label: str,
        confidence: float = 1.0
    ) -> None:
        """Add a prediction for evaluation."""
        self.true_labels[divergence_id] = true_label
        self.predictions[divergence_id] = predicted_label
        self.confidences[divergence_id] = confidence
    
    def evaluate(self) -> EvaluationResult:
        """
        Evaluate classifier and compute metrics.
        
        Returns: EvaluationResult with per-class metrics, confusion matrix, etc.
        """
        
        if len(self.true_labels) == 0:
            raise ValueError("No predictions to evaluate")
        
        if len(self.true_labels) != len(self.predictions):
            raise ValueError("Mismatch between true labels and predictions")
        
        # Get all categories
        all_categories = sorted(set(self.true_labels.values()) | set(self.predictions.values()))
        
        # Initialize per-class metrics
        per_class_metrics = {cat: PerClassMetrics(category=cat) for cat in all_categories}
        
        # Confusion matrix
        confusion_matrix_data = defaultdict(int)
        
        # Count matches and mismatches
        correct = 0
        for divergence_id, true_label in self.true_labels.items():
            pred_label = self.predictions[divergence_id]
            
            if true_label == pred_label:
                correct += 1
                per_class_metrics[true_label].true_positives += 1
            else:
                per_class_metrics[pred_label].false_positives += 1
                per_class_metrics[true_label].false_negatives += 1
            
            # Confusion matrix: (predicted, true)
            confusion_matrix_data[(pred_label, true_label)] += 1
        
        # Build confusion matrix
        confusion_matrix = ConfusionMatrix(
            categories=all_categories,
            matrix=dict(confusion_matrix_data)
        )
        
        # Compute macro averages
        valid_metrics = [m for m in per_class_metrics.values() if m.support > 0]
        
        macro_precision = sum(m.precision or 0 for m in valid_metrics) / len(valid_metrics) if valid_metrics else 0
        macro_recall = sum(m.recall or 0 for m in valid_metrics) / len(valid_metrics) if valid_metrics else 0
        macro_f1 = sum(m.f1 or 0 for m in valid_metrics) / len(valid_metrics) if valid_metrics else 0
        
        # Compute weighted averages
        total_support = sum(m.support for m in per_class_metrics.values())
        weighted_precision = (
            sum(m.precision * m.support for m in per_class_metrics.values() if m.precision is not None) / total_support
            if total_support > 0 else 0
        )
        weighted_recall = (
            sum(m.recall * m.support for m in per_class_metrics.values() if m.recall is not None) / total_support
            if total_support > 0 else 0
        )
        weighted_f1 = (
            sum(m.f1 * m.support for m in per_class_metrics.values() if m.f1 is not None) / total_support
            if total_support > 0 else 0
        )
        
        # Accuracy
        accuracy = correct / len(self.true_labels) if len(self.true_labels) > 0 else 0
        
        # Approximate 95% CI for macro F1 (bootstrap-inspired)
        ci_lower, ci_upper = self._approximate_ci_macro_f1(macro_f1, len(self.true_labels))
        
        result = EvaluationResult(
            classifier_name=self.classifier_name,
            total_samples=len(self.true_labels),
            per_class_metrics=per_class_metrics,
            confusion_matrix=confusion_matrix,
            macro_precision=macro_precision,
            macro_recall=macro_recall,
            macro_f1=macro_f1,
            macro_f1_ci_lower=ci_lower,
            macro_f1_ci_upper=ci_upper,
            weighted_precision=weighted_precision,
            weighted_recall=weighted_recall,
            weighted_f1=weighted_f1,
            accuracy=accuracy,
            evaluation_date=__import__('datetime').datetime.utcnow().isoformat(),
        )
        
        return result
    
    @staticmethod
    def _approximate_ci_macro_f1(macro_f1: float, n: int) -> Tuple[Optional[float], Optional[float]]:
        """
        Approximate 95% confidence interval for macro F1.
        
        Uses normal approximation with standard error.
        Only valid for n >= 30 and when F1 is not at extremes (0 or 1).
        
        Returns: (ci_lower, ci_upper) or (None, None) if approximation not applicable
        """
        
        if n < 30:
            return None, None  # Too small for normal approximation
        
        if macro_f1 <= 0 or macro_f1 >= 1:
            return None, None  # Not applicable at extremes
        
        # Approximate standard error (conservative)
        se = math.sqrt(macro_f1 * (1 - macro_f1) / n)
        
        # 95% CI using z=1.96
        z = 1.96
        ci_lower = max(0, macro_f1 - z * se)
        ci_upper = min(1, macro_f1 + z * se)
        
        return ci_lower, ci_upper
    
    def export_results_to_csv(self, csv_file: Path, result: EvaluationResult) -> None:
        """Export evaluation results to CSV."""
        
        rows = []
        
        # Header row with summary
        rows.append({
            "metric": "Summary",
            "value": f"{self.classifier_name}",
            "details": f"{result.total_samples} samples"
        })
        
        rows.append({
            "metric": "Accuracy",
            "value": f"{result.accuracy:.4f}",
            "details": f"{result.accuracy * 100:.2f}%"
        })
        
        rows.append({
            "metric": "Macro Precision",
            "value": f"{result.macro_precision:.4f}",
            "details": f"{result.macro_precision * 100:.2f}%"
        })
        
        rows.append({
            "metric": "Macro Recall",
            "value": f"{result.macro_recall:.4f}",
            "details": f"{result.macro_recall * 100:.2f}%"
        })
        
        rows.append({
            "metric": "Macro F1",
            "value": f"{result.macro_f1:.4f}",
            "details": (
                f"{result.macro_f1 * 100:.2f}% "
                f"(95% CI: {result.macro_f1_ci_lower:.4f}-{result.macro_f1_ci_upper:.4f})"
                if result.macro_f1_ci_lower is not None else
                f"{result.macro_f1 * 100:.2f}%"
            )
        })
        
        # Per-class metrics
        for cat, metrics in result.per_class_metrics.items():
            rows.append({
                "metric": f"Class: {cat}",
                "value": f"P={metrics.precision:.4f} R={metrics.recall:.4f} F1={metrics.f1:.4f}",
                "details": f"support={metrics.support}"
            })
        
        with open(csv_file, "w", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(f, fieldnames=["metric", "value", "details"])
            writer.writeheader()
            writer.writerows(rows)


class EvaluationValidator:
    """Validate evaluation is ready to run against consensus."""
    
    @staticmethod
    def validate_evaluation_readiness(
        consensus_labels: Dict[str, ConsensusLabel],
        classifier_predictions: Dict[str, str]
    ) -> Tuple[bool, List[str]]:
        """
        Validate classifier is ready for evaluation.
        
        Returns: (is_ready, error_messages)
        """
        errors = []
        
        # Gate 1: Consensus exists
        if not consensus_labels:
            errors.append("No consensus labels available")
        
        # Gate 2: Predictions exist
        if not classifier_predictions:
            errors.append("No classifier predictions provided")
        
        # Gate 3: Coverage: predictions must exist for all consensus
        if consensus_labels:
            missing = set(consensus_labels.keys()) - set(classifier_predictions.keys())
            if missing:
                errors.append(f"Classifier missing predictions for {len(missing)} consensus labels")
        
        # Gate 4: No extra predictions
        if classifier_predictions:
            extra = set(classifier_predictions.keys()) - set(consensus_labels.keys())
            if extra:
                errors.append(f"Classifier has {len(extra)} predictions not in consensus")
        
        is_ready = len(errors) == 0
        return is_ready, errors
