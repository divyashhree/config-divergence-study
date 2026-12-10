#!/usr/bin/env python
"""
Create initial simulated annotations for validation.

Based on heuristic classifications, creates annotations to demonstrate:
  - Workflow completeness
  - Annotation schema validation
  - Integration with divergence records
  
NOTE: These are simulated for validation purposes only.
Real annotations will be collected from human reviewers.
"""
import json
from pathlib import Path
from datetime import datetime

import pandas as pd


def main():
    # Load classifications and annotation tasks
    class_json = Path("data/divergence_classification/classifications.json")
    tasks_json = Path("data/annotation_tasks/annotation_tasks.json")
    
    with open(class_json) as f:
        classifications = json.load(f)
    
    with open(tasks_json) as f:
        tasks = json.load(f)
    
    print("=" * 70)
    print("CREATING INITIAL SIMULATED ANNOTATIONS FOR VALIDATION")
    print("=" * 70)
    print("\nNote: These are simulated based on heuristic classifications.")
    print("Real annotations will be collected from human reviewers.\n")
    
    # Create annotations based on heuristics
    annotations = []
    
    class_map = {c["divergence_id"]: c for c in classifications}
    task_map = {t["original_id"]: t for t in tasks}
    
    for task in tasks:
        div_id = task["original_id"]
        classification = class_map.get(div_id, {})
        
        # Heuristic-based simulation logic
        heuristic_intent = classification.get("likely_intent", "unknown")
        confidence = classification.get("confidence", "low")
        
        # Assign labels based on heuristics
        if "test_fixture" in str(classification.get("heuristic_flags", [])):
            # Test fixtures: likely accidental divergence
            label = "accidental"
            ann_confidence = "high"
            reason = "Divergence found in test/fixture path; likely infrastructure artifact"
        elif heuristic_intent == "unintended_test_divergence":
            label = "accidental"
            ann_confidence = "medium"
            reason = "Heuristic classified as test divergence; unlikely intentional production difference"
        elif heuristic_intent == "version_pinning":
            label = "intentional"
            ann_confidence = "medium"
            reason = "Version/image pinning typically intentional for environment stability"
        elif heuristic_intent == "unknown":
            label = "undetermined"
            ann_confidence = "low"
            reason = "Insufficient context from path; requires content analysis"
        else:
            label = "undetermined"
            ann_confidence = "low"
            reason = "Cannot determine from heuristic classification"
        
        annotations.append({
            "item_id": task["item_id"],
            "original_id": div_id,  # For validation
            "label": label,
            "confidence": ann_confidence,
            "reasoning": reason,
            "based_on_heuristic": True,  # Mark as simulated
        })
    
    # Write annotations
    output_dir = Path("data/annotation_results")
    output_dir.mkdir(parents=True, exist_ok=True)
    
    result_file = output_dir / "simulated_annotations.json"
    
    result_data = {
        "task_set_id": "configdrift_phase2_simulated_initial",
        "annotation_date": datetime.utcnow().isoformat(),
        "annotator_id": "heuristic_simulation",
        "annotations": annotations,
        "metadata": {
            "total_items": len(annotations),
            "based_on_heuristics": True,
            "note": "These annotations are simulated for validation. Real annotations will be collected from human reviewers.",
            "label_distribution": {
                "intentional": sum(1 for a in annotations if a["label"] == "intentional"),
                "accidental": sum(1 for a in annotations if a["label"] == "accidental"),
                "undetermined": sum(1 for a in annotations if a["label"] == "undetermined"),
            }
        }
    }
    
    with open(result_file, "w") as f:
        json.dump(result_data, f, indent=2)
    
    print(f"✅ Wrote simulated annotations to {result_file}\n")
    
    # Print summary
    print("SIMULATED ANNOTATION SUMMARY")
    print("-" * 70)
    
    ann_df = pd.DataFrame(annotations)
    
    print(f"\nTotal annotations: {len(annotations)}")
    print(f"\nLabel Distribution:")
    label_dist = ann_df["label"].value_counts()
    for label, count in label_dist.items():
        pct = 100 * count / len(annotations)
        print(f"  {label:20s} {count:2d} ({pct:5.1f}%)")
    
    print(f"\nConfidence Distribution:")
    conf_dist = ann_df["confidence"].value_counts()
    for conf, count in conf_dist.items():
        pct = 100 * count / len(annotations)
        print(f"  {conf:20s} {count:2d} ({pct:5.1f}%)")
    
    print(f"\nBy Repository:")
    for div_id in [a["original_id"] for a in annotations]:
        repo = div_id.split(":")[0]
        repo_anns = [a for a in annotations if a["original_id"].split(":")[0] == repo]
        labels = [a["label"] for a in repo_anns]
        label_summary = ", ".join([f"{label}:{labels.count(label)}" for label in set(labels)])
        print(f"  {repo:35s} {label_summary}")
    
    print("\n" + "=" * 70)
    print("ANNOTATION VALIDATION")
    print("=" * 70)
    
    # Validate annotations
    errors = []
    for ann in annotations:
        if ann["label"] not in ["intentional", "accidental", "undetermined"]:
            errors.append(f"Invalid label for {ann['item_id']}: {ann['label']}")
        if ann["confidence"] not in ["high", "medium", "low"]:
            errors.append(f"Invalid confidence for {ann['item_id']}: {ann['confidence']}")
        if not ann["reasoning"]:
            errors.append(f"Missing reasoning for {ann['item_id']}")
    
    if errors:
        print("❌ Validation errors:")
        for err in errors:
            print(f"  {err}")
    else:
        print("✅ All annotations valid")
    
    print("\n" + "=" * 70)
    print("NEXT STEPS")
    print("=" * 70)
    print("""
1. Collect real annotations from human reviewers
   - Use annotation_tasks.json as review guide
   - Save results to: data/annotation_results/annotation_results_[reviewer_id].json
   
2. Aggregate annotations
   - Combine multiple reviewers' annotations
   - Calculate inter-rater agreement (Cohen's kappa)
   - Flag low-agreement items for discussion
   
3. Validate against simulated annotations
   - Compare human labels with heuristic predictions
   - Adjust heuristics if needed
   
4. Proceed to maintenance mining + linkage analysis
""")
    
    return result_data


if __name__ == "__main__":
    main()
