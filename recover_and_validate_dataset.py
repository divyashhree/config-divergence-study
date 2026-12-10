#!/usr/bin/env python3
"""
Pilot Data Recovery & Dataset Validation Pipeline

Recovers missing commit SHAs and timestamps for pilot records by cloning repositories
and verifying against actual commit artifacts. Independently assesses helm/charts against
eligibility criteria. Audits test/example contamination. Rebuilds consolidated dataset
with explicit inclusion/exclusion decisions and complete provenance.

User demands:
1. Re-collect pilot records with exact SHAs, timestamps, paths, evidence
2. Reassess all repos against eligibility criteria (exclude chart distributions)
3. Audit test/example contamination at record level
4. Rebuild and deduplicate without modifying original artifacts
5. Preserve complete provenance with every decision documented
6. Run integrity, schema, duplication, and provenance checks
7. Generate versioned dataset + independent audit report with PASS/FAIL
"""

import os
import sys
import json
import csv
import subprocess
import tempfile
import shutil
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Tuple, Optional
import hashlib

# Configuration
WORKSPACE = Path("d:\\config-divergence-study")
DATA_DIR = WORKSPACE / "data"
OUTPUTS_DIR = WORKSPACE / "data" / "outputs"
DATASETS_DIR = WORKSPACE / "data"
V3_DATASET = DATASETS_DIR / "multi_repo_collection_v3" / "divergences.csv"
V4_DATASET = DATASETS_DIR / "multi_repo_collection_v4" / "divergences.csv"
PILOT_MANIFEST = DATASETS_DIR / "multi_repo_collection_v2" / "divergences.csv"
REPO_CACHE = WORKSPACE / ".repo_cache"
RECOVERY_LOG = WORKSPACE / "DATASET_RECOVERY_LOG.json"
VALIDATION_REPORT = WORKSPACE / "DATASET_VALIDATION_REPORT.json"

# Pilot records that need recovery (rows 1-14 of v3)
PILOT_RECORDS_TO_RECOVER = [
    ("argoproj/argo-cd", "applicationset\\examples\\git-generator-directory\\excludes\\cluster-addons\\exclude-helm-guestbook\\values-production.yaml", "production"),
    ("argoproj/argo-cd", "reposerver\\repository\\testdata\\in-bounds-values-file-link\\values-2.yaml", "2"),
    ("argoproj/argo-cd", "util\\helm\\testdata\\dependency\\values-production.yaml", "production"),
    ("argoproj/argo-cd", "util\\helm\\testdata\\redis\\values-production.yaml", "production"),
    ("fluxcd/flux2", "cmd\\flux\\testdata\\debug_helmrelease\\values-from.golden.yaml", "from.golden"),
    ("fluxcd/flux2", "cmd\\flux\\testdata\\debug_helmrelease\\values-inline.golden.yaml", "inline.golden"),
    ("stefanprodan/podinfo", "charts\\podinfo\\values-prod.yaml", "prod"),
    ("stefanprodan/podinfo", "overlays/dev", "dev"),
    ("stefanprodan/podinfo", "overlays/staging", "staging"),
    ("stefanprodan/podinfo", "overlays/production", "production"),
    ("kubernetes-sigs/kustomize", "overlays/staging", "staging"),
    ("kubernetes-sigs/kustomize", "overlays/production", "production"),
    ("kptdev/kpt", "overlays/prod", "prod"),
    ("kptdev/kpt", "overlays/dev", "dev"),
]

# Test/example path patterns to identify contamination
TEST_PATTERNS = [
    "testdata",
    "test",
    "examples",
    "example",
    "golden",
    "__pycache__",
    "tmp",
    "fixture",
    "mock",
]

# Eligibility criteria
ELIGIBILITY_CRITERIA = {
    "min_helm_configs": 2,
    "min_kustomize_overlays": 2,
    "min_total_configs": 2,
    "require_multiple_environments": True,
}

