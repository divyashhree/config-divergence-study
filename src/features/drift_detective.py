"""
ConfigDrift — Feature 1: Configuration Drift Detective

Provides interactive environment comparison and explainable risk assessment
based on Kubernetes and cloud-native configuration attributes.
"""

from typing import Any
import pandas as pd


# Risk Levels
RISK_CRITICAL = "CRITICAL"
RISK_HIGH = "HIGH"
RISK_MEDIUM = "MEDIUM"
RISK_LOW = "LOW"
RISK_OPERATIONAL = "OPERATIONAL_SPECIALIZATION"

# Known risk patterns and rules
SECURITY_SENSITIVE_PATHS = {
    "securityContext", "podSecurityContext", "runAsNonRoot", "runAsUser",
    "privileged", "allowPrivilegeEscalation", "readOnlyRootFilesystem",
    "capabilities.drop", "capabilities.add", "serviceAccountName",
    "automountServiceAccountToken", "seccompProfile",
}

RESOURCE_PATHS = {
    "resources.limits.cpu", "resources.limits.memory",
    "resources.requests.cpu", "resources.requests.memory",
}

SCALING_PATHS = {
    "replicaCount", "replicas", "hpa.enabled", "hpa.minReplicas",
    "hpa.maxReplicas", "hpa.cpu", "hpa.memory",
}

NETWORKING_PATHS = {
    "ingress.enabled", "ingress.hosts", "ingress.tls", "service.type",
    "service.port", "gateway", "grpcRoute", "httpRoute",
}

IMAGE_PATHS = {
    "image.tag", "image.repository", "imagePullPolicy", "appVersion", "version",
}


def filter_divergences_for_comparison(
    df: pd.DataFrame,
    repo_id: str | None = None,
    snapshot_id: str | None = None,
    env_a: str | None = None,
    env_b: str | None = None,
    category: str | None = None,
) -> pd.DataFrame:
    """Filter divergences DataFrame for a specific environment comparison."""
    if df.empty:
        return pd.DataFrame()

    sub = df.copy()
    if repo_id and "repo_id" in sub.columns:
        sub = sub[sub["repo_id"] == repo_id]

    if snapshot_id and "snapshot_id" in sub.columns:
        sub = sub[sub["snapshot_id"] == snapshot_id]

    if env_a and env_b and "env_pair" in sub.columns:
        pair1 = f"{env_a}::{env_b}"
        pair2 = f"{env_b}::{env_a}"
        sub = sub[sub["env_pair"].isin([pair1, pair2])]
    elif env_a and "env_a" in sub.columns:
        sub = sub[(sub["env_a"] == env_a) | (sub["env_b"] == env_a)]

    if category and category != "all" and "category" in sub.columns:
        sub = sub[sub["category"] == category]

    return sub


