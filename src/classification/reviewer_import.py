"""
Annotation import pipeline for real reviewer submissions.

Handles validation, deduplication prevention, and immutable persistence.
"""

import csv
import json
from pathlib import Path
from typing import Dict, List, Optional, Tuple
from dataclasses import asdict
from datetime import datetime

from src.annotation.models import AnnotationLabel, AnnotationRecord, AnnotationDataset


class ReviewerSubmissionValidator:
    """Validates reviewer submissions before import."""
    
    # Required columns in reviewer CSV
    REQUIRED_COLUMNS = {
        "divergence_id",
        "reviewer_id", 
        "category",
        "confidence",
        "rationale"
    }
    
    # Valid categories matching guidelines
    VALID_CATEGORIES = {
        "intentional",
        "accidental",
        "suspicious_unconfirmed",
        "undetermined"
    }
    
    def __init__(self, known_divergence_ids: set):
        """Initialize validator with known divergence IDs."""
        self.known_divergence_ids = known_divergence_ids
        self.errors = []
        self.warnings = []
    
    def validate_submission_csv(self, csv_file: Path) -> Tuple[bool, List[str]]:
        """
        Validate reviewer CSV submission.
        
        Returns: (is_valid, error_messages)
        """
        self.errors = []
        self.warnings = []
        
        try:
            with open(csv_file, "r", encoding="utf-8") as f:
                reader = csv.DictReader(f)
                if not reader.fieldnames:
                    self.errors.append("CSV file is empty or malformed.")
                    return False, self.errors
                
                # Check required columns
                missing_cols = self.REQUIRED_COLUMNS - set(reader.fieldnames or [])
                if missing_cols:
                    self.errors.append(f"Missing required columns: {missing_cols}")
                    return False, self.errors
                
                # Validate rows
                for row_num, row in enumerate(reader, start=2):  # start=2 (1 header + 1 first data)
                    self._validate_row(row, row_num)
        
        except Exception as e:
            self.errors.append(f"Failed to read CSV: {e}")
            return False, self.errors
        
        is_valid = len(self.errors) == 0
        return is_valid, self.errors + self.warnings
    
    def _validate_row(self, row: Dict, row_num: int) -> None:
        """Validate individual row."""
        
        # divergence_id check
        did = row.get("divergence_id", "").strip()
        if not did:
            self.errors.append(f"Row {row_num}: divergence_id is empty.")
            return
        
        if did not in self.known_divergence_ids:
            self.warnings.append(f"Row {row_num}: divergence_id '{did}' not in known dataset.")
        
        # reviewer_id check
        rid = row.get("reviewer_id", "").strip()
        if not rid:
            self.errors.append(f"Row {row_num}: reviewer_id is empty.")
            return
        
        # category check
        cat = row.get("category", "").strip().lower()
        if cat not in self.VALID_CATEGORIES:
            self.errors.append(
                f"Row {row_num}: invalid category '{cat}'. "
                f"Valid: {self.VALID_CATEGORIES}"
            )
        
        # confidence check (must be 1-5 integer)
        try:
            conf = int(row.get("confidence", "").strip())
            if conf < 1 or conf > 5:
                self.errors.append(f"Row {row_num}: confidence must be 1-5, got {conf}.")
        except (ValueError, AttributeError):
            self.errors.append(f"Row {row_num}: confidence must be integer 1-5.")
        
        # rationale check
        rat = row.get("rationale", "").strip()
        if not rat or len(rat) < 10:
            self.warnings.append(
                f"Row {row_num}: rationale is very short "
                f"(< 10 characters). Consider adding detail."
            )


