#!/usr/bin/env python
"""STEP 5: Cohort discovery and eligibility assessment."""
import json
import os
from pathlib import Path
import pandas as pd
from datetime import datetime, timezone

# Set GitHub token
GITHUB_TOKEN = os.environ.get("GITHUB_TOKEN")
if not GITHUB_TOKEN:
    raise SystemExit("GITHUB_TOKEN is not set; export it before running discovery.")

print(f"=== STEP 5: Cohort Discovery and Eligibility ===\n")

# Load raw candidates
with open("data/raw_candidates.json") as f:
    raw_data = json.load(f)
    candidates = raw_data.get("candidates", [])

print(f"Loaded {len(candidates)} candidates from data/raw_candidates.json")

# Parse each candidate
all_rows = []
for cand in candidates:
    repo_id = cand.get("repo_id") or cand.get("full_name")
    url = cand.get("html_url") or f"https://github.com/{repo_id}"
    
    # Map to eligibility log format
    row = {
        "repo_url": url,
        "repo_id": repo_id,
        "default_branch": cand.get("default_branch", "UNVERIFIED"),
        "head_sha": cand.get("head_sha", "UNVERIFIED"),
        "ecosystem": "unknown",
        "env_files_found": "UNVERIFIED",
        "env_evidence_links": "UNVERIFIED",
        "history_span_months": "UNVERIFIED",
        "commit_count": "UNVERIFIED",
        "contributor_count": "UNVERIFIED",
        "config_commit_count": "UNVERIFIED",
        "readme_is_tutorial": "UNVERIFIED",
        "is_fork": str(cand.get("fork", False)),
        "decision": "UNVERIFIED",
        "exclusion_reason": "pending assessment"
    }
    all_rows.append(row)

print(f"\nParsed candidates:")
for row in all_rows:
    print(f"  {row['repo_id']}: {row['is_fork']}")

# Check which were already assessed
existing_assessments = Path("data/processed/eligibility_assessment.csv")
if existing_assessments.exists():
    existing = pd.read_csv(existing_assessments)
    print(f"\nFound {len(existing)} existing assessments in {existing_assessments}")
    print(f"  Eligible: {(existing['eligible'] == True).sum()}")
    print(f"  Ineligible: {(existing['eligible'] == False).sum()}")
    
    # Mark already-assessed repos
    assessed_ids = set(existing["repo_id"].unique())
    for row in all_rows:
        if row["repo_id"] in assessed_ids:
            # Look up result
            result = existing[existing["repo_id"] == row["repo_id"]].iloc[0]
            row["decision"] = "eligible" if result["eligible"] else "ineligible"
            row["exclusion_reason"] = result["exclusion_reasons"] if not result["eligible"] else "none"

# Create output dataframe
eligibility_log = pd.DataFrame(all_rows)

# Save eligibility log
output_dir = Path("data/outputs") / f"20261226_step5"
output_dir.mkdir(parents=True, exist_ok=True)
log_path = output_dir / "eligibility_log.csv"
eligibility_log.to_csv(log_path, index=False)

print(f"\nEligibility log saved to: {log_path}")
print(eligibility_log.to_string())

# Count eligible
eligible_count = (eligibility_log["decision"] == "eligible").sum()
print(f"\n{eligible_count} repositories eligible")

if eligible_count < 8:
    print(f"\nINFERENTIAL GATE NOT MET: {eligible_count} eligible repositories (requires 8+)")
    # Record this gate status
    gate_status = {
        "gate": "inferential_analysis",
        "status": "not_met",
        "n_eligible": int(eligible_count),
        "threshold": 8,
        "message": f"Only {eligible_count} eligible repositories; threshold is 8 for multi-cluster models"
    }
    gate_path = output_dir / "inferential_gate_status.json"
    with open(gate_path, "w") as f:
        json.dump(gate_status, f, indent=2)
    print(f"Gate status saved to: {gate_path}")
else:
    print(f"\nINFERENTIAL GATE MET: {eligible_count} >= 8 eligible repositories")

# Check GitHub token for discovery
if GITHUB_TOKEN and len(GITHUB_TOKEN) > 20:
    print(f"\nGitHub token available; discovery enabled")
    # TODO: Implement GitHub discovery here
    print("GitHub discovery: TODO (would split queries by pattern and date range)")
else:
    print(f"\nNo GitHub token: discovery not run")
    discovery_status = {
        "status": "not_run",
        "reason": "no_token",
        "message": "GitHub API discovery requires GITHUB_TOKEN environment variable"
    }
    discovery_path = output_dir / "github_discovery_status.json"
    with open(discovery_path, "w") as f:
        json.dump(discovery_status, f, indent=2)
    print(f"Discovery status saved to: {discovery_path}")

print(f"\n=== STEP 5 Complete ===")
