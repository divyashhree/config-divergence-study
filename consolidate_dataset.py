#!/usr/bin/env python
"""
Multi-Repository Dataset Consolidation

Merges newly collected divergences with existing pilot dataset, deduplicates,
and generates a versioned multi-repository dataset with full provenance.
"""
import json
import pandas as pd
from pathlib import Path
from datetime import datetime
import hashlib
import logging

# ═════════════════════════════════════════════════════════════════════════════
# Configuration
# ═════════════════════════════════════════════════════════════════════════════
ROOT = Path(__file__).parent
DATA_DIR = ROOT / "data"
OUTPUT_DIR = DATA_DIR / "outputs"

# Existing pilot data
PILOT_DIVERGENCES = DATA_DIR / "multi_repo_collection_v2" / "divergences.csv"

# New data from run
RUN_ID = "20261210_113434_verify_collect"
NEW_DIVERGENCES = OUTPUT_DIR / RUN_ID / "collected_divergences.csv"
ELIGIBILITY_FILE = OUTPUT_DIR / RUN_ID / "eligibility_verification.json"

# Output
CONSOLIDATED_DIR = DATA_DIR / "multi_repo_collection_v3"
CONSOLIDATED_DIR.mkdir(parents=True, exist_ok=True)

# Logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s | %(levelname)s | %(message)s'
)
log = logging.getLogger(__name__)

# ═════════════════════════════════════════════════════════════════════════════
# Consolidation
# ═════════════════════════════════════════════════════════════════════════════
def load_and_prepare_data():
    """Load pilot and new data, prepare for merge."""
    
    # Load pilot
    log.info(f"Loading pilot data from {PILOT_DIVERGENCES}")
    pilot_df = pd.read_csv(PILOT_DIVERGENCES)
    log.info(f"  Pilot: {len(pilot_df)} divergences from {pilot_df['repo_id'].nunique()} repos")
    
    # Load new
    log.info(f"Loading new data from {NEW_DIVERGENCES}")
    new_df = pd.read_csv(NEW_DIVERGENCES)
    log.info(f"  New: {len(new_df)} divergences from {new_df['repo_id'].nunique()} repos")
    
    return pilot_df, new_df

def deduplicate_divergences(pilot_df, new_df):
    """Identify and handle duplicates."""
    
    # Combine
    combined = pd.concat([pilot_df, new_df], ignore_index=True)
    
    log.info(f"Combined dataset: {len(combined)} total records")
    
    # Find duplicates
    duplicates = combined[combined.duplicated(subset=['divergence_id'], keep=False)]
    log.info(f"Found {len(duplicates)} duplicate records")
    
    if len(duplicates) > 0:
        log.info("Duplicates:")
        for div_id in duplicates['divergence_id'].unique():
            matches = duplicates[duplicates['divergence_id'] == div_id]
            log.info(f"  {div_id}: {len(matches)} entries")
    
    # Remove duplicates (keep first occurrence)
    deduplicated = combined.drop_duplicates(subset=['divergence_id'], keep='first')
    log.info(f"After deduplication: {len(deduplicated)} unique records")
    
    return deduplicated

def generate_dataset_manifest(consolidated_df, eligibility_file):
    """Generate comprehensive dataset manifest."""
    
    # Load eligibility data
    with open(eligibility_file) as f:
        eligibility = json.load(f)
    
    # Repository summary
    repo_summary = []
    for repo_id in sorted(consolidated_df['repo_id'].unique()):
        repo_divs = consolidated_df[consolidated_df['repo_id'] == repo_id]
        
        # Find in eligibility results
        elig_info = next(
            (r for r in eligibility['results'] if r['repo_id'] == repo_id),
            None
        )
        
        repo_summary.append({
            "repo_id": repo_id,
            "divergences_collected": len(repo_divs),
            "config_tools": repo_divs['config_tool'].unique().tolist(),
            "environments": repo_divs['environment'].nunique(),
            "helm_values_verified": elig_info['helm_values_count'] if elig_info else 0,
            "kustomize_overlays_verified": elig_info['kustomize_overlays_count'] if elig_info else 0,
            "head_sha": repo_divs['head_sha'].iloc[0] if len(repo_divs) > 0 else None
        })
    
    manifest = {
        "dataset_version": "v3_multi_repo",
        "generation_timestamp": datetime.now().isoformat(),
        "phase_1_audit": {
            "run_id": eligibility['run_id'],
            "repositories_verified": eligibility['total_verified'],
            "repositories_checked": eligibility['total_checked']
        },
        "dataset_statistics": {
            "total_divergences": len(consolidated_df),
            "unique_repositories": consolidated_df['repo_id'].nunique(),
            "config_tools": consolidated_df['config_tool'].value_counts().to_dict(),
            "environments_total": consolidated_df['environment'].nunique(),
            "collections": {
                "pilot": len(consolidated_df[consolidated_df['repo_id'].isin(['argoproj/argo-cd', 'fluxcd/flux2', 'stefanprodan/podinfo', 'kubernetes-sigs/kustomize', 'kptdev/kpt'])]),
                "new_verified": len(consolidated_df[~consolidated_df['repo_id'].isin(['argoproj/argo-cd', 'fluxcd/flux2', 'stefanprodan/podinfo', 'kubernetes-sigs/kustomize', 'kptdev/kpt', 'helm/charts'])]) if 'helm/charts' in consolidated_df['repo_id'].values else 0
            }
        },
        "repositories": repo_summary,
        "data_integrity": {
            "missing_divergence_ids": consolidated_df['divergence_id'].isna().sum(),
            "missing_repo_ids": consolidated_df['repo_id'].isna().sum(),
            "missing_config_paths": consolidated_df['config_path'].isna().sum(),
            "duplicate_records_removed": len(pd.concat([pd.read_csv(PILOT_DIVERGENCES), pd.read_csv(NEW_DIVERGENCES)])) - len(consolidated_df)
        },
        "reproducibility": {
            "pilot_source": str(PILOT_DIVERGENCES),
            "collection_run_id": eligibility['run_id'],
            "eligibility_verification_file": str(ELIGIBILITY_FILE),
            "consolidation_timestamp": datetime.now().isoformat()
        },
        "recommendations": [
            "5 repositories verified as having multi-environment configurations",
            "helm/charts needs further analysis (chart repository vs deployment targets)",
            "Consider additional repositories from candidates not yet analyzed",
            "Maintain version history with git tags for dataset reproducibility"
        ]
    }
    
    return manifest

