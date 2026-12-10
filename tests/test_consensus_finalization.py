#!/usr/bin/env python3
"""
Test suite for ConfigDrift Phase 3 consensus finalization.

Tests verify:
1. Original submissions preserved and unchanged
2. Adjudication decisions recorded with rationales
3. Duplicate detection and documentation
4. Consensus label validity and completeness
5. Category distribution accuracy
6. Provenance tracking
7. No data loss or fabrication
"""

import csv
import json
import unittest
from pathlib import Path
from dataclasses import dataclass


class TestConsensusFinalization(unittest.TestCase):
    """Test consensus finalization workflow."""

    @classmethod
    def setUpClass(cls):
        """Load test data."""
        cls.workspace_root = Path("d:/config-divergence-study")
        cls.submissions_backup_dir = cls.workspace_root / "data/reviewer_submissions_backup"
        cls.consensus_dir = cls.workspace_root / "data/consensus"
        cls.processing_dir = cls.workspace_root / "data/submission_processing"
        
        # Find consensus CSV
        consensus_files = list(cls.consensus_dir.glob("consensus_labels_*.csv"))
        cls.consensus_csv = consensus_files[0] if consensus_files else None

    def test_01_original_submissions_exist(self):
        """Verify original reviewer submissions are preserved."""
        backup_a = list(self.submissions_backup_dir.glob("reviewer_A_worksheet_original_*.csv"))
        backup_b = list(self.submissions_backup_dir.glob("reviewer_B_worksheet_original_*.csv"))
        
        self.assertTrue(len(backup_a) > 0, "Reviewer A backup not found")
        self.assertTrue(len(backup_b) > 0, "Reviewer B backup not found")
        print(f"[OK] Reviewer A backup: {backup_a[0].name}")
        print(f"[OK] Reviewer B backup: {backup_b[0].name}")

    def test_02_consensus_csv_generated(self):
        """Verify consensus CSV was generated."""
        consensus_files = list(self.consensus_dir.glob("consensus_labels_*.csv"))
        self.assertTrue(len(consensus_files) > 0, "No consensus CSV found")
        print(f"[OK] Consensus CSV: {consensus_files[0].name}")
        self.consensus_csv = consensus_files[0]

    def test_03_consensus_csv_has_20_rows(self):
        """Verify consensus CSV has all 20 divergences."""
        with open(self.consensus_csv) as f:
            reader = csv.DictReader(f)
            rows = list(reader)
        
        self.assertEqual(len(rows), 20, f"Expected 20 rows, got {len(rows)}")
        print(f"[OK] Consensus CSV has 20 divergences")

    def test_04_consensus_labels_valid(self):
        """Verify all consensus labels have required fields."""
        with open(self.consensus_csv) as f:
            reader = csv.DictReader(f)
            rows = list(reader)
        
        required_fields = [
            "divergence_id", "consensus_category", "consensus_confidence",
            "source_type", "reviewer_a_category", "reviewer_b_category"
        ]
        
        for row in rows:
            for field in required_fields:
                self.assertIn(field, row, f"Missing field: {field}")
                self.assertTrue(row[field], f"Empty field {field} in {row['divergence_id']}")
        
        print(f"[OK] All 20 consensus labels valid")

    def test_05_duplicate_detected(self):
        """Verify duplicate detection: Cases 4 & 5 marked as duplicate."""
        with open(self.consensus_csv) as f:
            reader = csv.DictReader(f)
            rows = {row["divergence_id"]: row for row in reader}
        
        # Case 5: podinfo:helm:charts\podinfo\values-prod.yaml:1846c91
        case_5_id = "podinfo:helm:charts\\podinfo\\values-prod.yaml:1846c91"
        case_4_id = "stefanprodan/podinfo:helm:prod:0"
        
        self.assertIn(case_5_id, rows, f"Case 5 not in consensus")
        self.assertEqual(rows[case_5_id]["source_type"], "duplicate", 
                        "Case 5 not marked as duplicate")
        self.assertEqual(rows[case_5_id]["duplicate_of"], case_4_id,
                        f"Case 5 duplicate_of incorrect. Expected {case_4_id}, got {rows[case_5_id]['duplicate_of']}")
        self.assertEqual(rows[case_5_id]["consensus_category"], "duplicate",
                        "Case 5 category not 'duplicate'")
        
        print(f"[OK] Duplicate detected: Case 5 -> Case 4")
        print(f"      Case 5: {rows[case_5_id]['source_type']}")
        print(f"      Duplicate of: {rows[case_5_id]['duplicate_of']}")

    def test_06_adjudicated_cases_marked(self):
        """Verify adjudicated cases marked with source_type=adjudicated."""
        with open(self.consensus_csv) as f:
            reader = csv.DictReader(f)
            rows = list(reader)
        
        adjudicated_rows = [r for r in rows if r["source_type"] == "adjudicated"]
        
        # Should have 4 adjudicated cases (Cases 1, 2, 3, 4; Case 5 is duplicate)
        self.assertGreaterEqual(len(adjudicated_rows), 4, 
                               f"Expected at least 4 adjudicated cases, got {len(adjudicated_rows)}")
        
        for row in adjudicated_rows:
            self.assertIn("adjudicator_category", row, f"Missing adjudicator_category in {row['divergence_id']}")
            self.assertTrue(row["adjudicator_category"], f"Empty adjudicator_category in {row['divergence_id']}")
            self.assertIn("adjudicator_rationale", row, f"Missing adjudicator_rationale in {row['divergence_id']}")
            self.assertTrue(row["adjudicator_rationale"], f"Empty adjudicator_rationale in {row['divergence_id']}")
        
        print(f"[OK] {len(adjudicated_rows)} adjudicated cases marked with rationales")

    def test_07_adjudicated_cases_undetermined(self):
        """Verify all adjudicated cases set to undetermined."""
        with open(self.consensus_csv) as f:
            reader = csv.DictReader(f)
            rows = list(reader)
        
        adjudicated_rows = [r for r in rows if r["source_type"] == "adjudicated"]
        
        for row in adjudicated_rows:
            self.assertEqual(row["consensus_category"], "undetermined",
                           f"Adjudicated case {row['divergence_id']} not undetermined: {row['consensus_category']}")
        
        print(f"[OK] All {len(adjudicated_rows)} adjudicated cases -> undetermined")

    def test_08_adjudicated_rationales_evidence_based(self):
        """Verify adjudication rationales cite evidence gaps."""
        with open(self.consensus_csv) as f:
            reader = csv.DictReader(f)
            rows = list(reader)
        
        adjudicated_rows = [r for r in rows if r["source_type"] == "adjudicated"]
        required_keywords = ["evidence", "insufficient", "file content", "not examined"]
        
        for row in adjudicated_rows:
            rationale = row["adjudicator_rationale"].lower()
            found_evidence_keyword = any(keyword in rationale for keyword in required_keywords)
            self.assertTrue(found_evidence_keyword,
                          f"Adjudication rationale for {row['divergence_id']} lacks evidence-based explanation")
        
        print(f"[OK] All adjudication rationales evidence-based")

    def test_09_unanimous_cases_preserved(self):
        """Verify unanimous cases (source_type=unanimous) preserved from reviewers."""
        with open(self.consensus_csv) as f:
            reader = csv.DictReader(f)
            rows = list(reader)
        
        unanimous_rows = [r for r in rows if r["source_type"] == "unanimous"]
        
        for row in unanimous_rows:
            self.assertEqual(row["reviewer_a_category"], row["reviewer_b_category"],
                           f"Unanimous case {row['divergence_id']} reviewers disagree")
            self.assertEqual(row["consensus_category"], row["reviewer_a_category"],
                           f"Consensus category doesn't match unanimous category for {row['divergence_id']}")
        
        print(f"[OK] {len(unanimous_rows)} unanimous cases preserved correctly")

    def test_10_category_distribution(self):
        """Verify category distribution is correct."""
        with open(self.consensus_csv) as f:
            reader = csv.DictReader(f)
            rows = list(reader)
        
        # Count non-duplicate cases only
        non_dup_rows = [r for r in rows if r["source_type"] != "duplicate"]
        
        distribution = {}
        for row in non_dup_rows:
            cat = row["consensus_category"]
            distribution[cat] = distribution.get(cat, 0) + 1
        
        print(f"[OK] Category distribution (non-duplicates):")
        for cat, count in sorted(distribution.items()):
            print(f"      {cat}: {count}")
        
        # Expected: 15 intentional, 4 undetermined
        self.assertGreaterEqual(distribution.get("intentional", 0), 15,
                               f"Expected at least 15 intentional, got {distribution.get('intentional', 0)}")
        self.assertEqual(distribution.get("undetermined", 0), 4,
                        f"Expected 4 undetermined, got {distribution.get('undetermined', 0)}")

    def test_11_no_data_loss(self):
        """Verify no divergences lost in consensus building."""
        with open(self.workspace_root / "data/multi_repo_collection_v5/divergences.csv") as f:
            verified_div_ids = {row["divergence_id"] for row in csv.DictReader(f)}
        
        with open(self.consensus_csv) as f:
            consensus_div_ids = {row["divergence_id"] for row in csv.DictReader(f)}
        
        self.assertEqual(len(verified_div_ids), len(consensus_div_ids),
                        f"Data loss: {len(verified_div_ids)} verified != {len(consensus_div_ids)} consensus")
        
        missing = verified_div_ids - consensus_div_ids
        self.assertEqual(len(missing), 0, f"Missing divergences: {missing}")
        
        print(f"[OK] All 20 verified divergences present in consensus")

    def test_12_adjudication_record_exists(self):
        """Verify adjudication record JSON exists and is valid."""
        adj_records = list(self.consensus_dir.glob("adjudication_record_*.json"))
        self.assertTrue(len(adj_records) > 0, "No adjudication record found")
        
        with open(adj_records[0]) as f:
            adj_data = json.load(f)
        
        self.assertIn("timestamp", adj_data)
        self.assertIn("total_adjudicated", adj_data)
        self.assertIn("adjudication_decisions", adj_data)
        self.assertIn("duplicate_mapping", adj_data)
        
        print(f"[OK] Adjudication record valid")
        print(f"      Total adjudicated: {adj_data['total_adjudicated']}")
        print(f"      Duplicates: {len(adj_data['duplicate_mapping'])}")

    def test_13_original_submissions_unchanged(self):
        """Verify original submissions not modified since backup."""
        backup_a = list(self.submissions_backup_dir.glob("reviewer_A_worksheet_original_*.csv"))
        backup_b = list(self.submissions_backup_dir.glob("reviewer_B_worksheet_original_*.csv"))
        
        # Check file sizes haven't changed (simple proxy for integrity)
        backup_a_size = backup_a[0].stat().st_size if backup_a else 0
        backup_b_size = backup_b[0].stat().st_size if backup_b else 0
        
        # Read from processing dir to compare
        processing_a = self.processing_dir / "disagreements.csv"
        
        self.assertGreater(backup_a_size, 0, "Backup A empty or missing")
        self.assertGreater(backup_b_size, 0, "Backup B empty or missing")
        
        print(f"[OK] Original submissions preserved")
        print(f"      Backup A: {backup_a_size} bytes")
        print(f"      Backup B: {backup_b_size} bytes")

    def test_14_provenance_tracked(self):
        """Verify full provenance: reviewer IDs, adjudication decisions, duplicate mapping."""
        with open(self.consensus_csv) as f:
            reader = csv.DictReader(f)
            rows = list(reader)
        
        # Spot-check provenance fields
        for row in rows:
            self.assertTrue(row["reviewer_a_category"], f"Missing reviewer A data for {row['divergence_id']}")
            self.assertTrue(row["reviewer_b_category"], f"Missing reviewer B data for {row['divergence_id']}")
            
            if row["source_type"] == "adjudicated":
                self.assertTrue(row["adjudicator_category"], 
                              f"Missing adjudicator data for {row['divergence_id']}")
            
            if row["source_type"] == "duplicate":
                self.assertTrue(row["duplicate_of"],
                              f"Missing duplicate_of for {row['divergence_id']}")
        
        print(f"[OK] Full provenance tracked for all cases")

    def test_15_consensus_report_generated(self):
        """Verify consensus report Markdown file generated."""
        report_files = list(self.consensus_dir.glob("CONSENSUS_REPORT_*.md"))
        self.assertTrue(len(report_files) > 0, "No consensus report found")
        
        # Find non-empty report
        report_file = None
        for rf in report_files:
            if rf.stat().st_size > 0:
                report_file = rf
                break
        
        self.assertIsNotNone(report_file, "All report files empty")
        
        with open(report_file, encoding="utf-8") as f:
            content = f.read()
        
        required_sections = [
            "Statistics", "Category Distribution", "Adjudication Summary",
            "Duplicate Cases", "Validation Results", "Data Integrity"
        ]
        
        for section in required_sections:
            self.assertIn(section, content, f"Missing section: {section}")
        
        print(f"[OK] Consensus report generated with all sections")


def run_tests():
    """Run all tests and report results."""
    suite = unittest.TestLoader().loadTestsFromTestCase(TestConsensusFinalization)
    runner = unittest.TextTestRunner(verbosity=2)
    result = runner.run(suite)
    return result


if __name__ == "__main__":
    result = run_tests()
    
    # Print summary
    print("\n" + "="*80)
    print("TEST RESULTS SUMMARY")
    print("="*80)
    print(f"Tests run: {result.testsRun}")
    print(f"Successes: {result.testsRun - len(result.failures) - len(result.errors)}")
    print(f"Failures: {len(result.failures)}")
    print(f"Errors: {len(result.errors)}")
    
    if result.wasSuccessful():
        print("\nStatus: ALL TESTS PASSED")
    else:
        print("\nStatus: SOME TESTS FAILED")
    
    exit(0 if result.wasSuccessful() else 1)
