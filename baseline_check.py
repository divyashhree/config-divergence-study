import pandas as pd
import json
from pathlib import Path

# History labels
h = pd.read_csv('data/labels/history_labels.csv')
print('=== History Label Distribution ===')
print(h['label'].value_counts())
print()

# Eligibility
try:
    e = pd.read_csv('data/processed/eligibility_assessment.csv')
    print('=== Eligibility Status ===')
    print(f'Total assessed: {len(e)}')
    print(f'Eligible: {(e["decision"] == "eligible").sum()}')
    print(f'Ineligible: {(e["decision"] != "eligible").sum()}')
    print()
    print('Eligible repos:')
    print(e[e['decision'] == 'eligible']['repo_id'].tolist())
except Exception as ex:
    print(f'Eligibility file error: {ex}')
    print()
