#!/usr/bin/env python
"""
Phase 2: Multi-Environment Detection

Analyzes each repository's configuration structure to identify multi-environment setups.
Looks for Helm values files, Kustomize overlays, and environment-specific configs.
"""
import json
from pathlib import Path
import requests
import os
from datetime import datetime

def detect_environments_via_api(repo_id, token=None):
    """
    Detect multi-environment configurations using GitHub API.
    Looks for Helm values-*.yaml, Kustomize overlays/, etc.
    """
    headers = {
        "Accept": "application/vnd.github.v3+json",
        "User-Agent": "ConfigDrift-Research-Pipeline/0.2",
    }
    if token:
        headers["Authorization"] = f"Bearer {token}"
    
    environments = []
    
    # Pattern 1: Helm values-{env}.yaml files
    helm_patterns = [
        "values-prod.yaml",
        "values-production.yaml",
        "values-stg.yaml",
        "values-staging.yaml",
        "values-dev.yaml",
        "values-development.yaml",
        "values-test.yaml",
        "values-testing.yaml",
    ]
    
    for pattern in helm_patterns:
        url = "https://api.github.com/search/code"
        params = {"q": f"repo:{repo_id} filename:{pattern}", "per_page": 1}
        
        try:
            resp = requests.get(url, headers=headers, params=params, timeout=5)
            if resp.status_code == 200:
                data = resp.json()
                if data.get("total_count", 0) > 0:
                    env_name = pattern.replace("values-", "").replace(".yaml", "").replace(".yml", "")
                    if env_name not in environments:
                        environments.append(env_name)
        except:
            pass
    
    # Pattern 2: Kustomize overlays/{env} directories
    for env in ["prod", "production", "stg", "staging", "dev", "development", "test"]:
        url = "https://api.github.com/search/code"
        params = {"q": f"repo:{repo_id} path:overlays/{env} kustomization.yaml", "per_page": 1}
        
        try:
            resp = requests.get(url, headers=headers, params=params, timeout=5)
            if resp.status_code == 200:
                data = resp.json()
                if data.get("total_count", 0) > 0:
                    if env not in environments:
                        environments.append(env)
        except:
            pass
    
    return environments

def main():
    # Load validated repos
    validated_file = Path("data/phase2_validated_repos.json")
    if not validated_file.exists():
        print("✗ No validated repos found. Run phase2_validate_repos.py first.")
        return 1
    
    with open(validated_file) as f:
        data = json.load(f)
    
    repos = data.get("validated_repos", [])
    
    print("\n" + "="*70)
    print("Phase 2: Multi-Environment Configuration Detection")
    print("="*70)
    
    token = os.environ.get("GITHUB_TOKEN")
    
    multi_env_repos = []
    single_env_repos = []
    
    for i, repo in enumerate(repos, 1):
        repo_id = repo["repo_id"]
        print(f"\n[{i}/{len(repos)}] Detecting environments: {repo_id}")
        
        environments = detect_environments_via_api(repo_id, token)
        
        print(f"  Environments detected: {len(environments)}")
        if environments:
            for env in environments:
                print(f"    - {env}")
        
        # Categorize
        if len(environments) >= 2:
            print(f"  ✓ Multi-environment: {len(environments)} environments")
            multi_env_repos.append({
                "repo": repo,
                "environments": environments,
                "env_count": len(environments)
            })
        elif len(environments) == 1:
            print(f"  ⚠ Single environment: {environments[0]}")
            single_env_repos.append({
                "repo": repo,
                "environments": environments,
                "reason": "Only one environment detected"
            })
        else:
            print(f"  ⚠ No environment configs detected")
            single_env_repos.append({
                "repo": repo,
                "environments": [],
                "reason": "No multi-env configs found"
            })
    
    # Save results
    output_file = Path("data/phase2_environment_detection.json")
    output_file.parent.mkdir(parents=True, exist_ok=True)
    
    results = {
        "phase": 2,
        "stage": "environment_detection",
        "date": datetime.now().isoformat(),
        "total_analyzed": len(repos),
        "multi_env_count": len(multi_env_repos),
        "single_env_count": len(single_env_repos),
        "multi_env_repos": multi_env_repos,
        "single_env_repos": single_env_repos,
    }
    
    with open(output_file, "w") as f:
        json.dump(results, f, indent=2)
    
    # Print summary
    print("\n" + "="*70)
    print("Environment Detection Summary")
    print("="*70)
    print(f"Total analyzed: {len(repos)}")
    print(f"Multi-environment (2+): {len(multi_env_repos)}")
    print(f"Single environment (1): {len(single_env_repos)}")
    
    if multi_env_repos:
        print(f"\nMulti-Environment Repositories:")
        for item in sorted(multi_env_repos, key=lambda x: -x["env_count"]):
            repo = item["repo"]
            print(f"  {repo['repo_id']}: {item['env_count']} environments")
            print(f"    {', '.join(item['environments'])}")
    
    if single_env_repos:
        print(f"\nSingle-Environment/Non-Config Repositories:")
        for item in single_env_repos[:5]:  # Show first 5
            repo = item["repo"]
            reason = item.get("reason", "Unknown")
            print(f"  {repo['repo_id']}: {reason}")
    
    print(f"\nOutput: {output_file}")
    
    return 0 if len(multi_env_repos) > 0 else 1

if __name__ == "__main__":
    import sys
    sys.exit(main())
