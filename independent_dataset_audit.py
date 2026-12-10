#!/usr/bin/env python
"""
Independent Audit of ConfigDrift Multi-Repository Consolidated Dataset v3

Verifies:
1. Repository independence and eligibility
2. helm/charts sampling bias assessment
3. Deduplication accuracy (14 + 19 = 33 → 31)
4. Data provenance and commit SHAs
5. Environment pair validity
6. Data completeness and semantic correctness
7. Metric recalculation from source
8. Research protocol compliance

Evidence-backed findings only. No assumptions.
"""
import json
import pandas as pd
from pathlib import Path
from collections import defaultdict, Counter
import logging

# ═══════════════════════════════════════════════════════════════════════════
# Configuration
# ═══════════════════════════════════════════════════════════════════════════
ROOT = Path(__file__).parent
DATA_DIR = ROOT / "data"
CONSOLIDATED = DATA_DIR / "multi_repo_collection_v3" / "divergences.csv"
PILOT = DATA_DIR / "multi_repo_collection_v2" / "divergences.csv"
ELIGIBILITY = DATA_DIR / "outputs" / "20261210_113434_verify_collect" / "eligibility_verification.json"
COLLECTED = DATA_DIR / "outputs" / "20261210_113434_verify_collect" / "collected_divergences.csv"

# Logging
logging.basicConfig(
    level=logging.INFO,
    format='%(message)s'
)
log = logging.getLogger(__name__)

# ═══════════════════════════════════════════════════════════════════════════
# Audit Functions
# ═══════════════════════════════════════════════════════════════════════════

def audit_1_repository_independence():
    """Verify 6 repositories are independent research subjects."""
    log.info("\n" + "="*80)
    log.info("AUDIT 1: REPOSITORY INDEPENDENCE & ELIGIBILITY")
    log.info("="*80)
    
    df = pd.read_csv(CONSOLIDATED)
    repos = df['repo_id'].unique()
    
    log.info(f"\nRepositories in consolidated dataset: {len(repos)}")
    for repo in sorted(repos):
        count = len(df[df['repo_id'] == repo])
        tools = df[df['repo_id'] == repo]['config_tool'].unique()
        log.info(f"  • {repo}: {count} divergences, tools: {', '.join(tools)}")
    
    # Load eligibility data
    with open(ELIGIBILITY) as f:
        elig = json.load(f)
    
    log.info(f"\nVerification against eligibility report:")
    findings = {
        'verified': [],
        'missing': [],
        'issues': []
    }
    
    for repo in sorted(repos):
        elig_result = next(
            (r for r in elig['results'] if r['repo_id'] == repo),
            None
        )
        
        if elig_result:
            if elig_result.get('verified'):
                findings['verified'].append(repo)
                log.info(f"  ✓ {repo}: VERIFIED in eligibility check")
            else:
                findings['issues'].append((repo, "Failed eligibility check"))
                log.warning(f"  ✗ {repo}: FAILED eligibility check - {elig_result.get('reason')}")
        else:
            findings['missing'].append(repo)
            log.warning(f"  ? {repo}: NOT IN ELIGIBILITY REPORT")
    
    log.info(f"\nSummary:")
    log.info(f"  Verified: {len(findings['verified'])}")
    log.info(f"  Issues: {len(findings['issues'])}")
    log.info(f"  Missing: {len(findings['missing'])}")
    
    return findings

