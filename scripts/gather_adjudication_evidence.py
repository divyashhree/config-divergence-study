#!/usr/bin/env python3
"""
Gather detailed evidence for disputed ConfigDrift annotations.

For each of the 5 disputed divergences:
- Extract divergence metadata (repo, commit SHA, path, environment)
- Identify evidence sources and gaps
- Provide reproducible investigation steps
- Generate neutral evidence report (no adjudication)
"""

import csv
import json
from pathlib import Path
from dataclasses import dataclass, field, asdict
from typing import Optional, Dict, Any, List

# Define disputed case IDs
DISPUTED_CASES = [
    "argoproj/argo-cd:helm:production:0",
    "argoproj/argo-cd:helm:production:2",
    "argoproj/argo-cd:helm:production:3",
    "stefanprodan/podinfo:helm:prod:0",
    "podinfo:helm:charts\\podinfo\\values-prod.yaml:1846c91",
]


@dataclass
class ReviewerAssessment:
    """One reviewer's assessment of a divergence."""
    category: str
    confidence: int
    rationale: str


@dataclass
class DivergenceRecord:
    """Complete divergence metadata from v5 collection."""
    divergence_id: str
    repo_id: str
    config_tool: str
    environment: str
    config_path: str
    category: str  # Verification category from collection
    source: str
    head_sha: str
    collection_timestamp: str


@dataclass
class EvidenceGap:
    """Missing information needed for adjudication."""
    gap_type: str  # "file_content", "commit_history", "repository_structure", etc.
    description: str
    investigation_step: str
    reproducible_command: Optional[str] = None


@dataclass
class AdjudicationCase:
    """Complete evidence record for one disputed case."""
    divergence_id: str
    reviewer_a: ReviewerAssessment
    reviewer_b: ReviewerAssessment
    divergence_record: DivergenceRecord
    evidence_gaps: List[EvidenceGap] = field(default_factory=list)
    notes: str = ""


def load_divergences(divergences_path: Path) -> Dict[str, DivergenceRecord]:
    """Load divergence records from CSV."""
    divergences = {}
    with open(divergences_path) as f:
        reader = csv.DictReader(f)
        for row in reader:
            rec = DivergenceRecord(
                divergence_id=row["divergence_id"],
                repo_id=row["repo_id"],
                config_tool=row["config_tool"],
                environment=row["environment"],
                config_path=row["config_path"],
                category=row["category"],
                source=row["source"],
                head_sha=row["head_sha"],
                collection_timestamp=row["collection_timestamp"],
            )
            divergences[rec.divergence_id] = rec
    return divergences


def load_disagreements(disagreements_path: Path) -> Dict[str, tuple]:
    """Load disagreement data from CSV."""
    disagreements = {}
    with open(disagreements_path) as f:
        reader = csv.DictReader(f)
        for row in reader:
            div_id = row["divergence_id"]
            reviewer_a = ReviewerAssessment(
                category=row["reviewer_a_category"],
                confidence=int(row["reviewer_a_confidence"]),
                rationale=row["reviewer_a_rationale"],
            )
            reviewer_b = ReviewerAssessment(
                category=row["reviewer_b_category"],
                confidence=int(row["reviewer_b_confidence"]),
                rationale=row["reviewer_b_rationale"],
            )
            disagreements[div_id] = (reviewer_a, reviewer_b)
    return disagreements


def identify_evidence_gaps(
    divergence: DivergenceRecord, repo_id: str, head_sha: str, config_path: str
) -> List[EvidenceGap]:
    """Identify what evidence is missing for adjudication."""
    gaps = []

    # Gap 1: Actual file content
    gaps.append(
        EvidenceGap(
            gap_type="file_content",
            description="Actual YAML/config file content not examined",
            investigation_step=f"Retrieve {config_path} from commit {head_sha}",
            reproducible_command=f"git show {head_sha}:{config_path}",
        )
    )

    # Gap 2: Related configuration files
    gaps.append(
        EvidenceGap(
            gap_type="related_configs",
            description="Related values files, test fixtures, or base configs not compared",
            investigation_step="Identify related config files in same directory",
            reproducible_command=f"git ls-tree -r {head_sha} -- {config_path.rsplit('/', 1)[0]}",
        )
    )

    # Gap 3: Commit history and intent
    gaps.append(
        EvidenceGap(
            gap_type="commit_history",
            description="Commit message, PR context, and authorship intent unknown",
            investigation_step="Examine commit history for this file",
            reproducible_command=f"git log --oneline -n 20 {head_sha} -- {config_path}",
        )
    )

    # Gap 4: Directory structure context
    gaps.append(
        EvidenceGap(
            gap_type="directory_structure",
            description="Whether file is in /testdata, /examples, /prod, or other structural context",
            investigation_step="Map full directory structure to understand file purpose",
            reproducible_command=f"git show {head_sha}:$(dirname {config_path})/",
        )
    )

    # Gap 5: Test/example/production usage evidence
    if "test" in config_path.lower() or "example" in config_path.lower():
        gaps.append(
            EvidenceGap(
                gap_type="usage_context",
                description="Whether file is actually used in tests, examples, or production",
                investigation_step="Search for imports, references, or usage in test code",
                reproducible_command=f"git grep -n '{config_path.split('/')[-1]}' {head_sha}",
            )
        )

    return gaps


