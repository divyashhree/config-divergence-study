#!/usr/bin/env python
"""
Step 4: Run heuristic validation on fixture data.
Since stage 7 output is not being written to CSV, use the typical_env_specific
field as a proxy for L1 suspicious flags and validate against history labels.
"""
import json
from pathlib import Path
import pandas as pd
from scripts.validate_labels import validate_labels_against_reference

# Use fixtures output which has typical_env_specific field
divergences_path = Path("data/outputs/fixtures/divergences.csv")
history_labels_path = Path("data/labels/history_labels.csv")

print("=== Step 4: Heuristic Validation ===\n")

# Load fixtures divergences
divergences = pd.read_csv(divergences_path)
print(f"Loaded {len(divergences)} divergences from fixtures")
print(f"Columns: {list(divergences.columns)}")

# Load history labels
history = pd.read_csv(history_labels_path)
print(f"\nLoaded {len(history)} history labels")
print(f"History label distribution: {history['predictor_label'].value_counts().to_dict()}")

# Create heuristic labels using typically_env_specific as a proxy for L1 suspicious flag
# (False = suspicious/accidental, True = not suspicious/intentional)
heuristic_labels = divergences[['divergence_id', 'config_path', 'env_pair', 'typically_env_specific']].copy()
heuristic_labels['lifecycle_id'] = (
    divergences['repo_id'] + ':' + 
    divergences['env_pair'] + ':' + 
    divergences['config_path']
)
heuristic_labels['label'] = heuristic_labels['typically_env_specific'].apply(
    lambda x: 'intentional' if x else 'accidental'
)
heuristic_labels['item_id'] = heuristic_labels['lifecycle_id']

print(f"\nHeuristic labels summary:")
print(f"  Accidental (typically_env_specific=False): {(heuristic_labels['label'] == 'accidental').sum()}")
print(f"  Intentional (typically_env_specific=True): {(heuristic_labels['label'] == 'intentional').sum()}")

# Merge and validate
merged = heuristic_labels.merge(
    history[['lifecycle_id', 'predictor_label']],
    on='lifecycle_id',
    how='inner'
)
print(f"\nCommon items between heuristic and history labels: {len(merged)}")

# Run validation
result = validate_labels_against_reference(
    heuristic_labels[['item_id', 'label']],
    history,
    reference_label_col='predictor_label',
    validate_label_col='label',
    description='L1 heuristic flags (typically_env_specific proxy) vs history-mined labels',
)

# Save
output_path = Path("data/outputs/20261226_step5/heuristic_validation.json")
output_path.parent.mkdir(parents=True, exist_ok=True)
with open(output_path, "w") as f:
    json.dump(result, f, indent=2)

print(f"\nValidation result: {result['status']}")
print(f"Output saved to: {output_path}")
print(json.dumps(result, indent=2))