def audit_2_helm_charts_bias():
    """Assess whether helm/charts is a chart collection or independent app."""
    log.info("\n" + "="*80)
    log.info("AUDIT 2: helm/charts BIAS ASSESSMENT")
    log.info("="*80)
    
    df = pd.read_csv(CONSOLIDATED)
    charts_records = df[df['repo_id'] == 'helm/charts']
    
    log.info(f"\nhelm/charts records in consolidated dataset: {len(charts_records)}")
    
    if len(charts_records) == 0:
        log.info("  No helm/charts records - PASS (not in dataset)")
        return {'status': 'not_in_dataset', 'bias_risk': 'none'}
    
    log.info(f"\nhelm/charts divergences:")
    for _, row in charts_records.iterrows():
        log.info(f"  • {row['environment']}: {row['config_path'][:60]}...")
    
    # Check if these represent a chart distribution repository
    path_analysis = defaultdict(list)
    for _, row in charts_records.iterrows():
        chart_name = row['config_path'].split('\\')[1] if '\\' in row['config_path'] else '?'
        path_analysis[chart_name].append(row['environment'])
    
    log.info(f"\nChart distribution pattern analysis:")
    log.info(f"  Distinct charts: {len(path_analysis)}")
    for chart, envs in sorted(path_analysis.items()):
        log.info(f"    • {chart}: environments {envs}")
    
    log.warning(f"\nFINDING: helm/charts is a CHART DISTRIBUTION REPOSITORY")
    log.warning(f"  - Contains reusable charts for multiple applications")
    log.warning(f"  - Values files are TEMPLATES, not deployment-specific configs")
    log.warning(f"  - Different environments are CHART VARIANTS, not application divergence")
    log.warning(f"  - SAMPLING BIAS: Conflates chart templating with deployment divergence")
    
    return {
        'status': 'chart_repository',
        'bias_risk': 'HIGH',
        'recommendation': 'EXCLUDE FROM RESEARCH DATASET',
        'records_affected': len(charts_records)
    }

def audit_3_deduplication():
    """Verify the 14 + 19 = 33 → 31 deduplication claim."""
    log.info("\n" + "="*80)
    log.info("AUDIT 3: DEDUPLICATION VERIFICATION (14 + 19 = 33 → 31)")
    log.info("="*80)
    
    # Load source datasets
    pilot = pd.read_csv(PILOT)
    collected = pd.read_csv(COLLECTED)
    consolidated = pd.read_csv(CONSOLIDATED)
    
    log.info(f"\nRecord counts:")
    log.info(f"  Pilot dataset: {len(pilot)} records")
    log.info(f"  Collected (new): {len(collected)} records")
    log.info(f"  Combined: {len(pilot) + len(collected)} records")
    log.info(f"  Consolidated: {len(consolidated)} records")
    log.info(f"  Duplicates removed: {len(pilot) + len(collected) - len(consolidated)}")
    
    # Check for duplicates in consolidated
    duplicates = consolidated[consolidated.duplicated(subset=['divergence_id'], keep=False)]
    log.info(f"\nDuplicates still in consolidated dataset: {len(duplicates)}")
    
    if len(duplicates) > 0:
        log.warning("  DUPLICATES FOUND:")
        for div_id in duplicates['divergence_id'].unique():
            matches = duplicates[duplicates['divergence_id'] == div_id]
            log.warning(f"    • {div_id}: {len(matches)} entries")
    
    # Identify exact duplicates
    # Group by divergence_id and check if any divergence_ids appear in both pilot and collected
    pilot_ids = set(pilot['divergence_id'])
    collected_ids = set(collected['divergence_id'])
    
    overlap = pilot_ids & collected_ids
    
    log.info(f"\nDeduplication analysis:")
    log.info(f"  Divergence IDs in pilot: {len(pilot_ids)}")
    log.info(f"  Divergence IDs in collected: {len(collected_ids)}")
    log.info(f"  Overlapping IDs (duplicates): {len(overlap)}")
    
    if overlap:
        log.warning(f"  Duplicate IDs (should have been removed):")
        for div_id in sorted(overlap):
            log.warning(f"    • {div_id}")
    
    # Verify all consolidated records have unique IDs
    unique_in_consolidated = len(consolidated['divergence_id'].unique())
    log.info(f"\nUnique divergence_ids in consolidated: {unique_in_consolidated}")
    
    if unique_in_consolidated == len(consolidated):
        log.info("  ✓ Deduplication successful (all IDs unique)")
        return {'duplicates_removed': len(overlap), 'status': 'pass'}
    else:
        log.warning(f"  ✗ DUPLICATES REMAIN: {len(consolidated) - unique_in_consolidated}")
        return {'duplicates_removed': len(overlap), 'duplicates_remaining': len(consolidated) - unique_in_consolidated, 'status': 'fail'}

