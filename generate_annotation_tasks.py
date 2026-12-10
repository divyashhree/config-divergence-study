#!/usr/bin/env python
"""
Generate annotation dataset for human review.

Creates anonymized annotation tasks with:
  - Item IDs (anonymized to avoid bias)
  - Configuration excerpt/context
  - Environment pair information
  - Labeling instructions
  - Multiple labeling options

Supports: intentional, accidental, undetermined labels.
Ensures multiple divergence rows from same underlying change are linked.
"""
import json
from pathlib import Path
from uuid import uuid4
import hashlib

import pandas as pd


def generate_item_id(divergence_id: str) -> str:
    """Generate anonymized item ID using hash."""
    hash_obj = hashlib.sha256(divergence_id.encode())
    hash_hex = hash_obj.hexdigest()[:8]
    return f"ITEM_{hash_hex.upper()}"


def generate_annotation_task(divergence_row: pd.Series, classification: dict) -> dict:
    """Create a single annotation task."""
    
    return {
        "item_id": generate_item_id(divergence_row["divergence_id"]),
        "original_id": divergence_row["divergence_id"],  # For validation, not shown to annotator
        "repository": divergence_row["repo_id"],
        "configuration_tool": divergence_row["config_tool"],
        "environment_name": divergence_row["environment"],
        "config_path": divergence_row["config_path"],
        "category": divergence_row["category"],
        "source": divergence_row["source"],
        "heuristic_classification": {
            "likely_intent": classification.get("likely_intent", "unknown"),
            "impact_level": classification.get("impact_level", "unknown"),
            "operational_category": classification.get("operational_category", "unknown"),
            "heuristic_flags": classification.get("heuristic_flags", []),
            "confidence": classification.get("confidence", "low"),
        },
        "context": {
            "description": f"{divergence_row['config_tool'].capitalize()} configuration divergence between environments in {divergence_row['repo_id']}",
            "question": "Is this divergence intentional, accidental, or undetermined?",
        },
        "label_options": {
            "intentional": "Divergence is intentional (deliberately maintained across environments)",
            "accidental": "Divergence is accidental (unintended/unnoticed difference)",
            "undetermined": "Cannot determine from available information",
        },
        "annotator_instructions": """
Review the divergence details above. Based on your understanding of the repository,
configuration tool, and environment names, classify the divergence as:

INTENTIONAL: The divergence appears to be intentional. Examples:
  - Security hardening in production vs relaxed settings in dev/test
  - Performance tuning (resource limits, replicas) for production scale
  - Feature flags enabled only in specific environments
  - Debug logging disabled in production

ACCIDENTAL: The divergence appears to be accidental. Examples:
  - Test fixture values deployed to production
  - Local development settings not reverted before commit
  - Copy-paste errors with environment-specific values
  - Values that should have been parameterized

UNDETERMINED: You cannot determine intentionality from the information provided.
  - The difference could plausibly be either intentional or accidental
  - Requires additional context (commit history, PR review, team documentation)
""",
    }


