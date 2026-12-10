"""Final verification script for all research outputs."""
import json
import pandas as pd

errors = []

def check(cond, msg):
    if not cond:
        errors.append(msg)
        print(f"  FAIL: {msg}")
    else:
        print(f"  OK: {msg}")

# 1. rq2_classification.json
print("\n=== RQ2 ===")
with open("data/results/rq2_classification.json") as f:
    rq2 = json.load(f)
agr = rq2["agreement_report"]
check(agr["status"] == "pending_human_annotation", "rq2 agreement status pending")
check(agr["n_cases"] == 0, "rq2 n_cases == 0")
check("kappa" not in agr, "rq2 has no kappa")
check("simulated_kappa" not in agr, "rq2 has no simulated kappa")
check("annotation_disclosure" in rq2, "rq2 has annotation_disclosure")

# 2. rq4_evolution.json
print("\n=== RQ4 Evolution ===")
with open("data/results/rq4_evolution.json") as f:
    rq4 = json.load(f)
check("h5_status" in rq4, "rq4_evolution has h5_status")
check("h6_status" in rq4, "rq4_evolution has h6_status")
check(rq4["h5_status"] == "not_estimable", "h5_status == not_estimable")
check(rq4["evolution_summary"]["resolved_count"] == 0, "resolved_count == 0")
check("scientific_note" in rq4, "rq4 has scientific_note")

# 3. rq4_survival.json
print("\n=== RQ4 Survival ===")
with open("data/results/rq4_survival.json") as f:
    rq4s = json.load(f)
check(rq4s["n_items"] == 164, "survival n_items == 164")
check(rq4s["n_resolved_events"] == 0, "survival resolved_events == 0")
check(rq4s["h5_status"] == "not_estimable", "survival h5_status == not_estimable")
check(rq4s["n_censored"] == 164, "survival n_censored == 164")

# 4. Human worksheets (blank until completed by reviewers)
print("\n=== Annotation Worksheets ===")
wa = pd.read_csv("data/annotations/reviewer_A_worksheet.csv")
wb = pd.read_csv("data/annotations/reviewer_B_worksheet.csv")
check(wa["label"].isna().sum() == len(wa), "Worksheet A: no human labels yet")
check(wb["label"].isna().sum() == len(wb), "Worksheet B: no human labels yet")
print(f"  INFO: A labels={wa['label'].value_counts(dropna=False).to_dict()}")
print(f"  INFO: B labels={wb['label'].value_counts().to_dict()}")

# 5. ai_disagreements.csv
print("\n=== Disagreements ===")
dis = pd.read_csv("data/annotations/ai_disagreements.csv")
check(len(dis) == 1, "ai_disagreements: 1 disagreement")
check("suggested_adjudication" in dis.columns, "ai_disagreements has suggested_adjudication")

# 6. rq1_descriptive.json
print("\n=== RQ1 ===")
with open("data/results/rq1_descriptive.json") as f:
    rq1 = json.load(f)
check(rq1["unique_signatures_count"] == 164, "rq1 unique_signatures == 164")
check(rq1["total_snapshot_observations"] == 3762, "rq1 total_observations == 3762")
check(rq1["h1_status"] == "not_supported", "rq1 h1_status set")
check("category_bootstrap_ci_95" in rq1["distribution_stats"], "rq1 bootstrap CIs present")

# 7. rq3_association.json
print("\n=== RQ3 ===")
with open("data/results/rq3_association.json") as f:
    rq3 = json.load(f)
check(rq3["n_observations"] == 21, "rq3 n_observations == 21")
check(rq3["base_model"]["converged"] == True, "rq3 base_model converged")
check(len(rq3["robustness"]) >= 3, "rq3 robustness checks >= 3")

# 8. Result figures
import os
print("\n=== Figures ===")
figs = os.listdir("data/results/figures")
check("rq1_distribution.png" in figs, "rq1_distribution.png exists")
check("rq4_evolution.png" in figs, "rq4_evolution.png exists")
check("rq4_survival.png" in figs, "rq4_survival.png exists")

# 9. Dashboard syntax
import py_compile
print("\n=== Dashboard ===")
try:
    py_compile.compile("dashboard/app.py", doraise=True)
    check(True, "dashboard/app.py syntax OK")
except py_compile.PyCompileError as e:
    check(False, f"dashboard syntax error: {e}")

print(f"\n{'='*50}")
if errors:
    print(f"FAILED: {len(errors)} checks")
    for e in errors:
        print(f"  - {e}")
else:
    print("ALL CHECKS PASSED")
