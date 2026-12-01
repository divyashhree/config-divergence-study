"""
Inferential statistics for RQ3 and hypotheses H1-H3.

Implements:
- Overdispersion diagnostics (variance/mean & Pearson chi2/df)
- Count regression (Poisson / Negative Binomial) with cluster-robust SEs by repo_id
  and log(exposure_days / window_days) offset when applicable
- Automatic non-constant control inclusion + rank verification
- Robustness checks across 30-day, 90-day, and 180-day windows, corrective outcomes,
  and raw count vs density
- Structured hypothesis reporting (H1, H2, H3) without claiming causation
"""
from typing import Any

import numpy as np
import pandas as pd

from src.utils.config import get_section
from src.utils.logging_config import get_logger

logger = get_logger("inferential")


def _filter_valid_controls(df: pd.DataFrame, controls: list[str] | None) -> list[str]:
    """Keep only controls present in `df` with non-zero variance and >=2 distinct values."""
    if not controls:
        return []
    valid = []
    for c in controls:
        if c not in df.columns:
            continue
        series = df[c].dropna()
        if series.nunique() > 1 and float(series.std()) > 1e-12:
            valid.append(c)
    return valid


def test_association(
    dataset: pd.DataFrame,
    predictor: str = "raw_divergence_density",
    outcome: str = "maintenance_event_count",
    controls: list[str] | None = None,
    model_type: str = "auto",
    cluster_col: str | None = "repo_id",
    exposure_col: str | None = "exposure_days",
    window_col: str | None = "observation_window_days",
) -> dict[str, Any]:
    """
    Fit Poisson or Negative Binomial GLM with cluster-robust standard errors
    (when multiple observations per repository exist) and return IRRs + 95% CIs.
    """
    try:
        import statsmodels.api as sm
    except ImportError:
        return {"status": "error", "error": "statsmodels not available"}

    if predictor not in dataset.columns or outcome not in dataset.columns:
        missing = [c for c in (predictor, outcome) if c not in dataset.columns]
        return {"status": "not_estimable", "error": f"Missing columns: {missing}", "n_observations": len(dataset)}

    active_controls = _filter_valid_controls(dataset, controls)
    required_cols = [predictor, outcome] + active_controls
    extra_cols = []
    if cluster_col and cluster_col in dataset.columns:
        extra_cols.append(cluster_col)
    if exposure_col and exposure_col in dataset.columns and window_col and window_col in dataset.columns:
        extra_cols.extend([exposure_col, window_col])

    analysis_df = dataset[required_cols + extra_cols].dropna(subset=required_cols).copy()
    n = len(analysis_df)
    min_obs = int(get_section("analysis").get("min_observations_for_regression", 5))
    if n < max(min_obs, 5):
        return {
            "status": "not_estimable",
            "error": f"Insufficient observations: {n} (minimum {max(min_obs, 5)} required)",
            "n_observations": n,
        }

    # Verify predictor has variation
    if analysis_df[predictor].nunique() <= 1 or float(analysis_df[predictor].std()) <= 1e-12:
        return {
            "status": "not_estimable",
            "error": f"Predictor '{predictor}' has zero variance across {n} observations",
            "n_observations": n,
        }

    y = analysis_df[outcome].astype(float)
    X_cols = [predictor] + active_controls
    X = analysis_df[X_cols].astype(float)
    X = sm.add_constant(X, has_constant="add")

    # Ensure full column rank to avoid singular Hessian
    if np.linalg.matrix_rank(X.to_numpy()) < X.shape[1]:
        X = sm.add_constant(analysis_df[[predictor]].astype(float), has_constant="add")
        active_controls = []

    mean_y = float(y.mean())
    var_y = float(y.var()) if len(y) > 1 else 0.0
    overdispersion_ratio = var_y / max(mean_y, 1e-10)

    if model_type == "auto":
        model_type = "negbin" if overdispersion_ratio > 1.5 and mean_y > 0 else "poisson"

    offset = None
    if (
        exposure_col
        and window_col
        and exposure_col in analysis_df.columns
        and window_col in analysis_df.columns
    ):
        exp_ratio = (analysis_df[exposure_col].astype(float) / analysis_df[window_col].astype(float)).clip(lower=1e-4)
        if exp_ratio.nunique() > 1:
            offset = np.log(exp_ratio)

    fit_kwargs: dict[str, Any] = {"maxiter": 200, "disp": False}
    n_clusters = 0
    used_cluster_se = False
    if cluster_col and cluster_col in analysis_df.columns:
        groups = analysis_df[cluster_col].astype(str)
        n_clusters = int(groups.nunique())
        if n_clusters >= 2 and n_clusters < n:
            fit_kwargs["cov_type"] = "cluster"
            fit_kwargs["cov_kwds"] = {"groups": groups}
            used_cluster_se = True

    try:
        if model_type == "negbin":
            # Estimate auxiliary alpha via Poisson Pearson residual dispersion or default 1.0
            pois_pre = sm.GLM(y, X, family=sm.families.Poisson(), offset=offset).fit()
            pearson_disp = float(pois_pre.pearson_chi2 / max(pois_pre.df_resid, 1))
            alpha_est = max(min((pearson_disp - 1.0) / max(mean_y, 0.1), 5.0), 0.05)
            model = sm.GLM(y, X, family=sm.families.NegativeBinomial(alpha=alpha_est), offset=offset)
            fit_result = model.fit(**fit_kwargs)
        else:
            model = sm.GLM(y, X, family=sm.families.Poisson(), offset=offset)
            fit_result = model.fit(**fit_kwargs)
    except Exception as e:
        return {
            "status": "not_estimable",
            "error": f"Model fitting failed: {e}",
            "n_observations": n,
            "model_type": model_type,
        }

    pearson_dispersion = float(fit_result.pearson_chi2 / max(fit_result.df_resid, 1))
    conf_int_df = fit_result.conf_int()
    coefficients: dict[str, dict[str, Any]] = {}

    for name, coef, se, pval in zip(
        fit_result.params.index,
        fit_result.params.values,
        fit_result.bse.values,
        fit_result.pvalues.values,
    ):
        ci_lo, ci_hi = float(conf_int_df.loc[name, 0]), float(conf_int_df.loc[name, 1])
        # Clip exp inputs to avoid overflow in degenerate small samples
        irr_c = float(np.exp(np.clip(coef, -20, 20)))
        irr_l = float(np.exp(np.clip(ci_lo, -20, 20)))
        irr_u = float(np.exp(np.clip(ci_hi, -20, 20)))
        coefficients[name] = {
            "coefficient": round(float(coef), 4),
            "std_error": round(float(se), 4),
            "p_value": round(float(pval), 6),
            "ci_lower": round(ci_lo, 4),
            "ci_upper": round(ci_hi, 4),
            "irr": round(irr_c, 4),
            "irr_ci_lower": round(irr_l, 4),
            "irr_ci_upper": round(irr_u, 4),
        }

    return {
        "status": "estimated",
        "model_type": model_type,
        "covariance_type": "cluster_robust" if used_cluster_se else "non_robust",
        "n_clusters": n_clusters,
        "n_observations": n,
        "predictor": predictor,
        "outcome": outcome,
        "controls": active_controls,
        "coefficients": coefficients,
        "aic": round(float(fit_result.aic), 2),
        "bic": round(float(fit_result.bic_llf), 2) if hasattr(fit_result, "bic_llf") else None,
        "log_likelihood": round(float(fit_result.llf), 2),
        "overdispersion_ratio": round(overdispersion_ratio, 4),
        "pearson_dispersion": round(pearson_dispersion, 4),
        "mean_outcome": round(mean_y, 4),
        "var_outcome": round(var_y, 4),
        "converged": bool(getattr(fit_result, "converged", True)),
        "interpretation": _interpret_result(
            coefficients.get(predictor, {}), predictor, outcome, model_type
        ),
    }


