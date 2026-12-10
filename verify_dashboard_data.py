#!/usr/bin/env python
"""Verify dashboard data integrity."""
import json
from pathlib import Path

import pandas as pd

print("=" * 70)
print("DASHBOARD DATA VERIFICATION")
print("=" * 70)

# Check divergences
div_csv = Path('data/multi_repo_collection_v2/divergences.csv')
if div_csv.exists():
    df = pd.read_csv(div_csv)
    print(f"\n[OK] Divergences: {len(df)} records")
    print(f"     Columns: {list(df.columns)}")
    print(f"     Repositories: {df['repo_id'].nunique()}")
    print(f"     Environments: {df['environment'].nunique()}")
else:
    print(f"\n[ERROR] Divergences file not found: {div_csv}")

# Check classifications
class_json = Path('data/divergence_classification/classifications.json')
if class_json.exists():
    with open(class_json) as f:
        classes = json.load(f)
    print(f"\n[OK] Classifications: {len(classes)} records")
    intents = {}
    for c in classes:
        intent = c.get('likely_intent', 'unknown')
        intents[intent] = intents.get(intent, 0) + 1
    print(f"     Intent distribution: {intents}")
else:
    print(f"\n[ERROR] Classifications file not found: {class_json}")

# Check annotations
ann_csv = Path('data/annotations/ai_provisional_labels.csv')
if ann_csv.exists():
    ann_df = pd.read_csv(ann_csv)
    print(f"\n[OK] Annotations: {len(ann_df)} records")
    if 'provisional_label' in ann_df.columns:
        label_dist = ann_df['provisional_label'].value_counts().to_dict()
        print(f"     Label distribution: {label_dist}")
else:
    print(f"\n[ERROR] Annotations file not found: {ann_csv}")

# Check collection metadata
meta_json = Path('data/multi_repo_collection_v2/collection_results.json')
if meta_json.exists():
    with open(meta_json) as f:
        meta = json.load(f)
    print(f"\n[OK] Collection metadata: {meta['successful']}/{meta['total_repos']} repos")
    print(f"     Total divergences: {meta['total_divergences']}")
    for repo in meta['results']:
        print(f"     - {repo['repo_id']}: {repo['divergences_detected']} divergences (SHA: {repo['commit_sha'][:8]}...)")
else:
    print(f"\n[ERROR] Metadata file not found: {meta_json}")

print("\n" + "=" * 70)
print("Data verification complete. Dashboard ready for demonstration.")
print("=" * 70)
print("\nTo launch dashboard:")
print("  streamlit run dashboard_new.py")
print("\nOpen browser to: http://localhost:8501")
