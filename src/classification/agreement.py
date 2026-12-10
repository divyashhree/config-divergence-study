"""
Inter-rater agreement analysis for RQ2.

Computes Cohen's kappa and related reliability metrics STRICTLY from
independent human reviewer labels BEFORE third-reviewer adjudication.
Never computes empirical reliability from synthetic/simulated labels.
"""
from typing import Any

import numpy as np
import pandas as pd

from src.classification.labeling import build_final_resolved_labels
from src.utils.logging_config import get_logger

logger = get_logger("agreement")


def compute_cohens_kappa(
    labels_a: list[str],
    labels_b: list[str],
) -> dict[str, Any]:
    """
    Compute Cohen's kappa, raw agreement, category-wise agreement,
    confusion matrix, and label prevalence for two independent label lists.
    """
    if len(labels_a) != len(labels_b):
        raise ValueError(
            f"Label lists must be same length: {len(labels_a)} vs {len(labels_b)}"
        )
    if len(labels_a) == 0:
        raise ValueError("Cannot compute kappa on empty label lists")

    n = len(labels_a)
    all_labels = sorted(set(labels_a) | set(labels_b))

    matrix: dict[str, dict[str, int]] = {
        la: {lb: 0 for lb in all_labels} for la in all_labels
    }
    for la, lb in zip(labels_a, labels_b):
        matrix[la][lb] += 1

    agree_count = sum(1 for a, b in zip(labels_a, labels_b) if a == b)
    raw_agreement = agree_count / n

    expected = 0.0
    label_prevalence: dict[str, dict[str, Any]] = {}
    category_agreement: dict[str, dict[str, Any]] = {}

    for label in all_labels:
        count_a = sum(1 for x in labels_a if x == label)
        count_b = sum(1 for x in labels_b if x == label)
        p_a = count_a / n
        p_b = count_b / n
        expected += p_a * p_b
        label_prevalence[label] = {
            "reviewer_a_count": count_a,
            "reviewer_a_proportion": round(p_a, 4),
            "reviewer_b_count": count_b,
            "reviewer_b_proportion": round(p_b, 4),
        }

        both = matrix[label][label]
        either = sum(
            1 for a, b in zip(labels_a, labels_b) if a == label or b == label
        )
        category_agreement[label] = {
            "both_agreed": both,
            "assigned_by_either": either,
            "jaccard_agreement": round(both / either, 4) if either > 0 else 1.0,
        }

    if expected == 1.0:
        kappa = 1.0 if raw_agreement == 1.0 else 0.0
    else:
        kappa = (raw_agreement - expected) / (1.0 - expected)

    confusion_df = pd.DataFrame(matrix).T
    confusion_df.index.name = "Reviewer A"
    confusion_df.columns.name = "Reviewer B"

    return {
        "kappa": round(kappa, 4),
        "raw_agreement": round(raw_agreement, 4),
        "expected_agreement": round(expected, 4),
        "n_cases": n,
        "n_agree": agree_count,
        "n_disagree": n - agree_count,
        "confusion_matrix": confusion_df.to_dict(),
        "label_prevalence": label_prevalence,
        "category_agreement": category_agreement,
        "all_labels": all_labels,
        "interpretation": _interpret_kappa(kappa),
    }


def compute_kappa_bootstrap_ci(
    labels_a: list[str],
    labels_b: list[str],
    n_iterations: int = 1000,
    confidence: float = 0.95,
    random_seed: int = 42,
) -> dict[str, float]:
    """Compute bootstrap confidence interval for Cohen's kappa."""
    rng = np.random.RandomState(random_seed)
    n = len(labels_a)
    kappas: list[float] = []

    for _ in range(n_iterations):
        indices = rng.choice(n, size=n, replace=True)
        sample_a = [labels_a[i] for i in indices]
        sample_b = [labels_b[i] for i in indices]
        try:
            res = compute_cohens_kappa(sample_a, sample_b)
            kappas.append(res["kappa"])
        except (ValueError, ZeroDivisionError):
            continue

    if not kappas:
        return {
            "ci_lower": float("nan"),
            "ci_upper": float("nan"),
            "kappa_mean": float("nan"),
            "kappa_std": float("nan"),
        }

    alpha = 1 - confidence
    lower = np.percentile(kappas, 100 * alpha / 2)
    upper = np.percentile(kappas, 100 * (1 - alpha / 2))

    return {
        "ci_lower": round(float(lower), 4),
        "ci_upper": round(float(upper), 4),
        "kappa_mean": round(float(np.mean(kappas)), 4),
        "kappa_std": round(float(np.std(kappas)), 4),
    }