def run_robustness_checks(
    dataset: pd.DataFrame,
    predictor: str = "raw_divergence_density",
    outcome: str = "maintenance_event_count",
    controls: list[str] | None = None,
    alternative_windows: list[int] | None = None,
    window_datasets: dict[int, pd.DataFrame] | None = None,
) -> list[dict[str, Any]]:
    """
    Run sensitivity/robustness checks across specifications and observation windows (30, 90, 180d).
    """
    checks: list[dict[str, Any]] = []

    base = test_association(dataset, predictor, outcome, controls)
    base["check_name"] = "base_model"
    checks.append(base)

    if controls:
        no_ctrl = test_association(dataset, predictor, outcome, controls=None)
        no_ctrl["check_name"] = "no_controls"
        checks.append(no_ctrl)

    if "corrective_event_count" in dataset.columns:
        corr = test_association(dataset, predictor, "corrective_event_count", controls)
        corr["check_name"] = "corrective_outcome_only"
        checks.append(corr)

    if "maintenance_event_count" in dataset.columns and len(dataset) >= 10:
        threshold = dataset["maintenance_event_count"].quantile(0.9)
        filtered = dataset[dataset["maintenance_event_count"] <= threshold]
        if len(filtered) >= 5:
            ex = test_association(filtered, predictor, outcome, controls)
            ex["check_name"] = "exclude_high_activity"
            ex["n_excluded"] = len(dataset) - len(filtered)
            checks.append(ex)

    if "raw_divergence_count" in dataset.columns and predictor != "raw_divergence_count":
        rc = test_association(dataset, "raw_divergence_count", outcome, controls)
        rc["check_name"] = "raw_count_predictor"
        checks.append(rc)

    if window_datasets:
        target_windows = alternative_windows or sorted(window_datasets.keys())
        for w in target_windows:
            wdf = window_datasets.get(w)
            if wdf is not None and not wdf.empty:
                wres = test_association(wdf, predictor, outcome, controls)
                wres["check_name"] = f"window_{w}d"
                wres["window_days"] = w
                checks.append(wres)

    logger.info(f"Completed {len(checks)} robustness checks")
    return checks


