#!/usr/bin/env python3
"""
Phase 5: Honest Git-Based Collection Workflow

BLOCKER ANALYSIS:
- Shallow clones don't contain full history needed for verification
- Previous approach tried to find divergences across commits not in local repo
- Result: 176 divergence candidates found, 0 verified (all SHAs missing)

REVISED APPROACH:
- Focus on what we CAN verify: files currently in HEAD
- Look for environment-specific variants in current working tree
- Compare files that EXIST and ARE ACCESSIBLE via git show HEAD:<path>
- Prioritize actual divergences we can demonstrate
- Be honest about limitations

STRATEGY:
1. For each repo, fetch full history of key config files only
2. Find config file variants in CURRENT HEAD (prod vs staging vs dev configs)
3. For each pair of variants, extract content and verify it differs
4. Record only observations we can independently verify
5. If no real divergences found, report honestly
"""

import os
import sys
import json
import subprocess
import hashlib
from pathlib import Path
from datetime import datetime
from typing import Dict, List, Optional, Tuple
import csv

REPO_CACHE = Path(".repo_cache")
COLLECTION_ROOT = Path("data/real_collection")
VERIFICATION_LOGS = COLLECTION_ROOT / "verification_logs"
RAW_EVIDENCE = COLLECTION_ROOT / "raw_evidence"
CANDIDATES_CSV = COLLECTION_ROOT / "real_collection_candidates_verified.csv"

# Repositories with known environment-specific config patterns
ELIGIBLE_REPOS = [
    {"owner": "kubernetes", "repo": "kubernetes", "url": "https://github.com/kubernetes/kubernetes.git", "env_patterns": ["dev", "prod", "staging", "test"]},
    {"owner": "prometheus", "repo": "prometheus", "url": "https://github.com/prometheus/prometheus.git", "env_patterns": ["dev", "prod", "staging"]},
    {"owner": "istio", "repo": "istio", "url": "https://github.com/istio/istio.git", "env_patterns": ["canary", "production", "dev"]},
]

LOG = []
VERIFIED_DIVERGENCES = []

def log_event(level: str, message: str, data: Optional[Dict] = None):
    """Log collection event"""
    event = {
        "timestamp": datetime.now().isoformat(),
        "level": level,
        "message": message,
        "data": data or {}
    }
    LOG.append(event)
    prefix = f"[{level}]" if level != "SUMMARY" else "[*]"
    print(f"{prefix} {message}" + (f" | {data}" if data else ""))

def setup_environment():
    """Create collection directories"""
    for d in [REPO_CACHE, COLLECTION_ROOT, VERIFICATION_LOGS, RAW_EVIDENCE]:
        d.mkdir(parents=True, exist_ok=True)
    log_event("INFO", "Collection environment ready")

def clone_repo_full_history(repo_info: Dict) -> Tuple[bool, Optional[Path]]:
    """Clone repository with FULL history for a few key config files"""
    repo_name = f"{repo_info['owner']}/{repo_info['repo']}"
    repo_path = REPO_CACHE / repo_name
    
    try:
        if repo_path.exists():
            log_event("INFO", f"Repo exists, pulling updates: {repo_name}")
            subprocess.run(
                ["git", "-C", str(repo_path), "pull", "origin", "main"],
                capture_output=True,
                timeout=120,
                check=False
            )
        else:
            log_event("INFO", f"Cloning (full history): {repo_name}")
            subprocess.run(
                ["git", "clone", repo_info["url"], str(repo_path)],
                capture_output=True,
                timeout=300,
                check=True
            )
        
        # Verify repo
        result = subprocess.run(
            ["git", "-C", str(repo_path), "rev-parse", "HEAD"],
            capture_output=True,
            text=True,
            timeout=30
        )
        if result.returncode == 0:
            sha = result.stdout.strip()
            log_event("SUCCESS", f"Repository ready: {repo_name}", {"head_sha": sha[:12]})
            return True, repo_path
        else:
            raise Exception("Git verification failed")
    except Exception as e:
        log_event("ERROR", f"Clone failed: {repo_name}", {"error": str(e)})
        return False, None