def compute_agreement_report(
    annotations: pd.DataFrame,
    reviewer_a_id: str,
    reviewer_b_id: str,
    bootstrap_ci: bool = True,
    n_bootstrap: int = 1000,
    adjudications: pd.DataFrame | None = None,
) -> dict[str, Any]:
    """
    Generate an inter-rater reliability report from independent human annotations.

    Requires every input row to carry `source_type='human'` and requires two
    distinct reviewer IDs. Anything else returns `status='pending_human_annotation'`
    with no kappa. Simulated or unprovenanced labels must never produce a value.
    """
    if annotations.empty:
        return {
            "status": "pending_human_annotation",
            "error": "No human annotations recorded yet",
            "n_cases": 0,
        }

    human_df = annotations.copy()
    if "source_type" not in human_df.columns:
        return {
            "status": "pending_human_annotation",
            "error": "Annotations lack source_type; provenance cannot be verified as human",
            "n_cases": 0,
        }
    if not (human_df["source_type"].astype(str) == "human").all():
        return {
            "status": "pending_human_annotation",
            "error": "Input contains non-human rows (simulated or unverified); kappa not computed",
            "n_cases": 0,
        }
    if reviewer_a_id == reviewer_b_id:
        return {
            "status": "pending_human_annotation",
            "error": "Reviewer IDs must be distinct",
            "n_cases": 0,
        }

    a_rows = human_df[human_df["reviewer_id"] == reviewer_a_id].drop_duplicates("divergence_id")
    b_rows = human_df[human_df["reviewer_id"] == reviewer_b_id].drop_duplicates("divergence_id")

    a_labels = a_rows.set_index("divergence_id")["label"]
    b_labels = b_rows.set_index("divergence_id")["label"]
    common_ids = sorted(set(a_labels.index) & set(b_labels.index))

    if not common_ids:
        return {
            "status": "pending_human_annotation",
            "error": "No common divergence IDs between reviewers",
            "reviewer_a_count": len(a_labels),
            "reviewer_b_count": len(b_labels),
            "n_cases": 0,
        }

    labels_a = [str(a_labels[did]) for did in common_ids]
    labels_b = [str(b_labels[did]) for did in common_ids]

    kappa_result = compute_cohens_kappa(labels_a, labels_b)
    kappa_result["status"] = "completed"

    if bootstrap_ci and len(common_ids) >= 10:
        kappa_result["bootstrap_ci"] = compute_kappa_bootstrap_ci(
            labels_a, labels_b, n_iterations=n_bootstrap
        )
    elif len(common_ids) < 10:
        kappa_result["bootstrap_ci_note"] = (
            f"Bootstrap CI not computed: only {len(common_ids)} cases (minimum 10 recommended)"
        )

    disagreements = []
    for i, did in enumerate(common_ids):
        if labels_a[i] != labels_b[i]:
            disagreements.append({
                "divergence_id": did,
                "label_a": labels_a[i],
                "label_b": labels_b[i],
            })
    kappa_result["disagreement_details"] = disagreements

    # Optional category-level Cohen's kappa when reviewers assign taxonomy categories
    if "assigned_category" in human_df.columns:
        a_cats = a_rows.set_index("divergence_id")["assigned_category"].dropna()
        b_cats = b_rows.set_index("divergence_id")["assigned_category"].dropna()
        cat_ids = sorted(set(a_cats.index) & set(b_cats.index))
        cat_ids = [i for i in cat_ids if str(a_cats[i]).strip() and str(b_cats[i]).strip()]
        if cat_ids:
            kappa_result["category_kappa"] = compute_cohens_kappa(
                [str(a_cats[i]) for i in cat_ids],
                [str(b_cats[i]) for i in cat_ids],
            )

    # Adjudication outcomes summary (preserving original reviewer labels)
    if adjudications is not None and not adjudications.empty:
        resolved = build_final_resolved_labels(human_df, adjudications)
        kappa_result["adjudication_summary"] = {
            "total_adjudicated": int((resolved["resolution_method"] == "third_reviewer_adjudication").sum()),
            "pending_adjudication": int((resolved["resolution_method"] == "pending_adjudication").sum()),
            "final_label_distribution": resolved["final_label"].value_counts().to_dict(),
        }
    else:
        kappa_result["adjudication_summary"] = {
            "total_adjudicated": 0,
            "pending_adjudication": len(disagreements),
            "final_label_distribution": {},
        }

    for label, prev in kappa_result["label_prevalence"].items():
        total = prev["reviewer_a_count"] + prev["reviewer_b_count"]
        if total <= 2:
            kappa_result.setdefault("warnings", []).append(
                f"Label '{label}' is rare ({total} occurrences total); kappa may be unstable."
            )

    kappa_result["reviewer_a_id"] = reviewer_a_id
    kappa_result["reviewer_b_id"] = reviewer_b_id
    return kappa_result


def _interpret_kappa(kappa: float) -> str:
    """Interpret kappa value using Landis & Koch (1977) benchmarks."""
    if kappa < 0:
        return "Poor (less than chance agreement)"
    if kappa < 0.21:
        return "Slight agreement"
    if kappa < 0.41:
        return "Fair agreement"
    if kappa < 0.61:
        return "Moderate agreement"
    if kappa < 0.81:
        return "Substantial agreement"
    return "Almost perfect agreement"
