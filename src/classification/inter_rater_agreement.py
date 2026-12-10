"""
Inter-rater agreement calculation and reporting.

Implements Cohen's kappa for two-rater cases with explicit limitations.
"""

import csv
from pathlib import Path
from typing import Dict, List, Optional, Tuple
from dataclasses import dataclass
import math

from src.annotation.models import AnnotationDataset, AnnotationRecord


@dataclass
class InterRaterAgreementReport:
    """Inter-rater agreement report with limitations."""
    
    dataset_size: int  # Number of divergences rated
    num_raters: int
    rater_ids: List[str]
    agreement_percent: float  # Percent of unanimous labels
    cohens_kappa: Optional[float] = None
    kappa_ci_lower: Optional[float] = None
    kappa_ci_upper: Optional[float] = None
    
    # Category-level agreement
    category_agreement: Dict[str, float] = None
    
    # Limitations and caveats
    limitations: List[str] = None
    
    def __post_init__(self):
        if self.category_agreement is None:
            self.category_agreement = {}
        if self.limitations is None:
            self.limitations = []


class CohenKappaCalculator:
    """Calculate Cohen's kappa for two-rater agreement."""
    
    @staticmethod
    def calculate_cohens_kappa(
        annotation_dataset: AnnotationDataset,
        reviewer_pair: Optional[Tuple[str, str]] = None
    ) -> Tuple[Optional[float], Optional[float], Optional[float]]:
        """
        Calculate Cohen's kappa for a reviewer pair.
        
        Args:
            annotation_dataset: AnnotationDataset with labels
            reviewer_pair: (reviewer_id_1, reviewer_id_2) or None for first two
        
        Returns: (kappa, ci_lower, ci_upper) or (None, None, None) if not applicable
        """
        
        # Get relevant records (those with both reviewers)
        if reviewer_pair:
            reviewer_ids = set(reviewer_pair)
        else:
            # Auto-detect first two reviewers
            all_reviewers = set()
            for record in annotation_dataset.records.values():
                for label in record.labels:
                    all_reviewers.add(label.reviewer_id)
            
            if len(all_reviewers) < 2:
                return None, None, None
            
            reviewer_ids = set(sorted(all_reviewers)[:2])
        
        # Build rating matrix for selected reviewers
        ratings = []  # List of (rater1_label, rater2_label)
        
        for record in annotation_dataset.records.values():
            labels_by_rater = {label.reviewer_id: label.category for label in record.labels}
            
            # Only include if both reviewers rated
            rater1_id, rater2_id = sorted(reviewer_ids)
            if rater1_id in labels_by_rater and rater2_id in labels_by_rater:
                ratings.append((labels_by_rater[rater1_id], labels_by_rater[rater2_id]))
        
        if len(ratings) == 0:
            return None, None, None
        
        # Calculate kappa
        kappa = CohenKappaCalculator._compute_kappa(ratings)
        
        # Approximate 95% CI
        ci_lower, ci_upper = CohenKappaCalculator._approximate_ci(kappa, len(ratings))
        
        return kappa, ci_lower, ci_upper
    
    @staticmethod
    def _compute_kappa(ratings: List[Tuple[str, str]]) -> float:
        """
        Compute Cohen's kappa for a list of (rater1, rater2) ratings.
        
        kappa = (p_o - p_e) / (1 - p_e)
        
        where:
        - p_o = observed agreement (proportion of concordant pairs)
        - p_e = expected agreement (by chance)
        """
        
        if len(ratings) == 0:
            return 0.0
        
        # Observed agreement
        concordant = sum(1 for r1, r2 in ratings if r1 == r2)
        p_o = concordant / len(ratings)
        
        # Expected agreement by chance
        # Count category frequencies
        all_categories = set()
        rater1_counts = {}
        rater2_counts = {}
        
        for r1, r2 in ratings:
            all_categories.add(r1)
            all_categories.add(r2)
            rater1_counts[r1] = rater1_counts.get(r1, 0) + 1
            rater2_counts[r2] = rater2_counts.get(r2, 0) + 1
        
        n = len(ratings)
        p_e = 0.0
        for cat in all_categories:
            p_cat_r1 = rater1_counts.get(cat, 0) / n
            p_cat_r2 = rater2_counts.get(cat, 0) / n
            p_e += p_cat_r1 * p_cat_r2
        
        # Kappa
        if p_e >= 1.0:  # Edge case: all raters use single category
            return 0.0
        
        kappa = (p_o - p_e) / (1 - p_e)
        
        return max(-1.0, min(1.0, kappa))  # Clamp to [-1, 1]
    
    @staticmethod
    def _approximate_ci(kappa: float, n: int) -> Tuple[Optional[float], Optional[float]]:
        """
        Approximate 95% confidence interval for Cohen's kappa.
        
        Uses normal approximation with variance estimation.
        Only valid for n >= 50 and |kappa| < 0.95.
        
        Returns: (ci_lower, ci_upper) or (None, None) if approximation not applicable
        """
        
        if n < 50:
            return None, None  # Too small for reliable CI
        
        if abs(kappa) >= 0.95:
            return None, None  # Too close to boundary
        
        # Approximate standard error (conservative)
        se = math.sqrt((1 - kappa**2) / (n - 1))
        
        # 95% CI using z=1.96
        z = 1.96
        ci_lower = max(-1, kappa - z * se)
        ci_upper = min(1, kappa + z * se)
        
        return ci_lower, ci_upper


