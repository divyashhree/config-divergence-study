"""
Unit and integration tests for ConfigDrift Advanced Platform Features:
- Feature 1: Configuration Drift Detective
- Feature 2: Configuration Time Machine
- Feature 3: Configuration Impact Graph
- Feature 4: AI Research Copilot
"""

import pytest
import pandas as pd
from pathlib import Path

from src.features.drift_detective import (
    assess_drift_risk,
    filter_divergences_for_comparison,
    RISK_CRITICAL,
    RISK_HIGH,
    RISK_OPERATIONAL,
)
from src.features.time_machine import (
    replay_configuration_evolution,
    get_commit_evolution_chain,
)
from src.features.impact_graph import (
    build_impact_graph,
    generate_svg_impact_graph,
    NODE_DIVERGENCE,
    NODE_CONFIG_PATH,
)
from src.features.copilot import ResearchCopilot


# ─────────────────────────────────────────────────────────────────────────────
# Feature 1 Tests: Drift Detective
# ─────────────────────────────────────────────────────────────────────────────

def test_drift_detective_security_risk():
    row = {
        "config_path": "securityContext.runAsNonRoot",
        "category": "security",
        "value_env_a": "false",
        "value_env_b": "true",
        "env_a": "development",
        "env_b": "production",
        "diff_type": "value_changed",
        "resource_kind": "Deployment",
        "resource_name": "podinfo",
        "source_file_a": "charts/podinfo/values.yaml",
        "source_file_b": "charts/podinfo/values-prod.yaml",
        "evidence_level": "L1",
    }
    risk = assess_drift_risk(row)
    assert risk["risk_level"] == RISK_CRITICAL
    assert risk["is_likely_defect"] is True
    assert "security" in risk["category"]
    assert "remediation" in risk["recommended_remediation"].lower() or "verify" in risk["recommended_remediation"].lower()
    assert "root" in risk["why_it_matters"].lower()


def test_drift_detective_scaling_operational_specialization():
    row = {
        "config_path": "hpa.maxReplicas",
        "category": "replica_scaling",
        "value_env_a": "2",
        "value_env_b": "10",
        "env_a": "development",
        "env_b": "production",
        "diff_type": "value_changed",
        "resource_kind": "HorizontalPodAutoscaler",
        "resource_name": "podinfo",
    }
    risk = assess_drift_risk(row)
    assert risk["risk_level"] == RISK_OPERATIONAL
    assert risk["is_likely_defect"] is False
    assert "replica" in risk["why_it_matters"].lower()


def test_drift_detective_resource_limits_missing_in_prod():
    row = {
        "config_path": "resources.limits.memory",
        "category": "resource_limits",
        "value_env_a": "256Mi",
        "value_env_b": "",
        "env_a": "development",
        "env_b": "production",
        "diff_type": "key_missing_in_b",
        "resource_kind": "Deployment",
        "resource_name": "podinfo",
    }
    risk = assess_drift_risk(row)
    assert risk["risk_level"] == RISK_HIGH
    assert risk["is_likely_defect"] is True
    assert "oom" in risk["potential_consequences"].lower() or "memory" in risk["potential_consequences"].lower()


def test_drift_detective_filtering():
    df = pd.DataFrame([
        {"repo_id": "r1", "snapshot_id": "s1", "env_pair": "dev::prod", "category": "security"},
        {"repo_id": "r1", "snapshot_id": "s1", "env_pair": "dev::staging", "category": "replica_scaling"},
        {"repo_id": "r1", "snapshot_id": "s2", "env_pair": "dev::prod", "category": "persistence"},
    ])
    res = filter_divergences_for_comparison(df, repo_id="r1", snapshot_id="s1", env_a="dev", env_b="prod")
    assert len(res) == 1
    assert res.iloc[0]["category"] == "security"


# ─────────────────────────────────────────────────────────────────────────────
# Feature 2 Tests: Time Machine
# ─────────────────────────────────────────────────────────────────────────────

def test_time_machine_evolution_replay():
    snaps = pd.DataFrame([
        {"snapshot_id": "s1", "commit_date": "2024-07-01T00:00:00Z", "snapshot_month": "2024-07"},
        {"snapshot_id": "s2", "commit_date": "2024-08-01T00:00:00Z", "snapshot_month": "2024-08"},
    ])
    divs = pd.DataFrame([
        # Persistent
        {"snapshot_id": "s1", "config_path": "hpa.cpu", "env_pair": "dev::prod", "resource_kind": "HPA", "resource_name": "p", "value_env_a": "90", "value_env_b": "95", "diff_type": "value_changed"},
        {"snapshot_id": "s2", "config_path": "hpa.cpu", "env_pair": "dev::prod", "resource_kind": "HPA", "resource_name": "p", "value_env_a": "90", "value_env_b": "95", "diff_type": "value_changed"},
        # Resolved
        {"snapshot_id": "s1", "config_path": "old.flag", "env_pair": "dev::prod", "resource_kind": "Deploy", "resource_name": "p", "value_env_a": "a", "value_env_b": "b", "diff_type": "value_changed"},
        # Newly introduced
        {"snapshot_id": "s2", "config_path": "new.redis", "env_pair": "dev::prod", "resource_kind": "Deploy", "resource_name": "p", "value_env_a": "x", "value_env_b": "y", "diff_type": "value_changed"},
    ])

    replay = replay_configuration_evolution(divs, snaps, "s1", "s2")
    assert replay["status"] == "success"
    assert replay["summary"]["persistent"] == 1
    assert replay["summary"]["resolved"] == 1
    assert replay["summary"]["new"] == 1
    assert replay["elapsed_days"] == 31


