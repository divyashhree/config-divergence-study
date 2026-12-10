"""
Inter-rater agreement calculation and statistical analysis.
"""

from typing import List, Dict, Tuple, Optional
from math import sqrt
from collections import Counter
from .models import AnnotationDataset, AnnotationRecord


class AgreementCalculator:
    """Calculate inter-rater agreement metrics."""
    
    @staticmethod
    def cohens_kappa(dataset: AnnotationDataset) -> Dict[str, float]:
        """
        Calculate Cohen's kappa for pairwise reviewers.
        
        Returns dict with kappa, 95% CI, and metadata.
        """
        # Get overlap pairs
        overlap_pairs = AgreementCalculator._get_overlap_pairs(dataset)
        
        if not overlap_pairs:
            return {
                "kappa": None,
                "ci_lower": None,
                "ci_upper": None,
                "pairs": 0,
                "note": "No overlapping reviews found",
            }
        
        # Calculate kappa for each pair
        kappas = []
        for reviewer1, reviewer2, divergence_ids in overlap_pairs:
            labels1 = []
            labels2 = []
            
            for divergence_id in divergence_ids:
                record = dataset.records.get(divergence_id)
                if not record:
                    continue
                
                label1 = next((l.category for l in record.labels if l.reviewer_id == reviewer1), None)
                label2 = next((l.category for l in record.labels if l.reviewer_id == reviewer2), None)
                
                if label1 and label2:
                    labels1.append(label1)
                    labels2.append(label2)
            
            if labels1 and labels2:
                kappa = AgreementCalculator._calculate_kappa(labels1, labels2)
                kappas.append(kappa)
        
        if not kappas:
            return {
                "kappa": None,
                "ci_lower": None,
                "ci_upper": None,
                "pairs": 0,
                "note": "Could not calculate kappa",
            }
        
        mean_kappa = sum(kappas) / len(kappas)
        
        # 95% confidence interval (simple approximation)
        if len(kappas) > 1:
            se = sqrt(sum((k - mean_kappa) ** 2 for k in kappas) / (len(kappas) - 1)) / sqrt(len(kappas))
            ci_lower = mean_kappa - 1.96 * se
            ci_upper = mean_kappa + 1.96 * se
        else:
            # Single kappa value, no CI
            se = 0
            ci_lower = mean_kappa
            ci_upper = mean_kappa
        
        return {
            "kappa": round(mean_kappa, 3),
            "ci_lower": round(ci_lower, 3),
            "ci_upper": round(ci_upper, 3),
            "pairs": len(kappas),
            "individual_kappas": [round(k, 3) for k in kappas],
            "limitations": [
                "Based on available overlapping reviews",
                "Assumes nominal categories",
                "Confidence interval is approximation",
            ]
        }
    
    @staticmethod
    def raw_agreement(dataset: AnnotationDataset) -> Dict[str, any]:
        """Calculate raw (percent) agreement between pairs."""
        overlap_pairs = AgreementCalculator._get_overlap_pairs(dataset)
        
        if not overlap_pairs:
            return {
                "raw_agreement": None,
                "pairs": 0,
                "note": "No overlapping reviews",
            }
        
        pair_agreements = []
        for reviewer1, reviewer2, divergence_ids in overlap_pairs:
            matches = 0
            total = 0
            
            for divergence_id in divergence_ids:
                record = dataset.records.get(divergence_id)
                if not record:
                    continue
                
                label1 = next((l.category for l in record.labels if l.reviewer_id == reviewer1), None)
                label2 = next((l.category for l in record.labels if l.reviewer_id == reviewer2), None)
                
                if label1 and label2:
                    if label1 == label2:
                        matches += 1
                    total += 1
            
            if total > 0:
                agreement = matches / total
                pair_agreements.append(agreement)
        
        if not pair_agreements:
            return {"raw_agreement": None, "pairs": 0}
        
        mean_agreement = sum(pair_agreements) / len(pair_agreements)
        
        return {
            "raw_agreement": round(mean_agreement, 3),
            "pairs": len(pair_agreements),
            "individual_agreements": [round(a, 3) for a in pair_agreements],
        }
    
    @staticmethod
    def _get_overlap_pairs(dataset: AnnotationDataset) -> List[Tuple[str, str, List[str]]]:
        """Get overlapping divergences for each reviewer pair."""
        # Map divergence → reviewers
        divergence_reviewers = {}
        for record in dataset.records.values():
            reviewers = set(label.reviewer_id for label in record.labels)
            if len(reviewers) > 1:
                divergence_reviewers[record.divergence_id] = list(reviewers)
        
        # Find pairs with multiple reviewers
        pairs = {}
        for divergence_id, reviewer_list in divergence_reviewers.items():
            if len(reviewer_list) >= 2:
                # Create sorted pair key
                r1, r2 = sorted(reviewer_list[:2])
                pair_key = (r1, r2)
                if pair_key not in pairs:
                    pairs[pair_key] = []
                pairs[pair_key].append(divergence_id)
        
        return [(r1, r2, divs) for (r1, r2), divs in pairs.items()]
    
    @staticmethod
    def _calculate_kappa(labels1: List[str], labels2: List[str]) -> float:
        """Calculate Cohen's kappa for two label sequences."""
        if len(labels1) != len(labels2):
            raise ValueError("Label sequences must have same length")
        
        if len(labels1) == 0:
            return 0.0
        
        # Observed agreement
        observed = sum(1 for l1, l2 in zip(labels1, labels2) if l1 == l2) / len(labels1)
        
        # Expected agreement (marginal frequencies)
        counter1 = Counter(labels1)
        counter2 = Counter(labels2)
        n = len(labels1)
        
        expected = 0
        for category in counter1.keys() | counter2.keys():
            p1 = counter1.get(category, 0) / n
            p2 = counter2.get(category, 0) / n
            expected += p1 * p2
        
        # Cohen's kappa
        if expected == 1.0:
            return 1.0
        
        kappa = (observed - expected) / (1 - expected)
        return kappa
    
    @staticmethod
    def agreement_summary(dataset: AnnotationDataset) -> Dict:
        """Get comprehensive agreement summary."""
        total_records = len(dataset.records)
        reviewed_records = sum(1 for r in dataset.records.values() if r.labels)
        unanimous_records = sum(1 for r in dataset.records.values() if r.get_consensus_category())
        disagreement_records = sum(1 for r in dataset.records.values() if r.disagreement_detected)
        adjudicated_records = sum(1 for r in dataset.records.values() if r.adjudication)
        
        return {
            "total_records": total_records,
            "reviewed_records": reviewed_records,
            "unanimous_records": unanimous_records,
            "disagreement_records": disagreement_records,
            "adjudicated_records": adjudicated_records,
            "unadjudicated_disagreements": disagreement_records - adjudicated_records,
            "cohens_kappa": AgreementCalculator.cohens_kappa(dataset),
            "raw_agreement": AgreementCalculator.raw_agreement(dataset),
        }


