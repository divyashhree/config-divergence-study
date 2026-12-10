#!/usr/bin/env python
"""
Step 5: GitHub discovery - simpler queries for Helm and Kustomize.
"""
import json
import os
from pathlib import Path
import requests
from datetime import datetime, timezone

GITHUB_TOKEN = os.environ.get("GITHUB_TOKEN")
if not GITHUB_TOKEN:
    raise SystemExit("GITHUB_TOKEN is not set; export it before running discovery.")
MAX_CANDIDATES = 15

print("=== Step 5: GitHub Discovery (v2 - Simpler Queries) ===\n")

headers = {
    "Authorization": f"token {GITHUB_TOKEN}",
    "Accept": "application/vnd.github.v3+json"
}

discovered = []

# Simpler query patterns
queries = [
    ('Helm charts', 'filename:Chart.yaml stars:>=10'),
    ('Kustomize bases', 'filename:kustomization.yaml language:yaml stars:>=10'),
]

for query_name, search_query in queries:
    if len(discovered) >= MAX_CANDIDATES:
        break
    
    print(f"Searching: {query_name}")
    print(f"  Query: {search_query}")
    
    url = "https://api.github.com/search/repositories"
    params = {
        "q": search_query,
        "per_page": 20,
        "sort": "stars",
        "order": "desc"
    }
    
    try:
        response = requests.get(url, headers=headers, params=params, timeout=10)
        response.raise_for_status()
        results = response.json()
        
        found_in_query = 0
        for item in results.get("items", []):
            if len(discovered) >= MAX_CANDIDATES:
                break
            
            repo_id = item["full_name"]
            
            # Skip if already in discovered or is podinfo
            if repo_id == "stefanprodan/podinfo" or any(c.get("repo_id") == repo_id for c in discovered):
                continue
            
            discovered.append({
                "repo_id": repo_id,
                "full_name": item["full_name"],
                "url": item["html_url"],
                "default_branch": item.get("default_branch", "main"),
                "stars": item.get("stargazers_count", 0),
                "description": item.get("description", ""),
                "is_fork": item.get("fork", False),
                "is_archived": item.get("archived", False),
                "source_query": query_name,
                "discovered_at": datetime.now(timezone.utc).isoformat()
            })
            found_in_query += 1
            
        print(f"  Found {found_in_query} new candidates\n")
        
    except Exception as e:
        print(f"  Error: {e}\n")
        import traceback
        traceback.print_exc()

print(f"Total discovered: {len(discovered)}\n")

if discovered:
    # Load existing raw_candidates
    raw_candidates_path = Path("data/raw_candidates.json")
    if raw_candidates_path.exists():
        with open(raw_candidates_path) as f:
            existing = json.load(f)
            existing_ids = {c.get("repo_id") for c in existing.get("candidates", [])}
    else:
        existing = {"candidates": []}
        existing_ids = set()

    # Add new candidates
    new_count = 0
    for cand in discovered:
        if cand["repo_id"] not in existing_ids:
            existing["candidates"].append(cand)
            new_count += 1

    print(f"Added {new_count} new candidates")
    print(f"Total candidates now: {len(existing['candidates'])}")

    # Save
    with open(raw_candidates_path, "w") as f:
        json.dump(existing, f, indent=2)

    print(f"Saved to: {raw_candidates_path}")
    
    # Print summary
    print("\n" + "="*70)
    print("NEWLY DISCOVERED REPOS")
    print("="*70)
    for cand in discovered:
        print(f"{cand['repo_id']:<50} stars={cand['stars']:<5} {cand['source_query']}")
else:
    print("No new candidates discovered")

print("\n" + "="*70)
print(f"TOTAL CANDIDATES: {len(existing['candidates']) if discovered else 3}")
print("="*70)
