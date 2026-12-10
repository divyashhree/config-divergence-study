#!/usr/bin/env python
"""
Validate label sources against reference.

Computes precision, recall, F1, confusion matrix, and bootstrap 95% CIs.
Refuses to report metrics if any class has fewer than 20 items.
"""
import json
import logging
from pathlib import Path
from typing import Optional
import pandas as pd
import numpy as np
from sklearn.metrics import confusion_matrix, precision_recall_fscore_support

logger = logging.getLogger(__name__)
logging.basicConfig(level=logging.INFO)

PUBLICATION_THRESHOLD = 20


def validate_labels_against_reference(
    labels_to_validate: pd.DataFrame,
    reference_labels: pd.DataFrame,
    reference_label_col: str = "predictor_label",
    validate_label_col: str = "label",
    output_path: Optional[Path] = None,
    description: str = "",
) -> dict:
    """
    Validate one label source against a reference.

    For synthetic test data: use index-based merge.
    For real data with lifecycle_id: use that key.

    Args:
        labels_to_validate: DataFrame with label column (and optional item_id/lifecycle_id)
        reference_labels: DataFrame with reference_label_col column
        reference_label_col: Column name in reference containing labels
        validate_label_col: Column name in labels_to_validate containing labels
        output_path: Where to write JSON output (optional)
        description: Description of validation for output

    Returns:
        dict with metrics or refusal message
    """
    # Try to merge on explicit keys first
    if "item_id" in labels_to_validate.columns and "lifecycle_id" in reference_labels.columns:
        merged = labels_to_validate.merge(
            reference_labels[["lifecycle_id", reference_label_col]],
            left_on="item_id",
            right_on="lifecycle_id",
            how="inner",
        )
    elif "lifecycle_id" in labels_to_validate.columns and "lifecycle_id" in reference_labels.columns:
        merged = labels_to_validate.merge(
            reference_labels[["lifecycle_id", reference_label_col]],
            on="lifecycle_id",
            how="inner",
        )
    else:
        # Synthetic test data: merge by index
        merged = labels_to_validate.copy()
        merged[reference_label_col] = reference_labels[reference_label_col].values

    if len(merged) == 0:
        result = {
            "status": "error",
            "message": "No common items between label sources",
            "n_common": 0,
        }
        if output_path:
            with open(output_path, "w") as f:
                json.dump(result, f, indent=2)
        return result

    # Filter to intentional and accidental only
    merged_filtered = merged[
        merged[reference_label_col].isin(["intentional", "accidental"])
    ].copy()

    if len(merged_filtered) == 0:
        result = {
            "status": "error",
            "message": "No items with intentional or accidental reference labels",
            "n_common": len(merged),
            "n_with_positive_reference": 0,
        }
        if output_path:
            with open(output_path, "w") as f:
                json.dump(result, f, indent=2)
        return result

    # Count classes in reference
    class_counts = merged_filtered[reference_label_col].value_counts().to_dict()

    # Check gate
    classes = ["accidental", "intentional"]
    gate_failed = False
    gate_messages = []
    for cls in classes:
        cnt = class_counts.get(cls, 0)
        if cnt < PUBLICATION_THRESHOLD:
            gate_failed = True
            gate_messages.append(f"{cls}: {cnt} items (threshold: {PUBLICATION_THRESHOLD})")

    if gate_failed:
        result = {
            "status": "not_estimable",
            "reason": f"Insufficient positive labels for publication ({', '.join(gate_messages)})",
            "threshold": PUBLICATION_THRESHOLD,
            "n_common_items": len(merged_filtered),
            "class_counts": class_counts,
            "note": "No metrics computed. Provide at least 20 items per class to enable validation.",
        }
        if output_path:
            with open(output_path, "w") as f:
                json.dump(result, f, indent=2)
        return result

    # Gate passed; compute metrics
    y_true = merged_filtered[reference_label_col].values
    y_pred = merged_filtered[validate_label_col].values

    # Confusion matrix
    cm = confusion_matrix(y_true, y_pred, labels=classes)

    # Precision, recall, F1
    precision, recall, f1, support = precision_recall_fscore_support(
        y_true, y_pred, labels=classes, zero_division=0
    )

    # Bootstrap 95% CIs
    n_bootstrap = 1000
    precisions_boot = []
    recalls_boot = []
    f1s_boot = []

    np.random.seed(42)
    for _ in range(n_bootstrap):
        idx = np.random.choice(len(merged_filtered), len(merged_filtered), replace=True)
        boot_df = merged_filtered.iloc[idx]
        p, r, f, _ = precision_recall_fscore_support(
            boot_df[reference_label_col].values,
            boot_df[validate_label_col].values,
            labels=classes,
            zero_division=0,
        )
        precisions_boot.append(p)
        recalls_boot.append(r)
        f1s_boot.append(f)

    precisions_boot = np.array(precisions_boot)
    recalls_boot = np.array(recalls_boot)
    f1s_boot = np.array(f1s_boot)

    result = {
        "status": "computed",
        "description": description,
        "n_common_items": len(merged_filtered),
        "n_reference_accidental": int(support[0]),
        "n_reference_intentional": int(support[1]),
        "n_predicted_accidental": int((y_pred == "accidental").sum()),
        "n_predicted_intentional": int((y_pred == "intentional").sum()),
        "confusion_matrix": {
            "labels": classes,
            "true_accidental_pred_accidental": int(cm[0, 0]),
            "true_accidental_pred_intentional": int(cm[0, 1]),
            "true_intentional_pred_accidental": int(cm[1, 0]),
            "true_intentional_pred_intentional": int(cm[1, 1]),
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
            },
        },
        "bootstrap_ci_95": {
            "accidental": {
                "precision_ci": [
                    float(np.percentile(precisions_boot[:, 0], 2.5)),
                    float(np.percentile(precisions_boot[:, 0], 97.5)),
                ],
                "recall_ci": [
                    float(np.percentile(recalls_boot[:, 0], 2.5)),
                    float(np.percentile(recalls_boot[:, 0], 97.5)),
                ],
                "f1_ci": [
                    float(np.percentile(f1s_boot[:, 0], 2.5)),
                    float(np.percentile(f1s_boot[:, 0], 97.5)),
                ],
            },
            "intentional": {
                "precision_ci": [
                    float(np.percentile(precisions_boot[:, 1], 2.5)),
                    float(np.percentile(precisions_boot[:, 1], 97.5)),
                ],
                "recall_ci": [
                    float(np.percentile(recalls_boot[:, 1], 2.5)),
                    float(np.percentile(recalls_boot[:, 1], 97.5)),
                ],
                "f1_ci": [
                    float(np.percentile(f1s_boot[:, 1], 2.5)),
                    float(np.percentile(f1s_boot[:, 1], 97.5)),
                ],
            },
        },
        "note": "Validity measured as precision, recall, F1 of predicted labels against reference labels. Bootstrap resampling (1,000 resamples) used for 95% CIs. This is not inter-rater agreement or Cohen's kappa.",
    }

    if output_path:
        with open(output_path, "w") as f:
            json.dump(result, f, indent=2)

    return result


if __name__ == "__main__":
    import sys

    if len(sys.argv) < 2:
        print(
            "Usage: python validate_labels.py <labels_csv> [--reference <ref_csv>] [--output <output.json>] [--description <text>]"
        )
        sys.exit(1)

    labels_path = Path(sys.argv[1])
    reference_path = Path("data/labels/history_labels.csv")
    output_path = None
    description = ""

    # Parse args
    for i in range(2, len(sys.argv)):
        if sys.argv[i] == "--reference" and i + 1 < len(sys.argv):
            reference_path = Path(sys.argv[i + 1])
        elif sys.argv[i] == "--output" and i + 1 < len(sys.argv):
            output_path = Path(sys.argv[i + 1])
        elif sys.argv[i] == "--description" and i + 1 < len(sys.argv):
            description = sys.argv[i + 1]

    labels_df = pd.read_csv(labels_path)
    reference_df = pd.read_csv(reference_path)

    result = validate_labels_against_reference(
        labels_df,
        reference_df,
        output_path=output_path,
        description=description,
    )

    print(json.dumps(result, indent=2))