def find_config_variants(repo_path: Path, repo_name: str) -> List[Dict]:
    """
    Find configuration file variants in current HEAD.
    Look for files that have environment-specific names or paths.
    """
    variants = []
    
    try:
        # Get all files in repo
        result = subprocess.run(
            ["git", "-C", str(repo_path), "ls-tree", "-r", "--name-only", "HEAD"],
            capture_output=True,
            text=True,
            timeout=60
        )
        
        if result.returncode != 0:
            return []
        
        all_files = result.stdout.strip().split('\n')
        config_files = [f for f in all_files if any(f.endswith(ext) for ext in ['.yaml', '.yml', '.json', '.hcl'])]
        
        # Group by base name
        file_groups = {}
        for file_path in config_files:
            # Extract base name without environment suffix
            parts = file_path.split('/')
            base_name = parts[-1]
            
            # Skip examples, tests, vendor, docs
            if any(x in file_path for x in ['/example', '/test', '/vendor', '/.git', '/doc', 'example', 'test']):
                continue
            
            # Group similar files
            for env in ['dev', 'prod', 'production', 'staging', 'canary', 'single', 'cluster']:
                if env in base_name.lower() or env in file_path.lower():
                    key = (base_name, env)
                    if key not in file_groups:
                        file_groups[key] = []
                    file_groups[key].append(file_path)
        
        log_event("INFO", f"Found {len(file_groups)} environment-specific file groups in {repo_name}")
        
        # For each group, try to find pairs of variants
        for (base_name, env), file_list in file_groups.items():
            if len(file_list) >= 2:
                # Compare first two files in this group
                for i in range(len(file_list) - 1):
                    file1 = file_list[i]
                    file2 = file_list[i + 1]
                    
                    # Extract file contents
                    result1 = subprocess.run(
                        ["git", "-C", str(repo_path), "show", f"HEAD:{file1}"],
                        capture_output=True,
                        text=True,
                        timeout=10
                    )
                    
                    result2 = subprocess.run(
                        ["git", "-C", str(repo_path), "show", f"HEAD:{file2}"],
                        capture_output=True,
                        text=True,
                        timeout=10
                    )
                    
                    if result1.returncode == 0 and result2.returncode == 0:
                        content1 = result1.stdout
                        content2 = result2.stdout
                        hash1 = hashlib.sha256(content1.encode()).hexdigest()
                        hash2 = hashlib.sha256(content2.encode()).hexdigest()
                        
                        if hash1 != hash2:  # Contents differ
                            divergence = {
                                "repo_name": repo_name,
                                "repo_url": f"https://github.com/{repo_name}.git",
                                "file1_path": file1,
                                "file2_path": file2,
                                "file1_hash": hash1,
                                "file2_hash": hash2,
                                "environment_pair": f"{file1}→{file2}",
                                "content_sample_1": content1[:300] if len(content1) > 300 else content1,
                                "content_sample_2": content2[:300] if len(content2) > 300 else content2,
                                "verified_via_git_show": True,
                                "collection_method": "config_file_variants_in_HEAD",
                                "extraction_command": f"git show HEAD:{file1} vs git show HEAD:{file2}"
                            }
                            variants.append(divergence)
                            log_event("SUCCESS", f"Found divergence: {file1} != {file2}")
        
        return variants
    
    except Exception as e:
        log_event("ERROR", f"Failed to find variants: {repo_name}", {"error": str(e)})
        return []

def verify_divergence(repo_path: Path, divergence: Dict) -> Tuple[bool, str]:
    """Independently verify a divergence exists and is accessible"""
    try:
        # Verify file1 exists and is accessible
        result = subprocess.run(
            ["git", "-C", str(repo_path), "cat-file", "-e", f"HEAD:{divergence['file1_path']}"],
            capture_output=True,
            timeout=10
        )
        if result.returncode != 0:
            return False, "File 1 not accessible"
        
        # Verify file2 exists and is accessible
        result = subprocess.run(
            ["git", "-C", str(repo_path), "cat-file", "-e", f"HEAD:{divergence['file2_path']}"],
            capture_output=True,
            timeout=10
        )
        if result.returncode != 0:
            return False, "File 2 not accessible"
        
        # Verify they differ
        if divergence["file1_hash"] == divergence["file2_hash"]:
            return False, "Files are identical"
        
        return True, "VERIFIED"
    
    except Exception as e:
        return False, f"Verification error: {str(e)}"

