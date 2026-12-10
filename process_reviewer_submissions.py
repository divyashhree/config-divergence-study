#!/usr/bin/env python
"""
Process actual returned human reviewer submissions.

Workflow:
1. Preserve original reviewer files unchanged
2. Validate schema, reviewer IDs, completeness, duplicate detection
3. Confirm independent annotation of same 20 cases
4. Report any integrity issues
5. Import valid submissions into annotation system
6. Calculate agreement metrics (Cohen's kappa with CI)
7. Generate disagreement report
8. Create adjudication worksheet
9. Build consensus ONLY after adjudication
"""

import csv
import json
import shutil
from pathlib import Path
from dataclasses import dataclass, asdict
from datetime import datetime
from typing import Dict, List, Tuple, Optional, Set

import pandas as pd


@dataclass
class ValidationResult:
    """Result of submission validation."""
    is_valid: bool
    errors: List[str]
    warnings: List[str]
    divergence_count: int
    reviewer_id: str
    divergence_ids: Set[str]


def preserve_original_files(reviewer_packages_dir: Path) -> Dict[str, Path]:
    """Preserve original reviewer files unchanged."""
    
    backup_dir = Path("data/reviewer_submissions_backup")
    backup_dir.mkdir(parents=True, exist_ok=True)
    
    preserved = {}
    for reviewer_id in ["A", "B"]:
        original = reviewer_packages_dir / f"reviewer_{reviewer_id}_worksheet.csv"
        backup = backup_dir / f"reviewer_{reviewer_id}_worksheet_original_{datetime.now().isoformat().replace(':', '-')}.csv"
        
        if original.exists():
            shutil.copy2(original, backup)
            preserved[reviewer_id] = backup
            print(f"✓ Preserved {reviewer_id}: {backup}")
    
    return preserved


def validate_submission(csv_path: Path, expected_divergence_ids: Set[str]) -> ValidationResult:
    """Validate reviewer submission CSV."""
    
    errors = []
    warnings = []
    divergence_ids = set()
    
    # Required columns
    required_cols = {
        'divergence_id', 'repo_id', 'config_tool', 'environment', 'config_path',
        'reviewer_id', 'category', 'confidence', 'rationale'
    }
    
    # Valid categories
    valid_categories = {'intentional', 'accidental', 'suspicious_unconfirmed', 'undetermined'}
    
    try:
        df = pd.read_csv(csv_path, dtype=str)
        
        # Check columns
        actual_cols = set(df.columns) - {col for col in df.columns if col.isspace() or col == ''}
        missing_cols = required_cols - actual_cols
        if missing_cols:
            errors.append(f"Missing columns: {missing_cols}")
        
        # Get reviewer ID from first row
        reviewer_id = None
        if 'reviewer_id' in df.columns:
            reviewer_ids = df['reviewer_id'].unique()
            if len(reviewer_ids) != 1:
                errors.append(f"Multiple reviewer IDs found: {reviewer_ids}")
            else:
                reviewer_id = reviewer_ids[0]
        
        # Validate rows
        for idx, row in df.iterrows():
            row_num = idx + 2  # +1 for header, +1 for 1-indexing
            
            # Divergence ID
            did = str(row.get('divergence_id', '')).strip()
            if not did or did == 'nan':
                errors.append(f"Row {row_num}: Missing divergence_id")
                continue
            
            divergence_ids.add(did)
            
            # Category
            cat = str(row.get('category', '')).strip().lower()
            if cat == 'nan' or not cat:
                errors.append(f"Row {row_num} ({did}): Missing category")
            elif cat not in valid_categories:
                errors.append(f"Row {row_num} ({did}): Invalid category '{cat}'. Valid: {valid_categories}")
            
            # Confidence
            try:
                conf = int(str(row.get('confidence', '')).strip())
                if conf < 1 or conf > 5:
                    errors.append(f"Row {row_num} ({did}): Confidence out of range: {conf}")
            except (ValueError, TypeError):
                errors.append(f"Row {row_num} ({did}): Invalid confidence (must be 1-5)")
            
            # Rationale
            rat = str(row.get('rationale', '')).strip()
            if rat == 'nan' or not rat:
                warnings.append(f"Row {row_num} ({did}): Missing rationale")
        
        # Check divergence coverage
        missing_divergences = expected_divergence_ids - divergence_ids
        if missing_divergences:
            errors.append(f"Missing divergences ({len(missing_divergences)}): {missing_divergences}")
        
        extra_divergences = divergence_ids - expected_divergence_ids
        if extra_divergences:
            errors.append(f"Extra divergences ({len(extra_divergences)}): {extra_divergences}")
        
        # Check for duplicates
        if 'divergence_id' in df.columns:
            duplicate_dids = df[df['divergence_id'].duplicated()]['divergence_id'].unique()
            if len(duplicate_dids) > 0:
                errors.append(f"Duplicate divergence IDs: {list(duplicate_dids)}")
    
    except Exception as e:
        errors.append(f"Failed to parse CSV: {e}")
    
    is_valid = len(errors) == 0
    return ValidationResult(
        is_valid=is_valid,
        errors=errors,
        warnings=warnings,
        divergence_count=len(divergence_ids),
        reviewer_id=reviewer_id or "unknown",
        divergence_ids=divergence_ids
    )


