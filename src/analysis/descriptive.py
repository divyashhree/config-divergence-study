"""
Descriptive statistics for RQ1 and H4 hypothesis evaluation.

Generates:
- Category frequencies, proportions, and bootstrap 95% confidence intervals
- Medians, IQRs, and per-repository distributions
- Environment-pair distributions
- H4 test: Staging-production vs development-production accidental/suspicious rate
"""
from typing import Any

import numpy as np
import pandas as pd
from scipy import stats

from src.utils.config import get_section
from src.utils.logging_config import get_logger

logger = get_logger("descriptive")


def _bootstrap_proportion_ci(
    mask: np.ndarray,
    n_iterations: int = 1000,
    seed: int = 42,
) -> tuple[float, float]:
    if len(mask) == 0:
        return (0.0, 0.0)
    rng = np.random.RandomState(seed)
    n = len(mask)
    props = []
    for _ in range(n_iterations):
        idx = rng.randint(0, n, size=n)
        props.append(float(mask[idx].mean()))
    return (
        round(float(np.percentile(props, 2.5)), 4),
        round(float(np.percentile(props, 97.5)), 4),
    )


def _bootstrap_median_ci(
    values: np.ndarray,
    n_iterations: int = 1000,
    seed: int = 42,
) -> tuple[float, float]:
    if len(values) == 0:
        return (0.0, 0.0)
    rng = np.random.RandomState(seed)
    n = len(values)
    meds = []
    for _ in range(n_iterations):
        idx = rng.randint(0, n, size=n)
        meds.append(float(np.median(values[idx])))
    return (
        round(float(np.percentile(meds, 2.5)), 4),
        round(float(np.percentile(meds, 97.5)), 4),
    )


def describe_divergence_distribution(
    divergences: pd.DataFrame,
    bootstrap_iterations: int | None = None,
) -> dict[str, Any]:
    """Compute comprehensive descriptive statistics + bootstrap CIs for RQ1."""
    if divergences.empty:
        return {"n_divergences": 0, "n": 0, "note": "No divergence data available"}

    if bootstrap_iterations is None:
        bootstrap_iterations = int(get_section("analysis").get("bootstrap_iterations", 1000))

    n = len(divergences)
    repos = int(divergences["repo_id"].nunique()) if "repo_id" in divergences.columns else 0

    result: dict[str, Any] = {
        "n_divergences": n,
        "n_repositories": repos,
    }

    if "category" in divergences.columns:
        cat_dist = divergences["category"].value_counts()
        cat_ci = {}
        vals = divergences["category"].to_numpy()
        for cat in cat_dist.index:
            lo, hi = _bootstrap_proportion_ci(vals == cat, n_iterations=bootstrap_iterations)
            cat_ci[str(cat)] = {"ci_lower": lo, "ci_upper": hi}

        result["category_distribution"] = cat_dist.to_dict()
        result["category_proportions"] = (cat_dist / n).round(4).to_dict()
        result["category_bootstrap_ci_95"] = cat_ci
        result["n_categories"] = len(cat_dist)
        result["most_common_category"] = str(cat_dist.index[0])

    if "research_category" in divergences.columns:
        rcat_dist = divergences["research_category"].value_counts()
        result["research_category_distribution"] = rcat_dist.to_dict()
        result["research_category_proportions"] = (rcat_dist / n).round(4).to_dict()

    if "env_pair" in divergences.columns:
        pair_dist = divergences["env_pair"].value_counts()
        result["env_pair_distribution"] = pair_dist.to_dict()
        result["env_pair_proportions"] = (pair_dist / n).round(4).to_dict()

    if "evidence_level" in divergences.columns:
        result["evidence_level_distribution"] = divergences["evidence_level"].value_counts().to_dict()

    if "diff_type" in divergences.columns:
        result["diff_type_distribution"] = divergences["diff_type"].value_counts().to_dict()

    if "confidence" in divergences.columns:
        result["confidence_distribution"] = divergences["confidence"].value_counts().to_dict()

    if "is_from_default" in divergences.columns:
        from_default = int(divergences["is_from_default"].sum())
        result["from_default_count"] = from_default
        result["from_default_proportion"] = round(from_default / n, 4)

    if "repo_id" in divergences.columns:
        per_repo = divergences.groupby("repo_id").agg(
            n_divergences=("divergence_id", "count"),
            n_categories=("category", "nunique"),
        )
        counts_arr = per_repo["n_divergences"].to_numpy(dtype=float)
        q25 = float(np.percentile(counts_arr, 25))
        q75 = float(np.percentile(counts_arr, 75))
        med_lo, med_hi = _bootstrap_median_ci(counts_arr, n_iterations=bootstrap_iterations)
        result["per_repo_summary"] = {
            "mean_divergences": round(float(counts_arr.mean()), 2),
            "median_divergences": round(float(np.median(counts_arr)), 2),
            "median_ci_95": [med_lo, med_hi],
            "iqr_divergences": round(q75 - q25, 2),
            "q25": round(q25, 2),
            "q75": round(q75, 2),
            "std_divergences": round(float(per_repo["n_divergences"].std()), 2) if len(counts_arr) > 1 else 0.0,
            "min_divergences": int(counts_arr.min()),
            "max_divergences": int(counts_arr.max()),
            "mean_categories": round(float(per_repo["n_categories"].mean()), 2),
        }

    return result


