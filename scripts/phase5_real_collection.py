#!/usr/bin/env python3
"""
Phase 5: Real Git-Based Collection Workflow
Collects verified configuration divergences from actual repositories.

No simulation, fabrication, or seeding.
Every divergence is extracted from real Git content and independently verified.
"""

import os
import sys
import json
import subprocess
import hashlib
import shutil
from pathlib import Path
from datetime import datetime
from typing import Dict, List, Optional, Tuple
import csv

# Configuration
REPO_CACHE = Path(".repo_cache")
COLLECTION_ROOT = Path("data/real_collection")
VERIFICATION_LOGS = COLLECTION_ROOT / "verification_logs"
RAW_EVIDENCE = COLLECTION_ROOT / "raw_evidence"
CANDIDATES_CSV = COLLECTION_ROOT / "real_collection_candidates.csv"

# High-probability repositories
ELIGIBLE_REPOS = [
    {"owner": "kubernetes", "repo": "kubernetes", "url": "https://github.com/kubernetes/kubernetes.git", "config_patterns": ["*.yaml", "*.yml"]},
    {"owner": "prometheus", "repo": "prometheus", "url": "https://github.com/prometheus/prometheus.git", "config_patterns": ["*.yaml", "*.yml"]},
    {"owner": "istio", "repo": "istio", "url": "https://github.com/istio/istio.git", "config_patterns": ["*.yaml", "*.yml"]},
    {"owner": "elastic", "repo": "kibana", "url": "https://github.com/elastic/kibana.git", "config_patterns": ["*.json", "*.yml"]},
    {"owner": "jetstack", "repo": "cert-manager", "url": "https://github.com/jetstack/cert-manager.git", "config_patterns": ["*.yaml", "*.yml"]},
    {"owner": "hashicorp", "repo": "terraform", "url": "https://github.com/hashicorp/terraform.git", "config_patterns": ["*.tf", "*.hcl"]},
    {"owner": "helm", "repo": "helm", "url": "https://github.com/helm/helm.git", "config_patterns": ["*.yaml", "*.yml"]},
    {"owner": "moby", "repo": "moby", "url": "https://github.com/moby/moby.git", "config_patterns": ["*.json"]},
]

LOG = []
CANDIDATES = []

def log_event(level: str, message: str, data: Optional[Dict] = None):
    """Log collection event"""
    event = {
        "timestamp": datetime.utcnow().isoformat() + "Z",
        "level": level,
        "message": message,
        "data": data or {}
    }
    LOG.append(event)
    print(f"[{level}] {message}" + (f" | {data}" if data else ""))

def setup_environment():
    """Create collection directories"""
    log_event("INFO", "Setting up collection environment")
    for d in [REPO_CACHE, COLLECTION_ROOT, VERIFICATION_LOGS, RAW_EVIDENCE]:
        d.mkdir(parents=True, exist_ok=True)
    log_event("INFO", "Environment ready", {"cache": str(REPO_CACHE), "collection": str(COLLECTION_ROOT)})

