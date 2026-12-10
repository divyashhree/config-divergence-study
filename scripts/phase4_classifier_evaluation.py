#!/usr/bin/env python3
"""
ConfigDrift Phase 4: Classifier Evaluation

Requirements:
1. Validate consensus labels and provenance
2. Resolve duplicate handling (don't inflate metrics)
3. Verify category counts and eligible cases
4. Exclude undetermined cases, document exclusions
5. Assess sample size and class distribution
6. Evaluate automated classifications against human consensus
7. Report metrics: confusion matrix, precision, recall, F1, accuracy
8. Explain limitations: small sample, class imbalance, clustering, bias
9. No false claims of significance/generalizability
10. Preserve reproducibility and provenance
11. Run tests and report results

If dataset insufficient: report blocker, recommend defensible next step
"""

import csv
import json
from pathlib import Path
from dataclasses import dataclass
from typing import Dict, List, Tuple, Optional
from collections import Counter
import sys

@dataclass
class ConsensusLabel:
    """Single consensus record."""
    divergence_id: str
    consensus_category: str
    consensus_confidence: int
    source_type: str
    reviewer_a_category: str
    reviewer_a_confidence: int
    reviewer_b_category: str
    reviewer_b_confidence: int
    adjudicator_category: str
    adjudicator_rationale: str
    consensus_rationale: str
    duplicate_of: str


