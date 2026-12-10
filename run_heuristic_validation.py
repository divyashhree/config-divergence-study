#!/usr/bin/env python
"""Run heuristic validation against history labels."""
import json
from pathlib import Path
import pandas as pd
from scripts.validate_labels import validate_labels_against_reference

# Get latest run
outputs_dir = Path("data/outputs")
latest_run = sorted(outputs_dir.iterdir(), key=lambda x: x.stat().st_mtime)[-1]

print(f"Using run: {latest_run.name}")

# Load heuristic flags (L1) and history labels
try:
    divergences = pd.read_csv(latest_run / "divergences.csv")
    print(f"Divergences shape: {divergences.shape}")
    print(f"Divergences columns: {list(divergences.columns)[:10]}")
    
    # Check for L1 flag column
    if "l1_suspicious_flag" in divergences.columns:
        l1_col = "l1_suspicious_flag"
    elif "suspicious_flag" in divergences.columns:
        l1_col = "suspicious_flag"
    else:
        print("Available columns with 'flag' or 'suspicious':")
        print([c for c in divergences.columns if 'flag' in c.lower() or 'suspicious' in c.lower()])
        raise ValueError("No L1 flag column found")
    
    # Create a heuristic label dataframe (True/False for suspicious flag)
    heuristic_labels = divergences[["lifecycle_id", l1_col]].copy()
    heuristic_labels["label"] = heuristic_labels[l1_col].apply(lambda x: "accidental" if x else "intentional")
    heuristic_labels["item_id"] = heuristic_labels["lifecycle_id"]
    
    print(f"\nHeuristic labels summary:")
    print(f"  Suspicious (accidental): {(heuristic_labels['label'] == 'accidental').sum()}")
    print(f"  Not suspicious (intentional): {(heuristic_labels['label'] == 'intentional').sum()}")
    
    # Load history labels
    history = pd.read_csv("data/labels/history_labels.csv")
    
    # Validate
    result = validate_labels_against_reference(
        heuristic_labels[["item_id", "label"]],
        history,
        reference_label_col="predictor_label",
        validate_label_col="label",
        description="L1 heuristic flags vs history-mined labels",
    )
    
    # Save result
    output_path = latest_run / "heuristic_validation.json"
    with open(output_path, "w") as f:
        json.dump(result, f, indent=2)
    
    print(f"\nValidation result: {result['status']}")
    print(f"Output saved to: {output_path}")
    print(json.dumps(result, indent=2))
    
except Exception as e:
    print(f"Error: {e}")
    import traceback
    traceback.print_exc()