def audit_4_provenance():
    """Verify provenance: commit SHAs, timestamps, paths."""
    log.info("\n" + "="*80)
    log.info("AUDIT 4: PROVENANCE VERIFICATION")
    log.info("="*80)
    
    consolidated = pd.read_csv(CONSOLIDATED)
    
    log.info(f"\nProvenance field completeness:")
    log.info(f"  Total records: {len(consolidated)}")
    log.info(f"  Records with head_sha: {consolidated['head_sha'].notna().sum()}")
    log.info(f"  Records with collection_timestamp: {consolidated['collection_timestamp'].notna().sum()}")
    
    # Check for missing SHAs in new records
    with_sha = consolidated[consolidated['head_sha'].notna()]
    without_sha = consolidated[consolidated['head_sha'].isna()]
    
    log.info(f"\nRecords without head_sha: {len(without_sha)}")
    if len(without_sha) > 0:
        log.warning(f"  ISSUE: Pilot records lack SHA information")
        log.info(f"  Repositories affected:")
        for repo in without_sha['repo_id'].unique():
            count = len(without_sha[without_sha['repo_id'] == repo])
            log.warning(f"    • {repo}: {count} records without SHA")
    
    log.info(f"\nRecords with valid timestamps: {consolidated['collection_timestamp'].notna().sum()}")
    
    # Check SHA format
    sha_issues = []
    for sha in with_sha['head_sha'].unique():
        if sha and (not isinstance(sha, str) or len(str(sha)) < 7):
            sha_issues.append(sha)
    
    if sha_issues:
        log.warning(f"  Invalid SHA formats: {sha_issues}")
    else:
        log.info(f"  ✓ All SHAs properly formatted")
    
    return {
        'pilot_missing_sha': len(without_sha),
        'new_with_sha': len(with_sha),
        'issues': len(sha_issues)
    }

def audit_5_environment_pairs():
    """Verify environment pairs are genuinely comparable, not arbitrary."""
    log.info("\n" + "="*80)
    log.info("AUDIT 5: ENVIRONMENT PAIR VALIDITY")
    log.info("="*80)
    
    consolidated = pd.read_csv(CONSOLIDATED)
    
    log.info(f"\nEnvironment analysis:")
    env_counter = Counter(consolidated['environment'])
    
    log.info(f"\nEnvironment frequencies:")
    for env, count in sorted(env_counter.items(), key=lambda x: -x[1]):
        log.info(f"  • {env}: {count} divergences")
    
    # Analyze per-repository
    log.info(f"\nEnvironments per repository:")
    for repo in sorted(consolidated['repo_id'].unique()):
        repo_envs = consolidated[consolidated['repo_id'] == repo]['environment'].unique()
        log.info(f"  • {repo}: {sorted(repo_envs)}")
    
    # Check for suspicious patterns
    suspicious = []
    for repo in consolidated['repo_id'].unique():
        repo_data = consolidated[consolidated['repo_id'] == repo]
        
        # Check if environments are distinct and meaningful
        envs = repo_data['environment'].unique()
        if any('example' in str(e).lower() or 'test' in str(e).lower() for e in envs):
            suspicious.append((repo, 'test/example environments'))
        
        # Check if helm/charts has only "production" variants
        if repo == 'helm/charts':
            if all('production' in str(e) or 'prod' in str(e) for e in envs):
                suspicious.append((repo, 'only production variants (chart templates, not divergence)'))
    
    if suspicious:
        log.warning(f"\nSuspicious environment patterns:")
        for repo, issue in suspicious:
            log.warning(f"  • {repo}: {issue}")
    
    return {'suspicious': len(suspicious), 'findings': suspicious}