def main():
    # Load divergences
    div_csv = Path("data/multi_repo_collection_v2/divergences.csv")
    class_json = Path("data/divergence_classification/classifications.json")
    
    div_df = pd.read_csv(div_csv)
    
    with open(class_json) as f:
        classifications = json.load(f)
    
    # Create mapping from divergence_id to classification
    class_map = {c["divergence_id"]: c for c in classifications}
    
    print("=" * 70)
    print("ANNOTATION TASK GENERATION")
    print("=" * 70)
    print(f"\nGenerating tasks for {len(div_df)} divergences...\n")
    
    # Generate tasks
    tasks = []
    item_id_map = {}  # Track which item IDs belong together
    
    for _, row in div_df.iterrows():
        div_id = row["divergence_id"]
        classification = class_map.get(div_id, {})
        
        task = generate_annotation_task(row, classification)
        tasks.append(task)
        
        # Track item grouping (for related divergences from same change)
        item_id = task["item_id"]
        if item_id not in item_id_map:
            item_id_map[item_id] = []
        item_id_map[item_id].append(div_id)
    
    # Identify groups (multiple divergences with same item_id)
    groups = {item_id: div_ids for item_id, div_ids in item_id_map.items() if len(div_ids) > 1}
    
    # Write main annotation file
    output_dir = Path("data/annotation_tasks")
    output_dir.mkdir(parents=True, exist_ok=True)
    
    task_file = output_dir / "annotation_tasks.json"
    with open(task_file, "w") as f:
        json.dump(tasks, f, indent=2)
    print(f"✅ Wrote {len(tasks)} annotation tasks to {task_file}")
    
    # Write CSV for simpler viewing/editing
    task_rows = []
    for task in tasks:
        task_rows.append({
            "item_id": task["item_id"],
            "repository": task["repository"],
            "tool": task["configuration_tool"],
            "environment": task["environment_name"],
            "config_path": task["config_path"][:60] + "..." if len(task["config_path"]) > 60 else task["config_path"],
            "heuristic_intent": task["heuristic_classification"]["likely_intent"],
            "label": "",  # Empty for annotation
            "confidence": "",
        })
    
    task_csv = output_dir / "annotation_tasks.csv"
    pd.DataFrame(task_rows).to_csv(task_csv, index=False)
    print(f"✅ Wrote annotation task CSV to {task_csv}")
    
    # Write grouping info
    if groups:
        grouping_file = output_dir / "grouping_info.json"
        with open(grouping_file, "w") as f:
            json.dump(groups, f, indent=2)
        print(f"✅ Identified {len(groups)} grouped divergences (from same repository change)")
        print(f"   Wrote grouping info to {grouping_file}")
        
        print("\n   Grouped divergences (should receive same label):")
        for item_id, div_ids in sorted(groups.items()):
            print(f"   {item_id}: {len(div_ids)} items")
            for div_id in div_ids:
                row = div_df[div_df["divergence_id"] == div_id].iloc[0]
                print(f"     - {row['repo_id']} / {row['environment']}")
    
    # Write template annotation result file
    template_result = {
        "task_set_id": f"configdrift_phase2_{uuid4().hex[:8]}",
        "annotation_date": None,
        "annotator_id": None,
        "annotations": [
            {
                "item_id": "ITEM_????????",
                "label": "intentional | accidental | undetermined",
                "confidence": "high | medium | low",
                "notes": "Optional notes/justification"
            }
        ],
        "metadata": {
            "total_items": len(tasks),
            "grouped_items": len(groups),
            "annotation_guidelines": "See annotation_tasks.json for detailed instructions",
        }
    }
    
    template_file = output_dir / "annotation_results_template.json"
    with open(template_file, "w") as f:
        json.dump(template_result, f, indent=2)
    print(f"\n✅ Wrote annotation result template to {template_file}")
    
    # Print summary
    print("\n" + "=" * 70)
    print("ANNOTATION TASK SUMMARY")
    print("=" * 70)
    
    print(f"\nTotal tasks: {len(tasks)}")
    print(f"Grouped tasks: {len(groups)}")
    print(f"Distinct item IDs: {len(set(t['item_id'] for t in tasks))}")
    
    # Repository distribution
    repo_dist = {}
    for task in tasks:
        repo = task["repository"]
        repo_dist[repo] = repo_dist.get(repo, 0) + 1
    
    print("\nTasks by repository:")
    for repo in sorted(repo_dist.keys()):
        print(f"  {repo:35s} {repo_dist[repo]:2d}")
    
    # Tool distribution
    tool_dist = {}
    for task in tasks:
        tool = task["configuration_tool"]
        tool_dist[tool] = tool_dist.get(tool, 0) + 1
    
    print("\nTasks by configuration tool:")
    for tool in sorted(tool_dist.keys()):
        print(f"  {tool:35s} {tool_dist[tool]:2d}")
    
    # Heuristic distribution
    intent_dist = {}
    for task in tasks:
        intent = task["heuristic_classification"]["likely_intent"]
        intent_dist[intent] = intent_dist.get(intent, 0) + 1
    
    print("\nTasks by heuristic intent:")
    for intent in sorted(intent_dist.keys()):
        print(f"  {intent:35s} {intent_dist[intent]:2d}")
    
    print("\n" + "=" * 70)
    print("ANNOTATION INSTRUCTIONS")
    print("=" * 70)
    print("""
1. Open annotation_tasks.csv for overview
2. Review detailed context in annotation_tasks.json
3. For each task, determine: intentional, accidental, or undetermined
4. Grouped tasks (marked in grouping_info.json) MUST receive the same label
5. Optionally provide confidence (high/medium/low) and notes
6. Save results following annotation_results_template.json format

Expected annotation labels:
  - INTENTIONAL: Deliberately maintained divergence
  - ACCIDENTAL: Unintended or unnoticed difference
  - UNDETERMINED: Cannot determine from available info

Output file: data/annotation_tasks/annotation_results_[your_id].json
""")
    
    return tasks


if __name__ == "__main__":
    main()