class ValidationChecker:
    """Validate annotation dataset for completeness and correctness."""
    
    @staticmethod
    def validate_dataset(dataset: AnnotationDataset) -> Dict[str, List[str]]:
        """
        Validate entire annotation dataset.
        
        Returns dict with error/warning/info lists.
        """
        errors = []
        warnings = []
        info = []
        
        # Check for missing labels
        for divergence_id, record in dataset.records.items():
            if not record.labels:
                warnings.append(f"{divergence_id}: No labels")
        
        # Check for reviewer overlap violations
        divergence_reviewers = {}
        for record in dataset.records.values():
            if len(record.labels) > 1:
                reviewers = set(l.reviewer_id for l in record.labels)
                if len(reviewers) != len(record.labels):
                    errors.append(f"{record.divergence_id}: Duplicate reviewer labels")
        
        # Check for missing adjudication
        for divergence_id, record in dataset.records.items():
            if record.disagreement_detected and not record.adjudication:
                warnings.append(f"{divergence_id}: Disagreement without adjudication")
        
        # Check for incomplete rationales
        for divergence_id, record in dataset.records.items():
            for label in record.labels:
                if not label.rationale or len(label.rationale) < 10:
                    warnings.append(f"{divergence_id} ({label.reviewer_id}): Short rationale")
        
        # Check reviewer consistency
        if len(dataset.reviewers) > 0:
            info.append(f"Registered {len(dataset.reviewers)} reviewers")
        
        # Check for stale assignments
        for assignment in dataset.assignments:
            if not assignment.completed_at and assignment.started_at:
                info.append(f"Assignment {assignment.assignment_id}: In progress")
        
        return {
            "errors": errors,
            "warnings": warnings,
            "info": info,
            "valid": len(errors) == 0,
        }