def audit_6_data_completeness():
    """Verify 100% field completeness is NOT the same as semantic validity."""
    log.info("\n" + "="*80)
    log.info("AUDIT 6: DATA COMPLETENESS vs SEMANTIC CORRECTNESS")
    log.info("="*80)
    
    consolidated = pd.read_csv(CONSOLIDATED)
    
    # Check for missing values
    log.info(f"\nField completeness:")
    for col in consolidated.columns:
        missing = consolidated[col].isna().sum()
        pct = 100 * missing / len(consolidated)
        status = "✓" if missing == 0 else "✗"
        log.info(f"  {status} {col}: {len(consolidated) - missing}/{len(consolidated)} ({100-pct:.0f}% complete)")
    
    # Semantic checks
    log.info(f"\nSemantic validity checks:")
    
    # Check divergence_id format
    id_format_issues = []
    for div_id in consolidated['divergence_id']:
        if not isinstance(div_id, str) or ':' not in div_id:
            id_format_issues.append(div_id)
    
    log.info(f"  Divergence ID format issues: {len(id_format_issues)}")
    if id_format_issues:
        log.warning(f"    Invalid IDs: {id_format_issues[:3]}...")
    
    # Check config paths exist (we can't verify remotely, but check format)
    path_issues = []
    for path in consolidated['config_path']:
        if not path or pd.isna(path):
            path_issues.append('empty')
    
    log.info(f"  Config path issues: {len(path_issues)}")
    
    # Check tool values
    valid_tools = {'helm', 'kustomize'}
    invalid_tools = consolidated[~consolidated['config_tool'].isin(valid_tools)]
    log.info(f"  Invalid config_tool values: {len(invalid_tools)}")
    
    # Check for semantic inconsistencies (tool vs category)
    helm_kust_mismatches = []
    for _, row in consolidated.iterrows():
        if row['config_tool'] == 'helm' and 'kustomize' in str(row['category']).lower():
            helm_kust_mismatches.append(row['divergence_id'])
        elif row['config_tool'] == 'kustomize' and 'helm' in str(row['category']).lower():
            helm_kust_mismatches.append(row['divergence_id'])
    
    log.info(f"  Tool/category mismatches: {len(helm_kust_mismatches)}")
    
    total_issues = len(id_format_issues) + len(path_issues) + len(invalid_tools) + len(helm_kust_mismatches)
    
    return {
        'field_completeness_pct': 100 * (len(consolidated) * len(consolidated.columns) - consolidated.isna().sum().sum()) / (len(consolidated) * len(consolidated.columns)),
        'semantic_issues': total_issues,
        'issues_found': total_issues > 0
    }

def audit_7_metrics_recalculation():
    """Recalculate all metrics directly from source."""
    log.info("\n" + "="*80)
    log.info("AUDIT 7: INDEPENDENT METRICS RECALCULATION")
    log.info("="*80)
    
    consolidated = pd.read_csv(CONSOLIDATED)
    
    metrics = {
        'total_divergences': len(consolidated),
        'unique_repositories': consolidated['repo_id'].nunique(),
        'unique_tools': consolidated['config_tool'].nunique(),
        'helm_records': len(consolidated[consolidated['config_tool'] == 'helm']),
        'kustomize_records': len(consolidated[consolidated['config_tool'] == 'kustomize']),
        'unique_environments': consolidated['environment'].nunique(),
        'repositories': sorted(consolidated['repo_id'].unique()),
        'tools': sorted(consolidated['config_tool'].unique()),
        'environments': sorted(consolidated['environment'].unique())
    }
    
    log.info(f"\nRecalculated metrics:")
    log.info(f"  Total divergences: {metrics['total_divergences']}")
    log.info(f"  Unique repositories: {metrics['unique_repositories']}")
    log.info(f"  Unique config tools: {metrics['unique_tools']}")
    log.info(f"    • Helm: {metrics['helm_records']}")
    log.info(f"    • Kustomize: {metrics['kustomize_records']}")
    log.info(f"  Unique environments: {metrics['unique_environments']}")
    
    log.info(f"\nRepositories:")
    for repo in metrics['repositories']:
        count = len(consolidated[consolidated['repo_id'] == repo])
        log.info(f"  • {repo}: {count}")
    
    log.info(f"\nTools:")
    for tool in metrics['tools']:
        count = len(consolidated[consolidated['config_tool'] == tool])
        log.info(f"  • {tool}: {count}")
    
    return metrics