def load_submissions(reviewer_packages_dir: Path) -> Dict[str, pd.DataFrame]:
    """Load both reviewer submissions."""
    
    submissions = {}
    for reviewer_id in ["A", "B"]:
        csv_path = reviewer_packages_dir / f"reviewer_{reviewer_id}_worksheet.csv"
        df = pd.read_csv(csv_path, dtype=str)
        # Remove empty columns
        df = df.dropna(axis=1, how='all')
        submissions[reviewer_id] = df
    
    return submissions


def find_disagreements(submissions: Dict[str, pd.DataFrame]) -> List[Dict]:
    """Find divergences where reviewers disagreed."""
    
    disagreements = []
    
    df_a = submissions["A"].set_index('divergence_id')
    df_b = submissions["B"].set_index('divergence_id')
    
    for did in df_a.index:
        cat_a = str(df_a.loc[did, 'category']).strip().lower()
        cat_b = str(df_b.loc[did, 'category']).strip().lower()
        
        if cat_a != cat_b:
            disagreements.append({
                'divergence_id': did,
                'reviewer_a_category': cat_a,
                'reviewer_a_confidence': df_a.loc[did, 'confidence'],
                'reviewer_a_rationale': df_a.loc[did, 'rationale'],
                'reviewer_b_category': cat_b,
                'reviewer_b_confidence': df_b.loc[did, 'confidence'],
                'reviewer_b_rationale': df_b.loc[did, 'rationale'],
            })
    
    return disagreements


def calculate_agreement_metrics(submissions: Dict[str, pd.DataFrame]) -> Dict:
    """Calculate agreement metrics including Cohen's kappa."""
    
    df_a = submissions["A"].set_index('divergence_id')
    df_b = submissions["B"].set_index('divergence_id')
    
    # Extract categories
    categories_a = [str(df_a.loc[did, 'category']).strip().lower() for did in df_a.index]
    categories_b = [str(df_b.loc[did, 'category']).strip().lower() for did in df_b.index]
    
    # Percent agreement
    agreements = sum(1 for ca, cb in zip(categories_a, categories_b) if ca == cb)
    percent_agree = agreements / len(categories_a) if categories_a else 0
    
    # Cohen's kappa
    n = len(categories_a)
    all_categories = sorted(set(categories_a + categories_b))
    
    # Observed agreement
    p_o = agreements / n if n > 0 else 0
    
    # Expected agreement by chance
    p_e = 0.0
    for cat in all_categories:
        p_cat_a = categories_a.count(cat) / n
        p_cat_b = categories_b.count(cat) / n
        p_e += p_cat_a * p_cat_b
    
    # Kappa
    if p_e >= 1.0:
        kappa = 0.0
    else:
        kappa = (p_o - p_e) / (1 - p_e) if (1 - p_e) != 0 else 0.0
    
    # CI approximation (valid for n >= 50, |k| < 0.95)
    ci_lower = None
    ci_upper = None
    ci_note = None
    
    if n >= 50 and abs(kappa) < 0.95:
        import math
        se = math.sqrt((1 - kappa**2) / (n - 1))
        z = 1.96
        ci_lower = max(-1, kappa - z * se)
        ci_upper = min(1, kappa + z * se)
    else:
        if n < 50:
            ci_note = f"Sample size n={n} < 50; CI approximation unreliable"
        elif abs(kappa) >= 0.95:
            ci_note = f"Kappa near boundary (|κ|={abs(kappa):.3f}); CI invalid"
    
    return {
        'n_divergences': n,
        'agreements': agreements,
        'disagreements': n - agreements,
        'percent_agreement': percent_agree,
        'cohens_kappa': kappa,
        'kappa_ci_lower': ci_lower,
        'kappa_ci_upper': ci_upper,
        'ci_note': ci_note,
        'categories': all_categories,
    }


