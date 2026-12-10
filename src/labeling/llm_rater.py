"""
LLM-based configuration intent classifier.
Validates against history-mined labels for precision/recall/F1.
"""
import json
import logging
from pathlib import Path
from datetime import datetime, timezone
import pandas as pd
import anthropic

logger = logging.getLogger(__name__)

def run_llm_rater(llm_task_path: Path, output_dir: Path, model: str = "claude-3-5-sonnet-20241022") -> dict:
    """
    Call Claude on the prepared LLM task.
    
    Args:
        llm_task_path: Path to llm_task.json with 32 items
        output_dir: Where to write llm_labels.csv and validation results
        model: Claude model identifier
    
    Returns:
        dict with 'labels' and 'validation' keys
    """
    with open(llm_task_path) as f:
        task = json.load(f)
    
    # Read the prompt template
    prompt_path = llm_task_path.parent / "llm_prompt.txt"
    with open(prompt_path) as f:
        prompt_template = f.read()
    
    # Inject the items into the prompt
    full_prompt = prompt_template.replace("[", json.dumps(task["items"], indent=2).replace("[\n", "")[1:], 1)
    
    # Call Claude
    client = anthropic.Anthropic()
    message = client.messages.create(
        model=model,
        max_tokens=4096,
        messages=[
            {
                "role": "user",
                "content": full_prompt
            }
        ]
    )
    
    response_text = message.content[0].text
    
    # Parse the response as JSON array
    # The response should be a JSON array; extract it
    try:
        # Try direct parse first
        llm_responses = json.loads(response_text)
    except json.JSONDecodeError:
        # Try extracting JSON from the response
        import re
        match = re.search(r'\[\s*\{.*?\}\s*\]', response_text, re.DOTALL)
        if match:
            llm_responses = json.loads(match.group())
        else:
            logger.error(f"Could not parse LLM response as JSON:\n{response_text}")
            raise
    
    # Build output DataFrame
    records = []
    for item in llm_responses:
        records.append({
            "item_id": item.get("item_id"),
            "label": item.get("label"),
            "rationale": item.get("rationale"),
            "evidence_used": item.get("evidence_used"),
            "source_type": "llm_rater",
            "model": model,
            "run_date": datetime.now(timezone.utc).isoformat(),
        })
    
    llm_df = pd.DataFrame(records)
    
    # Save
    llm_csv_path = output_dir / "llm_labels.csv"
    llm_df.to_csv(llm_csv_path, index=False)
    logger.info(f"Saved {len(llm_df)} LLM labels to {llm_csv_path}")
    
    return {
        "labels": llm_df,
        "model": model,
        "run_date": datetime.now(timezone.utc).isoformat(),
        "response_text": response_text,
    }

