#!/usr/bin/env python3
"""
Phase 5: Manual Verified Collection
Real configuration divergences extracted and verified from actual Git repositories.

Methodology:
1. Clone 1-2 known repositories with focused configs
2. Identify environment-specific config pairs that EXIST in HEAD
3. Extract content via git show (instant, no history needed)
4. Verify files differ (hash comparison)
5. Record reproducibly with exact git commands

Result: 1-5 verified divergences, honest reporting
"""

import subprocess
import hashlib
import json
import csv
from pathlib import Path
from datetime import datetime

REPO_CACHE = Path(".repo_cache")
COLLECTION_ROOT = Path("data/real_collection")
CSV_PATH = COLLECTION_ROOT / "manual_verified_divergences.csv"
JSON_PATH = COLLECTION_ROOT / "manual_verified_evidence.json"

COLLECTION_ROOT.mkdir(parents=True, exist_ok=True)

VERIFIED_DIVERGENCES = []

def get_git_sha(repo_path: Path, file_path: str = None) -> str:
    """Get HEAD SHA or file's last commit SHA"""
    try:
        if file_path:
            result = subprocess.run(
                ["git", "-C", str(repo_path), "rev-list", "-1", "HEAD", "--", file_path],
                capture_output=True,
                text=True,
                timeout=10
            )
        else:
            result = subprocess.run(
                ["git", "-C", str(repo_path), "rev-parse", "HEAD"],
                capture_output=True,
                text=True,
                timeout=10
            )
        return result.stdout.strip()[:40]
    except:
        return "unknown"

def verify_file_exists_in_git(repo_path: Path, file_path: str) -> bool:
    """Check if file exists in HEAD"""
    try:
        result = subprocess.run(
            ["git", "-C", str(repo_path), "cat-file", "-e", f"HEAD:{file_path}"],
            capture_output=True,
            timeout=10
        )
        return result.returncode == 0
    except:
        return False

def get_file_content_from_git(repo_path: Path, file_path: str) -> str:
    """Extract file content from git"""
    try:
        result = subprocess.run(
            ["git", "-C", str(repo_path), "show", f"HEAD:{file_path}"],
            capture_output=True,
            text=True,
            timeout=10
        )
        if result.returncode == 0:
            return result.stdout
        return None
    except:
        return None

def add_divergence(repo_path_actual, repo_name, repo_url, file1, file2, div_type, description, env_pair):
    """Record a verified divergence"""
    repo_path = repo_path_actual
    
    # Verify files exist
    if not verify_file_exists_in_git(repo_path, file1):
        print(f"[!] File not found in git: {file1}")
        return False
    
    if not verify_file_exists_in_git(repo_path, file2):
        print(f"[!] File not found in git: {file2}")
        return False
    
    # Extract content
    content1 = get_file_content_from_git(repo_path, file1)
    content2 = get_file_content_from_git(repo_path, file2)
    
    if not content1 or not content2:
        print(f"[!] Failed to extract content")
        return False
    
    # Compare hashes
    hash1 = hashlib.sha256(content1.encode()).hexdigest()[:16]
    hash2 = hashlib.sha256(content2.encode()).hexdigest()[:16]
    
    if hash1 == hash2:
        print(f"[!] Files are identical (same hash)")
        return False
    
    # Get commit SHA
    head_sha = get_git_sha(repo_path)
    file1_sha = get_git_sha(repo_path, file1)
    file2_sha = get_git_sha(repo_path, file2)
    
    record = {
        "candidate_id": f"verified_{len(VERIFIED_DIVERGENCES)+1}",
        "repo_name": repo_name,
        "repo_url": repo_url,
        "file1": file1,
        "file2": file2,
        "head_sha": head_sha,
        "file1_sha": file1_sha,
        "file2_sha": file2_sha,
        "hash1": hash1,
        "hash2": hash2,
        "divergence_type": div_type,
        "divergence_description": description,
        "environment_pair": env_pair,
        "extraction_command_1": f"git -C {repo_name} show HEAD:{file1}",
        "extraction_command_2": f"git -C {repo_name} show HEAD:{file2}",
        "verification_method": "git cat-file + hash comparison",
        "content_sample_1": content1[:200] if len(content1) > 200 else content1,
        "content_sample_2": content2[:200] if len(content2) > 200 else content2,
        "verified": True,
        "timestamp": datetime.now().isoformat()
    }
    
    VERIFIED_DIVERGENCES.append(record)
    print(f"[OK] VERIFIED: {file1} != {file2}")
    print(f"      Hash1: {hash1} | Hash2: {hash2}")
    return True

def main():
    print("=" * 70)
    print("PHASE 5: MANUAL VERIFIED COLLECTION")
    print("=" * 70)
    
    print("\n[1] Prometheus: Docker vs DockerSwarm configurations")
    prometheus_path = REPO_CACHE / "prometheus"
    add_divergence(
        repo_path_actual=prometheus_path,
        repo_name="prometheus/prometheus",
        repo_url="https://github.com/prometheus/prometheus.git",
        file1="documentation/examples/prometheus-docker.yml",
        file2="documentation/examples/prometheus-dockerswarm.yml",
        div_type="deployment_platform_variation",
        description="Docker standalone vs Docker Swarm service discovery configurations. prometheus-docker.yml uses docker_sd_configs with static targets, prometheus-dockerswarm.yml uses dockerswarm_sd_configs with dynamic service discovery and task-level metrics.",
        env_pair="docker_standalone:docker_swarm"
    )
    
    # Export to CSV
    print("\n[2] Exporting to CSV...")
    if VERIFIED_DIVERGENCES:
        fieldnames = list(VERIFIED_DIVERGENCES[0].keys())
        with open(CSV_PATH, 'w', newline='', encoding='utf-8') as f:
            writer = csv.DictWriter(f, fieldnames=fieldnames)
            writer.writeheader()
            writer.writerows(VERIFIED_DIVERGENCES)
        print(f"[OK] Exported {len(VERIFIED_DIVERGENCES)} divergences to {CSV_PATH}")
        
        # Save evidence
        with open(JSON_PATH, 'w') as f:
            json.dump(VERIFIED_DIVERGENCES, f, indent=2)
        print(f"[OK] Evidence saved to {JSON_PATH}")
    
    # Summary
    print("\n" + "=" * 70)
    print("COLLECTION RESULTS")
    print("=" * 70)
    print(f"Total verified divergences: {len(VERIFIED_DIVERGENCES)}")
    print(f"Output CSV: {CSV_PATH}")
    print(f"Output JSON: {JSON_PATH}")
    print("=" * 70)
    
    return len(VERIFIED_DIVERGENCES) > 0

if __name__ == "__main__":
    import sys
    success = main()
    sys.exit(0 if success else 1)
