#!/usr/bin/env python
"""
Full eligibility assessment of discovered repositories.
"""
import json
from pathlib import Path
import csv

def assess_repository(repo):
    """Assess repository eligibility."""
    exclusion_reasons = []
    warnings = []
    
    patterns_exclude = ["example", "demo", "sample", "tutorial", "test"]
    repo_id_lower = repo["repo_id"].lower()
    for pattern in patterns_exclude:
        if pattern in repo_id_lower:
            exclusion_reasons.append(f"tutorial_pattern_in_name")
    
    desc_lower = (repo.get("description") or "").lower()
    for pattern in patterns_exclude:
        if pattern in desc_lower:
            exclusion_reasons.append(f"tutorial_pattern_in_description")
    
    if repo.get("is_fork"):
        exclusion_reasons.append("is_fork")
    
    stars = repo.get("stars", 0)
    if stars < 10:
        exclusion_reasons.append(f"low_stars_{stars}")
    
    eligible = len(exclusion_reasons) == 0
    return eligible, exclusion_reasons, warnings

def main():
    candidates_file = Path("data/raw_candidates.json")
    if not candidates_file.exists():
        print("✗ No discovery results found.")
        return 1
    
    with open(candidates_file) as f:
        data = json.load(f)
    
    print("\n" + "="*70)
    print("Full Eligibility Assessment")
    print("="*70)
    
    eligible_repos = []
    ineligible_repos = []
    
    # Process eligible repos from discovery
    for repo in data.get("eligible_repositories", []):
        eligible, reasons, warnings = assess_repository(repo)
        if eligible:
            eligible_repos.append(repo)
            print(f"\n✓ {repo['repo_id']} ({repo.get('stars', 'N/A')} stars)")
        else:
            ineligible_repos.append((repo, reasons))
            print(f"\n✗ {repo['repo_id']}")
            for r in reasons:
                print(f"  - {r}")
    
    # Process ineligible repos from discovery
    for item in data.get("ineligible_repositories", []):
        repo = item
        ineligible_repos.append((repo, item.get("exclusion_reasons", [])))
        print(f"\n✗ {repo['repo_id']} (from discovery)")
        for r in item.get("exclusion_reasons", []):
            print(f"  - {r}")
    
    # Save CSV
    output_file = Path("data/eligibility_assessment_full.csv")
    output_file.parent.mkdir(parents=True, exist_ok=True)
    
    with open(output_file, "w", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(["repo_id", "url", "stars", "decision", "reasons"])
        
        for repo in eligible_repos:
            writer.writerow([
                repo["repo_id"],
                repo["url"],
                repo.get("stars", "N/A"),
                "ELIGIBLE",
                ""
            ])
        
        for repo, reasons in ineligible_repos:
            writer.writerow([
                repo["repo_id"],
                repo["url"],
                repo.get("stars", "N/A"),
                "INELIGIBLE",
                "; ".join(reasons)
            ])
    
    print("\n" + "="*70)
    print("Summary")
    print("="*70)
    total = len(eligible_repos) + len(ineligible_repos)
    print(f"Total discovered: {total}")
    print(f"Eligible: {len(eligible_repos)}")
    print(f"Ineligible: {len(ineligible_repos)}")
    print(f"Output: {output_file}")
    
    print(f"\n{'='*70}")
    print("Eligible Repositories")
    print(f"{'='*70}")
    for repo in eligible_repos:
        print(f"{repo['repo_id']:<40} {repo.get('stars', 'N/A'):>6} stars")
    
    return 0

if __name__ == "__main__":
    import sys
    sys.exit(main())
