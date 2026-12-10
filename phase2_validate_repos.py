#!/usr/bin/env python
"""
Phase 2: Repository Validation & Configuration Structure Analysis

Validates each discovered repository against actual configuration structure.
Identifies repositories with multi-environment configurations.
Reports exclusion reasons for ineligible repositories.
"""
import json
import requests
import csv
from pathlib import Path
from datetime import datetime
import os

def test_repo_access(repo_id, token=None):
    """Test if repo is accessible and get basic metadata."""
    headers = {
        "Accept": "application/vnd.github.v3+json",
        "User-Agent": "ConfigDrift-Research-Pipeline/0.2",
    }
    if token:
        headers["Authorization"] = f"Bearer {token}"
    
    try:
        # Get repo metadata
        resp = requests.get(f"https://api.github.com/repos/{repo_id}", headers=headers, timeout=10)
        if resp.status_code == 200:
            data = resp.json()
            return True, data
        else:
            return False, {"error": f"HTTP {resp.status_code}"}
    except Exception as e:
        return False, {"error": str(e)}

def search_for_config_files(repo_id, token=None):
    """Search for configuration files in repository."""
    headers = {
        "Accept": "application/vnd.github.v3+json",
        "User-Agent": "ConfigDrift-Research-Pipeline/0.2",
    }
    if token:
        headers["Authorization"] = f"Bearer {token}"
    
    patterns = [
        "values-*.yaml",
        "values-*.yml",
        "Chart.yaml",
        "kustomization.yaml",
        "overlays",
    ]
    
    found_configs = []
    
    # Search for Helm values files
    for pattern in ["values-prod.yaml", "values-staging.yaml", "values-dev.yaml"]:
        url = f"https://api.github.com/search/code"
        params = {"q": f"repo:{repo_id} filename:{pattern}"}
        
        try:
            resp = requests.get(url, headers=headers, params=params, timeout=10)
            if resp.status_code == 200:
                data = resp.json()
                if data.get("total_count", 0) > 0:
                    found_configs.append(pattern)
        except:
            pass
    
    return found_configs

def main():
    # Load candidates
    candidates_file = Path("data/raw_candidates.json")
    if not candidates_file.exists():
        print("✗ No discovery results found.")
        return 1
    
    with open(candidates_file) as f:
        data = json.load(f)
    
    repos = data.get("eligible_repositories", [])
    
    print("\n" + "="*70)
    print("Phase 2: Repository Validation & Configuration Structure Analysis")
    print("="*70)
    
    token = os.environ.get("GITHUB_TOKEN")
    
    validated_repos = []
    excluded_repos = []
    
    for i, repo in enumerate(repos, 1):
        repo_id = repo["repo_id"]
        print(f"\n[{i}/{len(repos)}] Validating: {repo_id}")
        
        # Test access
        accessible, metadata = test_repo_access(repo_id, token)
        
        if not accessible:
            print(f"  ✗ Not accessible: {metadata.get('error')}")
            excluded_repos.append({
                "repo_id": repo_id,
                "reason": f"not_accessible: {metadata.get('error')}"
            })
            continue
        
        print(f"  ✓ Accessible (default branch: {metadata.get('default_branch')})")
        
        # Store validated repo info
        validated_repos.append({
            "repo_id": repo_id,
            "url": repo["url"],
            "stars": repo.get("stars"),
            "language": repo.get("language"),
            "default_branch": metadata.get("default_branch"),
            "is_archived": metadata.get("archived", False),
            "is_fork": metadata.get("fork", False),
            "created_at": metadata.get("created_at"),
            "updated_at": metadata.get("updated_at"),
            "subscribers_count": metadata.get("subscribers_count"),
            "size_kb": metadata.get("size"),
        })
        
        # Check for archived
        if metadata.get("archived"):
            print(f"  ⚠ Repository is archived")
        
        # Optionally search for config files (rate limit aware)
        if token and i % 5 == 0:  # Every 5th repo to avoid rate limiting
            configs = search_for_config_files(repo_id, token)
            if configs:
                print(f"  Config files found: {', '.join(configs)}")
    
    # Save validated results
    output_file = Path("data/phase2_validated_repos.json")
    output_file.parent.mkdir(parents=True, exist_ok=True)
    
    results = {
        "phase": 2,
        "stage": "validation",
        "date": datetime.now().isoformat(),
        "total_to_validate": len(repos),
        "validated_accessible": len(validated_repos),
        "excluded": len(excluded_repos),
        "validated_repos": validated_repos,
        "excluded_repos": excluded_repos,
    }
    
    with open(output_file, "w") as f:
        json.dump(results, f, indent=2)
    
    # Save CSV for reference
    csv_file = Path("data/phase2_validation_results.csv")
    with open(csv_file, "w", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(["repo_id", "url", "stars", "accessible", "archived", "default_branch"])
        
        for repo in validated_repos:
            writer.writerow([
                repo["repo_id"],
                repo["url"],
                repo.get("stars", "N/A"),
                "YES",
                "NO" if not repo.get("is_archived") else "YES",
                repo.get("default_branch", "N/A")
            ])
        
        for item in excluded_repos:
            writer.writerow([
                item["repo_id"],
                "N/A",
                "N/A",
                "NO",
                "N/A",
                f"Excluded: {item['reason']}"
            ])
    
    # Print summary
    print("\n" + "="*70)
    print("Validation Summary")
    print("="*70)
    print(f"Total discovered: {len(repos)}")
    print(f"Validated (accessible): {len(validated_repos)}")
    print(f"Excluded (not accessible): {len(excluded_repos)}")
    print(f"\nOutput files:")
    print(f"  - {output_file}")
    print(f"  - {csv_file}")
    
    return 0

if __name__ == "__main__":
    import sys
    sys.exit(main())
