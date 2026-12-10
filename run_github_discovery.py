#!/usr/bin/env python
"""
Run authenticated GitHub discovery for Helm/Kustomize repositories.

Usage:
  python run_github_discovery.py --token YOUR_TOKEN_HERE
  python run_github_discovery.py  # Will try to read from GITHUB_TOKEN env var or .env file
"""
import os
import sys
import json
import argparse
from pathlib import Path
import requests
from datetime import datetime

def load_token_from_env():
    """Load token from environment or .env file."""
    token = os.environ.get("GITHUB_TOKEN") or os.environ.get("GH_TOKEN")
    if token:
        return token
    
    env_file = Path(".env")
    if env_file.exists():
        try:
            with open(env_file) as f:
                for line in f:
                    if line.startswith("GITHUB_TOKEN="):
                        return line.split("=", 1)[1].strip().strip("'\"")
        except:
            pass
    
    return None

def test_token(token):
    """Test token validity."""
    headers = {
        "Authorization": f"Bearer {token}",
        "Accept": "application/vnd.github.v3+json",
        "User-Agent": "ConfigDrift-Research-Pipeline/0.2",
    }
    try:
        resp = requests.get("https://api.github.com/user", headers=headers, timeout=10)
        if resp.status_code == 200:
            data = resp.json()
            login = data.get("login", "unknown")
            print(f"✓ Token valid. Authenticated as: {login}")
            return True
        else:
            print(f"✗ Token validation failed (HTTP {resp.status_code})")
            return False
    except Exception as e:
        print(f"✗ Token validation error: {e}")
        return False

def search_repositories(token, queries, per_page=15):
    """Search GitHub for Helm/Kustomize repositories."""
    headers = {
        "Authorization": f"Bearer {token}",
        "Accept": "application/vnd.github.v3+json",
        "User-Agent": "ConfigDrift-Research-Pipeline/0.2",
    }
    
    all_results = []
    seen_repos = set()
    
    for query in queries:
        print(f"\nSearching: {query}")
        url = "https://api.github.com/search/repositories"
        params = {"q": query, "per_page": per_page, "sort": "stars", "order": "desc"}
        
        try:
            resp = requests.get(url, headers=headers, params=params, timeout=15)
            
            if resp.status_code == 200:
                data = resp.json()
                total_count = data.get("total_count", 0)
                items = data.get("items", [])
                
                print(f"  Found: {len(items)} items (total_count: {total_count})")
                
                for item in items:
                    repo_id = f"{item['owner']['login']}/{item['name']}"
                    if repo_id not in seen_repos:
                        seen_repos.add(repo_id)
                        all_results.append({
                            "repo_id": repo_id,
                            "url": item["html_url"],
                            "default_branch": item["default_branch"],
                            "stars": item["stargazers_count"],
                            "watchers": item["watchers_count"],
                            "forks": item["forks_count"],
                            "is_fork": item["fork"],
                            "created_at": item["created_at"],
                            "updated_at": item["updated_at"],
                            "language": item["language"],
                            "description": item["description"],
                        })
            else:
                print(f"  Error: HTTP {resp.status_code}")
                if resp.status_code == 403:
                    limit_reset = resp.headers.get("X-RateLimit-Reset")
                    print(f"  Rate limited. Reset at: {limit_reset}")
                elif resp.status_code == 422:
                    print(f"  Invalid query")
        except Exception as e:
            print(f"  Exception: {e}")
    
    return all_results, seen_repos

def assess_eligibility(repo):
    """Assess repository eligibility based on metadata."""
    exclusion_reasons = []
    
    # Check for tutorial/example/demo patterns
    if any(pattern in repo["repo_id"].lower() for pattern in ["example", "demo", "sample", "test"]):
        exclusion_reasons.append("tutorial_pattern_in_name")
    
    if any(pattern in (repo["description"] or "").lower() for pattern in ["example", "demo", "tutorial", "sample"]):
        exclusion_reasons.append("tutorial_pattern_in_description")
    
    # Check fork status
    if repo["is_fork"]:
        exclusion_reasons.append("is_fork")
    
    # Check stars (need active projects)
    if repo["stars"] < 10:
        exclusion_reasons.append(f"low_stars: {repo['stars']} (threshold: 10)")
    
    if exclusion_reasons:
        return False, exclusion_reasons
    
    return True, []

def main():
    parser = argparse.ArgumentParser(description="Run GitHub discovery for ConfigDrift")
    parser.add_argument("--token", type=str, help="GitHub Personal Access Token")
    parser.add_argument("--output", type=str, default="data/raw_candidates.json", help="Output file for results")
    args = parser.parse_args()
    
    # Get token
    token = args.token or load_token_from_env()
    if not token:
        print("✗ No GitHub token found. Please provide --token or set GITHUB_TOKEN environment variable.")
        return 1
    
    print("="*70)
    print("ConfigDrift GitHub Discovery — Authenticated")
    print("="*70)
    
    # Test token
    print("\nVerifying token...")
    if not test_token(token):
        return 1
    
    # Define search queries
    queries = [
        "filename:values-*.yaml stars:>=10 language:yaml",
        "filename:Chart.yaml stars:>=10 language:yaml",
        "filename:kustomization.yaml stars:>=10 language:yaml",
        "helm kubernetes stars:>=10 is:public",
        "kustomize kubernetes stars:>=10 is:public",
    ]
    
    # Run discovery
    print("\nStarting repository search...")
    repos, seen = search_repositories(token, queries, per_page=15)
    
    print(f"\n{'='*70}")
    print(f"Discovery Results: {len(repos)} unique repositories found")
    print(f"{'='*70}")
    
    # Assess eligibility
    eligible = []
    ineligible = []
    
    for repo in repos:
        is_eligible, reasons = assess_eligibility(repo)
        
        if is_eligible:
            eligible.append(repo)
            print(f"\n✓ ELIGIBLE: {repo['repo_id']}")
            print(f"  URL: {repo['url']}")
            print(f"  Stars: {repo['stars']} | Forks: {repo['forks']}")
        else:
            ineligible.append((repo, reasons))
            print(f"\n✗ INELIGIBLE: {repo['repo_id']}")
            for reason in reasons:
                print(f"  - {reason}")
    
    # Save results
    output_file = Path(args.output)
    output_file.parent.mkdir(parents=True, exist_ok=True)
    
    results = {
        "discovery_date": datetime.now().isoformat(),
        "total_repositories_found": len(repos),
        "eligible_count": len(eligible),
        "ineligible_count": len(ineligible),
        "eligible_repositories": eligible,
        "ineligible_repositories": [
            {"repo_id": r[0]["repo_id"], "url": r[0]["url"], "exclusion_reasons": r[1]}
            for r in ineligible
        ],
    }
    
    with open(output_file, "w") as f:
        json.dump(results, f, indent=2)
    
    print(f"\n{'='*70}")
    print(f"Summary")
    print(f"{'='*70}")
    print(f"Total discovered: {len(repos)}")
    print(f"Eligible: {len(eligible)}")
    print(f"Ineligible: {len(ineligible)}")
    print(f"Output: {output_file}")
    print(f"{'='*70}\n")
    
    return 0 if eligible else 1

if __name__ == "__main__":
    sys.exit(main())
