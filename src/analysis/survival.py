"""
Survival analysis for RQ4 and Hypothesis H5.

Implements:
- Kaplan-Meier survival curves (time to divergence resolution)
- Stratified log-rank test (H5: accidental vs intentional resolution time)
- Cox proportional hazards model with proportional hazards assumption diagnostics
"""
from typing import Any

import numpy as np
import pandas as pd

from src.utils.logging_config import get_logger

logger = get_logger("survival")


def run_survival_analysis(lifecycle_df: pd.DataFrame) -> dict[str, Any]:
    """
    Run Kaplan-Meier survival estimation, H5 log-rank comparison, and Cox PH
    regression (with Schoenfeld residual PH checks) on `divergence_lifecycle`.
    """
    if lifecycle_df.empty or len(lifecycle_df) < 2:
        return {
            "status": "not_estimable",
            "reason": "Insufficient longitudinal lifecycle observations (requires >= 2 consecutive snapshots per repo).",
            "n_items": int(len(lifecycle_df)),
        }

    try:
        from lifelines import CoxPHFitter, KaplanMeierFitter
        from lifelines.statistics import logrank_test
    except ImportError:
        return {"status": "error", "error": "lifelines package not installed"}

    df = lifecycle_df.dropna(subset=["duration_days", "event_observed"]).copy()
    df = df[df["duration_days"] > 0]
    if df.empty:
        return {"status": "not_estimable", "reason": "No positive-duration lifecycle records", "n_items": 0}

    kmf = KaplanMeierFitter()
    kmf.fit(durations=df["duration_days"], event_observed=df["event_observed"], label="All Divergences")

    median_surv = float(kmf.median_survival_time_) if np.isfinite(kmf.median_survival_time_) else None
    timeline_points = [
        {"days": float(t), "survival_prob": round(float(s), 4)}
        for t, s in zip(kmf.survival_function_.index, kmf.survival_function_["All Divergences"])
    ]

    result: dict[str, Any] = {
        "status": "estimated",
        "n_items": int(len(df)),
        "n_resolved_events": int(df["event_observed"].sum()),
        "n_censored": int((df["event_observed"] == 0).sum()),
        "median_survival_days": round(median_surv, 2) if median_surv is not None else None,
        "km_curve": timeline_points,
    }

    # Stratified KM by research category or evidence level
    strata_summaries: dict[str, Any] = {}
    for col in ("evidence_level", "human_label"):
        if col in df.columns:
            valid_mask = df[col].astype(str).str.strip() != ""
            non_empty = df[valid_mask]
            if non_empty[col].nunique() >= 2:
                col_summary = {}
                for grp, sub in non_empty.groupby(col):
                    k = KaplanMeierFitter()
                    k.fit(sub["duration_days"], event_observed=sub["event_observed"], label=str(grp))
                    med = float(k.median_survival_time_) if np.isfinite(k.median_survival_time_) else None
                    col_summary[str(grp)] = {
                        "n": int(len(sub)),
                        "n_resolved": int(sub["event_observed"].sum()),
                        "median_survival_days": round(med, 2) if med is not None else None,
                    }
                strata_summaries[col] = col_summary
    result["strata_summaries"] = strata_summaries

    # H5: Accidental divergence is resolved sooner than intentional divergence
    h5: dict[str, Any] = {
        "hypothesis": "H5",
        "statement": "Accidental divergence is resolved sooner than intentional divergence.",
        "null_hypothesis": "Survival distributions of resolution time are equal for accidental and intentional divergences.",
        "alternative_hypothesis": "Time-to-resolution differs (shorter for accidental) between accidental and intentional divergences.",
        "statistical_test": "Log-rank test + Cox proportional hazards model",
    }

    if "human_label" in df.columns:
        labeled = df[df["human_label"].isin(["accidental", "intentional"])].copy()
        acc = labeled[labeled["human_label"] == "accidental"]
        inten = labeled[labeled["human_label"] == "intentional"]
    else:
        labeled = pd.DataFrame()
        acc = pd.DataFrame()
        inten = pd.DataFrame()

    events_count = int(labeled["event_observed"].sum()) if not labeled.empty and "event_observed" in labeled.columns else 0
    if len(acc) < 3 or len(inten) < 3 or events_count < 3:
        h5.update({
            "status": "not_estimable",
            "reason": (
                f"Requires >= 3 human-labeled accidental and >= 3 intentional divergences with >= 3 resolution events "
                f"(observed: accidental={len(acc)}, intentional={len(inten)}, events={events_count})."
            ),
        })
    else:
        lr = logrank_test(
            acc["duration_days"], inten["duration_days"],
            event_observed_A=acc["event_observed"], event_observed_B=inten["event_observed"],
        )
        h5.update({
            "status": "estimated",
            "n_accidental": int(len(acc)),
            "n_intentional": int(len(inten)),
            "logrank_statistic": round(float(lr.test_statistic), 4),
            "logrank_p_value": round(float(lr.p_value), 6),
        })

        # Cox PH if sufficient events & variation
        if len(labeled) >= 10 and int(labeled["event_observed"].sum()) >= 5:
            cox_df = pd.DataFrame({
                "duration_days": labeled["duration_days"].astype(float),
                "event_observed": labeled["event_observed"].astype(int),
                "is_accidental": (labeled["human_label"] == "accidental").astype(int),
            })
            try:
                cph = CoxPHFitter()
                cph.fit(cox_df, duration_col="duration_days", event_col="event_observed")
                hr = float(cph.hazard_ratios_["is_accidental"])
                ci = cph.confidence_intervals_.loc["is_accidental"]
                ph_checks = {}
                try:
                    # Assess proportional hazards assumption using scaled Schoenfeld residuals
                    from lifelines.statistics import proportional_hazard_test
                    pht = proportional_hazard_test(cph, cox_df, time_transform="rank")
                    ph_checks = {
                        "ph_test_p_value": round(float(pht.p_value[0]), 6),
                        "ph_assumption_satisfied": bool(pht.p_value[0] >= 0.05),
                    }
                except Exception as ph_err:
                    ph_checks = {"ph_test_note": str(ph_err)}

                h5["cox_ph"] = {
                    "hazard_ratio_accidental": round(hr, 4),
                    "hr_ci_lower": round(float(np.exp(ci.iloc[0])), 4),
                    "hr_ci_upper": round(float(np.exp(ci.iloc[1])), 4),
                    "p_value": round(float(cph.summary.loc["is_accidental", "p"]), 6),
                    "concordance_index": round(float(cph.concordance_index_), 4),
                    **ph_checks,
                }
            except Exception as e:
                h5["cox_ph_note"] = f"Cox PH could not be estimated: {e}"

    result["H5"] = h5
    return result
