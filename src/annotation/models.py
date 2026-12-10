"""
Annotation data models with immutable history and provenance tracking.
"""

from dataclasses import dataclass, field, asdict
from typing import Optional, List, Dict, Any
from datetime import datetime
from enum import Enum
import json
import uuid


class ReviewStatus(Enum):
    """Status of a review assignment."""
    ASSIGNED = "assigned"
    IN_PROGRESS = "in_progress"
    COMPLETED = "completed"
    FLAGGED = "flagged"


@dataclass
class AnnotationLabel:
    """Single annotation label assigned by a reviewer."""
    
    divergence_id: str
    reviewer_id: str
    category: str  # From DivergenceCategory
    rationale: str
    confidence: int  # 1-5 scale
    timestamp: str = field(default_factory=lambda: datetime.utcnow().isoformat())
    annotation_id: str = field(default_factory=lambda: str(uuid.uuid4()))
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary."""
        return asdict(self)
    
    @staticmethod
    def from_dict(data: Dict) -> 'AnnotationLabel':
        """Create from dictionary."""
        return AnnotationLabel(**data)


@dataclass
class ReviewerAssignment:
    """Assignment of divergences to a reviewer for annotation."""
    
    reviewer_id: str
    divergence_ids: List[str] = field(default_factory=list)
    assignment_id: str = field(default_factory=lambda: str(uuid.uuid4()))
    status: ReviewStatus = ReviewStatus.ASSIGNED
    created_at: str = field(default_factory=lambda: datetime.utcnow().isoformat())
    started_at: Optional[str] = None
    completed_at: Optional[str] = None
    notes: str = ""
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary."""
        data = asdict(self)
        data['status'] = self.status.value
        return data
    
    @staticmethod
    def from_dict(data: Dict) -> 'ReviewerAssignment':
        """Create from dictionary."""
        data = data.copy()
        data['status'] = ReviewStatus(data['status'])
        return ReviewerAssignment(**data)


@dataclass
class AnnotationRecord:
    """Complete annotation record for a divergence including all reviews."""
    
    divergence_id: str
    dataset_version: str = "v5"
    labels: List[AnnotationLabel] = field(default_factory=list)
    provisional_ai_assessment: Optional[Dict[str, Any]] = None
    adjudication: Optional[Dict[str, Any]] = None
    disagreement_detected: bool = False
    created_at: str = field(default_factory=lambda: datetime.utcnow().isoformat())
    updated_at: str = field(default_factory=lambda: datetime.utcnow().isoformat())
    
    def add_label(self, label: AnnotationLabel) -> None:
        """Add a label (new review) to this record."""
        self.labels.append(label)
        self.updated_at = datetime.utcnow().isoformat()
    
    def set_adjudication(self, category: str, rationale: str, adjudicator_id: str) -> None:
        """Set adjudication for disagreement."""
        self.adjudication = {
            "category": category,
            "rationale": rationale,
            "adjudicator_id": adjudicator_id,
            "timestamp": datetime.utcnow().isoformat()
        }
        self.updated_at = datetime.utcnow().isoformat()
    
    def detect_disagreement(self) -> bool:
        """Detect if reviewers disagreed."""
        if len(self.labels) < 2:
            return False
        
        categories = set(label.category for label in self.labels)
        self.disagreement_detected = len(categories) > 1
        return self.disagreement_detected
    
    def get_consensus_category(self) -> Optional[str]:
        """Get consensus category if unanimous, None otherwise."""
        if not self.labels:
            return None
        
        categories = [label.category for label in self.labels]
        if len(set(categories)) == 1:
            return categories[0]
        
        return None
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary."""
        return {
            "divergence_id": self.divergence_id,
            "dataset_version": self.dataset_version,
            "labels": [label.to_dict() for label in self.labels],
            "provisional_ai_assessment": self.provisional_ai_assessment,
            "adjudication": self.adjudication,
            "disagreement_detected": self.disagreement_detected,
            "created_at": self.created_at,
            "updated_at": self.updated_at,
        }
    
    @staticmethod
    def from_dict(data: Dict) -> 'AnnotationRecord':
        """Create from dictionary."""
        record = AnnotationRecord(
            divergence_id=data["divergence_id"],
            dataset_version=data.get("dataset_version", "v5"),
            provisional_ai_assessment=data.get("provisional_ai_assessment"),
            adjudication=data.get("adjudication"),
            disagreement_detected=data.get("disagreement_detected", False),
            created_at=data.get("created_at", datetime.utcnow().isoformat()),
            updated_at=data.get("updated_at", datetime.utcnow().isoformat()),
        )
        
        for label_data in data.get("labels", []):
            record.labels.append(AnnotationLabel.from_dict(label_data))
        
        return record


@dataclass
class AnnotationDataset:
    """Collection of annotation records with metadata."""
    
    version: str = "1.0.0"
    collection_date: str = field(default_factory=lambda: datetime.utcnow().isoformat())
    source_dataset_version: str = "v5"
    records: Dict[str, AnnotationRecord] = field(default_factory=dict)
    reviewers: List[str] = field(default_factory=list)
    assignments: List[ReviewerAssignment] = field(default_factory=list)
    
    def add_record(self, record: AnnotationRecord) -> None:
        """Add annotation record."""
        self.records[record.divergence_id] = record
    
    def add_reviewer(self, reviewer_id: str) -> None:
        """Register a reviewer."""
        if reviewer_id not in self.reviewers:
            self.reviewers.append(reviewer_id)
    
    def get_records_with_disagreement(self) -> List[AnnotationRecord]:
        """Get all records with reviewer disagreement."""
        return [
            record for record in self.records.values()
            if record.disagreement_detected
        ]
    
    def get_incomplete_records(self) -> List[AnnotationRecord]:
        """Get records that need adjudication."""
        return [
            record for record in self.records.values()
            if record.disagreement_detected and not record.adjudication
        ]
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary."""
        return {
            "version": self.version,
            "collection_date": self.collection_date,
            "source_dataset_version": self.source_dataset_version,
            "records": {did: record.to_dict() for did, record in self.records.items()},
            "reviewers": self.reviewers,
            "assignments": [asn.to_dict() for asn in self.assignments],
        }
    
    @staticmethod
    def from_dict(data: Dict) -> 'AnnotationDataset':
        """Create from dictionary."""
        dataset = AnnotationDataset(
            version=data.get("version", "1.0.0"),
            collection_date=data.get("collection_date", datetime.utcnow().isoformat()),
            source_dataset_version=data.get("source_dataset_version", "v5"),
            reviewers=data.get("reviewers", []),
        )
        
        for record_data in data.get("records", {}).values():
            record = AnnotationRecord.from_dict(record_data)
            dataset.records[record.divergence_id] = record
        
        for assignment_data in data.get("assignments", []):
            dataset.assignments.append(ReviewerAssignment.from_dict(assignment_data))
        
        return dataset