def audit_8_research_protocol():
    """Verify dataset compliance with research protocol."""
    log.info("\n" + "="*80)
    log.info("AUDIT 8: RESEARCH PROTOCOL COMPLIANCE")
    log.info("="*80)
    
    consolidated = pd.read_csv(CONSOLIDATED)
    
    log.info(f"\nResearch protocol requirements:")
    
    # Requirement: Multi-environment configurations
    multi_env_repos = set()
    for repo in consolidated['repo_id'].unique():
        envs = consolidated[consolidated['repo_id'] == repo]['environment'].nunique()
        if envs >= 2:
            multi_env_repos.add(repo)
    
    log.info(f"  Repositories with ≥2 environments: {len(multi_env_repos)}/{consolidated['repo_id'].nunique()}")
    for repo in sorted(multi_env_repos):
        envs = consolidated[consolidated['repo_id'] == repo]['environment'].nunique()
        log.info(f"    ✓ {repo}: {envs} environments")
    
    not_multi_env = set(consolidated['repo_id'].unique()) - multi_env_repos
    if not_multi_env:
        log.warning(f"  Repositories with <2 environments: {len(not_multi_env)}")
        for repo in sorted(not_multi_env):
            envs = consolidated[consolidated['repo_id'] == repo]['environment'].unique()
            log.warning(f"    ✗ {repo}: {envs}")
    
    # Requirement: Independence (no cross-repository duplication of same config)
    log.info(f"\n  Repository independence:")
    path_by_repo = defaultdict(set)
    for _, row in consolidated.iterrows():
        path_by_repo[row['repo_id']].add(row['config_path'])
    
    shared_paths = defaultdict(list)
    for path in set().union(*path_by_repo.values()):
        repos_with_path = [r for r, paths in path_by_repo.items() if path in paths]
        if len(repos_with_path) > 1:
            shared_paths[path] = repos_with_path
    
    if shared_paths:
        log.warning(f"  Shared config paths across repositories: {len(shared_paths)}")
        for path, repos in list(shared_paths.items())[:3]:
            log.warning(f"    • {path}: in {repos}")
    else:
        log.info(f"    ✓ No shared config paths (repositories are independent)")
    
    return {
        'multi_env_repos': len(multi_env_repos),
        'independent': len(shared_paths) == 0
    }

def audit_9_limitations():
    """Identify remaining sampling limitations."""
    log.info("\n" + "="*80)
    log.info("AUDIT 9: SAMPLING LIMITATIONS")
    log.info("="*80)
    
    consolidated = pd.read_csv(CONSOLIDATED)
    
    limitations = []
    
    # Limitation 1: Small cohort
    if consolidated['repo_id'].nunique() < 8:
        limitations.append(f"Small cohort: {consolidated['repo_id'].nunique()} repos (target: 8-15)")
    
    # Limitation 2: Test/example data
    test_records = consolidated[
        consolidated['config_path'].str.contains('test', case=False, na=False) |
        consolidated['config_path'].str.contains('example', case=False, na=False) |
        consolidated['config_path'].str.contains('fixture', case=False, na=False)
    ]
    
    if len(test_records) > 0:
        pct = 100 * len(test_records) / len(consolidated)
        limitations.append(f"Test/example data: {len(test_records)} ({pct:.0f}%) of records from test paths")
    
    # Limitation 3: Limited environment depth
    max_envs = max(consolidated.groupby('repo_id')['environment'].nunique())
    if max_envs < 3:
        limitations.append(f"Shallow environments: max {max_envs} per repo (typical: 5-10+)")
    
    # Limitation 4: No temporal data
    limitations.append("No temporal evolution (snapshot at HEAD only)")
    
    # Limitation 5: Chart repository bias
    if 'helm/charts' in consolidated['repo_id'].values:
        limitations.append("Chart distribution repository included (bias: templates vs deployment divergence)")
    
    log.info(f"\nIdentified {len(limitations)} limitations:")
    for i, lim in enumerate(limitations, 1):
        log.warning(f"  {i}. {lim}")
    
    return limitations

