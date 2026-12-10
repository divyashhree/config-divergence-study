"""
Persistent annotation storage with immutable history.
"""

import json
import csv
from pathlib import Path
from typing import Dict, List, Optional
from datetime import datetime
from .models import AnnotationRecord, AnnotationDataset, AnnotationLabel, ReviewerAssignment


class AnnotationStore:
    """Manages persistent annotation storage with version control and history."""
    
    def __init__(self, base_dir: Path):
        """Initialize annotation store."""
        self.base_dir = Path(base_dir)
        self.base_dir.mkdir(parents=True, exist_ok=True)
        
        # Create subdirectories
        self.records_dir = self.base_dir / "records"
        self.records_dir.mkdir(exist_ok=True)
        
        self.history_dir = self.base_dir / "history"
        self.history_dir.mkdir(exist_ok=True)
        
        self.exports_dir = self.base_dir / "exports"
        self.exports_dir.mkdir(exist_ok=True)
        
        self.dataset_file = self.base_dir / "annotation_dataset.json"
        self.index_file = self.base_dir / "index.json"
    
    def save_record(self, record: AnnotationRecord) -> None:
        """Save annotation record with history."""
        divergence_id = record.divergence_id
        # Sanitize divergence_id for use in filename (remove colons)
        safe_id = divergence_id.replace(":", "_")
        
        # Save to individual file
        record_file = self.records_dir / f"{safe_id}.json"
        with open(record_file, "w", encoding="utf-8") as f:
            json.dump(record.to_dict(), f, indent=2)
        
        # Keep immutable history copy (use UTC ISO format without colons)
        from datetime import datetime as dt
        timestamp = dt.utcnow().isoformat().replace(":", "-")
        history_file = self.history_dir / f"{safe_id}_{timestamp}.json"
        with open(history_file, "w", encoding="utf-8") as f:
            json.dump(record.to_dict(), f, indent=2)
    
    def load_record(self, divergence_id: str) -> Optional[AnnotationRecord]:
        """Load annotation record."""
        safe_id = divergence_id.replace(":", "_")
        record_file = self.records_dir / f"{safe_id}.json"
        if not record_file.exists():
            return None
        
        with open(record_file, "r", encoding="utf-8") as f:
            data = json.load(f)
        
        return AnnotationRecord.from_dict(data)
    
    def save_dataset(self, dataset: AnnotationDataset) -> None:
        """Save complete annotation dataset."""
        with open(self.dataset_file, "w", encoding="utf-8") as f:
            json.dump(dataset.to_dict(), f, indent=2)
        
        # Keep timestamped backup (use timestamp safe for Windows)
        from datetime import datetime as dt
        timestamp = dt.utcnow().isoformat().replace(":", "-")
        backup_file = self.exports_dir / f"dataset_backup_{timestamp}.json"
        with open(backup_file, "w", encoding="utf-8") as f:
            json.dump(dataset.to_dict(), f, indent=2)
    
    def load_dataset(self) -> Optional[AnnotationDataset]:
        """Load complete annotation dataset."""
        if not self.dataset_file.exists():
            return None
        
        with open(self.dataset_file, "r", encoding="utf-8") as f:
            data = json.load(f)
        
        return AnnotationDataset.from_dict(data)
    
    def export_to_csv(self, csv_file: Path) -> None:
        """Export annotation dataset to CSV."""
        dataset = self.load_dataset()
        if not dataset:
            return
        
        rows = []
        for divergence_id, record in dataset.records.items():
            for label in record.labels:
                row = {
                    "divergence_id": divergence_id,
                    "reviewer_id": label.reviewer_id,
                    "category": label.category,
                    "confidence": label.confidence,
                    "rationale": label.rationale[:200],  # Truncate for CSV
                    "annotation_id": label.annotation_id,
                    "timestamp": label.timestamp,
                    "adjudication": "Yes" if record.adjudication else "No",
                }
                rows.append(row)
        
        if rows:
            with open(csv_file, "w", newline="", encoding="utf-8") as f:
                writer = csv.DictWriter(f, fieldnames=rows[0].keys())
                writer.writeheader()
                writer.writerows(rows)
    
    def export_consensus_to_csv(self, csv_file: Path) -> None:
        """Export consensus labels to CSV."""
        dataset = self.load_dataset()
        if not dataset:
            return
        
        rows = []
        for divergence_id, record in dataset.records.items():
            consensus = record.get_consensus_category()
            if consensus:
                row = {
                    "divergence_id": divergence_id,
                    "category": consensus,
                    "reviewers": len(record.labels),
                    "agreement": "unanimous",
                }
            elif record.adjudication:
                row = {
                    "divergence_id": divergence_id,
                    "category": record.adjudication.get("category"),
                    "reviewers": len(record.labels),
                    "agreement": "adjudicated",
                }
            else:
                row = {
                    "divergence_id": divergence_id,
                    "category": "DISAGREEMENT",
                    "reviewers": len(record.labels),
                    "agreement": "unresolved",
                }
            rows.append(row)
        
        if rows:
            with open(csv_file, "w", newline="", encoding="utf-8") as f:
                writer = csv.DictWriter(f, fieldnames=rows[0].keys())
                writer.writeheader()
                writer.writerows(rows)
    
    def save_index(self, index: Dict) -> None:
        """Save index file."""
        with open(self.index_file, "w", encoding="utf-8") as f:
            json.dump(index, f, indent=2)
    
    def load_index(self) -> Dict:
        """Load index file."""
        if not self.index_file.exists():
            return {}
        
        with open(self.index_file, "r", encoding="utf-8") as f:
            return json.load(f)
    
    def get_all_records(self) -> Dict[str, AnnotationRecord]:
        """Get all annotation records."""
        records = {}
        for record_file in self.records_dir.glob("*.json"):
            divergence_id = record_file.stem
            record = self.load_record(divergence_id)
            if record:
                records[divergence_id] = record
        
        return records
    
    def delete_annotation(self, divergence_id: str, annotation_id: str) -> bool:
        """Delete a specific annotation (creates new history entry)."""
        record = self.load_record(divergence_id)
        if not record:
            return False
        
        # Remove the annotation
        original_count = len(record.labels)
        record.labels = [l for l in record.labels if l.annotation_id != annotation_id]
        
        if len(record.labels) < original_count:
            self.save_record(record)
            return True
        
        return False
