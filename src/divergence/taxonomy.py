"""
Unified divergence taxonomy & L0-L3 evidence classification definitions.

Provides:
1. Path-based category classifier (`classify_path`) preserving backward-compatible
   domain categories (`replica_scaling`, `resource_limits`, etc.).
2. Canonical 12-category research taxonomy (`RESEARCH_TAXONOMY`) consistent across
   detection, classification, annotation, statistical analysis, dashboard, and docs.
3. Explicit L0-L3 evidence ladder definitions (`EVIDENCE_LEVELS`).
"""
import fnmatch
import re
from typing import Any

from src.utils.logging_config import get_logger

logger = get_logger("taxonomy")


# Path-level domain taxonomy (kept backward compatible for `classify_path`)
DEFAULT_TAXONOMY: dict[str, dict[str, Any]] = {
    "replica_scaling": {
        "patterns": [
            "replicaCount", "replicas",
            "autoscaling.*", "hpa.*",
            "*.replicaCount", "*.replicas",
            "*.autoscaling.*", "*.hpa.*",
            "*minReplicas*", "*maxReplicas*",
            "spec.replicas",
        ],
        "description": "Replica count and autoscaling configuration",
        "typically_env_specific": True,
        "research_category": "scaling",
        "rationale": "Production typically runs more replicas than dev/staging",
    },
    "resource_limits": {
        "patterns": [
            "resources.*", "*.resources.*",
            "*requests.cpu*", "*requests.memory*",
            "*limits.cpu*", "*limits.memory*",
        ],
        "description": "CPU and memory requests/limits",
        "typically_env_specific": True,
        "research_category": "resources",
        "rationale": "Resource allocation typically varies by environment",
    },
    "image_version": {
        "patterns": [
            "image.*", "*.image.*",
            "*imageTag*", "*imageRepository*",
            "*.tag", "*.repository", "*.image",
        ],
        "description": "Container image repository, tag, or pull policy",
        "typically_env_specific": True,
        "research_category": "image_version",
        "rationale": "Environments may deploy different versions",
    },
    "health_check": {
        "patterns": [
            "*Probe*", "*probe*",
            "livenessProbe.*", "readinessProbe.*", "startupProbe.*",
            "*.livenessProbe.*", "*.readinessProbe.*", "*.startupProbe.*",
        ],
        "description": "Health check and probe configuration",
        "typically_env_specific": False,
        "research_category": "health_checks",
        "rationale": "Probes usually should be consistent; differences warrant review",
    },
    "env_variable": {
        "patterns": [
            "env", "env.*", "env[*",
            "envFrom.*", "extraEnv.*", "extraEnvVars.*",
            "*.env", "*.env.*", "*.env[*",
            "*.extraEnv.*", "*.extraEnvVars.*",
        ],
        "description": "Environment variables and config injection",
        "typically_env_specific": True,
        "research_category": "env_feature_flags",
        "rationale": "Env vars often contain environment-specific settings",
    },
    "security": {
        "patterns": [
            "*security*", "*tls*", "*ssl*",
            "*rbac*", "*serviceAccount*",
            "*networkPolicy*", "*podSecurityPolicy*",
            "*securityContext*", "*secret*",
        ],
        "description": "Security, TLS, RBAC, network policy",
        "typically_env_specific": False,
        "research_category": "security",
        "rationale": "Security configuration should generally be consistent or stricter in prod",
    },
    "networking": {
        "patterns": [
            "service.*", "service",
            "ingress.hosts*", "ingress.tls*", "ingress.className*",
            "ingress.annotations*", "ingress.ingressClassName*",
            "*port*", "*host*", "*domain*", "*endpoint*", "*url*",
            "*.service.*", "*.ingress.hosts*", "*.ingress.tls*",
        ],
        "description": "Service, ingress, endpoints, and networking configuration",
        "typically_env_specific": True,
        "research_category": "networking",
        "rationale": "Hosts, domains, and service exposure vary by environment",
    },
    "feature_flag": {
        "patterns": [
            "*.enabled", "enabled",
            "*.enable", "enable",
        ],
        "description": "Feature toggles and component enablement",
        "typically_env_specific": True,
        "research_category": "env_feature_flags",
        "rationale": "Features may be selectively enabled per environment",
    },
    "persistence": {
        "patterns": [
            "persistence.*", "*storage*",
            "*pvc*", "*volume*",
            "*.persistence.*",
        ],
        "description": "Storage and persistence configuration",
        "typically_env_specific": True,
        "research_category": "resources",
        "rationale": "Storage classes and sizes often differ by environment",
    },
}