class ReviewerSubmissionImporter:
    """Import validated reviewer submissions into annotation dataset."""
    
    def __init__(self, store_base_dir: Path):
        """Initialize importer."""
        self.store_base_dir = Path(store_base_dir)
        self.store_base_dir.mkdir(parents=True, exist_ok=True)
    
    def import_submission(
        self,
        csv_file: Path,
        reviewer_id: str,
        dataset: AnnotationDataset
    ) -> Tuple[int, List[str]]:
        """
        Import reviewer submission CSV into dataset.
        
        Returns: (num_imported, error_messages)
        """
        errors = []
        imported_count = 0
        
        try:
            with open(csv_file, "r", encoding="utf-8") as f:
                reader = csv.DictReader(f)
                for row in reader:
                    try:
                        label = self._row_to_label(row, reviewer_id)
                        self._add_label_to_dataset(label, dataset)
                        imported_count += 1
                    except ValueError as e:
                        errors.append(f"Row skipped: {e}")
        
        except Exception as e:
            errors.append(f"Failed to import: {e}")
        
        return imported_count, errors
    
    def _row_to_label(self, row: Dict, reviewer_id: str) -> AnnotationLabel:
        """Convert CSV row to AnnotationLabel."""
        
        did = row.get("divergence_id", "").strip()
        if not did:
            raise ValueError("divergence_id required")
        
        cat = row.get("category", "").strip().lower()
        if cat not in ReviewerSubmissionValidator.VALID_CATEGORIES:
            raise ValueError(f"Invalid category: {cat}")
        
        try:
            conf = int(row.get("confidence", "").strip())
            if conf < 1 or conf > 5:
                raise ValueError(f"Confidence must be 1-5, got {conf}")
        except (ValueError, AttributeError, TypeError):
            raise ValueError("Confidence must be integer 1-5")
        
        rat = row.get("rationale", "").strip()
        if not rat:
            raise ValueError("rationale required")
        
        # Ensure confidence is int
        return AnnotationLabel(
            divergence_id=did,
            reviewer_id=reviewer_id,
            category=cat,
            confidence=int(conf),
            rationale=rat,
            timestamp=datetime.utcnow().isoformat()
        )
    
    def _add_label_to_dataset(self, label: AnnotationLabel, dataset: AnnotationDataset) -> None:
        """Add label to dataset, creating record if needed."""
        
        did = label.divergence_id
        
        # Get or create record
        if did not in dataset.records:
            dataset.records[did] = AnnotationRecord(divergence_id=did)
        
        record = dataset.records[did]
        
        # Check for duplicate: same reviewer shouldn't review same divergence twice
        for existing_label in record.labels:
            if existing_label.reviewer_id == label.reviewer_id:
                raise ValueError(
                    f"Reviewer {label.reviewer_id} already reviewed divergence {did}"
                )
        
        # Add label
        record.add_label(label)
        
        # Detect disagreement
        record.detect_disagreement()
        
        # Register reviewer if new
        if label.reviewer_id not in dataset.reviewers:
            dataset.add_reviewer(label.reviewer_id)
    
    def import_from_multiple_files(
        self,
        submission_dir: Path,
        reviewer_mapping: Dict[str, Path],
        dataset: AnnotationDataset
    ) -> Tuple[int, List[str]]:
        """
        Import from multiple reviewer files.
        
        Args:
            submission_dir: Directory containing submissions
            reviewer_mapping: Dict of {reviewer_id -> csv_file_path}
            dataset: AnnotationDataset to import into
        
        Returns: (total_imported, all_errors)
        """
        total_imported = 0
        all_errors = []
        
        for reviewer_id, csv_path in reviewer_mapping.items():
            full_path = submission_dir / csv_path
            count, errors = self.import_submission(full_path, reviewer_id, dataset)
            total_imported += count
            all_errors.extend([f"{reviewer_id}: {e}" for e in errors])
        
        return total_imported, all_errors


class ReviewerSubmissionExporter:
    """Export blank worksheets for reviewers to complete."""
    
    @staticmethod
    def export_blank_worksheet(
        output_csv: Path,
        divergence_ids: List[str],
        reviewer_id: str
    ) -> None:
        """
        Export blank worksheet CSV for reviewer.
        
        Each row has: divergence_id, reviewer_id (pre-filled), category, confidence, rationale (empty).
        """
        rows = []
        for did in divergence_ids:
            rows.append({
                "divergence_id": did,
                "reviewer_id": reviewer_id,
                "category": "",  # Reviewer fills: intentional, accidental, suspicious_unconfirmed, undetermined
                "confidence": "",  # Reviewer fills: 1, 2, 3, 4, or 5
                "rationale": ""  # Reviewer fills: justification
            })
        
        with open(output_csv, "w", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(f, fieldnames=["divergence_id", "reviewer_id", "category", "confidence", "rationale"])
            writer.writeheader()
            writer.writerows(rows)
    
    @staticmethod
    def export_blank_worksheets_batch(
        output_dir: Path,
        divergence_ids: List[str],
        reviewer_ids: List[str]
    ) -> None:
        """Export blank worksheets for multiple reviewers."""
        output_dir.mkdir(parents=True, exist_ok=True)
        
        for reviewer_id in reviewer_ids:
            output_file = output_dir / f"reviewer_{reviewer_id}_worksheet.csv"
            ReviewerSubmissionExporter.export_blank_worksheet(
                output_file, divergence_ids, reviewer_id
            )
