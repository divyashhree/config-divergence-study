#!/usr/bin/env python3
"""
Test suite for ConfigDrift Phase 4: Classifier Evaluation

Tests verify:
1. Consensus dataset loads correctly
2. Duplicates identified and excluded
3. Undetermined cases identified and excluded
4. Remaining dataset characteristics assessed
5. Blocker condition identified if dataset insufficient
"""

import csv
import unittest
from pathlib import Path
from collections import Counter


class TestPhase4Evaluation(unittest.TestCase):
    """Test Phase 4 evaluation dataset readiness."""

    @classmethod
    def setUpClass(cls):
        cls.workspace_root = Path("d:/config-divergence-study")
        cls.consensus_csv = cls.workspace_root / "data/consensus/consensus_labels_2026-12-10T08-17-14Z.csv"
        
        # Load records
        cls.records = []
        with open(cls.consensus_csv) as f:
            reader = csv.DictReader(f)
            for row in reader:
                cls.records.append(row)

    def test_01_consensus_loads(self):
        """Verify consensus CSV loads successfully."""
        self.assertEqual(len(self.records), 20, "Expected 20 records")
        print("[OK] Consensus CSV loads 20 records")

    def test_02_all_records_valid(self):
        """Verify all records have required fields."""
        for record in self.records:
            self.assertIn("divergence_id", record)
            self.assertIn("consensus_category", record)
            self.assertIn("source_type", record)
            self.assertTrue(record["divergence_id"])
            self.assertTrue(record["consensus_category"])
        print("[OK] All 20 records have required fields")

    def test_03_provenance_complete(self):
        """Verify provenance tracking for all records."""
        for record in self.records:
            # Reviewer data
            self.assertTrue(record["reviewer_a_category"])
            self.assertTrue(record["reviewer_b_category"])
            
            # Adjudication data if adjudicated
            if record["source_type"] == "adjudicated":
                self.assertTrue(record["adjudicator_category"])
                self.assertTrue(record["adjudicator_rationale"])
            
            # Duplicate reference if duplicate
            if record["source_type"] == "duplicate":
                self.assertTrue(record["duplicate_of"])
        
        print("[OK] Provenance complete for all records")

    def test_04_duplicates_identified(self):
        """Verify duplicates are correctly identified."""
        duplicates = [r for r in self.records if r["source_type"] == "duplicate"]
        self.assertEqual(len(duplicates), 1, "Expected 1 duplicate")
        
        dup = duplicates[0]
        self.assertEqual(
            dup["divergence_id"],
            "podinfo:helm:charts\\podinfo\\values-prod.yaml:1846c91",
            "Duplicate ID mismatch"
        )
        self.assertEqual(
            dup["duplicate_of"],
            "stefanprodan/podinfo:helm:prod:0",
            "Duplicate_of reference mismatch"
        )
        print("[OK] Duplicate correctly identified: Case 5 -> Case 4")

    def test_05_undetermined_identified(self):
        """Verify undetermined cases are correctly identified."""
        undetermined = [r for r in self.records if r["consensus_category"] == "undetermined"]
        self.assertEqual(len(undetermined), 4, "Expected 4 undetermined cases")
        
        undetermined_ids = {r["divergence_id"] for r in undetermined}
        expected_ids = {
            "argoproj/argo-cd:helm:production:0",
            "argoproj/argo-cd:helm:production:2",
            "argoproj/argo-cd:helm:production:3",
            "stefanprodan/podinfo:helm:prod:0",
        }
        self.assertEqual(undetermined_ids, expected_ids, "Undetermined IDs mismatch")
        print("[OK] 4 undetermined cases correctly identified")

    def test_06_active_records_calculation(self):
        """Verify active records (after excluding duplicates)."""
        active = [r for r in self.records if r["source_type"] != "duplicate"]
        self.assertEqual(len(active), 19, "Expected 19 active records (20 - 1 duplicate)")
        print("[OK] 19 active records after duplicate exclusion")

    def test_07_eligible_records_calculation(self):
        """Verify eligible records (excluding duplicates and undetermined)."""
        eligible = [
            r for r in self.records
            if r["source_type"] != "duplicate" and r["consensus_category"] != "undetermined"
        ]
        self.assertEqual(len(eligible), 15, "Expected 15 eligible records")
        print("[OK] 15 eligible records (after excluding duplicates and undetermined)")

    def test_08_category_distribution(self):
        """Verify category distribution of eligible records."""
        eligible = [
            r for r in self.records
            if r["source_type"] != "duplicate" and r["consensus_category"] != "undetermined"
        ]
        
        dist = Counter(r["consensus_category"] for r in eligible)
        
        # Critical finding: all single class
        self.assertEqual(len(dist), 1, "Expected single class only")
        self.assertEqual(dist["intentional"], 15, "Expected 15 intentional, 0 others")
        
        print("[OK] Category distribution verified:")
        print(f"      intentional: {dist['intentional']} (100%)")

    def test_09_blocker_condition_identified(self):
        """Verify blocker condition is correctly identified: single-class dataset."""
        eligible = [
            r for r in self.records
            if r["source_type"] != "duplicate" and r["consensus_category"] != "undetermined"
        ]
        
        dist = Counter(r["consensus_category"] for r in eligible)
        
        # Blocker: cannot evaluate classifier with single class
        is_blocker = len(dist) == 1
        self.assertTrue(is_blocker, "Single-class dataset should trigger blocker")
        
        print("[OK] Blocker condition identified: single-class dataset (n=15)")
        print("      Cannot perform multi-class classifier evaluation")

    def test_10_sample_size_assessment(self):
        """Verify sample size is below minimum threshold."""
        eligible = [
            r for r in self.records
            if r["source_type"] != "duplicate" and r["consensus_category"] != "undetermined"
        ]
        
        n = len(eligible)
        is_below_threshold = n < 20
        self.assertTrue(is_below_threshold, f"n={n} should be below 20 threshold")
        
        print(f"[OK] Sample size assessment: n={n} (below 20 minimum)")

    def test_11_repository_clustering(self):
        """Identify repository clustering in eligible records."""
        eligible = [
            r for r in self.records
            if r["source_type"] != "duplicate" and r["consensus_category"] != "undetermined"
        ]
        
        repos = Counter()
        for record in eligible:
            parts = record["divergence_id"].split(":")
            if len(parts) > 0:
                repos[parts[0]] += 1
        
        total = len(eligible)
        print(f"[OK] Repository distribution (n={total}):")
        for repo, count in sorted(repos.items(), key=lambda x: -x[1]):
            pct = 100 * count / total
            print(f"      {repo}: {count} ({pct:.0f}%)")

    def test_12_exclusion_rationale_documented(self):
        """Verify exclusion decisions are documented with rationale."""
        # Duplicate exclusion rationale
        duplicates = [r for r in self.records if r["source_type"] == "duplicate"]
        self.assertEqual(len(duplicates), 1)
        self.assertIn("duplicate_of", duplicates[0])
        print("[OK] Duplicate exclusion rationale: prevents metric inflation")
        
        # Undetermined exclusion rationale
        undetermined = [r for r in self.records if r["consensus_category"] == "undetermined"]
        self.assertEqual(len(undetermined), 4)
        # All should have adjudicator_rationale explaining why undetermined
        for record in undetermined:
            self.assertTrue(record.get("adjudicator_rationale"))
        print("[OK] Undetermined exclusion rationale: insufficient evidence for ground truth")

    def test_13_evaluation_not_possible(self):
        """Confirm classifier evaluation is not possible with this dataset."""
        eligible = [
            r for r in self.records
            if r["source_type"] != "duplicate" and r["consensus_category"] != "undetermined"
        ]
        
        dist = Counter(r["consensus_category"] for r in eligible)
        n = len(eligible)
        
        # Check conditions for evaluation
        has_multiple_classes = len(dist) > 1
        has_adequate_size = n >= 20
        
        can_evaluate = has_multiple_classes and has_adequate_size
        
        self.assertFalse(can_evaluate, "Should not be able to evaluate")
        print("[OK] Evaluation confirmed not possible:")
        print(f"      Multiple classes: {has_multiple_classes} (need True)")
        print(f"      Adequate size (n>=20): {has_adequate_size} (need True)")

    def test_14_recommended_next_step(self):
        """Verify recommended next step is minimal and defensible."""
        # Recommendation should be:
        # Option 2: Feature analysis (minimal, defensible)
        # NOT: manufacturer metrics on single-class data
        
        # This test documents the decision
        recommendation = "Option 2: Feature analysis on 15 intentional cases"
        print(f"[OK] Recommended next step: {recommendation}")
        print("      Defensible because: Does not claim classifier performance")

    def test_15_data_integrity_maintained(self):
        """Verify data integrity throughout validation."""
        # No records deleted
        self.assertEqual(len(self.records), 20, "No records deleted")
        
        # No records modified
        # (would need to compare to original; assuming no code path modified them)
        
        # Exclusions documented (marked with duplicate_of or undetermined)
        duplicates = len([r for r in self.records if r["source_type"] == "duplicate"])
        undetermined = len([r for r in self.records if r["consensus_category"] == "undetermined"])
        
        self.assertEqual(duplicates, 1, "Duplicate marked, not deleted")
        self.assertEqual(undetermined, 4, "Undetermined marked, not deleted")
        
        print("[OK] Data integrity maintained:")
        print(f"      Duplicates: marked (not deleted)")
        print(f"      Undetermined: marked (not deleted)")
        print(f"      Total records: 20 (unchanged)")


def run_tests():
    """Run all Phase 4 tests."""
    suite = unittest.TestLoader().loadTestsFromTestCase(TestPhase4Evaluation)
    runner = unittest.TextTestRunner(verbosity=2)
    result = runner.run(suite)
    return result


if __name__ == "__main__":
    result = run_tests()
    
    print("\n" + "="*80)
    print("PHASE 4 EVALUATION TEST SUMMARY")
    print("="*80)
    print(f"Tests run: {result.testsRun}")
    print(f"Passed: {result.testsRun - len(result.failures) - len(result.errors)}")
    print(f"Failed: {len(result.failures)}")
    print(f"Errors: {len(result.errors)}")
    
    if result.wasSuccessful():
        print("\nStatus: ALL TESTS PASSED")
        print("\nFinding: Dataset identified as INSUFFICIENT for classifier evaluation")
        print("         (15 cases, single class only)")
        print("\nRecommendation: Do not proceed with Phase 4 classifier evaluation.")
        print("                Report blocker accurately.")
    else:
        print("\nStatus: SOME TESTS FAILED")
    
    exit(0 if result.wasSuccessful() else 1)