def describe_density_distribution(analysis_dataset: pd.DataFrame) -> dict[str, Any]:
    """Descriptive statistics (mean, median, IQR, skewness) across repo-snapshots."""
    if analysis_dataset.empty:
        return {"n_observations": 0, "n": 0}

    result: dict[str, Any] = {"n_observations": len(analysis_dataset)}
    for col in [
        "raw_divergence_density",
        "suspicious_divergence_density",
        "accidental_divergence_density",
        "raw_divergence_count",
        "maintenance_event_count",
        "corrective_event_count",
    ]:
        if col in analysis_dataset.columns:
            series = analysis_dataset[col].dropna()
            if series.empty:
                continue
            q25 = float(series.quantile(0.25))
            q75 = float(series.quantile(0.75))
            result[f"{col}_stats"] = {
                "n": int(len(series)),
                "mean": round(float(series.mean()), 4),
                "median": round(float(series.median()), 4),
                "iqr": round(q75 - q25, 4),
                "std": round(float(series.std()), 4) if len(series) > 1 else 0.0,
                "min": round(float(series.min()), 4),
                "max": round(float(series.max()), 4),
                "q25": round(q25, 4),
                "q75": round(q75, 4),
                "skewness": round(float(series.skew()), 4) if len(series) > 2 else None,
            }
    return result


def generate_summary_table(
    divergences: pd.DataFrame,
    group_by: str = "category",
    bootstrap_iterations: int = 500,
) -> pd.DataFrame:
    """Generate a formatted summary table with counts, proportions, and bootstrap CIs."""
    if divergences.empty or group_by not in divergences.columns:
        return pd.DataFrame()

    df = divergences.copy()
    agg_dict: dict[str, Any] = {"divergence_id": "count"}
    rename_dict = {"divergence_id": "Count"}

    if "confidence" in df.columns:
        df["_high_conf"] = df["confidence"] == "high"
        agg_dict["_high_conf"] = "sum"
        rename_dict["_high_conf"] = "High Confidence"

    if "is_from_default" in df.columns:
        agg_dict["is_from_default"] = "sum"
        rename_dict["is_from_default"] = "From Default"

    table = df.groupby(group_by).agg(agg_dict).rename(columns=rename_dict)
    total = table["Count"].sum()
    table["Proportion"] = (table["Count"] / total).round(4)

    vals = df[group_by].to_numpy()
    ci_lows, ci_highs = [], []
    for key in table.index:
        lo, hi = _bootstrap_proportion_ci(vals == key, n_iterations=bootstrap_iterations)
        ci_lows.append(lo)
        ci_highs.append(hi)
    table["Prop CI95 Low"] = ci_lows
    table["Prop CI95 High"] = ci_highs
    return table.sort_values("Count", ascending=False)