class InterRaterAgreementReporter:
    """Generate inter-rater agreement reports."""
    
    @staticmethod
    def generate_report(
        annotation_dataset: AnnotationDataset,
        reviewer_pair: Optional[Tuple[str, str]] = None
    ) -> InterRaterAgreementReport:
        """
        Generate inter-rater agreement report.
        
        Returns: InterRaterAgreementReport with kappa, limitations, etc.
        """
        
        # Determine reviewers
        if reviewer_pair:
            reviewer_ids = list(reviewer_pair)
        else:
            all_reviewers = set()
            for record in annotation_dataset.records.values():
                for label in record.labels:
                    all_reviewers.add(label.reviewer_id)
            reviewer_ids = sorted(list(all_reviewers)[:2])
        
        # Count records with both reviewers
        records_with_both = 0
        for record in annotation_dataset.records.values():
            labels_by_rater = {label.reviewer_id: label for label in record.labels}
            if all(rid in labels_by_rater for rid in reviewer_ids):
                records_with_both += 1
        
        # Calculate kappa
        kappa, ci_lower, ci_upper = CohenKappaCalculator.calculate_cohens_kappa(
            annotation_dataset, tuple(reviewer_ids)
        )
        
        # Calculate percent agreement
        percent_agree = None
        if kappa is not None:
            # Recalculate for percent agreement
            ratings = []
            for record in annotation_dataset.records.values():
                labels_by_rater = {label.reviewer_id: label.category for label in record.labels}
                if all(rid in labels_by_rater for rid in reviewer_ids):
                    ratings.append((labels_by_rater[reviewer_ids[0]], labels_by_rater[reviewer_ids[1]]))
            
            if len(ratings) > 0:
                agree = sum(1 for r1, r2 in ratings if r1 == r2)
                percent_agree = agree / len(ratings)
        
        # Build limitations list
        limitations = InterRaterAgreementReporter._build_limitations(
            annotation_dataset, reviewer_ids, kappa, records_with_both
        )
        
        return InterRaterAgreementReport(
            dataset_size=records_with_both,
            num_raters=len(reviewer_ids),
            rater_ids=reviewer_ids,
            agreement_percent=percent_agree or 0.0,
            cohens_kappa=kappa,
            kappa_ci_lower=ci_lower,
            kappa_ci_upper=ci_upper,
            limitations=limitations
        )
    
    @staticmethod
    def _build_limitations(
        annotation_dataset: AnnotationDataset,
        reviewer_ids: List[str],
        kappa: Optional[float],
        dataset_size: int
    ) -> List[str]:
        """Build list of limitations and caveats."""
        
        limitations = []
        
        # Limitation 1: Sample size
        if dataset_size < 50:
            limitations.append(
                f"Sample size ({dataset_size}) is small. "
                f"Confidence intervals may be unreliable. "
                f"Recommend n >= 50."
            )
        
        # Limitation 2: Confidence interval
        if kappa is not None:
            if abs(kappa) >= 0.95:
                limitations.append(
                    f"Kappa = {kappa:.3f} is at boundary of approximation. "
                    f"Confidence interval not computed."
                )
        
        # Limitation 3: Category imbalance
        category_counts = {}
        for record in annotation_dataset.records.values():
            for label in record.labels:
                if label.reviewer_id == reviewer_ids[0]:
                    cat = label.category
                    category_counts[cat] = category_counts.get(cat, 0) + 1
        
        if len(category_counts) > 0:
            max_prop = max(count / sum(category_counts.values()) for count in category_counts.values())
            if max_prop > 0.8:
                limitations.append(
                    f"Category distribution is imbalanced. "
                    f"One category has {max_prop*100:.1f}% of labels. "
                    f"Kappa sensitive to base rate."
                )
        
        # Limitation 4: Multiple comparisons (if >2 reviewers)
        all_reviewers = set()
        for record in annotation_dataset.records.values():
            for label in record.labels:
                all_reviewers.add(label.reviewer_id)
        
        if len(all_reviewers) > 2:
            limitations.append(
                f"Dataset has {len(all_reviewers)} total reviewers. "
                f"Reporting agreement for first pair only. "
                f"Multiple comparisons may inflate Type I error."
            )
        
        # Limitation 5: Normal approximation validity
        if abs(kappa or 0) >= 0.95:
            limitations.append(
                "Kappa near boundary (|k| >= 0.95). "
                "Normal approximation for CI invalid. "
                "Consider exact methods (e.g., bootstrap)."
            )
        
        return limitations
    
    @staticmethod
    def export_report_to_csv(report: InterRaterAgreementReport, csv_file: Path) -> None:
        """Export agreement report to CSV."""
        
        rows = []
        
        rows.append({
            "metric": "Dataset Size",
            "value": report.dataset_size,
            "details": f"{report.dataset_size} divergences rated by both reviewers"
        })
        
        rows.append({
            "metric": "Number of Raters",
            "value": report.num_raters,
            "details": f"Reviewers: {', '.join(report.rater_ids)}"
        })
        
        rows.append({
            "metric": "Percent Agreement",
            "value": f"{report.agreement_percent:.4f}",
            "details": f"{report.agreement_percent * 100:.2f}%"
        })
        
        if report.cohens_kappa is not None:
            if report.kappa_ci_lower is not None:
                ci_str = f" (95% CI: {report.kappa_ci_lower:.4f}-{report.kappa_ci_upper:.4f})"
            else:
                ci_str = " (CI not computed)"
            
            rows.append({
                "metric": "Cohen's Kappa",
                "value": f"{report.cohens_kappa:.4f}",
                "details": f"kappa = {report.cohens_kappa:.4f}{ci_str}"
            })
        else:
            rows.append({
                "metric": "Cohen's Kappa",
                "value": "N/A",
                "details": "Could not calculate (insufficient data or overlap)"
            })
        
        # Limitations
        for i, limitation in enumerate(report.limitations, 1):
            rows.append({
                "metric": f"Limitation {i}",
                "value": "",
                "details": limitation
            })
        
        with open(csv_file, "w", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(f, fieldnames=["metric", "value", "details"])
            writer.writeheader()
            writer.writerows(rows)
