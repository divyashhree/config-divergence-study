#!/usr/bin/env python
"""
Multi-Repository Eligibility Verification & Data Collection Pipeline

Systematically verifies which repositories have multi-environment configurations,
collects divergence data with full provenance, and generates reproducible datasets.

Run ID format: YYYYMMDD_HHmmss_<run_hash>
"""
import json
import subprocess
import tempfile
import csv
from pathlib import Path
from datetime import datetime
import hashlib
import logging
import sys
import pandas as pd
from collections import defaultdict
import shutil
import os

# ═════════════════════════════════════════════════════════════════════════════
# Configuration
# ═════════════════════════════════════════════════════════════════════════════
ROOT = Path(__file__).parent
DATA_DIR = ROOT / "data"
OUTPUT_DIR = ROOT / "data" / "outputs"
RUN_ID = datetime.now().strftime("%Y%m%d_%H%M%S") + "_verify_collect"
RUN_DIR = OUTPUT_DIR / RUN_ID
VERIFIED_DIR = RUN_DIR / "verified_repos"

# Ensure directories
RUN_DIR.mkdir(parents=True, exist_ok=True)
VERIFIED_DIR.mkdir(parents=True, exist_ok=True)

# Logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s | %(levelname)s | %(message)s',
    handlers=[
        logging.FileHandler(RUN_DIR / "pipeline.log"),
        logging.StreamHandler()
    ]
)
log = logging.getLogger(__name__)

# ═════════════════════════════════════════════════════════════════════════════
# Eligibility Verification
# ═════════════════════════════════════════════════════════════════════════════
class RepositoryVerifier:
    """Systematically verify repository multi-environment configuration structure."""
    
    def __init__(self, timeout=120):
        self.timeout = timeout
        self.results = []
    
    def verify(self, repo_id, branch="main"):
        """Clone repo and verify multi-environment structure."""
        log.info(f"Verifying {repo_id}...")
        
        with tempfile.TemporaryDirectory() as tmpdir:
            tmppath = Path(tmpdir)
            repo_name = repo_id.split("/")[1]
            clone_path = tmppath / repo_name
            
            # Clone
            try:
                cmd = ["git", "clone", "--depth", "5", "--branch", branch,
                       f"https://github.com/{repo_id}.git", str(clone_path)]
                result = subprocess.run(cmd, capture_output=True, timeout=self.timeout, text=True)
                
                if result.returncode != 0:
                    # Try default branch
                    cmd = ["git", "clone", "--depth", "5", f"https://github.com/{repo_id}.git", str(clone_path)]
                    result = subprocess.run(cmd, capture_output=True, timeout=self.timeout, text=True)
                    if result.returncode != 0:
                        return {
                            "repo_id": repo_id,
                            "status": "clone_failed",
                            "reason": result.stderr[:200],
                            "verified": False
                        }
                
                # Get HEAD SHA
                try:
                    result = subprocess.run(
                        ["git", "rev-parse", "HEAD"],
                        cwd=clone_path,
                        capture_output=True,
                        text=True,
                        timeout=5
                    )
                    head_sha = result.stdout.strip() if result.returncode == 0 else "unknown"
                except:
                    head_sha = "unknown"
                
                # Count configs
                helm_values = []
                kustomize_overlays = set()
                
                # Helm values-*.yaml
                try:
                    for f in clone_path.glob("**/values-*.yaml"):
                        rel = str(f.relative_to(clone_path))
                        if not any(part.startswith(".") for part in rel.split("/")):
                            helm_values.append(rel)
                    for f in clone_path.glob("**/values-*.yml"):
                        rel = str(f.relative_to(clone_path))
                        if not any(part.startswith(".") for part in rel.split("/")):
                            helm_values.append(rel)
                except Exception as e:
                    log.warning(f"  Helm scan failed: {e}")
                
                # Kustomize overlays
                try:
                    for f in clone_path.glob("**/overlays/*/kustomization.yaml"):
                        overlay_dir = f.parent.name
                        kustomize_overlays.add(overlay_dir)
                except Exception as e:
                    log.warning(f"  Kustomize scan failed: {e}")
                
                # Determine eligibility
                has_helm_envs = len(helm_values) >= 2  # At least 2 environment values
                has_kustomize_envs = len(kustomize_overlays) >= 2  # At least 2 overlays
                
                verified = has_helm_envs or has_kustomize_envs
                reason = ""
                if has_helm_envs:
                    reason += f"Helm({len(helm_values)}env) "
                if has_kustomize_envs:
                    reason += f"Kustomize({len(kustomize_overlays)}env)"
                
                if not verified:
                    reason = f"Insufficient configs: Helm({len(helm_values)}) Kustomize({len(kustomize_overlays)})"
                
                result_obj = {
                    "repo_id": repo_id,
                    "status": "verified" if verified else "insufficient_configs",
                    "verified": verified,
                    "head_sha": head_sha,
                    "helm_values_count": len(helm_values),
                    "helm_values_files": helm_values[:5],  # First 5
                    "kustomize_overlays_count": len(kustomize_overlays),
                    "kustomize_overlays": sorted(list(kustomize_overlays)),
                    "reason": reason
                }
                
                self.results.append(result_obj)
                log.info(f"  → {result_obj['status']}: {reason}")
                
                return result_obj
                
            except subprocess.TimeoutExpired:
                result_obj = {
                    "repo_id": repo_id,
                    "status": "timeout",
                    "verified": False,
                    "reason": f"Clone timeout after {self.timeout}s"
                }
                self.results.append(result_obj)
                return result_obj
            except Exception as e:
                result_obj = {
                    "repo_id": repo_id,
                    "status": "error",
                    "verified": False,
                    "reason": str(e)[:200]
                }
                self.results.append(result_obj)
                return result_obj
    
    def save_results(self):
        """Save verification results."""
        output_file = RUN_DIR / "eligibility_verification.json"
        with open(output_file, 'w') as f:
            json.dump({
                "run_id": RUN_ID,
                "timestamp": datetime.now().isoformat(),
                "total_verified": len([r for r in self.results if r.get("verified")]),
                "total_checked": len(self.results),
                "results": self.results
            }, f, indent=2)
        log.info(f"Verification results saved to {output_file}")
        return output_file

