#!/usr/bin/env python
"""Validate the L1 heuristic assessment against history-mined labels.

The pipeline assigns each divergence signature an ``automated_assessment``
(``likely_intentional``, ``ambiguous``, ``insufficient_evidence``).  That
assessment is not a human label and not a validation label.  This script
compares it with the conservative history-mined labels and refuses to report
precision/recall unless each positive class reaches the publication threshold
of 20 items.  Only descriptive confusion counts are returned when the gate
fails.
"""
from __future__ import annotations

import json
from pathlib import Path

import pandas as pd

try:
    from scripts.validate_labels import validate_labels_against_reference
except ModuleNotFoundError:  # running as a script inside scripts/
    from validate_labels import validate_labels_against_reference

RUN = Path("data/outputs/20261125T195415_924fed")
HISTORY = Path("data/labels/history_labels.csv")


def main() -> int:
    divergences = pd.read_csv(RUN / "divergences.csv", low_memory=False)
    history = pd.read_csv(HISTORY)

    divergences["lifecycle_id"] = (
        divergences["repo_id"].astype(str)
        + ":"
        + divergences["env_pair"].astype(str)
        + ":"
        + divergences["config_path"].astype(str)
    )

    per_key = (
        divergences.groupby("lifecycle_id")["automated_assessment"]
        .agg(lambda values: values.iloc[0] if values.nunique() == 1 else "inconsistent")
        .reset_index()
    )

    predicted = per_key.copy()
    predicted["label"] = predicted["automated_assessment"].map(
        {
            "likely_intentional": "intentional",
            "ambiguous": "undetermined",
            "insufficient_evidence": "undetermined",
        }
    )
    predicted["item_id"] = predicted["lifecycle_id"]

    result = validate_labels_against_reference(
        predicted[["item_id", "label"]],
        history,
        reference_label_col="predictor_label",
        validate_label_col="label",
        description="L1 automated_assessment vs history-mined labels",
    )

    merged = history[["lifecycle_id", "predictor_label"]].merge(
        per_key, on="lifecycle_id", how="inner"
    )
    counts = pd.crosstab(merged["predictor_label"], merged["automated_assessment"])

    result["descriptive_confusion_counts"] = {
        str(row): {str(col): int(counts.loc[row, col]) for col in counts.columns}
        for row in counts.index
    }
    result["n_signatures_compared"] = int(len(merged))
    result["note"] = (
        "Counts only. The validation gate refused to compute precision, recall, "
        "or F1 because at least one positive class has fewer than 20 history "
        "labels. The L1 assessment is an automated heuristic, not a human label."
    )

    output = RUN / "heuristic_validation.json"
    output.write_text(json.dumps(result, indent=2), encoding="utf-8")
    print(json.dumps(result, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
