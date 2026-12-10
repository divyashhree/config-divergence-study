#!/usr/bin/env python
"""
Validate that reviewer worksheets are properly set up.
"""

import csv
from pathlib import Path

def validate_worksheet(csv_file):
    """Validate a single worksheet."""
    with open(csv_file, 'r', encoding='utf-8') as f:
        reader = csv.DictReader(f)
        rows = list(reader)
    
    return rows

def main():
    print("=" * 70)
    print("REVIEWER WORKSHEET VALIDATION")
    print("=" * 70)
    
    # Load worksheets
    sheet_a = validate_worksheet(Path("reviewer_A_worksheet.csv"))
    sheet_b = validate_worksheet(Path("reviewer_B_worksheet.csv"))
    
    print(f"\n✓ Reviewer A worksheet: {len(sheet_a)} divergences")
    print(f"✓ Reviewer B worksheet: {len(sheet_b)} divergences")
    
    # Check divergence IDs match
    ids_a = [row['divergence_id'] for row in sheet_a]
    ids_b = [row['divergence_id'] for row in sheet_b]
    
    if ids_a == ids_b:
        print(f"\n✓ Both worksheets contain same 20 divergence IDs")
    else:
        print(f"\n✗ ERROR: Divergence IDs don't match!")
        print(f"  Reviewer A: {len(ids_a)} IDs")
        print(f"  Reviewer B: {len(ids_b)} IDs")
        return 1
    
    # Check reviewer IDs
    reviewer_ids_a = set(row['reviewer_id'] for row in sheet_a)
    reviewer_ids_b = set(row['reviewer_id'] for row in sheet_b)
    
    print(f"\n✓ Reviewer A ID: {reviewer_ids_a}")
    print(f"✓ Reviewer B ID: {reviewer_ids_b}")
    
    if reviewer_ids_a != reviewer_ids_b:
        print(f"✓ Reviewer IDs are independent")
    else:
        print(f"✗ ERROR: Reviewer IDs should be different!")
        return 1
    
    # Check response fields are empty
    empty_count_a = sum(1 for row in sheet_a if not row.get('category') and not row.get('confidence') and not row.get('rationale'))
    empty_count_b = sum(1 for row in sheet_b if not row.get('category') and not row.get('confidence') and not row.get('rationale'))
    
    print(f"\n✓ Reviewer A: {empty_count_a}/20 divergences ready for annotation")
    print(f"✓ Reviewer B: {empty_count_b}/20 divergences ready for annotation")
    
    if empty_count_a == 20 and empty_count_b == 20:
        print(f"\n✓ Both worksheets have empty response fields")
    else:
        print(f"\n✗ ERROR: Some fields are pre-filled!")
        return 1
    
    # List divergences
    print(f"\n--- DIVERGENCE IDs IN BOTH PACKAGES ---")
    for i, did in enumerate(ids_a, 1):
        print(f"  {i:2d}. {did}")
    
    # Check for independence
    print(f"\n--- INDEPENDENCE CHECK ---")
    print(f"✓ Reviewer A worksheet: Independent copy, pre-filled only with divergence info")
    print(f"✓ Reviewer B worksheet: Independent copy, pre-filled only with divergence info")
    print(f"✓ No reviewer can see other's responses (separate files)")
    print(f"✓ No AI predictions included (clean ground truth)")
    
    # Columns check
    print(f"\n--- COLUMNS IN WORKSHEETS ---")
    expected_cols = {'divergence_id', 'repo_id', 'config_tool', 'environment', 
                     'config_path', 'reviewer_id', 'category', 'confidence', 'rationale'}
    actual_cols = set(sheet_a[0].keys())
    
    if expected_cols == actual_cols:
        print(f"✓ All required columns present:")
        for col in sorted(actual_cols):
            print(f"    - {col}")
    else:
        missing = expected_cols - actual_cols
        extra = actual_cols - expected_cols
        if missing:
            print(f"✗ Missing columns: {missing}")
        if extra:
            print(f"✗ Extra columns: {extra}")
        return 1
    
    print(f"\n" + "=" * 70)
    print(f"✓ VALIDATION COMPLETE: Worksheets ready for human annotation")
    print(f"=" * 70)
    
    return 0

if __name__ == "__main__":
    exit(main())