def evaluate_rq3_hypotheses(
    analysis_dataset: pd.DataFrame,
    controls: list[str] | None = None,
) -> dict[str, dict[str, Any]]:
    """
    Formally test H1, H2, and H3 using genuine human-labeled accidental density
    (when available) and clearly report non-estimable hypotheses without fabricating data.
    """
    default_controls = controls or [
        "baseline_maintenance_rate",
        "repo_age_days",
        "repo_stars",
        "repo_contributors",
        "num_environments",
        "total_comparable_paths",
    ]
    results: dict[str, dict[str, Any]] = {}

    # H1: Higher accidental-divergence density -> more subsequent fix episodes
    h1_base = {
        "hypothesis": "H1",
        "statement": "Higher accidental-divergence density is associated with more subsequent configuration fix episodes.",
        "null_hypothesis": "IRR = 1.0 for accidental_divergence_density predicting corrective_event_count.",
        "alternative_hypothesis": "IRR != 1.0 (expected > 1.0) for accidental_divergence_density.",
        "variables": {"predictor": "accidental_divergence_density", "outcome": "corrective_event_count", "controls": default_controls},
    }
    has_acc = (
        not analysis_dataset.empty
        and "accidental_divergence_density" in analysis_dataset.columns
        and analysis_dataset["accidental_divergence_density"].notna().sum() >= 5
    )
    if has_acc:
        fit = test_association(analysis_dataset, "accidental_divergence_density", "corrective_event_count", default_controls)
        h1_base.update(fit)
    else:
        h1_base.update({
            "status": "not_estimable",
            "reason": "Human-annotated accidental_divergence_density requires >= 5 annotated repository-month observations.",
            "n_observations": int(len(analysis_dataset)),
        })
    results["H1"] = h1_base

    # H2: Increasing accidental divergence predicts higher subsequent fix rate
    h2_base = {
        "hypothesis": "H2",
        "statement": "Increasing accidental divergence (delta from prior snapshot) predicts a higher subsequent fix rate.",
        "null_hypothesis": "IRR = 1.0 for delta_accidental_density predicting corrective_event_count.",
        "alternative_hypothesis": "IRR > 1.0 for delta_accidental_density.",
        "variables": {"predictor": "delta_accidental_density", "outcome": "corrective_event_count", "controls": default_controls},
    }
    has_delta = (
        not analysis_dataset.empty
        and "delta_accidental_density" in analysis_dataset.columns
        and analysis_dataset["delta_accidental_density"].notna().sum() >= 5
    )
    if has_delta:
        fit = test_association(analysis_dataset, "delta_accidental_density", "corrective_event_count", default_controls)
        h2_base.update(fit)
    else:
        h2_base.update({
            "status": "not_estimable",
            "reason": "Requires >= 5 annotated sequential monthly deltas (delta_accidental_density).",
            "n_observations": int(len(analysis_dataset)),
        })
    results["H2"] = h2_base

    # H3: Association varies by divergence category
    h3_base = {
        "hypothesis": "H3",
        "statement": "The association between divergence and subsequent fix episodes varies across divergence taxonomy categories.",
        "null_hypothesis": "Category-specific IRRs do not differ across divergence categories.",
        "alternative_hypothesis": "At least one category-specific divergence count exhibits a distinct IRR.",
    }
    cat_cols = [c for c in analysis_dataset.columns if c.startswith("div_count_")] if not analysis_dataset.empty else []
    cat_results: dict[str, Any] = {}
    for col in cat_cols:
        if analysis_dataset[col].nunique() > 1 and len(analysis_dataset) >= 5:
            cat_results[col] = test_association(analysis_dataset, col, "corrective_event_count", default_controls)
    if cat_results and any(v.get("status") == "estimated" for v in cat_results.values()):
        h3_base.update({"status": "estimated", "category_models": cat_results, "n_observations": len(analysis_dataset)})
    else:
        h3_base.update({
            "status": "not_estimable",
            "reason": "Insufficient multi-repository longitudinal variance across category counts for category-stratified count regression.",
            "n_observations": int(len(analysis_dataset)),
        })
    results["H3"] = h3_base

    return results


def _interpret_result(
    coef_info: dict, predictor: str, outcome: str, model_type: str,
) -> str:
    if not coef_info:
        return "Model did not produce a coefficient for the predictor."
    p = coef_info.get("p_value", 1.0)
    irr = coef_info.get("irr", 1.0)
    irr_lo = coef_info.get("irr_ci_lower", 0)
    irr_hi = coef_info.get("irr_ci_upper", 0)
    sig = f"statistically significant (p = {p:.4f})" if p < 0.05 else f"not statistically significant (p = {p:.4f})"
    direction = "positively" if irr > 1 else "negatively" if irr < 1 else "not"
    return (
        f"The {model_type} model indicates a {sig} {direction} association between "
        f"{predictor} and {outcome}. IRR = {irr:.3f} (95% CI: {irr_lo:.3f}–{irr_hi:.3f}). "
        f"This is an observational association, not evidence of causality."
    )
