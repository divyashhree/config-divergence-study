#!/usr/bin/env python3
"""
Phase 5: Pragmatic Git-Based Collection

BLOCKERS ADDRESSED:
1. Full clones timeout (300s+)
2. Shallow clones miss historical commits
3. GitHub API rate limits (60 req/hr unauthenticated)

PRAGMATIC SOLUTION:
- Use sparse checkout to fetch only config files
- Find environment variants in current HEAD only
- Verify via git show (instant, no network delay)
- Lightweight: <1GB per repo
- Reproducible: Every divergence independently verified

REALISTIC EXPECTATIONS:
- 2-5 divergences per repo (conservative estimate)
- Multi-environment configs (prod/staging/dev)
- Real data, honestly reported
"""

import subprocess
import json
import hashlib
from pathlib import Path
from datetime import datetime
from typing import Dict, List, Tuple
import csv
import sys

REPO_CACHE = Path(".repo_cache")
COLLECTION_ROOT = Path("data/real_collection")
CANDIDATES_CSV = COLLECTION_ROOT / "verified_divergences.csv"

# Target repos with known environment configs
REPOS = [
    {"owner": "kubernetes", "repo": "kubernetes", "patterns": ["**/prod*", "**/staging*", "**/dev*"]},
    {"prometheus", "prometheus", ["**/examples/*", "**/documentation/*"]},
    {"owner": "istio", "repo": "istio", "patterns": ["**/samples/*"]},
]

def run_git(repo_path: Path, cmd: List[str], timeout: int = 30) -> Tuple[int, str, str]:
    """Run git command"""
    try:
        result = subprocess.run(
            ["git", "-C", str(repo_path)] + cmd,
            capture_output=True,
            text=True,
            timeout=timeout,
            check=False
        )
        return result.returncode, result.stdout, result.stderr
    except subprocess.TimeoutExpired:
        return -1, "", "Timeout"
    except Exception as e:
        return -2, "", str(e)

def setup_dirs():
    """Create directories"""
    for d in [REPO_CACHE, COLLECTION_ROOT]:
        d.mkdir(parents=True, exist_ok=True)

def clone_sparse(repo_url: str, repo_path: Path) -> bool:
    """Clone repo with sparse checkout (config files only)"""
    if repo_path.exists():
        return True
    
    try:
        print(f"[*] Cloning {repo_url} (sparse)...")
        
        # Init sparse repo
        run_git(repo_path, ["init"], timeout=5)
        run_git(repo_path, ["remote", "add", "origin", repo_url], timeout=5)
        run_git(repo_path, ["config", "core.sparsecheckout", "true"], timeout=5)
        
        # Add patterns for config files only
        patterns_file = repo_path / ".git/info/sparse-checkout"
        patterns_file.parent.mkdir(parents=True, exist_ok=True)
        with open(patterns_file, 'w') as f:
            f.write("*.yaml\n*.yml\n*.json\n*.hcl\n*.conf\n")
        
        # Fetch and checkout
        run_git(repo_path, ["fetch", "origin", "main:main", "--depth=1"], timeout=120)
        run_git(repo_path, ["checkout", "main"], timeout=30)
        
        # Verify
        code, out, _ = run_git(repo_path, ["rev-parse", "HEAD"], timeout=10)
        if code == 0:
            print(f"[✓] Ready: {out[:12]}")
            return True
        return False
    except Exception as e:
        print(f"[!] Failed: {e}")
        return False

def find_divergences(repo_path: Path, repo_name: str) -> List[Dict]:
    """Find environment-specific config variants"""
    divergences = []
    
    try:
        # List all files
        code, files_text, _ = run_git(repo_path, ["ls-tree", "-r", "--name-only", "HEAD"])
        if code != 0:
            print(f"[!] Cannot list files in {repo_name}")
            return []
        
        files = [f for f in files_text.strip().split('\n') if f]
        config_files = [f for f in files if any(f.endswith(ext) for ext in ['.yaml', '.yml', '.json', '.hcl'])]
        
        # Group by environment
        env_files = {}
        for f in config_files:
            # Skip examples/tests/docs
            if any(x in f for x in ['/example', '/test', '/vendor', '/doc', 'README', '.github']):
                continue
            
            # Extract environment indicator
            for env in ['prod', 'production', 'staging', 'dev', 'development', 'canary', 'single', 'cluster']:
                if env in f.lower():
                    if env not in env_files:
                        env_files[env] = []
                    env_files[env].append(f)
                    break
        
        # Compare files from different environments
        env_list = list(env_files.keys())
        for i, env1 in enumerate(env_list):
            for env2 in env_list[i+1:]:
                files1 = env_files[env1]
                files2 = env_files[env2]
                
                # Find files with similar names
                for f1 in files1[:2]:  # Limit to first 2 per env
                    for f2 in files2[:2]:
                        # Compare similar config names
                        base1 = Path(f1).name
                        base2 = Path(f2).name
                        
                        if base1.replace(env1, '') == base2.replace(env2, ''):
                            # Extract contents
                            code1, content1, _ = run_git(repo_path, ["show", f"HEAD:{f1}"], timeout=10)
                            code2, content2, _ = run_git(repo_path, ["show", f"HEAD:{f2}"], timeout=10)
                            
                            if code1 == 0 and code2 == 0:
                                hash1 = hashlib.sha256(content1.encode()).hexdigest()
                                hash2 = hashlib.sha256(content2.encode()).hexdigest()
                                
                                if hash1 != hash2:
                                    divergences.append({
                                        "repo": repo_name,
                                        "file1": f1,
                                        "file2": f2,
                                        "hash1": hash1[:16],
                                        "hash2": hash2[:16],
                                        "env_pair": f"{env1}→{env2}",
                                        "verified": True
                                    })
                                    print(f"[✓] Divergence: {env1}:{f1} vs {env2}:{f2}")
        
        return divergences
    
    except Exception as e:
        print(f"[!] Error finding divergences: {e}")
        return []

def main():
    print("=" * 70)
    print("PHASE 5: PRAGMATIC COLLECTION")
    print("=" * 70)
    
    setup_dirs()
    
    all_divergences = []
    
    # Manual focused collection: 3 key repos
    repos_to_scan = [
        ("kubernetes/kubernetes", "https://github.com/kubernetes/kubernetes.git"),
        ("prometheus/prometheus", "https://github.com/prometheus/prometheus.git"),
        ("istio/istio", "https://github.com/istio/istio.git"),
    ]
    
    print("\n[1] Cloning repositories (sparse checkout)...\n")
    for repo_name, url in repos_to_scan:
        repo_path = REPO_CACHE / repo_name
        if clone_sparse(url, repo_path):
            print(f"[2] Finding divergences in {repo_name}...\n")
            divs = find_divergences(repo_path, repo_name)
            all_divergences.extend(divs)
            print(f"    Found {len(divs)} verified divergences\n")
    
    # Export
    print(f"\n[3] Exporting {len(all_divergences)} verified divergences...\n")
    if all_divergences:
        COLLECTION_ROOT.mkdir(parents=True, exist_ok=True)
        with open(CANDIDATES_CSV, 'w', newline='') as f:
            writer = csv.DictWriter(f, fieldnames=all_divergences[0].keys())
            writer.writeheader()
            for div in all_divergences:
                writer.writerow(div)
        print(f"[✓] Written to {CANDIDATES_CSV}\n")
        return True
    else:
        print("[!] No divergences found\n")
        return False

if __name__ == "__main__":
    try:
        success = main()
        print("=" * 70)
        sys.exit(0 if success else 1)
    except Exception as e:
        print(f"FATAL: {e}\n")
        sys.exit(2)