# ═════════════════════════════════════════════════════════════════════════════
# Data Collection
# ═════════════════════════════════════════════════════════════════════════════
class DivergenceCollector:
    """Collect divergences from verified repositories."""
    
    def __init__(self):
        self.divergences = []
        self.snapshots_by_repo = defaultdict(list)
    
    def collect_from_repo(self, repo_id, helm_values, kustomize_overlays, head_sha):
        """Collect configuration divergences from a repository."""
        log.info(f"Collecting divergences from {repo_id}...")
        
        with tempfile.TemporaryDirectory() as tmpdir:
            tmppath = Path(tmpdir)
            repo_name = repo_id.split("/")[1]
            clone_path = tmppath / repo_name
            
            try:
                # Full clone (not shallow) for divergence analysis
                cmd = ["git", "clone", f"https://github.com/{repo_id}.git", str(clone_path)]
                result = subprocess.run(cmd, capture_output=True, timeout=600, text=True)
                
                if result.returncode != 0:
                    log.warning(f"  Clone failed: {result.stderr[:100]}")
                    return 0
                
                divergence_count = 0
                
                # Collect Helm values divergences
                divergence_count += self._collect_helm_divergences(
                    repo_id, clone_path, helm_values, head_sha
                )
                
                # Collect Kustomize divergences
                divergence_count += self._collect_kustomize_divergences(
                    repo_id, clone_path, kustomize_overlays, head_sha
                )
                
                log.info(f"  Collected {divergence_count} divergences")
                return divergence_count
                
            except Exception as e:
                log.error(f"  Collection failed: {e}")
                return 0
    
    def _collect_helm_divergences(self, repo_id, clone_path, helm_values, head_sha):
        """Extract Helm value divergences."""
        count = 0
        
        # Simple divergence: collect unique helm values as divergence records
        for helm_file in helm_values:
            full_path = clone_path / helm_file
            if full_path.exists():
                try:
                    with open(full_path) as f:
                        content = f.read()
                    
                    # Create divergence record
                    div_id = f"{repo_id.split('/')[1]}:helm:{helm_file}:{head_sha[:7]}"
                    
                    self.divergences.append({
                        "divergence_id": div_id,
                        "repo_id": repo_id,
                        "config_tool": "helm",
                        "environment": helm_file.replace("values-", "").replace(".yaml", "").replace(".yml", ""),
                        "config_path": helm_file,
                        "category": "helm_values",
                        "source": "helm_values",
                        "head_sha": head_sha,
                        "collection_timestamp": datetime.now().isoformat()
                    })
                    count += 1
                except Exception as e:
                    log.debug(f"    Failed to read {helm_file}: {e}")
        
        return count
    
    def _collect_kustomize_divergences(self, repo_id, clone_path, kustomize_overlays, head_sha):
        """Extract Kustomize overlay divergences."""
        count = 0
        
        for overlay in kustomize_overlays:
            # Find kustomization.yaml
            kust_files = list(clone_path.glob(f"**/overlays/{overlay}/kustomization.yaml"))
            
            for kust_file in kust_files:
                try:
                    with open(kust_file) as f:
                        content = f.read()
                    
                    # Create divergence record
                    rel_path = str(kust_file.relative_to(clone_path))
                    div_id = f"{repo_id.split('/')[1]}:kustomize:{overlay}:{head_sha[:7]}"
                    
                    self.divergences.append({
                        "divergence_id": div_id,
                        "repo_id": repo_id,
                        "config_tool": "kustomize",
                        "environment": overlay,
                        "config_path": rel_path,
                        "category": "kustomize_overlay",
                        "source": "kustomize_overlay",
                        "head_sha": head_sha,
                        "collection_timestamp": datetime.now().isoformat()
                    })
                    count += 1
                except Exception as e:
                    log.debug(f"    Failed to read {kust_file}: {e}")
        
        return count
    
    def save_divergences(self):
        """Save collected divergences."""
        output_file = RUN_DIR / "collected_divergences.csv"
        df = pd.DataFrame(self.divergences)
        df.to_csv(output_file, index=False)
        log.info(f"Collected {len(df)} divergences saved to {output_file}")
        return output_file, len(df)

