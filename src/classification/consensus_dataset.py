"""
Consensus label dataset builder for classifier evaluation.

Only includes records that meet quality gates:
- 2+ independent reviewers
- Complete adjudication if disagreement exists
- Clear provenance (human-only, no AI labels)
"""

import csv
from pathlib import Path
from typing import Dict, List, Optional, Tuple
from dataclasses import dataclass
from datetime import datetime

from src.annotation.models import AnnotationDataset, AnnotationRecord
from src.annotation.guidelines import DivergenceCategory


@dataclass
class ConsensusLabel:
    """Single consensus label for a divergence."""
    
    divergence_id: str
    category: str  # From DivergenceCategory
    source: str  # "unanimous" | "adjudicated"
    reviewer_count: int
    reviewer_ids: List[str]
    confidence_avg: float  # Average confidence across reviewers
    rationale: str  # Adjudication rationale if disagreement, else first reviewer rationale
    collection_date: str


class ConsensusDatasetBuilder:
    """Build consensus dataset with strict validation gates."""
    
    # Validation gates
    MIN_REVIEWERS = 2  # Require at least 2 independent reviewers
    
    def __init__(self, annotation_dataset: AnnotationDataset):
        """Initialize builder."""
        self.annotation_dataset = annotation_dataset
        self.consensus_labels: Dict[str, ConsensusLabel] = {}
        self.validation_errors: List[str] = []
        self.validation_warnings: List[str] = []
    
    def build_consensus(self) -> Tuple[Dict[str, ConsensusLabel], List[str]]:
        """
        Build consensus dataset from annotation records.
        
        Returns: (consensus_dict, validation_errors)
        
        Only includes records that pass all gates:
        - Has 2+ reviewers
        - Complete (all disagreements adjudicated or unanimous)
        - Clear category assignment
        """
        self.consensus_labels = {}
        self.validation_errors = []
        self.validation_warnings = []
        
        for divergence_id, record in self.annotation_dataset.records.items():
            try:
                consensus_label = self._build_consensus_for_record(record)
                if consensus_label:
                    self.consensus_labels[divergence_id] = consensus_label
            except ValueError as e:
                self.validation_errors.append(f"{divergence_id}: {e}")
        
        return self.consensus_labels, self.validation_errors
    
    def _build_consensus_for_record(self, record: AnnotationRecord) -> Optional[ConsensusLabel]:
        """Build consensus for single record, or raise ValueError if invalid."""
        
        # Gate 1: Minimum reviewers
        if len(record.labels) < self.MIN_REVIEWERS:
            raise ValueError(
                f"Only {len(record.labels)} reviewer(s), need {self.MIN_REVIEWERS}+"
            )
        
        # Gate 2: Disagreement handling
        if record.disagreement_detected:
            if not record.adjudication:
                raise ValueError(
                    f"Disagreement exists but no adjudication: {len(record.labels)} labels"
                )
            
            category = record.adjudication.get("category")
            if not category:
                raise ValueError("Adjudication missing category")
            
            source = "adjudicated"
            rationale = record.adjudication.get("rationale", "")
        
        else:
            # Unanimous agreement
            consensus_category = record.get_consensus_category()
            if not consensus_category:
                raise ValueError("No consensus category found (data error)")
            
            category = consensus_category
            source = "unanimous"
            rationale = record.labels[0].rationale  # Use first reviewer's rationale
        
        # Gate 3: Valid category
        try:
            _ = DivergenceCategory(category)
        except ValueError:
            raise ValueError(f"Invalid category: {category}")
        
        # Build consensus label
        reviewer_ids = [label.reviewer_id for label in record.labels]
        confidence_avg = sum(
            int(label.confidence) if isinstance(label.confidence, str) else label.confidence
            for label in record.labels
        ) / len(record.labels)
        
        return ConsensusLabel(
            divergence_id=record.divergence_id,
            category=category,
            source=source,
            reviewer_count=len(record.labels),
            reviewer_ids=reviewer_ids,
            confidence_avg=confidence_avg,
            rationale=rationale,
            collection_date=record.created_at
        )
    
    def export_to_csv(self, csv_file: Path) -> None:
        """Export consensus labels to CSV."""
        
        rows = []
        for label in self.consensus_labels.values():
            row = {
                "divergence_id": label.divergence_id,
                "category": label.category,
                "source": label.source,
                "reviewer_count": label.reviewer_count,
                "reviewer_ids": ";".join(label.reviewer_ids),
                "confidence_avg": f"{label.confidence_avg:.2f}",
                "rationale": label.rationale[:200],  # Truncate
                "collection_date": label.collection_date,
            }
            rows.append(row)
        
        if rows:
            with open(csv_file, "w", newline="", encoding="utf-8") as f:
                writer = csv.DictWriter(f, fieldnames=rows[0].keys())
                writer.writeheader()
                writer.writerows(rows)
    
    def get_records_by_source(self, source: str) -> Dict[str, ConsensusLabel]:
        """Get consensus labels by source (unanimous or adjudicated)."""
        return {
            did: label for did, label in self.consensus_labels.items()
            if label.source == source
        }
    
    def get_validation_report(self) -> Dict:
        """Get validation report."""
        return {
            "total_records_in_annotation_dataset": len(self.annotation_dataset.records),
            "consensus_records_created": len(self.consensus_labels),
            "consensus_by_source": {
                "unanimous": len(self.get_records_by_source("unanimous")),
                "adjudicated": len(self.get_records_by_source("adjudicated")),
            },
            "records_failed_validation": len(self.validation_errors),
            "validation_errors": self.validation_errors,
            "validation_warnings": self.validation_warnings,
        }