def generate_disagreement_report(disagreements: List[Dict], output_path: Path) -> None:
    """Generate detailed disagreement report."""
    
    rows = []
    for d in disagreements:
        rows.append({
            'divergence_id': d['divergence_id'],
            'reviewer_a_category': d['reviewer_a_category'],
            'reviewer_a_confidence': d['reviewer_a_confidence'],
            'reviewer_a_rationale': d['reviewer_a_rationale'][:100] if d['reviewer_a_rationale'] else '',
            'reviewer_b_category': d['reviewer_b_category'],
            'reviewer_b_confidence': d['reviewer_b_confidence'],
            'reviewer_b_rationale': d['reviewer_b_rationale'][:100] if d['reviewer_b_rationale'] else '',
        })
    
    df = pd.DataFrame(rows)
    df.to_csv(output_path, index=False, encoding='utf-8')
    print(f"✓ Disagreement report: {output_path}")


def create_adjudication_worksheet(divergences: List[Dict], output_path: Path) -> None:
    """Create adjudication worksheet for disputed cases."""
    
    rows = []
    for d in divergences:
        rows.append({
            'divergence_id': d['divergence_id'],
            'reviewer_a_category': d['reviewer_a_category'],
            'reviewer_a_confidence': d['reviewer_a_confidence'],
            'reviewer_a_rationale': d['reviewer_a_rationale'],
            'reviewer_b_category': d['reviewer_b_category'],
            'reviewer_b_confidence': d['reviewer_b_confidence'],
            'reviewer_b_rationale': d['reviewer_b_rationale'],
            'adjudicator_category': '',
            'adjudicator_rationale': '',
        })
    
    df = pd.DataFrame(rows)
    df.to_csv(output_path, index=False, encoding='utf-8')
    print(f"✓ Adjudication worksheet: {output_path}")