def test_h4_env_pair_accidental_rate(
    divergences: pd.DataFrame,
    resolved_annotations: pd.DataFrame | None = None,
) -> dict[str, Any]:
    """
    Test H4: Non-scaling staging-production divergences are more frequently accidental
    than development-production divergences.

    Uses genuine human labels when available; otherwise clearly marks the test
    `'not_estimable'` pending human annotation (with L1 heuristic exploratory comparison
    reported separately without substituting for human labels).
    """
    base_result: dict[str, Any] = {
        "hypothesis": "H4",
        "statement": "Staging-production divergence on non-scaling keys is more frequently accidental than development-production divergence.",
        "null_hypothesis": "Proportion of accidental divergence on non-scaling keys is equal between staging::production and development::production.",
        "alternative_hypothesis": "Proportion of accidental divergence on non-scaling keys differs (higher in staging::production) vs development::production.",
        "statistical_test": "Fisher's exact test (two-sided, odds ratio)",
    }

    if divergences.empty:
        return {**base_result, "status": "not_estimable", "reason": "No divergence records available"}

    non_scaling = divergences[~divergences["category"].isin(["replica_scaling", "scaling"])].copy()
    stg_mask = non_scaling["env_pair"].astype(str).isin(["staging::production", "production::staging"])
    dev_mask = non_scaling["env_pair"].astype(str).isin(["development::production", "production::development"])

    n_stg = int(stg_mask.sum())
    n_dev = int(dev_mask.sum())

    if resolved_annotations is None or resolved_annotations.empty:
        return {
            **base_result,
            "status": "not_estimable",
            "reason": "Genuine human annotations (L2) are required to classify accidental intent; human annotation is pending.",
            "n_staging_prod_non_scaling": n_stg,
            "n_dev_prod_non_scaling": n_dev,
        }

    lcol = "final_label" if "final_label" in resolved_annotations.columns else "label"
    merged = non_scaling.merge(
        resolved_annotations[["divergence_id", lcol]],
        on="divergence_id",
        how="inner",
    )
    stg_sub = merged[merged["env_pair"].astype(str).isin(["staging::production", "production::staging"])]
    dev_sub = merged[merged["env_pair"].astype(str).isin(["development::production", "production::development"])]

    if len(stg_sub) < 5 or len(dev_sub) < 5:
        return {
            **base_result,
            "status": "not_estimable",
            "reason": f"Insufficient annotated non-scaling pairs (staging::prod={len(stg_sub)}, dev::prod={len(dev_sub)}; minimum 5 each).",
            "n_staging_prod_annotated": int(len(stg_sub)),
            "n_dev_prod_annotated": int(len(dev_sub)),
        }

    stg_acc = int((stg_sub[lcol] == "accidental").sum())
    stg_non = int(len(stg_sub) - stg_acc)
    dev_acc = int((dev_sub[lcol] == "accidental").sum())
    dev_non = int(len(dev_sub) - dev_acc)

    table = [[stg_acc, stg_non], [dev_acc, dev_non]]
    odds_ratio, p_val = stats.fisher_exact(table, alternative="two-sided")

    return {
        **base_result,
        "status": "estimated",
        "n_staging_prod": len(stg_sub),
        "n_dev_prod": len(dev_sub),
        "staging_prod_accidental_rate": round(stg_acc / len(stg_sub), 4),
        "dev_prod_accidental_rate": round(dev_acc / len(dev_sub), 4),
        "odds_ratio": round(float(odds_ratio), 4) if np.isfinite(odds_ratio) else None,
        "p_value": round(float(p_val), 6),
        "contingency_table": table,
        "limitation": "Observational cross-pair comparison; small subgroup counts may reduce power.",
    }