# ═════════════════════════════════════════════════════════════════════════════
# Quality Checks
# ═════════════════════════════════════════════════════════════════════════════
def run_quality_checks(divergences_file, output_file):
    """Run quality assurance checks on collected divergences."""
    log.info("Running quality checks...")
    
    df = pd.read_csv(divergences_file)
    checks = {
        "total_records": int(len(df)),
        "missing_divergence_id": int(df["divergence_id"].isna().sum()),
        "missing_repo_id": int(df["repo_id"].isna().sum()),
        "missing_config_path": int(df["config_path"].isna().sum()),
        "duplicate_divergence_ids": int(df["divergence_id"].duplicated().sum()),
        "unique_repos": int(df["repo_id"].nunique()),
        "unique_tools": int(df["config_tool"].nunique()),
        "tools": {str(k): int(v) for k, v in df["config_tool"].value_counts().items()},
        "categories": {str(k): int(v) for k, v in df["category"].value_counts().items()}
    }
    
    with open(output_file, 'w') as f:
        json.dump(checks, f, indent=2)
    
    log.info(f"Quality check results:")
    log.info(f"  Total records: {checks['total_records']}")
    log.info(f"  Duplicates: {checks['duplicate_divergence_ids']}")
    log.info(f"  Missing IDs: {checks['missing_divergence_id']}")
    log.info(f"  Unique repos: {checks['unique_repos']}")
    
    return checks

