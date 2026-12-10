#!/usr/bin/env python3
"""
Rebuild dataset v5 - Fix data integrity issues found in validation gate.

Issues to fix:
1. Remove 4 records with invalid SHA 2e701b26 (argoproj/argo-cd collection attempt)
2. Detect and remove semantic duplicates (same divergence, different SHAs)
3. Keep only verified records with valid SHAs
4. Rebuild into clean v5 dataset
"""

import csv
import json
from pathlib import Path
from datetime import datetime

WORKSPACE = Path("d:\\config-divergence-study")
V4_DATASET = WORKSPACE / "data" / "multi_repo_collection_v4" / "divergences.csv"
V5_DATASET = WORKSPACE / "data" / "multi_repo_collection_v5" / "divergences.csv"
REMOVAL_LOG = WORKSPACE / "DATASET_v5_REMOVAL_LOG.json"

print("\n" + "="*80)
print("REBUILD DATASET v5 - Remove Invalid Records and Duplicates")
print("="*80)

# Create output directory
V5_DATASET.parent.mkdir(parents=True, exist_ok=True)

# Load v4
print("\nLoading v4 dataset...")
v4_records = []
with open(V4_DATASET, encoding="utf-8") as f:
    reader = csv.DictReader(f)
    v4_records = list(reader)

print(f"Loaded {len(v4_records)} records from v4")

# Identify records to remove
removal_log = {
    "timestamp": datetime.utcnow().isoformat(),
    "v4_input": len(v4_records),
    "removals": {
        "invalid_sha": [],
        "semantic_duplicates": [],
    }
}

invalid_shas = set()
to_remove = set()

# Step 1: Identify all records with invalid SHA 2e701b26
print("\n[Step 1] Identifying records with invalid SHA...")
for i, record in enumerate(v4_records):
    sha = record.get("head_sha", "")
    # The invalid SHA starts with 2e701b26
    if sha.startswith("2e701b26"):
        to_remove.add(i)
        removal_log["removals"]["invalid_sha"].append({
            "index": i,
            "divergence_id": record.get("divergence_id"),
            "sha": sha[:8],
            "reason": "SHA does not exist in repository (invalid collection attempt)"
        })
        print(f"  Removing record {i}: {record.get('divergence_id')} (invalid SHA {sha[:8]})")

print(f"Identified {len(removal_log['removals']['invalid_sha'])} records with invalid SHAs")

# Step 2: Detect semantic duplicates (same repo+environment+tool, different SHAs)
print("\n[Step 2] Detecting semantic duplicates...")
divergence_keys = {}  # (repo, environment, tool) -> [(index, sha), ...]

for i, record in enumerate(v4_records):
    if i in to_remove:
        continue  # Skip already marked for removal
    
    repo = record.get("repo_id", "")
    env = record.get("environment", "")
    tool = record.get("config_tool", "")
    sha = record.get("head_sha", "")
    
    key = (repo, env, tool)
    
    if key not in divergence_keys:
        divergence_keys[key] = []
    
    divergence_keys[key].append((i, sha, record.get("divergence_id")))

# Find duplicates with different SHAs
duplicates_found = []
for key, records_list in divergence_keys.items():
    if len(records_list) > 1:
        # Multiple records for same divergence
        shas = set(r[1] for r in records_list)
        if len(shas) > 1:
            # Different SHAs - this is a problem
            duplicates_found.append({
                "divergence": f"{key[0]}:{key[2]}:{key[1]}",
                "records": records_list,
                "shas_count": len(shas)
            })
            
            print(f"  Found semantic duplicate: {key[0]}:{key[2]}:{key[1]}")
            for idx, sha, did in records_list:
                print(f"    - Index {idx}: SHA {sha[:8]} | {did}")

# For duplicates with different SHAs, keep the one with valid SHA, remove the other
print(f"\nProcessing {len(duplicates_found)} semantic duplicates with conflicting SHAs...")
for dup in duplicates_found:
    records_list = dup["records"]
    
    # Find which records have valid SHAs (not 2e701b26)
    valid_records = [r for r in records_list if not r[1].startswith("2e701b26")]
    invalid_records = [r for r in records_list if r[1].startswith("2e701b26")]
    
    # Keep the one with valid SHA, remove others
    if valid_records:
        for idx, sha, did in invalid_records:
            if idx not in to_remove:  # Only if not already marked
                to_remove.add(idx)
                removal_log["removals"]["semantic_duplicates"].append({
                    "index": idx,
                    "divergence_id": did,
                    "sha": sha[:8],
                    "reason": "Semantic duplicate with invalid SHA (kept: valid SHA version)"
                })
                print(f"  Removing duplicate {idx}: {did} (keeping index {valid_records[0][0]})")

print(f"Identified {len(removal_log['removals']['semantic_duplicates'])} semantic duplicates to remove")

# Step 3: Build cleaned dataset
print("\n[Step 3] Building v5 dataset...")
v5_records = []
for i, record in enumerate(v4_records):
    if i not in to_remove:
        v5_records.append(record)

print(f"v5 dataset: {len(v5_records)} records (removed {len(to_remove)} invalid/duplicate)")

# Step 4: Save v5 dataset
print("\n[Step 4] Saving v5 dataset...")
fieldnames = list(v5_records[0].keys()) if v5_records else []
with open(V5_DATASET, "w", newline="", encoding="utf-8") as f:
    writer = csv.DictWriter(f, fieldnames=fieldnames)
    writer.writeheader()
    writer.writerows(v5_records)

print(f"Saved {len(v5_records)} records to {V5_DATASET}")

# Step 5: Save removal log
removal_log["v5_output"] = len(v5_records)
removal_log["total_removed"] = len(to_remove)
removal_log["records_by_status"] = {
    "invalid_sha": len(removal_log["removals"]["invalid_sha"]),
    "semantic_duplicates": len(removal_log["removals"]["semantic_duplicates"]),
}

with open(REMOVAL_LOG, "w", encoding="utf-8") as f:
    json.dump(removal_log, f, indent=2)

print(f"Saved removal log to {REMOVAL_LOG}")

# Summary
print("\n" + "="*80)
print("REBUILD SUMMARY")
print("="*80)
print(f"v4 input:         {removal_log['v4_input']} records")
print(f"Invalid SHAs:     {len(removal_log['removals']['invalid_sha'])} removed")
print(f"Duplicates:       {len(removal_log['removals']['semantic_duplicates'])} removed")
print(f"v5 output:        {removal_log['v5_output']} records")
print("="*80 + "\n")

exit(0)
