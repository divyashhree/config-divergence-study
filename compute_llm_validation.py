"""Validate the LLM rater against history-mined positive labels.

Only history-labelled ``accidental`` and ``intentional`` points are ground truth.
The LLM never sees those labels or any post-snapshot evidence.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

RUN = Path("data/outputs/20261125T195415_924fed")
LABELS = ["intentional", "accidental", "suspicious", "undetermined"]
N_BOOT = 1000
SEED = 20261209


def metrics(y_true: np.ndarray, y_pred: np.ndarray, positive: str) -> dict:
    tp = int(((y_true == positive) & (y_pred == positive)).sum())
    fp = int(((y_true != positive) & (y_pred == positive)).sum())
    fn = int(((y_true == positive) & (y_pred != positive)).sum())
    precision = tp / (tp + fp) if (tp + fp) else None
    recall = tp / (tp + fn) if (tp + fn) else None
    f1 = (
        2 * precision * recall / (precision + recall)
        if precision is not None and recall is not None and (precision + recall)
        else None
    )
    return {"tp": tp, "fp": fp, "fn": fn, "precision": precision, "recall": recall, "f1": f1}


def bootstrap(y_true: np.ndarray, y_pred: np.ndarray, positive: str) -> dict:
    rng = np.random.default_rng(SEED)
    values = {"precision": [], "recall": [], "f1": []}
    for _ in range(N_BOOT):
        idx = rng.integers(0, len(y_true), len(y_true))
        m = metrics(y_true[idx], y_pred[idx], positive)
        for key in values:
            if m[key] is not None:
                values[key].append(m[key])
    out = {}
    for key, vals in values.items():
        if vals:
            out[key] = {
                "ci95_low": float(np.percentile(vals, 2.5)),
                "ci95_high": float(np.percentile(vals, 97.5)),
                "n_defined_resamples": len(vals),
            }
        else:
            out[key] = {"ci95_low": None, "ci95_high": None, "n_defined_resamples": 0}
    return out


def main() -> int:
    history = pd.read_csv("data/labels/history_labels.csv")
    llm_path = Path("data/labels/llm_labels.csv")
    if not llm_path.exists():
        print(f"Missing {llm_path}")
        return 1
    llm = pd.read_csv(llm_path)

    merged = history.merge(
        llm[["lifecycle_id", "label", "rationale", "evidence_used", "model", "run_date", "prompt_sha256"]],
        on="lifecycle_id",
        suffixes=("_history", "_llm"),
    )
    rated = merged[merged["label_llm"].notna()].copy()

    positives = rated[rated["label_history"].isin(["accidental", "intentional"])]
    result: dict = {
        "n_history_points": int(len(history)),
        "n_rated_by_llm": int(len(rated)),
        "n_history_positive_rated": int(len(positives)),
        "history_positive_support": positives["label_history"].value_counts().to_dict(),
        "llm_model": sorted(rated["model"].dropna().unique().tolist()),
        "llm_model_provenance": (
            "The model string was recorded by the orchestrator from its own configuration; "
            "the blinded subagent did not report a model identifier. Treat the exact model "
            "version as UNVERIFIED."
        ),
        "rater_type": "AI subagent (not a human reviewer)",
        "llm_run_date": sorted(rated["run_date"].dropna().unique().tolist()),
        "prompt_sha256": sorted(rated["prompt_sha256"].dropna().unique().tolist()),
        "sampling": {
            "all_history_positives_rated": True,
            "undetermined_sample_size": int((rated["label_history"] == "undetermined").sum()),
            "note": "Precision uses the rated set, which includes a sample of undetermined points.",
        },
    }

    if positives.empty:
        result["status"] = "not_estimable"
        result["reason"] = "No history-mined accidental or intentional labels were rated."
        (RUN / "llm_validation.json").write_text(json.dumps(result, indent=2), encoding="utf-8")
        print(json.dumps(result, indent=2))
        return 0

    y_true = positives["label_history"].to_numpy()
    y_pred = positives["label_llm"].to_numpy()

    # Confusion matrix on the positive ground-truth subset.
    cm = pd.crosstab(
        pd.Categorical(positives["label_history"], categories=["accidental", "intentional"]),
        pd.Categorical(positives["label_llm"], categories=LABELS),
        dropna=False,
    )
    result["confusion_matrix_history_positive"] = {
        str(idx): {str(col): int(cm.loc[idx, col]) for col in cm.columns} for idx in cm.index
    }

    # Precision is computed over all rated items so that false positives on
    # history-undetermined points are visible; recall/F1 use positive support.
    result["per_class"] = {}
    for positive in ["accidental", "intentional"]:
        support = int((rated["label_history"] == positive).sum())
        full = metrics(
            rated["label_history"].to_numpy(), rated["label_llm"].to_numpy(), positive
        )
        boot = bootstrap(
            rated["label_history"].to_numpy(), rated["label_llm"].to_numpy(), positive
        )
        result["per_class"][positive] = {
            "support": support,
            "reliable": support >= 20,
            "metrics_rated_set": full,
            "bootstrap_95ci": boot,
        }

    result["status"] = "estimated_with_unreliable_classes"
    result["reliability_note"] = (
        "A class with fewer than 20 history-labelled items is marked unreliable. "
        "These numbers describe agreement with history-mined validation labels and are "
        "not inter-rater reliability and not kappa."
    )
    (RUN / "llm_validation.json").write_text(json.dumps(result, indent=2), encoding="utf-8")
    print(json.dumps(result, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