def assess_drift_risk(row: pd.Series | dict[str, Any]) -> dict[str, Any]:
    """
    Perform an explainable risk assessment for a configuration difference.

    Returns structured analysis:
    - risk_level: CRITICAL, HIGH, MEDIUM, LOW, or OPERATIONAL_SPECIALIZATION
    - is_likely_defect: bool (False for expected operational variances like scaling)
    - what_differs: text summary
    - where_differs: resource and file location
    - why_it_matters: technical rationale
    - potential_consequences: operational or security impact
    - recommended_remediation: concrete actionable remediation
    - evidence_tier: L0, L1, L2, L3
    """
    path = str(row.get("config_path", ""))
    cat = str(row.get("category", "unknown"))
    val_a = str(row.get("value_env_a", ""))
    val_b = str(row.get("value_env_b", ""))
    env_a = str(row.get("env_a", "env_a"))
    env_b = str(row.get("env_b", "env_b"))
    diff_type = str(row.get("diff_type", ""))
    res_kind = str(row.get("resource_kind", ""))
    res_name = str(row.get("resource_name", ""))
    src_a = str(row.get("source_file_a", ""))
    src_b = str(row.get("source_file_b", ""))
    evidence_lvl = str(row.get("evidence_level", "L0"))
    flags = str(row.get("heuristic_flags", ""))

    what_differs = f"Path `{path}` ({diff_type}): '{val_a}' in {env_a} vs '{val_b}' in {env_b}"
    where_differs = f"Resource `{res_kind}/{res_name}` (Defined in {src_a} vs {src_b})"

    # Rule 1: Security Context & Privileges
    if cat == "security" or any(s.lower() in path.lower() for s in SECURITY_SENSITIVE_PATHS):
        if "runAsNonRoot" in path or "privileged" in path:
            return {
                "risk_level": RISK_CRITICAL,
                "is_likely_defect": True,
                "category": "security",
                "what_differs": what_differs,
                "where_differs": where_differs,
                "why_it_matters": "Pod security controls differ across environments. If dev runs with elevated root permissions while prod enforces non-root, containers may fail at deployment or expose prod to container escape.",
                "potential_consequences": "Admission controller rejection in prod, or container breakout vulnerability in dev if compromised.",
                "recommended_remediation": f"Verify if non-root is mandatory. Harmonize `{path}: true` across all environments in base values.",
                "evidence_tier": evidence_lvl,
                "flags": flags,
            }
        return {
            "risk_level": RISK_HIGH,
            "is_likely_defect": True,
            "category": "security",
            "what_differs": what_differs,
            "where_differs": where_differs,
            "why_it_matters": "Security configuration asymmetry (service accounts, read-only filesystems, or capabilities).",
            "potential_consequences": "Inconsistent authorization boundaries or unexpected runtime privilege differences.",
            "recommended_remediation": f"Audit `{path}` against organizational PodSecurityStandards policy.",
            "evidence_tier": evidence_lvl,
            "flags": flags,
        }

    # Rule 2: Resource Limits & Requests
    if cat == "resource_limits" or any(r.lower() in path.lower() for r in RESOURCE_PATHS):
        is_prod = "prod" in env_a.lower() or "prod" in env_b.lower()
        if is_prod and (val_a == "" or val_b == "" or diff_type in ("key_missing_in_a", "key_missing_in_b")):
            return {
                "risk_level": RISK_HIGH,
                "is_likely_defect": True,
                "category": "resource_limits",
                "what_differs": what_differs,
                "where_differs": where_differs,
                "why_it_matters": "Missing resource limit or request in one environment. Pods without memory limits can cause node memory exhaustion (OOM), triggering noisy-neighbor evictions.",
                "potential_consequences": "Unbounded memory consumption leading to node-level Out-Of-Memory (OOM) kills or CPU starvation.",
                "recommended_remediation": f"Define explicit `resources.requests` and `resources.limits` for both CPU and memory in `{src_a}` and `{src_b}`.",
                "evidence_tier": evidence_lvl,
                "flags": flags,
            }
        return {
            "risk_level": RISK_OPERATIONAL,
            "is_likely_defect": False,
            "category": "resource_limits",
            "what_differs": what_differs,
            "where_differs": where_differs,
            "why_it_matters": "Resource allocation sizing varies between environments. This is standard operational practice (prod requires more CPU/RAM than dev).",
            "potential_consequences": "Performance disparity under load; benchmarks in dev will not match prod throughput.",
            "recommended_remediation": "Confirm sizing adheres to capacity planning benchmarks. No immediate fix required.",
            "evidence_tier": evidence_lvl,
            "flags": flags,
        }

    # Rule 3: Scaling & Replicas
    if cat == "replica_scaling" or any(sc.lower() in path.lower() for sc in SCALING_PATHS):
        return {
            "risk_level": RISK_OPERATIONAL,
            "is_likely_defect": False,
            "category": "replica_scaling",
            "what_differs": what_differs,
            "where_differs": where_differs,
            "why_it_matters": "Replica counts and auto-scaling rules differ. Production environments typically require multi-replica HA, while dev runs single replicas.",
            "potential_consequences": "Single point of failure in dev (acceptable); ensure prod has minimum 2 replicas across distinct availability zones.",
            "recommended_remediation": "Verify pod disruption budgets (PDB) and anti-affinity rules accompany higher prod replicas.",
            "evidence_tier": evidence_lvl,
            "flags": flags,
        }

    # Rule 4: Image Tag & Release Drift
    if cat == "image_version" or any(im.lower() in path.lower() for im in IMAGE_PATHS):
        return {
            "risk_level": RISK_HIGH,
            "is_likely_defect": True,
            "category": "image_version",
            "what_differs": what_differs,
            "where_differs": where_differs,
            "why_it_matters": "Container image repository or tag discrepancy between environments. Deploying different image versions can cause schema incompatibilities.",
            "potential_consequences": "Silent functional deviation or testing on an unrepresentative build artifact.",
            "recommended_remediation": "Verify that image tag promotion follows the continuous delivery pipeline from staging to production.",
            "evidence_tier": evidence_lvl,
            "flags": flags,
        }

    # Rule 5: Persistence & Storage
    if cat == "persistence" or "persistence" in path.lower() or "volume" in path.lower() or "storage" in path.lower():
        return {
            "risk_level": RISK_MEDIUM,
            "is_likely_defect": False,
            "category": "persistence",
            "what_differs": what_differs,
            "where_differs": where_differs,
            "why_it_matters": "Storage backends or persistent volumes differ (e.g., ephemeral emptyDir in dev vs cloud SSD PVC in prod).",
            "potential_consequences": "State loss upon pod restart in environments using ephemeral storage; IOPS bottlenecks.",
            "recommended_remediation": "Confirm that databases and stateful caches in production use provisioned storage classes with appropriate backup policies.",
            "evidence_tier": evidence_lvl,
            "flags": flags,
        }

    # Default / Unknown Structural Divergence
    return {
        "risk_level": RISK_LOW if diff_type == "value_changed" else RISK_MEDIUM,
        "is_likely_defect": False,
        "category": cat if cat != "unknown" else "structural_difference",
        "what_differs": what_differs,
        "where_differs": where_differs,
        "why_it_matters": f"Structural configuration discrepancy on key `{path}`. May represent an environment-specific feature flag or optional add-on.",
        "potential_consequences": "Subtle behavioral differences between environments during testing and deployment.",
        "recommended_remediation": f"Inspect why `{path}` is omitted or altered between {env_a} and {env_b}. Document intentionality in Helm values comments.",
        "evidence_tier": evidence_lvl,
        "flags": flags,
    }
