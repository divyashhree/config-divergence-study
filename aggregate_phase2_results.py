#!/usr/bin/env python
"""
Aggregate Phase 2 multi-repository data collection results.

Combines:
  - Multi-repo divergence CSV into summary statistics
  - Per-repo divergence counts and metadata
  - Cross-repository analysis
  - Comparison with Phase 1 pilot

Outputs:
  - phase2_aggregated_results.json: Summary stats and per-repo breakdown
  - phase2_aggregation_report.txt: Human-readable report
"""
import json
from datetime import datetime
from pathlib import Path

import pandas as pd


def main():
    output_dir = Path("data/multi_repo_collection_v2")
    divergences_csv = output_dir / "divergences.csv"
    collection_json = output_dir / "collection_results.json"

    # Load data
    divergences_df = pd.read_csv(divergences_csv)
    with open(collection_json) as f:
        collection_results = json.load(f)

    # Compute aggregations
    total_divergences = len(divergences_df)
    successful_repos = collection_results["successful"]
    failed_repos = collection_results["failed"]

    # Per-repo breakdown
    per_repo = {}
    for repo_result in collection_results["results"]:
        repo_id = repo_result["repo_id"]
        repo_divs = divergences_df[divergences_df["repo_id"] == repo_id]
        per_repo[repo_id] = {
            "total_divergences": int(len(repo_divs)),
            "commit_sha": repo_result["commit_sha"],
            "url": repo_result["url"],
            "stars": int(repo_result["stars"]),
            "helm_values": int(repo_result["helm_values_count"]),
            "kustomize_overlays": int(repo_result["kustomize_overlays_count"]),
            "helm_divergences": int((repo_divs["config_tool"] == "helm").sum()),
            "kustomize_divergences": int((repo_divs["config_tool"] == "kustomize").sum()),
            "environments": repo_divs["environment"].unique().tolist(),
            "config_paths": repo_divs["config_path"].unique().tolist(),
        }

    # Tool distribution
    helm_count = int((divergences_df["config_tool"] == "helm").sum())
    kustomize_count = int((divergences_df["config_tool"] == "kustomize").sum())

    # Environment breakdown (convert pandas int64 to Python int)
    environments = {str(k): int(v) for k, v in divergences_df["environment"].value_counts().items()}

    # Category breakdown (should all be environment_specific for Phase 2)
    categories = {str(k): int(v) for k, v in divergences_df["category"].value_counts().items()}

    # Build aggregation result
    aggregation = {
        "phase": "Phase 2 - Multi-Repository Data Collection",
        "timestamp": datetime.utcnow().isoformat(),
        "summary": {
            "total_repositories_scanned": int(collection_results["total_repos"]),
            "successful_clones": int(successful_repos),
            "failed_clones": int(failed_repos),
            "total_divergences": int(total_divergences),
            "divergences_per_repo": {
                "mean": float(total_divergences / successful_repos),
                "min": int(min(r["divergences_detected"] for r in collection_results["results"])),
                "max": int(max(r["divergences_detected"] for r in collection_results["results"])),
            },
        },
        "tool_distribution": {
            "helm": int(helm_count),
            "kustomize": int(kustomize_count),
            "helm_percentage": f"{100 * helm_count / total_divergences:.1f}%",
            "kustomize_percentage": f"{100 * kustomize_count / total_divergences:.1f}%",
        },
        "environment_distribution": environments,
        "category_distribution": categories,
        "per_repository": per_repo,
        "failed_repositories": [
            {"repo_id": e["repo_id"], "error": e["error"]} for e in collection_results["errors"]
        ],
    }

    # Write JSON output
    output_file = Path("data/phase2_aggregated_results.json")
    with open(output_file, "w") as f:
        json.dump(aggregation, f, indent=2)

    print(f"✓ Wrote aggregated results to {output_file}")

    # Generate human-readable report
    report_lines = [
        "=" * 70,
        "PHASE 2 - MULTI-REPOSITORY DATA COLLECTION AGGREGATION",
        "=" * 70,
        "",
        "SUMMARY",
        "-" * 70,
        f"Total Repositories Scanned:  {collection_results['total_repos']}",
        f"Successful Clones:           {successful_repos}",
        f"Failed Clones:               {failed_repos}",
        f"Total Divergences Detected:  {total_divergences}",
        f"Mean Divergences/Repo:       {total_divergences / successful_repos:.1f}",
        "",
        "TOOL DISTRIBUTION",
        "-" * 70,
        f"Helm Divergences:            {helm_count} ({100 * helm_count / total_divergences:.1f}%)",
        f"Kustomize Divergences:       {kustomize_count} ({100 * kustomize_count / total_divergences:.1f}%)",
        "",
        "ENVIRONMENT BREAKDOWN",
        "-" * 70,
    ]

    for env, count in sorted(environments.items(), key=lambda x: x[1], reverse=True):
        report_lines.append(f"{env:30s} {count:3d} divergences")

    report_lines.extend(
        [
            "",
            "PER-REPOSITORY BREAKDOWN",
            "-" * 70,
        ]
    )

    for repo_id in sorted(per_repo.keys()):
        repo_data = per_repo[repo_id]
        report_lines.append(f"\n{repo_id}")
        report_lines.append(f"  Commit SHA:          {repo_data['commit_sha']}")
        report_lines.append(f"  Stars:               {repo_data['stars']:,}")
        report_lines.append(f"  Total Divergences:   {repo_data['total_divergences']}")
        report_lines.append(f"  Helm:                {repo_data['helm_divergences']}")
        report_lines.append(f"  Kustomize:           {repo_data['kustomize_divergences']}")
        report_lines.append(f"  Config Files Found:  {repo_data['helm_values'] + repo_data['kustomize_overlays']}")
        report_lines.append(
            f"  Environments:        {', '.join(repo_data['environments'])}"
        )

    if collection_results["errors"]:
        report_lines.extend(
            [
                "",
                "FAILED REPOSITORIES",
                "-" * 70,
            ]
        )
        for error in collection_results["errors"]:
            report_lines.append(f"{error['repo_id']:30s} {error['error']}")

    report_lines.extend(
        [
            "",
            "=" * 70,
            "NEXT STEPS",
            "=" * 70,
            "1. Review per-repository divergence details in divergences.csv",
            "2. Adapt pipeline stages 1-9 for multi-repo batch execution",
            "3. Run heuristic classification on collected divergences",
            "4. Generate annotation tasks for divergence labeling",
            "5. Collect human annotations to validate divergence categorization",
            "6. Compare Phase 1 pilot (podinfo) with Phase 2 multi-repo results",
            "",
        ]
    )

    report_text = "\n".join(report_lines)
    report_file = Path("data/phase2_aggregation_report.txt")
    with open(report_file, "w") as f:
        f.write(report_text)

    print(f"✓ Wrote aggregation report to {report_file}")
    print("\n" + report_text)


if __name__ == "__main__":
    main()
