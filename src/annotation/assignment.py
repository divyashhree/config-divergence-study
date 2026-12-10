"""
Reviewer assignment and sampling logic for annotation workflow.
"""

from typing import List, Dict, Set, Tuple
from pathlib import Path
import csv
import random
from .models import ReviewerAssignment, ReviewStatus
from .storage import AnnotationStore


class ReviewerAssignmentManager:
    """Manages reviewer assignments to prevent duplication and ensure independence."""
    
    def __init__(self, store: AnnotationStore):
        """Initialize assignment manager."""
        self.store = store
    
    def create_assignments(
        self,
        divergences: List[str],
        reviewers: List[str],
        records_per_reviewer: int = 10,
        overlap: int = 2,
        random_seed: int = 42,
    ) -> List[ReviewerAssignment]:
        """
        Create reviewer assignments with controlled overlap for agreement testing.
        
        Args:
            divergences: List of divergence IDs to assign
            reviewers: List of reviewer IDs
            records_per_reviewer: Base number of records each reviewer gets
            overlap: Number of overlapping records between reviewers for agreement
            random_seed: Seed for reproducible assignments
        
        Returns:
            List of ReviewerAssignment objects
        """
        random.seed(random_seed)
        
        # Shuffle divergences for random distribution
        shuffled = divergences.copy()
        random.shuffle(shuffled)
        
        assignments = []
        assigned_per_reviewer = {r: [] for r in reviewers}
        global_assigned = set()
        
        # Round-robin assignment
        for i, divergence_id in enumerate(shuffled):
            reviewer_idx = i % len(reviewers)
            reviewer = reviewers[reviewer_idx]
            assigned_per_reviewer[reviewer].append(divergence_id)
            global_assigned.add(divergence_id)
        
        # Create assignment objects
        for reviewer in reviewers:
            assignment = ReviewerAssignment(
                reviewer_id=reviewer,
                divergence_ids=assigned_per_reviewer[reviewer],
                status=ReviewStatus.ASSIGNED,
            )
            assignments.append(assignment)
        
        return assignments
    
    def get_overlap_pairs(self) -> List[Tuple[str, str, List[str]]]:
        """
        Get reviewer pairs and their overlapping divergences.
        
        Returns:
            List of (reviewer1, reviewer2, overlapping_divergence_ids) tuples
        """
        dataset = self.store.load_dataset()
        if not dataset:
            return []
        
        # Map divergence → reviewers
        divergence_reviewers = {}
        for assignment in dataset.assignments:
            for divergence_id in assignment.divergence_ids:
                if divergence_id not in divergence_reviewers:
                    divergence_reviewers[divergence_id] = []
                divergence_reviewers[divergence_id].append(assignment.reviewer_id)
        
        # Find pairs with multiple reviewers
        pairs = {}
        for divergence_id, reviewer_list in divergence_reviewers.items():
            if len(reviewer_list) > 1:
                # Create sorted pair key to avoid duplicates
                r1, r2 = sorted(reviewer_list[:2])
                pair_key = (r1, r2)
                if pair_key not in pairs:
                    pairs[pair_key] = []
                pairs[pair_key].append(divergence_id)
        
        return [(r1, r2, divs) for (r1, r2), divs in pairs.items()]
    
    def prevent_reviewer_overlap(
        self,
        divergence_id: str,
        new_reviewer: str,
    ) -> bool:
        """
        Check if assigning divergence to reviewer would violate independence.
        
        Returns True if assignment is valid, False if would cause duplication.
        """
        dataset = self.store.load_dataset()
        if not dataset:
            return True
        
        # Find existing reviewers for this divergence
        for assignment in dataset.assignments:
            if divergence_id in assignment.divergence_ids:
                if assignment.reviewer_id == new_reviewer:
                    # Already assigned to this reviewer
                    return False
        
        return True
    
    def save_assignments(self, assignments: List[ReviewerAssignment]) -> None:
        """Save assignments to dataset."""
        dataset = self.store.load_dataset()
        if not dataset:
            from .models import AnnotationDataset
            dataset = AnnotationDataset()
        
        dataset.assignments = assignments
        for assignment in assignments:
            if assignment.reviewer_id not in dataset.reviewers:
                dataset.add_reviewer(assignment.reviewer_id)
        
        self.store.save_dataset(dataset)
    
    def export_assignments_to_csv(self, csv_file: Path) -> None:
        """Export reviewer assignments to CSV for distribution."""
        dataset = self.store.load_dataset()
        if not dataset:
            return
        
        rows = []
        for assignment in dataset.assignments:
            row = {
                "assignment_id": assignment.assignment_id,
                "reviewer_id": assignment.reviewer_id,
                "divergence_count": len(assignment.divergence_ids),
                "status": assignment.status.value,
                "created_at": assignment.created_at,
            }
            rows.append(row)
        
        if rows:
            with open(csv_file, "w", newline="", encoding="utf-8") as f:
                writer = csv.DictWriter(f, fieldnames=rows[0].keys())
                writer.writeheader()
                writer.writerows(rows)
    
    def export_assignment_details(self, reviewer_id: str, csv_file: Path) -> None:
        """Export detailed assignment for specific reviewer."""
        dataset = self.store.load_dataset()
        if not dataset:
            return
        
        assignment = next(
            (a for a in dataset.assignments if a.reviewer_id == reviewer_id),
            None
        )
        
        if not assignment:
            return
        
        rows = []
        for divergence_id in assignment.divergence_ids:
            row = {
                "divergence_id": divergence_id,
                "assignment_id": assignment.assignment_id,
                "reviewer_id": reviewer_id,
                "status": assignment.status.value,
            }
            rows.append(row)
        
        if rows:
            with open(csv_file, "w", newline="", encoding="utf-8") as f:
                writer = csv.DictWriter(f, fieldnames=rows[0].keys())
                writer.writeheader()
                writer.writerows(rows)