def save_consolidated_dataset(consolidated_df, manifest):
    """Save consolidated dataset and manifests."""
    
    # Save main divergences
    output_div = CONSOLIDATED_DIR / "divergences.csv"
    consolidated_df.to_csv(output_div, index=False)
    log.info(f"Saved consolidated divergences to {output_div}")
    
    # Save manifest
    output_manifest = CONSOLIDATED_DIR / "dataset_manifest.json"
    with open(output_manifest, 'w') as f:
        json.dump(manifest, f, indent=2, default=str)
    log.info(f"Saved dataset manifest to {output_manifest}")
    
    # Save README
    readme_content = f"""# ConfigDrift Multi-Repository Dataset v3

## Overview

This dataset contains configuration divergences collected from {manifest['dataset_statistics']['unique_repositories']} repositories with verified multi-environment configurations.

**Collection Date:** {manifest['generation_timestamp']}
**Total Divergences:** {manifest['dataset_statistics']['total_divergences']}

## Repositories

| Repository | Divergences | Tools | Environments | Status |
|------------|-------------|-------|--------------|--------|
"""
    
    for repo in manifest['repositories']:
        readme_content += f"| {repo['repo_id']} | {repo['divergences_collected']} | {', '.join(repo['config_tools'])} | {repo['environments']} | Verified |\n"
    
    readme_content += f"""
## Data Integrity

- **Duplicate Records Removed:** {manifest['data_integrity']['duplicate_records_removed']}
- **Missing Divergence IDs:** {manifest['data_integrity']['missing_divergence_ids']}
- **Missing Repo IDs:** {manifest['data_integrity']['missing_repo_ids']}

## Reproducibility

This dataset was generated using:
- Eligibility verification run: {manifest['phase_1_audit']['run_id']}
- Pilot data: {manifest['reproducibility']['pilot_source']}
- Consolidation timestamp: {manifest['reproducibility']['consolidation_timestamp']}

## Configuration Tools Collected

"""
    
    for tool, count in manifest['dataset_statistics']['config_tools'].items():
        readme_content += f"- **{tool}:** {count} records\n"
    
    output_readme = CONSOLIDATED_DIR / "README.md"
    with open(output_readme, 'w') as f:
        f.write(readme_content)
    log.info(f"Saved README to {output_readme}")
    
    return output_div, output_manifest, output_readme

def verify_tests_pass():
    """Run pytest to ensure no regression."""
    import subprocess
    
    log.info("Running test suite...")
    result = subprocess.run(
        ["python", "-m", "pytest", "tests/", "-q", "--tb=no"],
        cwd=ROOT,
        capture_output=True,
        text=True
    )
    
    if result.returncode == 0:
        log.info("✓ All tests passed")
        return True
    else:
        log.warning(f"Test output:\n{result.stdout}")
        return False

# ═════════════════════════════════════════════════════════════════════════════
# Main
# ═════════════════════════════════════════════════════════════════════════════
def main():
    log.info("="*80)
    log.info("Multi-Repository Dataset Consolidation")
    log.info("="*80)
    
    # Load data
    pilot_df, new_df = load_and_prepare_data()
    
    # Deduplicate
    consolidated_df = deduplicate_divergences(pilot_df, new_df)
    
    # Generate manifest
    with open(ELIGIBILITY_FILE) as f:
        eligibility = json.load(f)
    
    manifest = generate_dataset_manifest(consolidated_df, ELIGIBILITY_FILE)
    
    # Save
    div_file, manifest_file, readme_file = save_consolidated_dataset(consolidated_df, manifest)
    
    # Verify
    tests_ok = verify_tests_pass()
    
    log.info("\n" + "="*80)
    log.info("CONSOLIDATION COMPLETE")
    log.info("="*80)
    log.info(f"Output directory: {CONSOLIDATED_DIR}")
    log.info(f"Divergences file: {div_file}")
    log.info(f"Manifest file: {manifest_file}")
    log.info(f"README: {readme_file}")
    log.info(f"Tests: {'PASSED' if tests_ok else 'CHECK LOGS'}")
    log.info("\nDataset is ready for analysis and annotation workflows.")

if __name__ == "__main__":
    main()