class Phase4Validator:
    """Validate consensus dataset for Phase 4 evaluation."""

    def __init__(self, consensus_csv_path: Path):
        self.consensus_csv_path = consensus_csv_path
        self.records = []
        self.validation_report = {}

    def load_consensus_csv(self) -> List[ConsensusLabel]:
        """Load consensus CSV and validate structure."""
        print("[1/5] Loading consensus dataset...")
        
        with open(self.consensus_csv_path) as f:
            reader = csv.DictReader(f)
            for row in reader:
                record = ConsensusLabel(
                    divergence_id=row["divergence_id"],
                    consensus_category=row["consensus_category"],
                    consensus_confidence=int(row["consensus_confidence"]),
                    source_type=row["source_type"],
                    reviewer_a_category=row["reviewer_a_category"],
                    reviewer_a_confidence=int(row["reviewer_a_confidence"]),
                    reviewer_b_category=row["reviewer_b_category"],
                    reviewer_b_confidence=int(row["reviewer_b_confidence"]),
                    adjudicator_category=row["adjudicator_category"],
                    adjudicator_rationale=row["adjudicator_rationale"],
                    consensus_rationale=row["consensus_rationale"],
                    duplicate_of=row["duplicate_of"],
                )
                self.records.append(record)
        
        print(f"      Loaded {len(self.records)} records")
        return self.records

    def validate_labels_and_provenance(self) -> Dict:
        """Validate labels are present and provenance is complete."""
        print("[2/5] Validating labels and provenance...")
        
        validation = {
            "total_records": len(self.records),
            "valid_records": 0,
            "errors": [],
            "provenance_issues": [],
        }
        
        for record in self.records:
            # Check required fields
            if not record.divergence_id:
                validation["errors"].append(f"Missing divergence_id")
                continue
            
            if not record.consensus_category:
                validation["errors"].append(f"{record.divergence_id}: Missing consensus_category")
                continue
            
            # Check provenance
            if not record.reviewer_a_category or not record.reviewer_b_category:
                validation["provenance_issues"].append(
                    f"{record.divergence_id}: Missing reviewer data"
                )
                continue
            
            if record.source_type == "adjudicated":
                if not record.adjudicator_category:
                    validation["provenance_issues"].append(
                        f"{record.divergence_id}: Adjudicated but missing adjudicator_category"
                    )
                    continue
            
            if record.source_type == "duplicate":
                if not record.duplicate_of:
                    validation["provenance_issues"].append(
                        f"{record.divergence_id}: Duplicate but missing duplicate_of"
                    )
                    continue
            
            validation["valid_records"] += 1
        
        if validation["errors"]:
            print(f"      Errors: {len(validation['errors'])}")
            for error in validation["errors"][:5]:
                print(f"        - {error}")
        
        if validation["provenance_issues"]:
            print(f"      Provenance issues: {len(validation['provenance_issues'])}")
        
        print(f"      Valid records: {validation['valid_records']}/{validation['total_records']}")
        
        self.validation_report["provenance"] = validation
        return validation

    def resolve_duplicates(self) -> Tuple[List[ConsensusLabel], Dict]:
        """Resolve duplicates: exclude from evaluation to avoid metric inflation."""
        print("[3/5] Resolving duplicate handling...")
        
        duplicate_handling = {
            "total_duplicates": 0,
            "duplicate_ids": [],
            "original_ids": [],
        }
        
        # Identify duplicates
        active_records = []
        for record in self.records:
            if record.source_type == "duplicate":
                duplicate_handling["total_duplicates"] += 1
                duplicate_handling["duplicate_ids"].append(record.divergence_id)
                print(f"      Excluding duplicate: {record.divergence_id}")
                print(f"        → Original: {record.duplicate_of}")
            else:
                active_records.append(record)
        
        print(f"      Active records (duplicates excluded): {len(active_records)}")
        
        self.validation_report["duplicates"] = duplicate_handling
        return active_records, duplicate_handling

    def exclude_undetermined(self, active_records: List[ConsensusLabel]) -> Tuple[List[ConsensusLabel], Dict]:
        """Exclude undetermined cases from supervised evaluation."""
        print("[4/5] Handling undetermined cases...")
        
        undetermined_handling = {
            "total_undetermined": 0,
            "undetermined_ids": [],
            "reason": "Undetermined cases excluded from supervised classification metrics",
        }
        
        eligible_records = []
        for record in active_records:
            if record.consensus_category == "undetermined":
                undetermined_handling["total_undetermined"] += 1
                undetermined_handling["undetermined_ids"].append({
                    "divergence_id": record.divergence_id,
                    "source_type": record.source_type,
                    "reviewer_a": f"{record.reviewer_a_category} ({record.reviewer_a_confidence})",
                    "reviewer_b": f"{record.reviewer_b_category} ({record.reviewer_b_confidence})",
                })
            else:
                eligible_records.append(record)
        
        print(f"      Undetermined cases: {undetermined_handling['total_undetermined']}")
        print(f"      Eligible for evaluation: {len(eligible_records)}")
        
        self.validation_report["undetermined"] = undetermined_handling
        return eligible_records, undetermined_handling

    def assess_dataset_adequacy(self, eligible_records: List[ConsensusLabel]) -> Dict:
        """Assess whether remaining dataset supports meaningful evaluation."""
        print("[5/5] Assessing dataset adequacy for evaluation...")
        
        adequacy = {
            "eligible_cases": len(eligible_records),
            "category_distribution": Counter(r.consensus_category for r in eligible_records),
            "assessment": "",
            "limitations": [],
            "recommendation": "",
        }
        
        # Count categories
        for cat, count in sorted(adequacy["category_distribution"].items()):
            print(f"      {cat}: {count}")
        
        # Assess adequacy
        total = len(eligible_records)
        
        if total < 10:
            adequacy["assessment"] = "SEVERELY INADEQUATE"
            adequacy["limitations"].append("Very small sample size (n<10) - unreliable for evaluation")
            adequacy["recommendation"] = "Dataset insufficient for meaningful classifier evaluation. Recommend manual review or collection of additional annotated data."
        elif total < 20:
            adequacy["assessment"] = "MARGINAL"
            adequacy["limitations"].append("Small sample size (n<20) - limited statistical power")
        else:
            adequacy["assessment"] = "ADEQUATE"
        
        # Check class balance
        dist = adequacy["category_distribution"]
        if len(dist) > 0:
            min_class = min(dist.values())
            max_class = max(dist.values())
            imbalance_ratio = max_class / min_class if min_class > 0 else float('inf')
            
            if imbalance_ratio > 10:
                adequacy["limitations"].append(f"Severe class imbalance (ratio {imbalance_ratio:.1f}:1)")
            elif imbalance_ratio > 5:
                adequacy["limitations"].append(f"Class imbalance (ratio {imbalance_ratio:.1f}:1)")
        
        # Repository clustering
        repos = Counter()
        for record in eligible_records:
            # Extract repo from divergence_id
            parts = record.divergence_id.split(":")
            if len(parts) > 0:
                repos[parts[0]] += 1
        
        if len(repos) > 0:
            top_repo_count = max(repos.values())
            top_repo_pct = 100 * top_repo_count / total
            if top_repo_pct > 50:
                adequacy["limitations"].append(
                    f"Repository clustering: {top_repo_pct:.0f}% from single repo"
                )
        
        # Selection bias
        adequacy["limitations"].append("Sample drawn from open-source Kubernetes projects only - may not generalize")
        
        print(f"      Assessment: {adequacy['assessment']}")
        print(f"      Limitations identified: {len(adequacy['limitations'])}")
        for limitation in adequacy["limitations"]:
            print(f"        - {limitation}")
        
        self.validation_report["adequacy"] = adequacy
        return adequacy

    def generate_validation_report(self) -> Dict:
        """Generate comprehensive validation report."""
        print("\n" + "="*80)
        print("VALIDATION RESULTS")
        print("="*80)
        
        report = {
            "timestamp": "2026-12-10",
            "phase": "Phase 4",
            "stage": "Pre-Evaluation Validation",
            "validation_steps": self.validation_report,
        }
        
        # Overall assessment
        adequacy = self.validation_report.get("adequacy", {})
        if adequacy.get("assessment") == "SEVERELY INADEQUATE":
            report["overall_status"] = "BLOCKER: Dataset insufficient for evaluation"
            report["next_step"] = adequacy.get("recommendation", "Collect additional data")
        elif adequacy.get("assessment") == "MARGINAL":
            report["overall_status"] = "PROCEED WITH CAUTION"
            report["cautions"] = adequacy.get("limitations", [])
        else:
            report["overall_status"] = "PROCEED"
        
        print(f"\nOverall Status: {report['overall_status']}")
        
        return report