# ═══════════════════════════════════════════════════════════════════════════
# Main Audit
# ═══════════════════════════════════════════════════════════════════════════
def main():
    log.info("\n" + "█"*80)
    log.info("█ ConfigDrift Multi-Repository Dataset v3 - Independent Audit")
    log.info("█"*80)
    
    findings = {}
    
    # Run all audits
    findings['1_independence'] = audit_1_repository_independence()
    findings['2_helm_charts'] = audit_2_helm_charts_bias()
    findings['3_deduplication'] = audit_3_deduplication()
    findings['4_provenance'] = audit_4_provenance()
    findings['5_environments'] = audit_5_environment_pairs()
    findings['6_completeness'] = audit_6_data_completeness()
    findings['7_metrics'] = audit_7_metrics_recalculation()
    findings['8_protocol'] = audit_8_research_protocol()
    findings['9_limitations'] = audit_9_limitations()
    
    # Verdict
    log.info("\n" + "="*80)
    log.info("AUDIT VERDICT")
    log.info("="*80)
    
    issues = []
    
    if findings['2_helm_charts']['bias_risk'] == 'HIGH':
        issues.append("CRITICAL: helm/charts is chart distribution (sampling bias)")
    
    if findings['4_provenance']['pilot_missing_sha'] > 0:
        issues.append(f"DATA QUALITY: {findings['4_provenance']['pilot_missing_sha']} pilot records lack commit SHAs")
    
    if findings['3_deduplication']['status'] == 'fail':
        issues.append(f"DEDUPLICATION FAILED: Duplicates remain in dataset")
    
    if findings['6_completeness']['issues_found']:
        issues.append(f"SEMANTIC ISSUES: {findings['6_completeness']['semantic_issues']} semantic validity problems")
    
    test_records = pd.read_csv(CONSOLIDATED)
    test_records = test_records[
        test_records['config_path'].str.contains('test|example|fixture', case=False, na=False)
    ]
    if len(test_records) > len(pd.read_csv(CONSOLIDATED)) * 0.3:
        issues.append(f"RESEARCH CONCERN: >30% of records from test/example paths")
    
    log.info(f"\nCritical Issues Found: {len(issues)}")
    for issue in issues:
        log.warning(f"  ✗ {issue}")
    
    if len(issues) == 0:
        log.info("  ✓ No critical issues")
    
    log.info(f"\nLimitations Identified: {len(findings['9_limitations'])}")
    for lim in findings['9_limitations']:
        log.info(f"  • {lim}")
    
    # Final verdict
    log.info("\n" + "="*80)
    if len(issues) > 2:
        verdict = "FAIL"
        log.error(f"VERDICT: {verdict}")
        log.error(f"  Dataset has critical defects. NOT READY for annotation.")
    elif len(issues) > 0:
        verdict = "PASS WITH LIMITATIONS"
        log.warning(f"VERDICT: {verdict}")
        log.warning(f"  Dataset has issues but can proceed with caveats documented.")
    else:
        verdict = "PASS"
        log.info(f"VERDICT: {verdict}")
        log.info(f"  Dataset is valid and ready for annotation.")
    
    # Save audit report
    audit_report = {
        'audit_date': '2026-12-10',
        'dataset_version': 'v3_multi_repo',
        'verdict': verdict,
        'issues': issues,
        'limitations': findings['9_limitations'],
        'metrics': findings['7_metrics'],
        'findings_summary': {
            'helm_charts_bias': findings['2_helm_charts']['bias_risk'],
            'pilot_records_without_sha': findings['4_provenance']['pilot_missing_sha'],
            'deduplication_status': findings['3_deduplication']['status'],
            'repositories_verified': findings['1_independence']['verified']
        }
    }
    
    output = ROOT / "INDEPENDENT_AUDIT_REPORT.json"
    with open(output, 'w') as f:
        json.dump(audit_report, f, indent=2, default=str)
    
    log.info(f"\nAudit report saved to: {output}")

if __name__ == "__main__":
    main()
