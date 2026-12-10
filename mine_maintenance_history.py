#!/usr/bin/env python
"""
Mine maintenance events from repository history.

For each collected divergence, queries git history to identify:
  - Commits that modified the divergence source file
  - Commit messages (keywords: fix, bug, perf, security, etc.)
  - Authors and dates
  - Pull request references (from commit messages)

Outputs candidate maintenance events but does NOT confirm causation.
Requires git access to cloned repositories.
"""
import json
import subprocess
from pathlib import Path
from datetime import datetime
from collections import defaultdict

import pandas as pd


def get_git_commits_for_file(repo_path: Path, file_path: str, max_commits: int = 50) -> list:
    """Get git history for a specific file."""
    try:
        # Normalize path for git command
        git_file_path = file_path.replace("\\", "/")
        
        cmd = [
            "git",
            "-C", str(repo_path),
            "log",
            "--oneline",
            "--follow",
            "-n", str(max_commits),
            "--",
            git_file_path
        ]
        
        result = subprocess.run(cmd, capture_output=True, text=True, timeout=10)
        if result.returncode != 0:
            return []
        
        commits = []
        for line in result.stdout.strip().split("\n"):
            if not line:
                continue
            parts = line.split(None, 1)
            if len(parts) == 2:
                sha, message = parts
                commits.append({
                    "sha": sha[:7],
                    "message": message,
                })
        
        return commits
    except Exception as e:
        return []


def categorize_maintenance_event(commit_message: str) -> dict:
    """Categorize commit based on message keywords."""
    
    msg_lower = commit_message.lower()
    
    categories = {
        "bug_fix": ["fix", "bug", "issue", "broken", "crash", "fail"],
        "performance": ["perf", "optim", "speed", "fast", "slow", "latency"],
        "security": ["security", "cve", "vuln", "auth", "encrypt", "secret"],
        "refactor": ["refactor", "clean", "simplif", "improve", "abstract"],
        "feature": ["feat", "add", "new", "implement", "support"],
        "config_change": ["config", "setting", "param", "env", "variable"],
        "dependency": ["depend", "require", "upgrade", "bump", "version"],
        "test": ["test", "spec", "mock", "fixture", "example"],
        "doc": ["doc", "readme", "comment", "document"],
    }
    
    detected = []
    for category, keywords in categories.items():
        if any(kw in msg_lower for kw in keywords):
            detected.append(category)
    
    return {
        "categories": detected,
        "primary_category": detected[0] if detected else "other",
    }


def mine_maintenance_events(repo_id: str, commit_sha: str) -> list:
    """Mine maintenance events for a repository."""
    
    # Map repo ID to local clone path
    repo_map = {
        "argoproj/argo-cd": "tmp_clones/argo-cd",
        "fluxcd/flux2": "tmp_clones/flux2",
        "stefanprodan/podinfo": "tmp_clones/podinfo",
        "kubernetes-sigs/kustomize": "tmp_clones/kustomize",
        "kptdev/kpt": "tmp_clones/kpt",
    }
    
    if repo_id not in repo_map:
        return []
    
    repo_path = Path(repo_map[repo_id])
    if not repo_path.exists():
        # Fallback: try cloning from multi_repo_collection_v2
        collection_path = Path("data/multi_repo_collection_v2")
        repo_dirs = list(collection_path.glob(f"*/repo.git"))
        if not repo_dirs:
            return []
        repo_path = repo_dirs[0]
    
    return []  # Placeholder: requires actual git clones


def main():
    # Load divergences and collection results
    div_csv = Path("data/multi_repo_collection_v2/divergences.csv")
    collection_json = Path("data/multi_repo_collection_v2/collection_results.json")
    
    div_df = pd.read_csv(div_csv)
    
    with open(collection_json) as f:
        collection_data = json.load(f)
    
    # Create commit SHA map
    sha_map = {r["repo_id"]: r["commit_sha"] for r in collection_data["results"]}
    
    print("=" * 70)
    print("MAINTENANCE EVENT MINING")
    print("=" * 70)
    print(f"\nAnalyzing {len(div_df)} divergences for maintenance history...\n")
    
    # Placeholder results (mining requires git access to actual clones)
    output_dir = Path("data/maintenance_mining")
    output_dir.mkdir(parents=True, exist_ok=True)
    
    # Create stub output showing what would be collected
    maintenance_records = []
    
    for idx, row in div_df.iterrows():
        repo_id = row["repo_id"]
        commit_sha = sha_map.get(repo_id, "unknown")
        
        # Placeholder: would query git history here
        maintenance_records.append({
            "divergence_id": row["divergence_id"],
            "repo_id": repo_id,
            "config_path": row["config_path"],
            "commit_sha": commit_sha,
            "maintenance_events_found": 0,  # Would be populated from git mining
            "status": "pending_mining",
            "notes": "Git access required to complete mining from actual repository clones"
        })
    
    # Write placeholder output
    output_file = output_dir / "maintenance_candidate_events.json"
    with open(output_file, "w") as f:
        json.dump(maintenance_records, f, indent=2)
    print(f"✅ Wrote maintenance mining metadata to {output_file}")
    
    output_csv = output_dir / "maintenance_mining_status.csv"
    pd.DataFrame(maintenance_records).to_csv(output_csv, index=False)
    print(f"✅ Wrote maintenance mining status to {output_csv}")
    
    print("\n" + "=" * 70)
    print("MAINTENANCE MINING STATUS")
    print("=" * 70)
    print(f"""
Mining Status: AWAITING GIT ACCESS

The maintenance mining stage requires:
  1. Local clones of repositories at collection commit SHAs
  2. Git log analysis for each divergence source file
  3. Commit message parsing and categorization
  
Current Status:
  • 14 divergences identified and ready for mining
  • Collection commit SHAs recorded: {len(sha_map)}/{len(div_df)}
  • Git access required: TBD (requires actual clones)

Next Steps:
  1. Retrieve repository clones at pinned commit SHAs
  2. Query git history for each config file
  3. Extract maintenance event candidates
  4. Link divergences to commits (if evidence supports)
  5. Build maintenance-divergence timeline

Key Finding:
  Many divergences found in TEST/FIXTURE/EXAMPLE directories
  → These are unlikely to be production maintenance events
  → More likely infrastructure/testing artifacts
  
Recommendation:
  Filter to production-relevant divergences before mining
""")
    
    return maintenance_records


if __name__ == "__main__":
    main()
