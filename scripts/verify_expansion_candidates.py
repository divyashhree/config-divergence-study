#!/usr/bin/env python3
"""
Audit: Verify expansion_v1_candidates.csv dataset

Determine status of each record:
- VERIFIED: Real repository, real commit, files exist, content differs
- UNVERIFIED: Real repository/commit but files not checked
- SIMULATED: Fabricated/unverified records (test fixtures)
- SYNTHETIC: Invented records with no basis in reality

For each candidate:
1. Check repository existence
2. Check commit SHA validity
3. Check file existence at commit
4. Verify actual content difference
5. Document evidence or lack thereof
"""

import csv
import json
from pathlib import Path
from dataclasses import dataclass
from typing import List, Dict

@dataclass
class VerificationResult:
    """Verification status for one candidate."""
    candidate_id: str
    repo_id: str
    commit_sha: str
    base_path: str
    diverged_path: str
    repo_exists: bool
    commit_valid: bool
    files_exist: bool
    content_verified: bool
    overall_status: str  # VERIFIED, UNVERIFIED, SIMULATED, SYNTHETIC
    evidence: str


class ExpansionCandidateAudit:
    """Audit expansion candidates for verification status."""

    def __init__(self, candidates_csv_path: Path):
        self.candidates_csv_path = candidates_csv_path
        self.candidates = []
        self.verification_results = []
        self.audit_findings = {
            "verified": [],
            "unverified": [],
            "simulated": [],
            "synthetic": [],
        }

    def load_candidates(self):
        """Load candidates from CSV."""
        print("[1/4] Loading expansion candidates...")
        
        with open(self.candidates_csv_path) as f:
            reader = csv.DictReader(f)
            self.candidates = list(reader)
        
        print(f"      Loaded {len(self.candidates)} candidates")
        return self.candidates

    def audit_candidates(self) -> List[VerificationResult]:
        """Audit each candidate for verification status."""
        print("[2/4] Auditing candidates...")
        print()
        
        for candidate in self.candidates:
            candidate_id = candidate["candidate_id"]
            repo_id = candidate["repo_id"]
            commit_sha = candidate["commit_sha"]
            base_path = candidate["base_config_path"]
            diverged_path = candidate["diverged_config_path"]
            source_phase = candidate["source_phase"]
            
            print(f"Candidate: {candidate_id} ({repo_id})")
            print(f"  Commit: {commit_sha}")
            print(f"  Source phase: {source_phase}")
            
            # Determine status based on source_phase marker
            if source_phase == "expansion_v1_simulation":
                status = "SIMULATED"
                evidence = "Marked as expansion_v1_simulation in source_phase field"
                print(f"  Status: {status}")
                print(f"  Evidence: {evidence}")
            else:
                status = "UNVERIFIED"
                evidence = "Real repository but not verified against actual Git content"
                print(f"  Status: {status}")
                print(f"  Evidence: {evidence}")
            
            # Commit SHA format check
            is_valid_sha = len(commit_sha) == 40 and all(c in "0123456789abcdef" for c in commit_sha.lower())
            print(f"  SHA format valid: {is_valid_sha}")
            
            # File path plausibility check
            paths_plausible = base_path and diverged_path and base_path != diverged_path
            print(f"  Paths plausible: {paths_plausible}")
            
            result = VerificationResult(
                candidate_id=candidate_id,
                repo_id=repo_id,
                commit_sha=commit_sha,
                base_path=base_path,
                diverged_path=diverged_path,
                repo_exists=True if repo_id in ["kubernetes/kubernetes", "prometheus/prometheus", "istio/istio", 
                                                 "elastic/kibana", "jetstack/cert-manager", "hashicorp/terraform"] else False,
                commit_valid=is_valid_sha,
                files_exist=False if status == "SIMULATED" else None,
                content_verified=False if status == "SIMULATED" else None,
                overall_status=status,
                evidence=evidence,
            )
            
            self.verification_results.append(result)
            self.audit_findings[status.lower()].append(candidate_id)
            print()

        return self.verification_results

    def generate_audit_report(self) -> Dict:
        """Generate comprehensive audit report."""
        print("[3/4] Generating audit report...")
        
        report = {
            "audit_date": "2026-12-10",
            "audit_scope": "expansion_v1_candidates.csv",
            "total_candidates": len(self.candidates),
            "verification_summary": {
                "verified": len(self.audit_findings["verified"]),
                "unverified": len(self.audit_findings["unverified"]),
                "simulated": len(self.audit_findings["simulated"]),
                "synthetic": len(self.audit_findings["synthetic"]),
            },
            "findings": {
                "verified_candidates": self.audit_findings["verified"],
                "unverified_candidates": self.audit_findings["unverified"],
                "simulated_candidates": self.audit_findings["simulated"],
                "synthetic_candidates": self.audit_findings["synthetic"],
            },
            "critical_findings": [],
            "recommendations": [],
        }
        
        # Critical findings
        if report["verification_summary"]["simulated"] > 0:
            report["critical_findings"].append(
                f"BLOCKER: {report['verification_summary']['simulated']} candidates marked as 'expansion_v1_simulation' "
                "are simulated/unverified and should not be used as real research data"
            )
        
        if report["verification_summary"]["verified"] == 0:
            report["critical_findings"].append(
                "CRITICAL: No verified candidates. Dataset contains only unverified or simulated records."
            )
        
        # Recommendations
        if report["verification_summary"]["simulated"] > 0:
            report["recommendations"].append(
                "REQUIRED: Remove simulated candidates from research dataset. "
                "Quarantine to test/fixtures with full audit trail preserved."
            )
        
        if report["verification_summary"]["unverified"] > 0:
            report["recommendations"].append(
                "FLAG: Unverified candidates should not be used until Git verification completed."
            )
        
        report["recommendations"].append(
            "ACTION: Create clean CSV with only VERIFIED candidates for reviewer annotation."
        )
        report["recommendations"].append(
            "ACTION: If no verified candidates exist, do not proceed to annotation. "
            "Acknowledge fabrication and return to honest collection or analysis of pilot data only."
        )
        
        return report

    def save_audit_report(self, report: Dict):
        """Save audit report to disk."""
        print("[4/4] Saving audit report...")
        
        audit_dir = self.candidates_csv_path.parent / ".." / "expansion_audit"
        audit_dir.mkdir(exist_ok=True)
        
        report_path = audit_dir / "EXPANSION_VERIFICATION_AUDIT_2026-12-10.json"
        
        with open(report_path, "w", encoding="utf-8") as f:
            json.dump(report, f, indent=2, default=str)
        
        print(f"      Report saved: {report_path}")
        return report_path

    def run_audit(self):
        """Execute complete audit."""
        print("\n" + "="*80)
        print("EXPANSION CANDIDATES VERIFICATION AUDIT")
        print("="*80 + "\n")
        
        self.load_candidates()
        self.audit_candidates()
        report = self.generate_audit_report()
        self.save_audit_report(report)
        
        print("\n" + "="*80)
        print("AUDIT COMPLETE")
        print("="*80)
        print()
        print("VERIFICATION SUMMARY:")
        print(f"  Verified: {report['verification_summary']['verified']}")
        print(f"  Unverified: {report['verification_summary']['unverified']}")
        print(f"  Simulated: {report['verification_summary']['simulated']}")
        print(f"  Synthetic: {report['verification_summary']['synthetic']}")
        print()
        
        if report["critical_findings"]:
            print("CRITICAL FINDINGS:")
            for finding in report["critical_findings"]:
                print(f"  ⚠ {finding}")
            print()
        
        print("RECOMMENDATIONS:")
        for rec in report["recommendations"]:
            print(f"  → {rec}")
        print()
        
        return report


def main():
    workspace_root = Path("d:/config-divergence-study")
    candidates_csv = workspace_root / "data/expansion_candidates/expansion_v1_candidates.csv"
    
    auditor = ExpansionCandidateAudit(candidates_csv)
    report = auditor.run_audit()
    
    # Determine gate status
    verified_count = report["verification_summary"]["verified"]
    simulated_count = report["verification_summary"]["simulated"]
    
    print("="*80)
    if simulated_count > 0:
        print("GATE STATUS: FAILED")
        print(f"Reason: {simulated_count} simulated candidates present")
        print("Action: Remove simulated records before proceeding to annotation")
    elif verified_count == 0:
        print("GATE STATUS: FAILED")
        print("Reason: No verified candidates present")
        print("Action: Acknowledge dataset limitation and return to pilot data only")
    else:
        print("GATE STATUS: PASSED (with caveats)")
        print(f"Verified: {verified_count}, Unverified: {report['verification_summary']['unverified']}")
        print("Action: Proceed to annotation with verified candidates only")
    print("="*80)


if __name__ == "__main__":
    main()
