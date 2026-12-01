"""
Run strict repository eligibility assessment on cloned repositories.

Usage:
    python assess_repos.py
    python assess_repos.py --repos-dir data/repos --candidates data/raw/candidates.json
"""
import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))

from src.discovery.eligibility import assess_eligibility, batch_assess
from src.discovery.github_search import load_candidates
from src.utils.config import get_section, resolve_project_path
from src.utils.logging_config import setup_logging


def main():
    parser = argparse.ArgumentParser(description="Assess repository eligibility against study criteria")
    parser.add_argument("--repos-dir", type=str, default=None, help="Directory with cloned repositories")
    parser.add_argument("--candidates", type=str, default=None, help="Optional enriched candidates JSON")
    parser.add_argument("--output", type=str, default=None, help="Output base path (without extension)")
    args = parser.parse_args()

    setup_logging(level="INFO", log_dir="data/logs")
    storage_cfg = get_section("storage")
    repos_dir = Path(args.repos_dir) if args.repos_dir else resolve_project_path(storage_cfg.get("repos_dir", "data/repos"))
    output_path = (
        Path(args.output) if args.output
        else resolve_project_path(storage_cfg.get("processed_dir", "data/processed")) / "eligibility_assessment"
    )

    candidates_map = {}
    if args.candidates and Path(args.candidates).exists():
        for c in load_candidates(Path(args.candidates)):
            candidates_map[c["repo_id"]] = c
            candidates_map[c["repo_id"].split("/")[-1]] = c

    if not repos_dir.exists():
        print(f"No cloned repositories directory found at {repos_dir}.")
        print("Clone eligible candidate repositories first or run `python run_full_pipeline.py --discover`.")
        sys.exit(0)

    assessments = []
    for repo_dir in sorted(repos_dir.iterdir()):
        if not repo_dir.is_dir() or repo_dir.name.startswith("."):
            continue

        meta = candidates_map.get(repo_dir.name, {})
        repo_id = meta.get("repo_id", f"local/{repo_dir.name}")
        print(f"\nAssessing: {repo_id}")
        result = assess_eligibility(repo_path=repo_dir, repo_id=repo_id, metadata=meta)
        assessments.append(result)

        status = "ELIGIBLE" if result["eligible"] else "EXCLUDED"
        print(f"  [{status}] envs={result['environments_detected']} "
              f"commits={result['config_commit_count']} contribs={result['contributor_count']}")
        for reason in result["exclusion_reasons"]:
            print(f"    - {reason}")

    if not assessments:
        print("No repository directories found to assess.")
        sys.exit(0)

    df = batch_assess(assessments, output_path)
    print(f"\n{'=' * 70}")
    print(f"ELIGIBILITY SUMMARY: {int(df['eligible'].sum())}/{len(df)} eligible")
    print(f"{'=' * 70}")
    print(df[["repo_id", "eligible", "total_environments", "config_commit_count", "contributor_count"]].to_string(index=False))


if __name__ == "__main__":
    main()