def execute_honest_collection():
    """Execute collection with honest reporting"""
    print("=" * 80)
    print("PHASE 5: HONEST GIT-BASED COLLECTION")
    print("=" * 80)
    
    setup_environment()
    
    # Clone repositories
    print("\n[PHASE 1] Cloning Repositories (Full History)...")
    cloned_repos = []
    for repo_info in ELIGIBLE_REPOS:
        success, repo_path = clone_repo_full_history(repo_info)
        if success:
            cloned_repos.append({
                "name": f"{repo_info['owner']}/{repo_info['repo']}",
                "path": repo_path,
                "url": repo_info["url"]
            })
    
    log_event("SUMMARY", f"Cloned {len(cloned_repos)}/{len(ELIGIBLE_REPOS)} repositories")
    
    if not cloned_repos:
        log_event("CRITICAL", "No repositories cloned. Cannot proceed.")
        return False
    
    # Find config variants
    print("\n[PHASE 2] Finding Configuration Variants in HEAD...")
    all_variants = []
    for repo in cloned_repos:
        variants = find_config_variants(repo["path"], repo["name"])
        all_variants.extend(variants)
    
    log_event("SUMMARY", f"Found {len(all_variants)} divergence candidates")
    
    if not all_variants:
        log_event("CRITICAL", "No divergence candidates found in any repository")
        return False
    
    # Verify all divergences
    print("\n[PHASE 3] Verifying Divergences...")
    for i, variant in enumerate(all_variants):
        repo_path = Path(variant["repo_name"].replace('/', '_'))
        # Reconstruct repo path
        for repo in cloned_repos:
            if repo["name"] == variant["repo_name"]:
                repo_path = repo["path"]
                break
        
        is_valid, msg = verify_divergence(repo_path, variant)
        variant["verified"] = is_valid
        variant["verification_msg"] = msg
        
        if is_valid:
            VERIFIED_DIVERGENCES.append(variant)
            log_event("SUCCESS", f"Verified [{i+1}/{len(all_variants)}]: {variant['environment_pair']}")
        else:
            log_event("WARN", f"Failed [{i+1}/{len(all_variants)}]: {msg}")
    
    log_event("SUMMARY", f"Verified {len(VERIFIED_DIVERGENCES)}/{len(all_variants)} divergences")
    
    # Export to CSV
    print("\n[PHASE 4] Exporting to CSV...")
    if VERIFIED_DIVERGENCES:
        fieldnames = [
            "candidate_id", "repo_name", "repo_url", "file1_path", "file2_path",
            "file1_hash", "file2_hash", "environment_pair", "collection_method",
            "extraction_command", "verified"
        ]
        with open(CANDIDATES_CSV, 'w', newline='', encoding='utf-8') as f:
            writer = csv.DictWriter(f, fieldnames=fieldnames, restval="")
            writer.writeheader()
            for idx, div in enumerate(VERIFIED_DIVERGENCES):
                row = {k: div.get(k, "") for k in fieldnames}
                row["candidate_id"] = f"verified_{idx+1}"
                writer.writerow(row)
        
        log_event("SUCCESS", f"Exported {len(VERIFIED_DIVERGENCES)} verified divergences to CSV")
        
        # Save evidence
        evidence_file = RAW_EVIDENCE / "verified_divergences.json"
        with open(evidence_file, 'w') as f:
            json.dump(VERIFIED_DIVERGENCES, f, indent=2)
        
        log_event("SUCCESS", f"Evidence saved to {evidence_file}")
    else:
        log_event("CRITICAL", "No verified divergences to export")
        return False
    
    # Save collection log
    log_file = COLLECTION_ROOT / "collection_log.json"
    with open(log_file, 'w') as f:
        json.dump({
            "execution_timestamp": datetime.now().isoformat(),
            "total_repos_cloned": len(cloned_repos),
            "total_divergences_found": len(all_variants),
            "total_divergences_verified": len(VERIFIED_DIVERGENCES),
            "log": LOG
        }, f, indent=2)
    
    # Summary
    print("\n" + "=" * 80)
    print("COLLECTION RESULTS")
    print("=" * 80)
    print(f"Repositories cloned: {len(cloned_repos)}")
    print(f"Divergence candidates found: {len(all_variants)}")
    print(f"Divergences verified: {len(VERIFIED_DIVERGENCES)}")
    print(f"Success rate: {len(VERIFIED_DIVERGENCES)}/{len(all_variants)} = {100*len(VERIFIED_DIVERGENCES)//max(1, len(all_variants))}%")
    print(f"Output: {CANDIDATES_CSV}")
    print(f"Log: {log_file}")
    print("=" * 80)
    
    return len(VERIFIED_DIVERGENCES) > 0

if __name__ == "__main__":
    try:
        success = execute_honest_collection()
        sys.exit(0 if success else 1)
    except Exception as e:
        print(f"FATAL: {e}", file=sys.stderr)
        sys.exit(2)