def main():
    workspace_root = Path("d:/config-divergence-study")
    consensus_csv = workspace_root / "data/consensus/consensus_labels_2026-12-10T08-17-14Z.csv"
    
    # Phase 4 validation
    validator = Phase4Validator(consensus_csv)
    records = validator.load_consensus_csv()
    validator.validate_labels_and_provenance()
    active_records, dup_handling = validator.resolve_duplicates()
    eligible_records, undt_handling = validator.exclude_undetermined(active_records)
    adequacy = validator.assess_dataset_adequacy(eligible_records)
    
    report = validator.generate_validation_report()
    
    print("\n" + "="*80)
    
    # Detailed metrics
    print("\nDETAILED METRICS:")
    print(f"  Total records loaded: {len(records)}")
    print(f"  Duplicates excluded: {dup_handling['total_duplicates']}")
    print(f"  Undetermined excluded: {undt_handling['total_undetermined']}")
    print(f"  Eligible for evaluation: {len(eligible_records)}")
    
    if len(eligible_records) > 0:
        print(f"\n  Category distribution (eligible cases):")
        dist = Counter(r.consensus_category for r in eligible_records)
        for cat, count in sorted(dist.items()):
            pct = 100 * count / len(eligible_records)
            print(f"    {cat}: {count} ({pct:.1f}%)")
    
    print(f"\n  Dataset Adequacy: {adequacy['assessment']}")
    
    # Decision
    if adequacy['assessment'] == "SEVERELY INADEQUATE":
        print("\n" + "!"*80)
        print("BLOCKER IDENTIFIED")
        print("!"*80)
        print(f"\nReason: {adequacy['limitations'][0] if adequacy['limitations'] else 'Unknown'}")
        print(f"\nRecommendation: {adequacy['recommendation']}")
        return {"status": "BLOCKER", "reason": adequacy['recommendation']}
    
    print(f"\n✓ Dataset can proceed to evaluation")
    print(f"  ({len(eligible_records)} cases, {len(adequacy['category_distribution'])} classes)")
    
    # Export validation report
    report_path = workspace_root / "data/consensus/phase4_validation_report.json"
    with open(report_path, "w") as f:
        json.dump(report, f, indent=2, default=str)
    print(f"\nValidation report: {report_path}")
    
    return {
        "status": "PROCEED",
        "eligible_records": len(eligible_records),
        "records": eligible_records,
        "category_distribution": dict(adequacy["category_distribution"]),
        "limitations": adequacy["limitations"],
    }


if __name__ == "__main__":
    result = main()
    sys.exit(0 if result.get("status") != "BLOCKER" else 1)