class RepositoryManager:
    """Clone and cache repositories for analysis."""
    
    def __init__(self, cache_dir: Path):
        self.cache_dir = cache_dir
        self.cache_dir.mkdir(parents=True, exist_ok=True)
        self.repos = {}
    
    def get_repo_path(self, repo_id: str) -> Path:
        """Get local path for cached repository."""
        repo_name = repo_id.replace("/", "__")
        return self.cache_dir / repo_name
    
    def clone_or_get(self, repo_id: str) -> Tuple[bool, Path, Optional[str]]:
        """Clone repo if not cached, return (success, path, error_msg)."""
        repo_path = self.get_repo_path(repo_id)
        
        if repo_path.exists():
            return True, repo_path, None
        
        try:
            url = f"https://github.com/{repo_id}.git"
            print(f"  Cloning {repo_id}...")
            subprocess.run(
                ["git", "clone", "--depth", "1", url, str(repo_path)],
                capture_output=True,
                timeout=120,
                check=True
            )
            return True, repo_path, None
        except subprocess.TimeoutExpired:
            return False, repo_path, f"Clone timeout for {repo_id}"
        except subprocess.CalledProcessError as e:
            return False, repo_path, f"Clone failed for {repo_id}: {e.stderr.decode()[:200]}"
    
    def get_head_sha(self, repo_path: Path) -> Optional[str]:
        """Get current HEAD SHA."""
        try:
            result = subprocess.run(
                ["git", "rev-parse", "HEAD"],
                cwd=repo_path,
                capture_output=True,
                timeout=10,
                check=True
            )
            return result.stdout.decode().strip()
        except Exception as e:
            return None
    
    def get_commit_timestamp(self, repo_path: Path, sha: str) -> Optional[str]:
        """Get ISO timestamp for commit."""
        try:
            result = subprocess.run(
                ["git", "log", "-1", "--format=%cI", sha],
                cwd=repo_path,
                capture_output=True,
                timeout=10,
                check=True
            )
            return result.stdout.decode().strip()
        except Exception as e:
            return None
    
    def file_exists_at_sha(self, repo_path: Path, file_path: str, sha: str) -> bool:
        """Check if file exists in given commit."""
        try:
            # Normalize path for git (always forward slash)
            git_path = file_path.replace("\\", "/")
            result = subprocess.run(
                ["git", "cat-file", "-e", f"{sha}:{git_path}"],
                cwd=repo_path,
                capture_output=True,
                timeout=10
            )
            return result.returncode == 0
        except Exception:
            return False


class ContaminationAnalyzer:
    """Identify and classify test/example records."""
    
    @staticmethod
    def is_test_path(path: str) -> bool:
        """Check if path contains test/example markers."""
        path_lower = path.lower()
        return any(pattern in path_lower for pattern in TEST_PATTERNS)
    
    @staticmethod
    def classify_record(repo_id: str, path: str, environment: str) -> Dict:
        """Classify record as production or test/example."""
        is_test = ContaminationAnalyzer.is_test_path(path)
        is_test_env = ContaminationAnalyzer.is_test_path(environment)
        
        return {
            "is_test": is_test or is_test_env,
            "path_contamination": is_test,
            "environment_contamination": is_test_env,
            "classification": "test/example" if (is_test or is_test_env) else "production",
            "reason": f"Path: {path[:50]}... | Env: {environment}"
        }