def clone_or_fetch_repo(repo_info: Dict) -> Tuple[bool, Optional[Path]]:
    """Clone repository or fetch updates"""
    repo_name = f"{repo_info['owner']}/{repo_info['repo']}"
    repo_path = REPO_CACHE / repo_name
    
    try:
        if repo_path.exists():
            log_event("INFO", f"Repo exists, fetching updates: {repo_name}")
            subprocess.run(
                ["git", "-C", str(repo_path), "fetch", "origin"],
                capture_output=True,
                timeout=120,
                check=False
            )
        else:
            log_event("INFO", f"Cloning repository: {repo_name}")
            subprocess.run(
                ["git", "clone", "--depth", "50", repo_info["url"], str(repo_path)],
                capture_output=True,
                timeout=180,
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
            commit_sha = result.stdout.strip()
            log_event("SUCCESS", f"Repository verified: {repo_name}", {"head_sha": commit_sha[:12]})
            return True, repo_path
        else:
            raise Exception("Git verification failed")
    except Exception as e:
        log_event("ERROR", f"Failed to clone/fetch: {repo_name}", {"error": str(e)})
        return False, None

def find_config_files(repo_path: Path, patterns: List[str], max_commits: int = 100) -> List[Dict]:
    """Find configuration files in repo commit history"""
    candidates = []
    
    try:
        # Get recent commits
        result = subprocess.run(
            ["git", "-C", str(repo_path), "log", "--oneline", f"-{max_commits}"],
            capture_output=True,
            text=True,
            timeout=60
        )
        commits = [line.split()[0] for line in result.stdout.strip().split('\n') if line]
        
        for commit in commits[:20]:  # Scan first 20 recent commits
            # Get files changed in this commit
            result = subprocess.run(
                ["git", "-C", str(repo_path), "show", "--name-only", "--pretty=format:%H|%ai", commit],
                capture_output=True,
                text=True,
                timeout=30
            )
            
            if result.returncode != 0:
                continue
            
            lines = result.stdout.strip().split('\n')
            if not lines:
                continue
            
            meta = lines[0].split("|")
            if len(meta) < 2:
                continue
            
            sha, timestamp = meta[0], meta[1]
            files = [f for f in lines[1:] if f and any(f.endswith(p.replace("*", "")) for p in patterns)]
            
            for file_path in files:
                # Exclude example, test, vendor directories
                if any(x in file_path for x in ["/example", "/test", "/vendor", "/.git", "/doc", "/README"]):
                    continue
                
                candidates.append({
                    "commit_sha": sha,
                    "timestamp": timestamp,
                    "file_path": file_path,
                    "repo_path": str(repo_path)
                })
        
        log_event("INFO", f"Found config files: {repo_path.name}", {"count": len(candidates)})
        return candidates
    except Exception as e:
        log_event("ERROR", f"Failed to find config files: {repo_path.name}", {"error": str(e)})
        return []

def extract_file_content(repo_path: Path, commit_sha: str, file_path: str) -> Optional[Tuple[str, str]]:
    """Extract file content from Git using git show"""
    try:
        result = subprocess.run(
            ["git", "-C", str(repo_path), "show", f"{commit_sha}:{file_path}"],
            capture_output=True,
            text=True,
            timeout=10
        )
        
        if result.returncode == 0:
            content = result.stdout
            content_hash = hashlib.sha256(content.encode()).hexdigest()
            return content, content_hash
        else:
            return None, None
    except Exception as e:
        log_event("WARN", f"Failed to extract file: {file_path}@{commit_sha[:12]}", {"error": str(e)})
        return None, None

def find_divergences(repo_path: Path, repo_name: str) -> List[Dict]:
    """Find configuration divergences in repository"""
    divergences = []
    
    try:
        # Get commit history
        result = subprocess.run(
            ["git", "-C", str(repo_path), "log", "--all", "--name-status", "--pretty=format:%H|%ai", "-100"],
            capture_output=True,
            text=True,
            timeout=60
        )
        
        if result.returncode != 0:
            return []
        
        lines = result.stdout.strip().split('\n')
        i = 0
        config_files = {}  # Track config files by name
        
        while i < len(lines):
            if not lines[i]:
                i += 1
                continue
            
            # Parse commit line
            meta = lines[i].split("|")
            if len(meta) < 2:
                i += 1
                continue
            
            sha, timestamp = meta[0], meta[1]
            i += 1
            
            # Scan file changes
            while i < len(lines) and lines[i] and "|" not in lines[i]:
                parts = lines[i].split('\t')
                if len(parts) >= 2:
                    status, file_path = parts[0], parts[1]
                    
                    # Only interested in config-like files
                    if any(file_path.endswith(ext) for ext in ['.yaml', '.yml', '.json', '.hcl', '.conf']):
                        if file_path not in config_files:
                            config_files[file_path] = []
                        config_files[file_path].append((sha, timestamp))
                
                i += 1
        
        # Find files with multiple versions (divergences)
        for file_path, versions in config_files.items():
            if len(versions) >= 2:
                # Extract two versions and compare
                v1_sha, v1_time = versions[0]
                v2_sha, v2_time = versions[-1]  # Oldest and newest
                
                content1, hash1 = extract_file_content(repo_path, v1_sha, file_path)
                content2, hash2 = extract_file_content(repo_path, v2_sha, file_path)
                
                if content1 and content2 and hash1 != hash2:
                    # Found a divergence
                    divergence = {
                        "repo_name": repo_name,
                        "repo_path": str(repo_path),
                        "file_path": file_path,
                        "commit_sha_1": v1_sha,
                        "commit_sha_2": v2_sha,
                        "timestamp_1": v1_time,
                        "timestamp_2": v2_time,
                        "content_hash_1": hash1,
                        "content_hash_2": hash2,
                        "divergence_type": "config_variant",
                        "evidence": f"File changed across {len(versions)} commits; versions differ",
                    }
                    divergences.append(divergence)
                    
                    # Save evidence
                    evidence_file = RAW_EVIDENCE / f"{repo_name.replace('/', '_')}_{file_path.replace('/', '_')}.json"
                    evidence_file.parent.mkdir(parents=True, exist_ok=True)
                    with open(evidence_file, 'w') as f:
                        json.dump({
                            "divergence": divergence,
                            "content_v1_sample": content1[:500],
                            "content_v2_sample": content2[:500]
                        }, f, indent=2)
        
        log_event("SUCCESS", f"Found divergences in {repo_name}", {"count": len(divergences)})
        return divergences
    
    except Exception as e:
        log_event("ERROR", f"Failed to find divergences: {repo_name}", {"error": str(e)})
        return []

def verify_candidate(candidate: Dict) -> Tuple[bool, str]:
    """Independently verify a candidate divergence"""
    try:
        repo_path = Path(candidate["repo_path"])
        sha = candidate["commit_sha_1"]
        file_path = candidate["file_path"]
        
        # Verify SHA exists
        result = subprocess.run(
            ["git", "-C", str(repo_path), "cat-file", "-e", sha],
            capture_output=True,
            timeout=10
        )
        if result.returncode != 0:
            return False, "Commit SHA not found"
        
        # Verify file exists at commit
        result = subprocess.run(
            ["git", "-C", str(repo_path), "cat-file", "-e", f"{sha}:{file_path}"],
            capture_output=True,
            timeout=10
        )
        if result.returncode != 0:
            return False, "File path not found at commit"
        
        # Verify content is accessible
        content, content_hash = extract_file_content(repo_path, sha, file_path)
        if not content:
            return False, "Content extraction failed"
        
        # Verify second commit
        sha2 = candidate["commit_sha_2"]
        result = subprocess.run(
            ["git", "-C", str(repo_path), "cat-file", "-e", sha2],
            capture_output=True,
            timeout=10
        )
        if result.returncode != 0:
            return False, "Second commit SHA not found"
        
        return True, "VERIFIED"
    
    except Exception as e:
        return False, f"Verification error: {str(e)}"

def execute_collection():
    """Execute the entire collection workflow"""
    print("=" * 80)
    print("PHASE 5: REAL GIT-BASED COLLECTION WORKFLOW")
    print("=" * 80)
    
    setup_environment()
    
    # Phase 1: Clone repositories
    print("\n[PHASE 1] Cloning Repositories...")
    cloned_repos = []
    for repo_info in ELIGIBLE_REPOS:
        success, repo_path = clone_or_fetch_repo(repo_info)
        if success:
            cloned_repos.append({
                "name": f"{repo_info['owner']}/{repo_info['repo']}",
                "path": repo_path,
                "patterns": repo_info["config_patterns"]
            })
    
    log_event("SUMMARY", f"Cloned {len(cloned_repos)}/{len(ELIGIBLE_REPOS)} repositories")
    
    # Phase 2: Find divergences in each repo
    print("\n[PHASE 2] Finding Divergences...")
    all_divergences = []
    for repo in cloned_repos:
        divergences = find_divergences(repo["path"], repo["name"])
        all_divergences.extend(divergences)
    
    log_event("SUMMARY", f"Found {len(all_divergences)} total divergence candidates")
    
    # Phase 3: Verify all candidates
    print("\n[PHASE 3] Verifying Candidates...")
    verified_candidates = []
    for i, candidate in enumerate(all_divergences):
        is_valid, verification_msg = verify_candidate(candidate)
        candidate["verified"] = is_valid
        candidate["verification_message"] = verification_msg
        
        if is_valid:
            verified_candidates.append(candidate)
            log_event("SUCCESS", f"Verified [{i+1}/{len(all_divergences)}]: {candidate['file_path']}")
        else:
            log_event("WARN", f"Failed verification [{i+1}/{len(all_divergences)}]: {verification_msg}")
    
    log_event("SUMMARY", f"Verified {len(verified_candidates)}/{len(all_divergences)} candidates")
    
    # Phase 4: Export to CSV
    print("\n[PHASE 4] Exporting to CSV...")
    if verified_candidates:
        fieldnames = [
            "candidate_id", "repo_name", "file_path", "commit_sha_1", "commit_sha_2",
            "timestamp_1", "timestamp_2", "content_hash_1", "content_hash_2",
            "divergence_type", "evidence", "verified"
        ]
        with open(CANDIDATES_CSV, 'w', newline='') as f:
            writer = csv.DictWriter(f, fieldnames=fieldnames, restval="")
            writer.writeheader()
            for i, cand in enumerate(verified_candidates):
                row = {k: cand.get(k, "") for k in fieldnames}
                row["candidate_id"] = f"real_collection_{i+1}"
                writer.writerow(row)
        
        log_event("SUCCESS", f"Exported to {CANDIDATES_CSV}", {"count": len(verified_candidates)})
    else:
        log_event("CRITICAL", "No verified candidates to export")
    
    # Phase 5: Save collection log
    log_file = COLLECTION_ROOT / "collection_log.json"
    with open(log_file, 'w') as f:
        json.dump({
            "execution_timestamp": datetime.utcnow().isoformat() + "Z",
            "total_repos_eligible": len(ELIGIBLE_REPOS),
            "total_repos_cloned": len(cloned_repos),
            "total_divergences_found": len(all_divergences),
            "total_divergences_verified": len(verified_candidates),
            "log": LOG
        }, f, indent=2)
    
    log_event("COMPLETE", "Collection workflow finished")
    
    # Summary
    print("\n" + "=" * 80)
    print("COLLECTION SUMMARY")
    print("=" * 80)
    print(f"Repositories cloned: {len(cloned_repos)}/{len(ELIGIBLE_REPOS)}")
    print(f"Divergences found: {len(all_divergences)}")
    print(f"Divergences verified: {len(verified_candidates)}")
    print(f"Candidates CSV: {CANDIDATES_CSV}")
    print(f"Collection log: {log_file}")
    print("=" * 80)
    
    return len(verified_candidates) > 0

if __name__ == "__main__":
    try:
        success = execute_collection()
        sys.exit(0 if success else 1)
    except Exception as e:
        print(f"FATAL ERROR: {e}")
        log_event("FATAL", str(e))
        sys.exit(2)
