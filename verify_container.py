"""Verify all research data is accessible inside the container."""
import json
import os
import stat
import pandas as pd
from pathlib import Path

root = Path("/app")

files = {
    "rq1_descriptive.json": root / "data/results/rq1_descriptive.json",
    "rq2_classification.json": root / "data/results/rq2_classification.json",
    "rq3_association.json": root / "data/results/rq3_association.json",
    "rq4_evolution.json": root / "data/results/rq4_evolution.json",
    "rq4_survival.json": root / "data/results/rq4_survival.json",
    "ai_provisional_labels.csv": root / "data/annotations/ai_provisional_labels.csv",
    "sample_reviewer_A.csv": root / "data/annotations/sample_reviewer_A_worksheet.csv",
    "sample_reviewer_B.csv": root / "data/annotations/sample_reviewer_B_worksheet.csv",
    "ai_disagreements.csv": root / "data/annotations/ai_disagreements.csv",
    "study_config.yaml": root / "config/study_config.yaml",
    "startup.sh": root / "startup.sh",
    "dashboard/app.py": root / "dashboard/app.py",
}

print("=== File Checks ===")
all_ok = True
for name, path in files.items():
    exists = path.exists()
    size = path.stat().st_size if exists else 0
    status = "OK" if exists else "MISSING"
    if not exists:
        all_ok = False
    print(f"  {status}: {name} ({size:,} bytes)")

print("\n=== startup.sh permissions ===")
sh_mode = oct(os.stat(str(root / "startup.sh")).st_mode)
print(f"  mode: {sh_mode}")
is_exec = bool(os.stat(str(root / "startup.sh")).st_mode & stat.S_IXUSR)
print(f"  executable: {is_exec}")

print("\n=== Environment ===")
port = os.environ.get("PORT", "NOT SET")
print(f"  PORT={port}")

print("\n=== Annotation worksheets ===")
wa = pd.read_csv(root / "data/annotations/sample_reviewer_A_worksheet.csv")
wb = pd.read_csv(root / "data/annotations/sample_reviewer_B_worksheet.csv")
print(f"  Reviewer A: {len(wa)} rows, null labels={wa['label'].isna().sum()}, labels={wa['label'].value_counts().to_dict()}")
print(f"  Reviewer B: {len(wb)} rows, null labels={wb['label'].isna().sum()}, labels={wb['label'].value_counts().to_dict()}")

print("\n=== RQ2 agreement report ===")
with open(root / "data/results/rq2_classification.json") as f:
    rq2 = json.load(f)
agr = rq2["agreement_report"]
print(f"  status={agr['status']}, n_cases={agr['n_cases']}, kappa_present={'kappa' in agr}")

print("\n=== Figures ===")
figs = list((root / "data/results/figures").glob("*.png"))
print(f"  {[f.name for f in figs]}")

print("\n=== RQ4 evolution keys ===")
with open(root / "data/results/rq4_evolution.json") as f:
    rq4 = json.load(f)
print(f"  h5_status={rq4.get('h5_status')}, h6_status={rq4.get('h6_status')}")
print(f"  resolved_count={rq4['evolution_summary']['resolved_count']}")

print()
print("ALL CONTAINER DATA CHECKS PASSED" if all_ok else "SOME CHECKS FAILED")