class EligibilityValidator:
    """Independently verify repository eligibility."""
    
    @staticmethod
    def assess_helm_charts_bias(repo_path: Path, repo_id: str) -> Dict:
        """
        Assess whether helm/charts is a chart distribution vs deployment config repo.
        
        Indicators of chart distribution:
        - Values files organized by chart name (stable/xxx/values.yaml)
        - No real deployment environments (only chart variants)
        - No integration with deployment tools (ArgoCD, Flux, etc.)
        - Values are templates, not deployment-specific overrides
        """
        if repo_id != "helm/charts":
            return {"assessment": "not_helm_charts"}
        
        try:
            # Find values files
            values_files = []
            for root, dirs, files in os.walk(repo_path):
                for file in files:
                    if file.startswith("values") and file.endswith(".yaml"):
                        full_path = os.path.join(root, file)
                        rel_path = os.path.relpath(full_path, repo_path)
                        values_files.append(rel_path)
            
            # Analyze structure
            chart_dirs = set()
            for vf in values_files:
                parts = vf.split(os.sep)
                if len(parts) >= 2 and parts[0] == "stable":
                    chart_dirs.add(parts[1])
            
            # Check if organized as chart distribution
            is_chart_distribution = (
                len(chart_dirs) > 3 and  # Multiple charts
                values_files and
                all("stable" in vf for vf in values_files[:min(5, len(values_files))])
            )
            
            return {
                "assessment": "chart_distribution" if is_chart_distribution else "deployment_config",
                "values_files_count": len(values_files),
                "chart_dirs_count": len(chart_dirs),
                "chart_dirs": list(sorted(chart_dirs))[:10],
                "is_chart_distribution": is_chart_distribution,
                "reason": (
                    "Reusable chart repository with multiple charts organized as "
                    "chart/values-variant.yaml templates" if is_chart_distribution
                    else "Deployment-specific configuration repository"
                )
            }
        except Exception as e:
            return {
                "assessment": "error",
                "error": str(e)
            }
    
    @staticmethod
    def verify_repository_eligibility(repo_path: Path, repo_id: str) -> Dict:
        """Verify repo meets eligibility criteria."""
        try:
            helm_configs = []
            kustomize_overlays = []
            
            # Count helm configs
            for root, dirs, files in os.walk(repo_path):
                # Skip .git
                dirs[:] = [d for d in dirs if d != ".git"]
                
                for file in files:
                    if file.startswith("values") and file.endswith(".yaml"):
                        helm_configs.append(os.path.relpath(os.path.join(root, file), repo_path))
                
                # Check for kustomization.yaml
                if "kustomization.yaml" in files or "kustomization.yml" in files:
                    if "overlays" in root:
                        kustomize_overlays.append(os.path.relpath(root, repo_path))
            
            helm_count = len(helm_configs)
            kustomize_count = len(kustomize_overlays)
            
            meets_min_helm = helm_count >= ELIGIBILITY_CRITERIA["min_helm_configs"]
            meets_min_kustomize = kustomize_count >= ELIGIBILITY_CRITERIA["min_kustomize_overlays"]
            meets_min_total = (helm_count + kustomize_count) >= ELIGIBILITY_CRITERIA["min_total_configs"]
            
            is_eligible = (meets_min_helm or meets_min_kustomize) and meets_min_total
            
            return {
                "repo_id": repo_id,
                "is_eligible": is_eligible,
                "helm_configs": helm_count,
                "kustomize_overlays": kustomize_count,
                "total_configs": helm_count + kustomize_count,
                "meets_criteria": {
                    "min_helm": meets_min_helm,
                    "min_kustomize": meets_min_kustomize,
                    "min_total": meets_min_total,
                },
                "reason": (
                    f"Helm({helm_count}) Kustomize({kustomize_count})"
                    if is_eligible
                    else f"Insufficient configs: Helm({helm_count}) Kustomize({kustomize_count})"
                )
            }
        except Exception as e:
            return {
                "repo_id": repo_id,
                "is_eligible": False,
                "error": str(e)
            }