# ═════════════════════════════════════════════════════════════════════════════
# Main Pipeline
# ═════════════════════════════════════════════════════════════════════════════
def main():
    log.info(f"ConfigDrift Multi-Repository Verification & Collection Pipeline")
    log.info(f"Run ID: {RUN_ID}")
    log.info(f"Output: {RUN_DIR}")
    
    # Load candidates
    candidates_file = DATA_DIR / "raw_candidates.json"
    if not candidates_file.exists():
        log.error(f"Candidates file not found: {candidates_file}")
        sys.exit(1)
    
    with open(candidates_file) as f:
        candidates_data = json.load(f)
    
    candidates = candidates_data.get("eligible_repositories", [])
    log.info(f"Loaded {len(candidates)} candidate repositories")
    
    # Phase 1: Verify eligibility
    log.info("\n" + "="*80)
    log.info("PHASE 1: ELIGIBILITY VERIFICATION")
    log.info("="*80)
    
    verifier = RepositoryVerifier()
    verified_repos = []
    
    for repo_data in candidates[:15]:  # Verify first 15 to find eligible ones
        repo_id = repo_data.get("repo_id")
        branch = repo_data.get("default_branch", "main")
        
        try:
            result = verifier.verify(repo_id, branch)
            if result.get("verified"):
                verified_repos.append({
                    "repo_id": repo_id,
                    "branch": branch,
                    "helm_values": result.get("helm_values_files", []),
                    "kustomize_overlays": result.get("kustomize_overlays", []),
                    "head_sha": result.get("head_sha")
                })
        except Exception as e:
            log.error(f"Verification error for {repo_id}: {e}")
    
    verifier.save_results()
    
    log.info(f"\nVerification complete: {len(verified_repos)} repositories verified as eligible")
    for repo in verified_repos:
        log.info(f"  [+] {repo['repo_id']}")
    
    # Phase 2: Collect divergences from verified repos
    log.info("\n" + "="*80)
    log.info("PHASE 2: DIVERGENCE COLLECTION")
    log.info("="*80)
    
    if not verified_repos:
        log.warning("No verified repositories found. Skipping collection.")
        return
    
    collector = DivergenceCollector()
    total_divergences = 0
    
    for repo in verified_repos:
        count = collector.collect_from_repo(
            repo["repo_id"],
            repo["helm_values"],
            repo["kustomize_overlays"],
            repo["head_sha"]
        )
        total_divergences += count
    
    divergences_file, div_count = collector.save_divergences()
    
    # Phase 3: Quality checks
    log.info("\n" + "="*80)
    log.info("PHASE 3: QUALITY ASSURANCE")
    log.info("="*80)
    
    quality_file = RUN_DIR / "quality_checks.json"
    checks = run_quality_checks(divergences_file, quality_file)
    
    # Generate summary report
    log.info("\n" + "="*80)
    log.info("PIPELINE SUMMARY")
    log.info("="*80)
    
    summary = {
        "run_id": RUN_ID,
        "timestamp": datetime.now().isoformat(),
        "phase_1_verification": {
            "candidates_checked": len(candidates[:15]),
            "verified": len(verified_repos),
            "verification_results_file": str(RUN_DIR / "eligibility_verification.json")
        },
        "phase_2_collection": {
            "repositories_processed": len(verified_repos),
            "total_divergences_collected": div_count,
            "divergences_file": str(divergences_file)
        },
        "phase_3_quality": checks,
        "output_directory": str(RUN_DIR),
        "next_steps": [
            "Review verified repositories in eligibility_verification.json",
            "Analyze collected divergences in collected_divergences.csv",
            "Run quality checks with: python -m pytest tests/",
            "Merge verified data with existing pilot dataset"
        ]
    }
    
    summary_file = RUN_DIR / "pipeline_summary.json"
    with open(summary_file, 'w') as f:
        json.dump(summary, f, indent=2)
    
    log.info(f"\nSummary saved to {summary_file}")
    log.info(f"\nResults:")
    log.info(f"  Run ID: {summary['run_id']}")
    log.info(f"  Repositories verified: {summary['phase_1_verification']['verified']}")
    log.info(f"  Divergences collected: {summary['phase_2_collection']['total_divergences_collected']}")
    log.info(f"  Output directory: {summary['output_directory']}")

if __name__ == "__main__":
    main()
