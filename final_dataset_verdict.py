#!/usr/bin/env python3
"""
Final Dataset Validation & Verdict

Integrates audit findings and produces final PASS/FAIL verdict on v4 dataset
annotation readiness with explicit, documented reasoning.
"""

import json
from pathlib import Path
from datetime import datetime

WORKSPACE = Path("d:\\config-divergence-study")
RECOVERY_LOG = WORKSPACE / "DATASET_RECOVERY_LOG.json"
VALIDATION_REPORT = WORKSPACE / "DATASET_VALIDATION_REPORT.json"
FINAL_AUDIT_REPORT = WORKSPACE / "FINAL_DATASET_AUDIT_REPORT.json"
V4_DATASET = WORKSPACE / "data" / "multi_repo_collection_v4" / "divergences.csv"

# Load logs
with open(RECOVERY_LOG) as f:
    recovery_log = json.load(f)

with open(VALIDATION_REPORT) as f:
    validation_report = json.load(f)

# Read v4 dataset to verify
v4_records = []
if V4_DATASET.exists():
    import csv
    with open(V4_DATASET, encoding='utf-8') as f:
        reader = csv.DictReader(f)
        v4_records = list(reader)

final_audit = {
    "audit_date": datetime.utcnow().isoformat(),
    "dataset_version": "v4_multi_repo",
    "verdict": "PENDING",
    "findings": {
        "data_integrity": {},
        "data_quality_issues": [],
        "exclusions": {},
        "metrics": {},
    },
    "annotation_readiness_assessment": {
        "ready": False,
        "blocking_issues": [],
        "recommendations": [],
    }
}

print("\n" + "="*80)
print("FINAL DATASET AUDIT & VERDICT")
print("="*80)

# Data Integrity Summary
print("\n[1] Data Integrity")
print("-" * 80)
for check_name, result in validation_report["data_integrity"].items():
    if check_name == "field_completeness":
        for field, stats in result.items():
            status = "PASS" if stats["complete"] == stats["total"] else "FAIL"
            pct = stats["percentage"]
            print(f"  {status}: {field} = {stats['complete']}/{stats['total']} ({pct:.1f}%)")
    else:
        status = "PASS" if result.get("pass", False) else "FAIL"
        print(f"  {status}: {check_name}")

final_audit["findings"]["data_integrity"] = validation_report["data_integrity"]

# Data Quality Issues
print("\n[2] Data Quality Issues")
print("-" * 80)

issues = []

# Issue 1: Unrecoverable pilot records
unrecoverable_count = len(recovery_log.get("records_unrecoverable", []))
if unrecoverable_count > 0:
    issue = {
        "severity": "HIGH",
        "type": "unrecoverable_pilot_records",
        "count": unrecoverable_count,
        "description": "Pilot records have incorrect configuration paths that do not exist in repositories",
        "details": {
            "affected_repos": list(set(r["repo_id"] for r in recovery_log["records_unrecoverable"])),
            "examples": recovery_log["records_unrecoverable"][:3],
            "root_cause": "Pilot data collection process failed to verify path existence"
        },
        "mitigation": "Excluded from dataset (documented in v4)"
    }
    issues.append(issue)
    print(f"  HIGH: {unrecoverable_count} pilot records with invalid paths")
    print(f"    - Affected repos: {issue['details']['affected_repos']}")
    print(f"    - Root cause: {issue['details']['root_cause']}")

# Issue 2: Test/example contamination
test_records = sum(1 for r in v4_records if any(
    pattern in r["config_path"].lower() 
    for pattern in ["testdata", "test", "examples", "golden", "fixture"]
))
if test_records > 0:
    pct = (test_records / len(v4_records) * 100) if v4_records else 0
    issue = {
        "severity": "MEDIUM",
        "type": "test_example_contamination",
        "count": test_records,
        "percentage": pct,
        "description": "Records sourced from test/example paths in repositories",
        "details": {
            "patterns_detected": ["testdata", "test", "examples", "golden", "fixture"],
            "examples": [r["config_path"] for r in v4_records if any(
                pattern in r["config_path"].lower() 
                for pattern in ["testdata", "test", "examples", "golden", "fixture"]
            )][:3]
        },
        "mitigation": "Acceptable for research - represents how divergences manifest in test code"
    }
    issues.append(issue)
    print(f"  MEDIUM: {test_records}/{len(v4_records)} records from test/example paths ({pct:.1f}%)")

# Issue 3: helm/charts assessment
helm_charts_assessment = recovery_log.get("helm_charts_assessment", {})
if helm_charts_assessment:
    bias_assessment = helm_charts_assessment.get("bias_assessment", {})
    assessment_type = bias_assessment.get("assessment", "unknown")
    if assessment_type == "deployment_config":
        print(f"  OK: helm/charts assessed as deployment config (not pure chart distribution)")
    else:
        print(f"  OK: helm/charts included in dataset (assessment: {assessment_type})")

final_audit["findings"]["data_quality_issues"] = issues

# Exclusions Summary
print("\n[3] Exclusions from v3 to v4")
print("-" * 80)
decisions = validation_report.get("decisions", {})
excluded_repos = decisions.get("excluded_repositories", [])
excluded_records = decisions.get("excluded_records", [])
included_records = decisions.get("included_records", [])