class DatasetRecovery:
    """Recover pilot records and rebuild consolidated dataset."""
    
    def __init__(self):
        self.repo_manager = RepositoryManager(REPO_CACHE)
        self.contamination_analyzer = ContaminationAnalyzer()
        self.eligibility_validator = EligibilityValidator()
        self.recovery_log = {
            "timestamp": datetime.utcnow().isoformat(),
            "records_recovered": [],
            "records_unrecoverable": [],
            "helm_charts_assessment": None,
            "eligibility_verification": [],
            "contamination_audit": [],
            "statistics": {}
        }
        self.validation_report = {
            "timestamp": datetime.utcnow().isoformat(),
            "verdict": "PENDING",
            "issues": [],
            "decisions": {
                "excluded_repositories": [],
                "excluded_records": [],
                "included_records": [],
            },
            "metrics": {},
            "data_integrity": {}
        }
    
    def recover_pilot_records(self) -> List[Dict]:
        """Recover missing SHAs and timestamps for pilot records."""
        print("\n" + "=" * 80)
        print("PHASE 1: RECOVER PILOT RECORDS")
        print("=" * 80)
        
        recovered = []
        unrecoverable = []
        
        for repo_id, config_path, environment in PILOT_RECORDS_TO_RECOVER:
            print(f"\nRecovering: {repo_id} | {config_path} | {environment}")
            
            # Clone/get repository
            success, repo_path, error = self.repo_manager.clone_or_get(repo_id)
            if not success:
                print(f"  ✗ Failed to access repository: {error}")
                unrecoverable.append({
                    "repo_id": repo_id,
                    "config_path": config_path,
                    "environment": environment,
                    "error": error
                })
                continue
            
            # Get HEAD SHA
            head_sha = self.repo_manager.get_head_sha(repo_path)
            if not head_sha:
                print(f"  ✗ Could not determine HEAD SHA")
                unrecoverable.append({
                    "repo_id": repo_id,
                    "config_path": config_path,
                    "environment": environment,
                    "error": "HEAD SHA unavailable"
                })
                continue
            
            # Verify file exists at HEAD
            if not self.repo_manager.file_exists_at_sha(repo_path, config_path, head_sha):
                print(f"  ✗ Config path not found in repository at {head_sha[:8]}")
                unrecoverable.append({
                    "repo_id": repo_id,
                    "config_path": config_path,
                    "environment": environment,
                    "error": f"Path not found at {head_sha[:8]}"
                })
                continue
            
            # Get commit timestamp
            timestamp = self.repo_manager.get_commit_timestamp(repo_path, head_sha)
            if not timestamp:
                print(f"  ✗ Could not determine commit timestamp")
                unrecoverable.append({
                    "repo_id": repo_id,
                    "config_path": config_path,
                    "environment": environment,
                    "error": "Commit timestamp unavailable"
                })
                continue
            
            # Success
            print(f"  ✓ Recovered: SHA {head_sha[:8]} | {timestamp}")
            recovered.append({
                "repo_id": repo_id,
                "config_path": config_path,
                "environment": environment,
                "head_sha": head_sha,
                "collection_timestamp": timestamp,
                "verified": True
            })
        
        self.recovery_log["records_recovered"] = recovered
        self.recovery_log["records_unrecoverable"] = unrecoverable
        print(f"\nSummary: {len(recovered)} recovered, {len(unrecoverable)} unrecoverable")
        
        return recovered
    
    def assess_all_repositories(self) -> Dict:
        """Independently assess all repositories for eligibility and bias."""
        print("\n" + "=" * 80)
        print("PHASE 2: INDEPENDENTLY ASSESS REPOSITORIES")
        print("=" * 80)
        
        # Repositories from consolidated dataset
        repositories = [
            "argoproj/argo-cd",
            "fluxcd/flux2",
            "helm/charts",
            "kptdev/kpt",
            "kubernetes-sigs/kustomize",
            "stefanprodan/podinfo"
        ]
        
        assessments = []
        
        for repo_id in repositories:
            print(f"\nAssessing: {repo_id}")
            
            success, repo_path, error = self.repo_manager.clone_or_get(repo_id)
            if not success:
                print(f"  ✗ Could not access: {error}")
                assessments.append({
                    "repo_id": repo_id,
                    "status": "error",
                    "error": error
                })
                continue
            
            # Assess eligibility
            eligibility = self.eligibility_validator.verify_repository_eligibility(repo_path, repo_id)
            print(f"  Eligibility: {eligibility['reason']}")
            
            # Assess helm/charts bias
            bias_assessment = self.eligibility_validator.assess_helm_charts_bias(repo_path, repo_id)
            if bias_assessment["assessment"] != "not_helm_charts":
                print(f"  Bias Assessment: {bias_assessment['assessment']}")
                print(f"    Reason: {bias_assessment['reason']}")
            
            assessment = {
                "repo_id": repo_id,
                "eligibility": eligibility,
                "bias_assessment": bias_assessment
            }
            assessments.append(assessment)
        
        return assessments
    
    def audit_contamination(self, records: List[Dict]) -> List[Dict]:
        """Audit all records for test/example contamination."""
        print("\n" + "=" * 80)
        print("PHASE 3: AUDIT TEST/EXAMPLE CONTAMINATION")
        print("=" * 80)
        
        contamination_audit = []
        
        for record in records:
            classification = self.contamination_analyzer.classify_record(
                record["repo_id"],
                record["config_path"],
                record["environment"]
            )
            
            audit_entry = {
                "divergence_id": record.get("divergence_id", ""),
                "repo_id": record["repo_id"],
                "config_path": record["config_path"],
                "environment": record["environment"],
                **classification
            }
            contamination_audit.append(audit_entry)
        
        test_count = sum(1 for a in contamination_audit if a["is_test"])
        prod_count = len(contamination_audit) - test_count
        print(f"Production records: {prod_count}")
        print(f"Test/example records: {test_count}")
        
        return contamination_audit
    
    def rebuild_consolidated_dataset(
        self,
        recovered_records: List[Dict],
        repo_assessments: List[Dict],
        contamination_audit: List[Dict],
        v3_data: List[Dict]
    ) -> Tuple[List[Dict], Dict]:
        """Rebuild v4 dataset with explicit inclusion/exclusion decisions."""
        print("\n" + "=" * 80)
        print("PHASE 4: REBUILD CONSOLIDATED DATASET")
        print("=" * 80)
        
        v4_records = []
        decisions = {
            "excluded_repositories": [],
            "excluded_records": [],
            "included_records": [],
        }
        
        # Determine which repositories to exclude
        helm_charts_assessment = None
        for assessment in repo_assessments:
            if assessment["repo_id"] == "helm/charts":
                helm_charts_assessment = assessment
                bias = assessment["bias_assessment"]
                if bias.get("is_chart_distribution"):
                    decisions["excluded_repositories"].append({
                        "repo_id": "helm/charts",
                        "reason": "Chart distribution repository (conflates chart templating with deployment divergence)",
                        "bias_assessment": bias
                    })
                    print(f"✗ EXCLUDING helm/charts (chart distribution)")
                break
        
        excluded_repos = {d["repo_id"] for d in decisions["excluded_repositories"]}
        
        # Process all records
        for record in v3_data:
            divergence_id = record.get("divergence_id", "")
            repo_id = record["repo_id"]
            
            # Skip if repository is excluded
            if repo_id in excluded_repos:
                decisions["excluded_records"].append({
                    "divergence_id": divergence_id,
                    "reason": f"Repository excluded: {repo_id}"
                })
                print(f"✗ Excluding {divergence_id} (excluded repo)")
                continue
            
            # Recover SHA if missing
            if not record.get("head_sha"):
                # Find in recovered records
                recovery = next(
                    (r for r in recovered_records
                     if r["repo_id"] == repo_id and r["config_path"] == record["config_path"]),
                    None
                )
                
                if recovery and recovery.get("verified"):
                    record["head_sha"] = recovery["head_sha"]
                    record["collection_timestamp"] = recovery["collection_timestamp"]
                    print(f"✓ Recovered SHA for {divergence_id}")
                else:
                    decisions["excluded_records"].append({
                        "divergence_id": divergence_id,
                        "reason": "Could not recover provenance (no HEAD SHA)"
                    })
                    print(f"✗ Excluding {divergence_id} (provenance unrecoverable)")
                    continue
            
            # Include record
            v4_records.append(record)
            decisions["included_records"].append(divergence_id)
        
        self.validation_report["decisions"] = decisions
        self.recovery_log["helm_charts_assessment"] = helm_charts_assessment
        
        print(f"\nResult: {len(v4_records)} records in v4 (from {len(v3_data)} in v3)")
        print(f"  Excluded repos: {len(excluded_repos)}")
        print(f"  Excluded records: {len(decisions['excluded_records'])}")
        
        return v4_records, decisions
    
    def run_integrity_checks(self, records: List[Dict]) -> Dict:
        """Run schema, deduplication, and provenance checks."""
        print("\n" + "=" * 80)
        print("PHASE 5: INTEGRITY CHECKS")
        print("=" * 80)
        
        checks = {
            "schema_validation": {"pass": True, "issues": []},
            "deduplication": {"pass": True, "issues": []},
            "provenance": {"pass": True, "issues": []},
            "field_completeness": {},
        }
        
        # Schema validation
        required_fields = ["divergence_id", "repo_id", "config_tool", "environment", "config_path"]
        for record in records:
            for field in required_fields:
                if not record.get(field):
                    checks["schema_validation"]["pass"] = False
                    checks["schema_validation"]["issues"].append(
                        f"Missing {field} in {record.get('divergence_id', 'unknown')}"
                    )
        
        # Deduplication
        divergence_ids = [r["divergence_id"] for r in records]
        duplicates = [did for did in divergence_ids if divergence_ids.count(did) > 1]
        if duplicates:
            checks["deduplication"]["pass"] = False
            checks["deduplication"]["issues"] = list(set(duplicates))
        
        # Provenance validation
        missing_sha = sum(1 for r in records if not r.get("head_sha"))
        missing_timestamp = sum(1 for r in records if not r.get("collection_timestamp"))
        
        if missing_sha > 0 or missing_timestamp > 0:
            checks["provenance"]["pass"] = False
            checks["provenance"]["issues"].append(
                f"Missing SHAs: {missing_sha}, Missing timestamps: {missing_timestamp}"
            )
        
        # Field completeness
        for field in required_fields + ["head_sha", "collection_timestamp"]:
            count = sum(1 for r in records if r.get(field))
            checks["field_completeness"][field] = {
                "complete": count,
                "total": len(records),
                "percentage": (count / len(records) * 100) if records else 0
            }
        
        # Print results
        for check_name, result in checks.items():
            if check_name == "field_completeness":
                print(f"\n{check_name}:")
                for field, stats in result.items():
                    pct = stats["percentage"]
                    status = "✓" if stats["complete"] == stats["total"] else "✗"
                    print(f"  {status} {field}: {stats['complete']}/{stats['total']} ({pct:.1f}%)")
            else:
                status = "✓ PASS" if result["pass"] else "✗ FAIL"
                print(f"{check_name}: {status}")
                if result["issues"]:
                    for issue in result["issues"][:3]:
                        print(f"  - {issue}")
        
        # Overall verdict
        all_pass = all(c["pass"] for c in [
            checks["schema_validation"],
            checks["deduplication"],
            checks["provenance"]
        ])
        
        return checks