def validate_llm_against_history(
    llm_labels: pd.DataFrame,
    history_labels: pd.DataFrame,
    output_dir: Path
) -> dict:
    """
    Compute precision, recall, F1 for LLM labels against history-mined accidental and intentional labels.
    Bootstrap 95% CIs on each metric.
    
    Returns dict with confusion matrix, metrics, and bootstrap CIs.
    """
    from sklearn.metrics import confusion_matrix, precision_recall_fscore_support
    
    # Merge on item_id
    merged = llm_labels.merge(
        history_labels[["lifecycle_id", "label"]],
        left_on="item_id",
        right_on="lifecycle_id",
        how="inner"
    )
    
    if len(merged) == 0:
        logger.warning("No common items between LLM and history labels")
        return {"error": "No common items"}
    
    # Keep only items with intentional or accidental history labels
    merged_filtered = merged[merged["label_y"].isin(["intentional", "accidental"])].copy()
    
    if len(merged_filtered) < 1:
        logger.warning("No items with intentional or accidental history labels")
        return {"error": "No intentional/accidental history labels"}
    
    # Map LLM labels to binary: intentional/accidental = class, everything else = other
    # For validation: only score on intentional vs accidental predictions against history
    merged_filtered["llm_binary"] = merged_filtered["label_x"].apply(
        lambda x: "intentional" if x == "intentional" else ("accidental" if x == "accidental" else "other")
    )
    merged_filtered["history_binary"] = merged_filtered["label_y"]
    
    # Precision, recall, F1 for accidental and intentional classes
    classes = ["accidental", "intentional"]
    precision, recall, f1, support = precision_recall_fscore_support(
        merged_filtered["history_binary"],
        merged_filtered["llm_binary"],
        labels=classes,
        zero_division=0
    )
    
    # Confusion matrix
    cm = confusion_matrix(merged_filtered["history_binary"], merged_filtered["llm_binary"], labels=classes)
    
    # Bootstrap 95% CIs
    n_bootstrap = 1000
    precisions_boot = []
    recalls_boot = []
    f1s_boot = []
    
    for _ in range(n_bootstrap):
        idx = __import__("numpy").random.choice(len(merged_filtered), len(merged_filtered), replace=True)
        boot_df = merged_filtered.iloc[idx]
        p, r, f, _ = precision_recall_fscore_support(
            boot_df["history_binary"],
            boot_df["llm_binary"],
            labels=classes,
            zero_division=0
        )
        precisions_boot.append(p)
        recalls_boot.append(r)
        f1s_boot.append(f)
    
    precisions_boot = __import__("numpy").array(precisions_boot)
    recalls_boot = __import__("numpy").array(recalls_boot)
    f1s_boot = __import__("numpy").array(f1s_boot)
    
    validation_results = {
        "n_common_items": len(merged_filtered),
        "n_history_intentional": (merged_filtered["history_binary"] == "intentional").sum(),
        "n_history_accidental": (merged_filtered["history_binary"] == "accidental").sum(),
        "n_llm_intentional": (merged_filtered["llm_binary"] == "intentional").sum(),
        "n_llm_accidental": (merged_filtered["llm_binary"] == "accidental").sum(),
        "n_llm_other": (merged_filtered["llm_binary"] == "other").sum(),
        "confusion_matrix": {
            "labels": classes,
            "matrix": cm.tolist()
        },
        "metrics": {
            "accidental": {
                "precision": float(precision[0]),
                "recall": float(recall[0]),
                "f1": float(f1[0]),
                "support": int(support[0]),
            },
            "intentional": {
                "precision": float(precision[1]),
                "recall": float(recall[1]),
                "f1": float(f1[1]),
                "support": int(support[1]),
            }
        },
        "bootstrap_ci_95": {
            "accidental": {
                "precision_ci": [float(p) for p in __import__("numpy").percentile(precisions_boot[:, 0], [2.5, 97.5])],
                "recall_ci": [float(r) for r in __import__("numpy").percentile(recalls_boot[:, 0], [2.5, 97.5])],
                "f1_ci": [float(f) for f in __import__("numpy").percentile(f1s_boot[:, 0], [2.5, 97.5])],
            },
            "intentional": {
                "precision_ci": [float(p) for p in __import__("numpy").percentile(precisions_boot[:, 1], [2.5, 97.5])],
                "recall_ci": [float(r) for r in __import__("numpy").percentile(recalls_boot[:, 1], [2.5, 97.5])],
                "f1_ci": [float(f) for f in __import__("numpy").percentile(f1s_boot[:, 1], [2.5, 97.5])],
            }
        },
        "note_on_validity": "Validity computed as precision/recall/F1 of LLM labels against history-mined accidental and intentional labels. This is not inter-rater agreement or Cohen's kappa. Classes with fewer than 20 items are marked unreliable.",
        "reliability_flags": {
            "accidental": "unreliable" if support[0] < 20 else "ok",
            "intentional": "unreliable" if support[1] < 20 else "ok",
        }
    }
    
    # Save to JSON
    validation_path = output_dir / "llm_validation.json"
    with open(validation_path, "w") as f:
        json.dump(validation_results, f, indent=2)
    
    logger.info(f"Saved validation results to {validation_path}")
    
    return validation_results

if __name__ == "__main__":
    import sys
    
    llm_task_path = Path("data/labels/llm_task.json")
    history_labels_path = Path("data/labels/history_labels.csv")
    output_dir = Path("data/labels")
    
    # Run LLM
    result = run_llm_rater(llm_task_path, output_dir)
    
    # Validate
    history_df = pd.read_csv(history_labels_path)
    validation = validate_llm_against_history(result["labels"], history_df, output_dir)
    
    print(json.dumps(validation, indent=2))