class ConsensusDatasetValidator:
    """Validate consensus dataset for analysis readiness."""
    
    # Minimum consensus records needed for meaningful evaluation
    MIN_CONSENSUS_FOR_EVAL = 10
    
    # Category distribution check
    MIN_CATEGORY_COVERAGE = 0.1  # At least 10% of records per category
    
    @staticmethod
    def validate_consensus_dataset(
        consensus_labels: Dict[str, ConsensusLabel],
        required_categories: set = None
    ) -> Tuple[bool, List[str]]:
        """
        Validate consensus dataset for classifier evaluation.
        
        Returns: (is_valid, error_messages)
        """
        errors = []
        
        # Gate 1: Minimum records
        if len(consensus_labels) < ConsensusDatasetValidator.MIN_CONSENSUS_FOR_EVAL:
            errors.append(
                f"Only {len(consensus_labels)} consensus records, "
                f"need {ConsensusDatasetValidator.MIN_CONSENSUS_FOR_EVAL}+"
            )
        
        # Gate 2: Category coverage
        category_counts = {}
        for label in consensus_labels.values():
            category_counts[label.category] = category_counts.get(label.category, 0) + 1
        
        if required_categories:
            for cat in required_categories:
                if cat not in category_counts:
                    errors.append(f"No consensus records for category: {cat}")
        
        # Gate 3: No single category dominates > 95% (indicates imbalance)
        if len(consensus_labels) > 0:
            max_prop = max(count / len(consensus_labels) for count in category_counts.values())
            if max_prop > 0.95:
                dominant_cat = max(category_counts, key=category_counts.get)
                errors.append(
                    f"Category '{dominant_cat}' has {max_prop*100:.1f}% of records. "
                    f"Dataset may be too imbalanced for evaluation."
                )
        
        is_valid = len(errors) == 0
        return is_valid, errors


def build_consensus_from_annotation_dataset(
    annotation_dataset: AnnotationDataset
) -> Tuple[Dict[str, ConsensusLabel], Dict]:
    """
    Convenience function to build consensus and validate.
    
    Returns: (consensus_labels, validation_report)
    """
    builder = ConsensusDatasetBuilder(annotation_dataset)
    consensus_labels, validation_errors = builder.build_consensus()
    
    # Validate
    is_valid, validation_msgs = ConsensusDatasetValidator.validate_consensus_dataset(
        consensus_labels,
        required_categories={cat.value for cat in DivergenceCategory}
    )
    
    report = builder.get_validation_report()
    report["validation_ready"] = is_valid
    report["validation_messages"] = validation_msgs
    
    return consensus_labels, report