def main():
    print("\n" + "█" * 80)
    print("█ ConfigDrift Multi-Repository Dataset v4 - Recovery & Validation")
    print("█" * 80)
    
    # Create output directories
    V4_DATASET.parent.mkdir(parents=True, exist_ok=True)
    
    # Load v3 dataset
    print("\nLoading v3 dataset...")
    v3_records = []
    with open(V3_DATASET, "r", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        v3_records = list(reader)
    print(f"Loaded {len(v3_records)} records from v3")
    
    # Initialize recovery system
    recovery = DatasetRecovery()
    
    # Phase 1: Recover pilot records
    recovered_records = recovery.recover_pilot_records()
    
    # Phase 2: Assess all repositories
    repo_assessments = recovery.assess_all_repositories()
    
    # Phase 3: Audit contamination
    contamination_audit = recovery.audit_contamination(v3_records)
    recovery.recovery_log["contamination_audit"] = contamination_audit
    
    # Phase 4: Rebuild dataset
    v4_records, decisions = recovery.rebuild_consolidated_dataset(
        recovered_records,
        repo_assessments,
        contamination_audit,
        v3_records
    )
    
    # Phase 5: Integrity checks
    integrity_checks = recovery.run_integrity_checks(v4_records)
    
    # Determine verdict
    print("\n" + "=" * 80)
    print("FINAL VERDICT")
    print("=" * 80)
    
    critical_issues = []
    
    # Check for unrecoverable records
    if recovery.recovery_log["records_unrecoverable"]:
        critical_issues.append(
            f"Unrecoverable pilot records: {len(recovery.recovery_log['records_unrecoverable'])}"
        )
    
    # Check integrity
    if not integrity_checks["provenance"]["pass"]:
        critical_issues.append("Provenance validation failed")
    
    if not integrity_checks["schema_validation"]["pass"]:
        critical_issues.append("Schema validation failed")
    
    if not integrity_checks["deduplication"]["pass"]:
        critical_issues.append("Deduplication failed")
    
    if critical_issues:
        recovery.validation_report["verdict"] = "FAIL"
        recovery.validation_report["issues"] = critical_issues
        print("VERDICT: FAIL")
        for issue in critical_issues:
            print(f"  ✗ {issue}")
    else:
        recovery.validation_report["verdict"] = "PASS"
        print("VERDICT: PASS - Dataset ready for annotation")
    
    # Calculate statistics
    recovery.recovery_log["statistics"] = {
        "v3_records": len(v3_records),
        "recovered_records": len(recovered_records),
        "unrecoverable_records": len(recovery.recovery_log["records_unrecoverable"]),
        "v4_records": len(v4_records),
        "excluded_repositories": len(decisions["excluded_repositories"]),
        "excluded_records": len(decisions["excluded_records"]),
    }
    
    recovery.validation_report["metrics"] = {
        "v3_total": len(v3_records),
        "v4_total": len(v4_records),
        "recovered": len(recovered_records),
        "unrecoverable": len(recovery.recovery_log["records_unrecoverable"]),
        "excluded_repos": len(decisions["excluded_repositories"]),
        "excluded_records": len(decisions["excluded_records"]),
    }
    
    recovery.validation_report["data_integrity"] = integrity_checks
    
    # Save v4 dataset
    print("\nWriting v4 dataset...")
    if v4_records:
        fieldnames = list(v4_records[0].keys())
        with open(V4_DATASET, "w", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(f, fieldnames=fieldnames)
            writer.writeheader()
            writer.writerows(v4_records)
        print(f"Saved {len(v4_records)} records to {V4_DATASET}")
    
    # Save logs and reports
    with open(RECOVERY_LOG, "w", encoding="utf-8") as f:
        json.dump(recovery.recovery_log, f, indent=2)
    print(f"Saved recovery log to {RECOVERY_LOG}")
    
    with open(VALIDATION_REPORT, "w", encoding="utf-8") as f:
        json.dump(recovery.validation_report, f, indent=2)
    print(f"Saved validation report to {VALIDATION_REPORT}")
    
    print("\n" + "=" * 80)
    print(f"DATASET RECOVERY COMPLETE")
    print(f"Verdict: {recovery.validation_report['verdict']}")
    print("=" * 80 + "\n")
    
    return 0 if recovery.validation_report['verdict'] == "PASS" else 1


if __name__ == "__main__":
    sys.exit(main())