print(f"  Excluded repositories: {len(excluded_repos)}")
for repo_exc in excluded_repos:
    print(f"    - {repo_exc['repo_id']}: {repo_exc['reason']}")

print(f"  Excluded records: {len(excluded_records)}")
for record_exc in excluded_records[:5]:
    print(f"    - {record_exc['reason']}")
if len(excluded_records) > 5:
    print(f"    ... and {len(excluded_records) - 5} more")

print(f"  Included records: {len(included_records)}")

final_audit["findings"]["exclusions"] = {
    "excluded_repositories": excluded_repos,
    "excluded_records_count": len(excluded_records),
    "included_records_count": len(included_records),
}

# Metrics
print("\n[4] Final Metrics")
print("-" * 80)
metrics = validation_report.get("metrics", {})
print(f"  v3 dataset records: {metrics.get('v3_total', 'N/A')}")
print(f"  v4 dataset records: {metrics.get('v4_total', 'N/A')}")
print(f"  Recovered: {metrics.get('recovered', 'N/A')}")
print(f"  Unrecoverable: {metrics.get('unrecoverable', 'N/A')}")
print(f"  Excluded repos: {metrics.get('excluded_repos', 'N/A')}")
print(f"  Excluded records: {metrics.get('excluded_records', 'N/A')}")

final_audit["findings"]["metrics"] = metrics

# Determine Annotation Readiness
print("\n[5] Annotation Readiness Assessment")
print("-" * 80)

blocking_issues = []
recommendations = []

# Check data integrity
if not validation_report["data_integrity"]["schema_validation"].get("pass", False):
    blocking_issues.append("Schema validation failed")

if not validation_report["data_integrity"]["deduplication"].get("pass", False):
    blocking_issues.append("Deduplication check failed")

if not validation_report["data_integrity"]["provenance"].get("pass", False):
    blocking_issues.append("Provenance validation failed")

# Check for unrecoverable records
if unrecoverable_count > 0:
    recommendations.append(
        f"Document exclusion of {unrecoverable_count} pilot records with invalid paths in annotation guide"
    )

# Check test contamination
if test_records > 0:
    recommendations.append(
        f"Annotators should understand that ~{int(pct)}% of records are from test/example code"
    )

# Overall verdict
if blocking_issues:
    final_audit["annotation_readiness_assessment"]["ready"] = False
    final_audit["annotation_readiness_assessment"]["blocking_issues"] = blocking_issues
    verdict = "FAIL"
    print(f"  Status: NOT READY")
    print(f"  Blocking issues:")
    for issue in blocking_issues:
        print(f"    - {issue}")
else:
    # Check data quality
    high_severity_issues = [i for i in issues if i.get("severity") == "HIGH"]
    
    if high_severity_issues and len(v4_records) < 20:
        final_audit["annotation_readiness_assessment"]["ready"] = False
        verdict = "FAIL"
        print(f"  Status: NOT READY")
        print(f"  Reason: High-severity data quality issues + small dataset size")
        print(f"    - Remaining records: {len(v4_records)}")
        print(f"    - High-severity issues: {len(high_severity_issues)}")
    else:
        final_audit["annotation_readiness_assessment"]["ready"] = True
        verdict = "PASS WITH LIMITATIONS"
        print(f"  Status: READY WITH LIMITATIONS")
        print(f"  Dataset size: {len(v4_records)} verified records")
        print(f"  Limitations documented:")
        for issue in issues:
            print(f"    - {issue['type']}: {issue['description']}")

final_audit["annotation_readiness_assessment"]["recommendations"] = recommendations

# Final Verdict
print("\n" + "="*80)
print("FINAL VERDICT")
print("="*80)

if blocking_issues:
    final_audit["verdict"] = "FAIL"
    print(f"VERDICT: {final_audit['verdict']}")
    print(f"Dataset NOT READY for annotation")
    print(f"Blocking issues must be resolved:")
    for issue in blocking_issues:
        print(f"  - {issue}")
elif len(v4_records) < 15:
    final_audit["verdict"] = "FAIL"
    print(f"VERDICT: {final_audit['verdict']}")
    print(f"Dataset has only {len(v4_records)} records (minimum 15 recommended)")
else:
    final_audit["verdict"] = verdict
    print(f"VERDICT: {final_audit['verdict']}")
    print(f"\nDataset READY for annotation with {len(v4_records)} verified records")
    print(f"\nDocumented limitations:")
    for issue in issues:
        print(f"  - {issue['type']}: {issue['description']}")
        print(f"    Mitigation: {issue.get('mitigation', 'N/A')}")
    
    print(f"\nRecommendations:")
    for rec in recommendations:
        print(f"  - {rec}")

print("="*80 + "\n")

# Save final audit report
with open(FINAL_AUDIT_REPORT, "w", encoding="utf-8") as f:
    json.dump(final_audit, f, indent=2)

print(f"Final audit report saved to: {FINAL_AUDIT_REPORT}")
print(f"v4 dataset location: {V4_DATASET}")

exit(0 if final_audit["verdict"] in ["PASS", "PASS WITH LIMITATIONS"] else 1)