# Canonical 12-category research taxonomy (plus 'unknown' fallback)
RESEARCH_TAXONOMY: dict[str, dict[str, Any]] = {
    "scaling": {
        "description": "Replica counts, HPA min/max, scaling thresholds",
        "typically_env_specific": True,
    },
    "resources": {
        "description": "CPU/memory requests/limits and storage sizing",
        "typically_env_specific": True,
    },
    "endpoints_hosts": {
        "description": "Hostnames, ingress domains, URLs, and service endpoints",
        "typically_env_specific": True,
    },
    "image_version": {
        "description": "Container image repositories, tags, digests, pull policies",
        "typically_env_specific": True,
    },
    "health_checks": {
        "description": "Liveness, readiness, and startup probes",
        "typically_env_specific": False,
    },
    "env_feature_flags": {
        "description": "Environment variables, config injection, and feature flags",
        "typically_env_specific": True,
    },
    "security": {
        "description": "SecurityContext, TLS, RBAC, ServiceAccount, NetworkPolicy, secrets",
        "typically_env_specific": False,
    },
    "networking": {
        "description": "Service types, ports, ingress classes, and network topology",
        "typically_env_specific": True,
    },
    "structural_differences": {
        "description": "Resource-level additions/deletions or YAML type/shape mismatches",
        "typically_env_specific": False,
    },
    "missing_extra_keys": {
        "description": "Configuration keys present in one environment and absent in another",
        "typically_env_specific": False,
    },
    "default_override": {
        "description": "Divergence driven by one environment inheriting chart defaults while another overrides",
        "typically_env_specific": None,
    },
    "copy_paste_inconsistency": {
        "description": "Cross-environment token leakage or near-duplicate key inconsistency",
        "typically_env_specific": False,
    },
    "unknown": {
        "description": "Differences not matching any defined taxonomy category",
        "typically_env_specific": None,
    },
}

EVIDENCE_LEVELS: dict[str, dict[str, str]] = {
    "L0": {
        "name": "Raw Structural Difference",
        "definition": "Automatically detected semantic difference between effective environment configurations.",
        "criteria": "Semantic diff engine flags differing value, type, nullity, or missing key/resource.",
        "evidence_source": "Rendered manifests or merged Helm/Kustomize configurations.",
        "limitations": "Captures raw difference only; makes no claim about developer intent or defect status.",
        "confidence_interpretation": "High observational certainty that configs differ; zero causal or intent certainty.",
    },
    "L1": {
        "name": "Suspicious (Heuristic Signal)",
        "definition": "Difference exhibiting automated risk heuristics associated with accidental drift.",
        "criteria": (
            "Matches at least one explainable heuristic: cross-environment token leakage, "
            "type mismatch, near-duplicate key, odd-one-out key, stale default override, "
            "or weakened production security/probe setting."
        ),
        "evidence_source": "Deterministic static heuristics over config values, keys, and provenance.",
        "limitations": "Heuristics are signals, not proof of accidental error; require human review.",
        "confidence_interpretation": "Elevated suspicion for prioritization; never treated as confirmed accidental.",
    },
    "L2": {
        "name": "Human-Annotated Classification",
        "definition": "Independent classification assigned by trained human reviewers (with adjudication).",
        "criteria": "Two independent reviewers assign label (intentional/accidental/suspicious/undetermined) with rationale.",
        "evidence_source": "Manual inspection of config context, chart docs, and prior/contemporary commits.",
        "limitations": "Subject to human judgment and context availability; quantified via Cohen's kappa.",
        "confidence_interpretation": "Primary ground-truth classification for RQ2 and predictor construction.",
    },
    "L3": {
        "name": "Historically Corroborated Accidental",
        "definition": "Divergence later corroborated by corrective maintenance (fix/sync/revert) on the same path/resource.",
        "criteria": "Subsequent corrective/sync/revert commit or PR/issue explicitly resolves or references the diverged path.",
        "evidence_source": "Post-snapshot Git commits, diffs, PRs, and issue links (STRICTLY EXCLUDED from RQ3 predictors).",
        "limitations": "Future-looking validation signal; MUST NOT leak into RQ3 predictors.",
        "confidence_interpretation": "Strongest observational evidence of accidental drift, still non-causal.",
    },
}