def build_case_evidence(
    divergence_id: str,
    reviewer_a: ReviewerAssessment,
    reviewer_b: ReviewerAssessment,
    divergence: DivergenceRecord,
) -> AdjudicationCase:
    """Assemble complete evidence for one disputed case."""
    gaps = identify_evidence_gaps(
        divergence,
        divergence.repo_id,
        divergence.head_sha,
        divergence.config_path,
    )

    # Build contextual notes
    notes = []
    notes.append(f"Reviewer A: {reviewer_a.category} (conf={reviewer_a.confidence})")
    notes.append(f"Reviewer B: {reviewer_b.category} (conf={reviewer_b.confidence})")

    # Analyze naming and structure clues
    if "production" in divergence.environment or "prod" in divergence.environment:
        notes.append("Environment context: 'production' or 'prod' in environment label")
    if "testdata" in divergence.config_path.lower():
        notes.append("Path context: File is located in /testdata directory")
    if "example" in divergence.config_path.lower():
        notes.append("Path context: File is located in /example directory")

    return AdjudicationCase(
        divergence_id=divergence_id,
        reviewer_a=reviewer_a,
        reviewer_b=reviewer_b,
        divergence_record=divergence,
        evidence_gaps=gaps,
        notes=" | ".join(notes),
    )


def main():
    workspace_root = Path("d:/config-divergence-study")
    divergences_path = workspace_root / "data/multi_repo_collection_v5/divergences.csv"
    disagreements_path = (
        workspace_root / "data/submission_processing/disagreements.csv"
    )
    output_path = workspace_root / "data/submission_processing/adjudication_evidence.json"

    # Load data
    print("[1/4] Loading divergence records...")
    divergences = load_divergences(divergences_path)
    print(f"      Loaded {len(divergences)} divergence records")

    print("[2/4] Loading disagreement assessments...")
    disagreements = load_disagreements(disagreements_path)
    print(f"      Loaded {len(disagreements)} disagreement cases")

    # Build evidence for each disputed case
    print("[3/4] Building evidence records for 5 disputed cases...")
    evidence_cases = []
    for case_id in DISPUTED_CASES:
        if case_id not in divergences:
            print(f"      WARNING: Divergence {case_id} not found in v5 collection")
            continue
        if case_id not in disagreements:
            print(f"      WARNING: Disagreement {case_id} not found")
            continue

        reviewer_a, reviewer_b = disagreements[case_id]
        divergence = divergences[case_id]
        case = build_case_evidence(case_id, reviewer_a, reviewer_b, divergence)
        evidence_cases.append(case)
        print(f"      ✓ {case_id}")

    # Export evidence report
    print(f"[4/4] Exporting evidence report to {output_path}...")
    output_data = {
        "report_type": "adjudication_evidence",
        "disputed_case_count": len(evidence_cases),
        "cases": [asdict(case) for case in evidence_cases],
    }

    with open(output_path, "w") as f:
        json.dump(output_data, f, indent=2)

    print(f"      Saved to {output_path}")
    print()
    print("=" * 80)
    print("ADJUDICATION EVIDENCE REPORT")
    print("=" * 80)

    for idx, case in enumerate(evidence_cases, 1):
        print()
        print(f"\n[CASE {idx}/5] {case.divergence_id}")
        print("-" * 80)
        print(f"Repository: {case.divergence_record.repo_id}")
        print(f"Commit SHA: {case.divergence_record.head_sha}")
        print(f"Config Tool: {case.divergence_record.config_tool}")
        print(f"Environment: {case.divergence_record.environment}")
        print(f"Config Path: {case.divergence_record.config_path}")
        print()
        print("REVIEWER A ASSESSMENT:")
        print(f"  Category: {case.reviewer_a.category}")
        print(f"  Confidence: {case.reviewer_a.confidence}/5")
        print(f"  Rationale: {case.reviewer_a.rationale}")
        print()
        print("REVIEWER B ASSESSMENT:")
        print(f"  Category: {case.reviewer_b.category}")
        print(f"  Confidence: {case.reviewer_b.confidence}/5")
        print(f"  Rationale: {case.reviewer_b.rationale}")
        print()
        print("CONTEXT NOTES:")
        for note in case.notes.split(" | "):
            print(f"  • {note}")
        print()
        print("MISSING EVIDENCE & INVESTIGATION STEPS:")
        for gap_idx, gap in enumerate(case.evidence_gaps, 1):
            print()
            print(f"  [{gap_idx}] {gap.gap_type.upper()}")
            print(f"      Description: {gap.description}")
            print(f"      Investigation: {gap.investigation_step}")
            if gap.reproducible_command:
                print(f"      Reproducible command:")
                print(f"        $ cd {case.divergence_record.repo_id}")
                print(f"        $ {gap.reproducible_command}")


if __name__ == "__main__":
    main()