def main():
    print("=" * 80)
    print("PROCESS ACTUAL HUMAN REVIEWER SUBMISSIONS")
    print("=" * 80)
    
    reviewer_packages_dir = Path("reviewer_packages")
    output_dir = Path("data/submission_processing")
    output_dir.mkdir(parents=True, exist_ok=True)
    
    # Load expected divergence IDs from verified dataset
    divergences_df = pd.read_csv("data/multi_repo_collection_v5/divergences.csv")
    expected_divergence_ids = set(divergences_df['divergence_id'].unique())
    print(f"\n✓ Verified dataset v5: {len(expected_divergence_ids)} expected divergences")
    
    # Step 1: Preserve original files
    print("\n--- STEP 1: PRESERVE ORIGINAL FILES ---")
    preserved = preserve_original_files(reviewer_packages_dir)
    
    # Step 2-3: Validate submissions
    print("\n--- STEP 2-3: VALIDATE SUBMISSIONS ---")
    validation_results = {}
    for reviewer_id in ["A", "B"]:
        csv_path = reviewer_packages_dir / f"reviewer_{reviewer_id}_worksheet.csv"
        result = validate_submission(csv_path, expected_divergence_ids)
        validation_results[reviewer_id] = result
        
        print(f"\nReviewer {reviewer_id}:")
        print(f"  Divergences: {result.divergence_count}/20")
        print(f"  Valid: {result.is_valid}")
        
        if result.errors:
            print(f"  Errors ({len(result.errors)}):")
            for error in result.errors[:5]:
                print(f"    ✗ {error}")
            if len(result.errors) > 5:
                print(f"    ... and {len(result.errors) - 5} more")
        
        if result.warnings:
            print(f"  Warnings ({len(result.warnings)}):")
            for warning in result.warnings[:3]:
                print(f"    ⚠ {warning}")
    
    # Step 4: Confirm independent annotation
    print("\n--- STEP 4: CONFIRM INDEPENDENT ANNOTATION ---")
    all_valid = all(r.is_valid for r in validation_results.values())
    all_same_divergences = validation_results["A"].divergence_ids == validation_results["B"].divergence_ids
    
    if all_valid and all_same_divergences:
        print("✓ Both reviewers independently annotated same 20 divergences")
    else:
        print("✗ ISSUES FOUND:")
        if not all_valid:
            print("  - Validation errors present")
        if not all_same_divergences:
            print("  - Divergence sets don't match")
    
    # Step 5: Load submissions
    print("\n--- STEP 5: LOAD SUBMISSIONS ---")
    submissions = load_submissions(reviewer_packages_dir)
    print(f"✓ Loaded Reviewer A: {len(submissions['A'])} rows")
    print(f"✓ Loaded Reviewer B: {len(submissions['B'])} rows")
    
    # Step 6: Calculate agreement metrics
    print("\n--- STEP 6: CALCULATE AGREEMENT METRICS ---")
    metrics = calculate_agreement_metrics(submissions)
    
    print(f"  Total divergences: {metrics['n_divergences']}")
    print(f"  Agreements: {metrics['agreements']}")
    print(f"  Disagreements: {metrics['disagreements']}")
    print(f"  Percent agreement: {metrics['percent_agreement']*100:.1f}%")
    print(f"  Cohen's κ: {metrics['cohens_kappa']:.4f}")
    if metrics['kappa_ci_lower'] is not None:
        print(f"  95% CI: [{metrics['kappa_ci_lower']:.4f}, {metrics['kappa_ci_upper']:.4f}]")
    if metrics['ci_note']:
        print(f"  ⚠ {metrics['ci_note']}")
    
    # Step 7: Generate disagreement report
    print("\n--- STEP 7: DISAGREEMENT REPORT ---")
    disagreements = find_disagreements(submissions)
    print(f"  Found {len(disagreements)} divergences with disagreement:")
    
    if disagreements:
        disagreement_report = output_dir / "disagreements.csv"
        generate_disagreement_report(disagreements, disagreement_report)
        
        for d in disagreements[:5]:
            print(f"    - {d['divergence_id']}")
            print(f"      A: {d['reviewer_a_category']} (conf {d['reviewer_a_confidence']})")
            print(f"      B: {d['reviewer_b_category']} (conf {d['reviewer_b_confidence']})")
        
        if len(disagreements) > 5:
            print(f"    ... and {len(disagreements) - 5} more")
    
    # Step 8-9: Create adjudication worksheet
    print("\n--- STEP 8-9: ADJUDICATION WORKSHEET ---")
    if disagreements:
        adjudication_ws = output_dir / "adjudication_worksheet.csv"
        create_adjudication_worksheet(disagreements, adjudication_ws)
        print(f"  Disagreements to adjudicate: {len(disagreements)}")
        print(f"  Action: Fill in adjudicator_category and adjudicator_rationale")
        print(f"  File: {adjudication_ws}")
    else:
        print("  No disagreements found - no adjudication needed")
    
    # Summary report
    print("\n" + "=" * 80)
    print("SUBMISSION PROCESSING SUMMARY")
    print("=" * 80)
    
    summary = {
        'processing_date': datetime.now().isoformat(),
        'submission_status': 'VALID' if all_valid else 'ISSUES_FOUND',
        'reviewers': 2,
        'divergences_per_reviewer': len(submissions['A']),
        'validation': {
            'reviewer_a': {
                'valid': validation_results['A'].is_valid,
                'errors': len(validation_results['A'].errors),
                'warnings': len(validation_results['A'].warnings),
            },
            'reviewer_b': {
                'valid': validation_results['B'].is_valid,
                'errors': len(validation_results['B'].errors),
                'warnings': len(validation_results['B'].warnings),
            }
        },
        'agreement_metrics': {
            'percent_agreement': round(metrics['percent_agreement'], 4),
            'cohens_kappa': round(metrics['cohens_kappa'], 4),
            'kappa_ci': [round(metrics['kappa_ci_lower'], 4), round(metrics['kappa_ci_upper'], 4)] if metrics['kappa_ci_lower'] else None,
            'disagreements': metrics['disagreements'],
        },
        'next_steps': 'ADJUDICATION_REQUIRED' if disagreements else 'BUILD_CONSENSUS',
    }
    
    summary_path = output_dir / "summary.json"
    with open(summary_path, 'w') as f:
        json.dump(summary, f, indent=2)
    
    print(f"\n✓ Summary report: {summary_path}")
    print(f"\n✓ Processing complete")
    print(f"✓ Outputs in: {output_dir}")
    
    if disagreements:
        print(f"\n⚠ NEXT: Complete adjudication_worksheet.csv")
        print(f"  Then: Run build_consensus_after_adjudication.py")
    else:
        print(f"\n✓ No disagreements - ready to build consensus")

if __name__ == "__main__":
    main()