def test_time_machine_commit_chain():
    snaps = pd.DataFrame([
        {"commit_sha": "abc123456789", "commit_date": "2024-07-12T00:00:00Z", "snapshot_month": "2024-07", "environments": "dev|prod", "config_paths": "values.yaml"}
    ])
    maint = pd.DataFrame([
        {"source_id": "def987654321", "event_date": "2024-07-15T00:00:00Z", "title": "Fix memory limit", "category": "corrective", "signals_used": "diff"}
    ])

    chain = get_commit_evolution_chain(snaps, maint)
    assert len(chain) == 2
    assert chain[0]["type"] == "snapshot_anchor"
    assert chain[1]["type"] == "maintenance_commit"
    assert chain[0]["commit_sha"] == "abc123456789"[:12]


# ─────────────────────────────────────────────────────────────────────────────
# Feature 3 Tests: Impact Graph
# ─────────────────────────────────────────────────────────────────────────────

def test_impact_graph_construction():
    divs = pd.DataFrame([
        {
            "divergence_id": "div-001-uuid",
            "config_path": "securityContext.privileged",
            "env_pair": "dev::prod",
            "env_a": "dev",
            "env_b": "prod",
            "category": "security",
            "resource_kind": "Deployment",
            "resource_name": "podinfo",
            "source_file_a": "charts/podinfo/values.yaml",
            "source_file_b": "charts/podinfo/values-prod.yaml",
        }
    ])
    maint = pd.DataFrame([
        {"event_id": "ev-001", "source_id": "commit1", "event_date": "2024-08-01", "category": "corrective"}
    ])
    linkage = pd.DataFrame([
        {
            "divergence_id": "div-001-uuid",
            "linked_event_ids": "ev-001",
            "linked_event_count": 1,
            "linkage_confidence": "high",
        }
    ])

    graph = build_impact_graph(divs, maint, linkage, selected_divergence_id="div-001-uuid")
    assert graph["summary"]["total_nodes"] > 0
    assert graph["summary"]["total_edges"] > 0
    assert any(n["type"] == NODE_DIVERGENCE for n in graph["nodes"])
    assert any(n["type"] == NODE_CONFIG_PATH for n in graph["nodes"])
    assert len(graph["selected_subgraph"]) > 0

    svg = generate_svg_impact_graph(graph, width=800, height=400)
    assert "<svg" in svg
    assert "</svg>" in svg
    assert "<circle" in svg
    assert "<line" in svg


# ─────────────────────────────────────────────────────────────────────────────
# Feature 4 Tests: AI Research Copilot
# ─────────────────────────────────────────────────────────────────────────────

def test_copilot_staging_vs_production():
    divs = pd.DataFrame([
        {"config_path": "p1", "env_pair": "staging::production", "category": "security", "diff_type": "key_missing"}
    ])
    copilot = ResearchCopilot(df_divergences=divs)
    res = copilot.query("Why does production differ from staging?")
    assert "staging" in res["answer_markdown"].lower()
    assert "production" in res["answer_markdown"].lower()
    assert len(res["evidence_sources"]) > 0


def test_copilot_persistence_guardrail():
    copilot = ResearchCopilot()
    res = copilot.query("Which configurations have remained persistent?")
    assert "163 out of 164" in res["answer_markdown"] or "persistence" in res["answer_markdown"].lower()
    # Must enforce guardrail that persistence != intentionality
    assert "intentionality" in res["answer_markdown"].lower() or "guardrail" in res["answer_markdown"].lower()


def test_copilot_causality_and_limitations():
    copilot = ResearchCopilot()
    res_causal = copilot.query("Is divergence causally linked to bug fixes?")
    assert "not supported" in res_causal["answer_markdown"].lower() or "not statistically significant" in res_causal["answer_markdown"].lower()

    res_lim = copilot.query("What are the limitations of this result?")
    assert "cluster" in res_lim["answer_markdown"].lower()
    assert "survival" in res_lim["answer_markdown"].lower()