def _strip_array_indices(path: str) -> str:
    return re.sub(r"\[[^\]]+\]", "", path)


def _match_config_path(path: str, pattern: str) -> bool:
    clean_path = _strip_array_indices(path)
    clean_pattern = _strip_array_indices(pattern)
    if fnmatch.fnmatch(clean_path, clean_pattern):
        return True
    return fnmatch.fnmatch(clean_path.lower(), clean_pattern.lower())


def classify_path(
    path: str,
    taxonomy: dict[str, dict[str, Any]] | None = None,
) -> str:
    """Classify a configuration path into the path-level domain taxonomy."""
    if taxonomy is None:
        taxonomy = DEFAULT_TAXONOMY
    for category, definition in taxonomy.items():
        for pattern in definition.get("patterns", []):
            if _match_config_path(path, pattern):
                return category
    return "unknown"


def classify_research_category(
    path: str,
    diff_type: str,
    path_category: str,
    is_from_default: bool = False,
    heuristic_flags: list[str] | None = None,
) -> str:
    """
    Map a divergence record into the unified 12-category canonical research taxonomy.
    """
    flags = set(heuristic_flags or [])
    p_low = path.lower()

    if "cross_env_token" in flags or "near_duplicate_key" in flags:
        return "copy_paste_inconsistency"

    if diff_type == "type_changed" or p_low.startswith("resource:"):
        return "structural_differences"

    if path_category == "networking" and any(k in p_low for k in ("host", "domain", "endpoint", "url", "addr")):
        return "endpoints_hosts"

    if path_category in DEFAULT_TAXONOMY:
        mapped = DEFAULT_TAXONOMY[path_category]["research_category"]
        if diff_type in ("key_missing_in_a", "key_missing_in_b") and path_category == "unknown":
            return "missing_extra_keys"
        return mapped

    if diff_type in ("key_missing_in_a", "key_missing_in_b"):
        return "missing_extra_keys"

    if is_from_default:
        return "default_override"

    return "unknown"


def get_category_info(
    category: str,
    taxonomy: dict[str, dict[str, Any]] | None = None,
) -> dict[str, Any]:
    """Get metadata for either a path-level category or a canonical research category."""
    if taxonomy is None:
        if category in DEFAULT_TAXONOMY:
            return DEFAULT_TAXONOMY[category]
        if category in RESEARCH_TAXONOMY:
            return RESEARCH_TAXONOMY[category]
        return {
            "description": "Unknown category",
            "typically_env_specific": None,
            "rationale": "No matching taxonomy entry",
        }
    return taxonomy.get(category, {
        "description": "Unknown category",
        "typically_env_specific": None,
        "rationale": "No matching taxonomy entry",
    })


def is_typically_env_specific(
    category: str,
    taxonomy: dict[str, dict[str, Any]] | None = None,
) -> bool | None:
    """Return whether differences in `category` are typically intentional per environment."""
    return get_category_info(category, taxonomy).get("typically_env_specific")


def get_all_categories(taxonomy: dict[str, dict[str, Any]] | None = None) -> list[str]:
    """List all path-level categories including 'unknown'."""
    if taxonomy is None:
        taxonomy = DEFAULT_TAXONOMY
    return sorted(taxonomy.keys()) + ["unknown"]


def get_all_research_categories() -> list[str]:
    """List all canonical 12-category research taxonomy names plus 'unknown'."""
    return list(RESEARCH_TAXONOMY.keys())
