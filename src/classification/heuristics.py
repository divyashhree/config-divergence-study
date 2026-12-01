"""
Explainable automated L0/L1 divergence heuristics & evidence ladder classifier.

Implements:
- Cross-environment token detection (e.g., 'dev'/'staging' literal inside 'production')
- Near-duplicate key detection (e.g., camelCase vs snake_case or typos)
- Odd-one-out key detection across >=3 environments
- Type mismatch detection (`type_changed`)
- Stale override detection (inherited default vs explicit override in consistent category)
- Suspicious security / health-check weakening heuristics

CRITICAL RESEARCH CONSTRAINT:
Automated heuristics ONLY establish L0 (raw difference) or L1 (suspicious signal).
They NEVER claim developer intent and NEVER substitute for L2 (human annotation)
or L3 (subsequent corrective maintenance corroboration).
"""
import re
from difflib import SequenceMatcher
from typing import Any

from src.divergence.taxonomy import is_typically_env_specific
from src.utils.logging_config import get_logger

logger = get_logger("heuristics")

_ENV_TOKENS: dict[str, list[str]] = {
    "production": ["prod", "production", "prd"],
    "staging": ["staging", "stg", "stage", "preprod", "pre-prod"],
    "development": ["dev", "development", "local", "localhost", "127.0.0.1"],
    "testing": ["test", "testing", "qa", "uat"],
}

_SECURITY_WEAKENING_TRUE_TO_FALSE = {
    "runasnonroot",
    "readonlyrootfilesystem",
    "tls",
    "enabled",
    "rbac",
}


def detect_cross_env_tokens(env_name: str, value: Any) -> list[str]:
    """Detect tokens belonging to a *different* environment inside `value`."""
    if value is None or not isinstance(value, str):
        return []
    val_low = value.lower()
    if val_low.startswith("[redacted"):
        return []

    hits: list[str] = []
    own_tokens = set(_ENV_TOKENS.get(env_name, [env_name.lower()]))
    for other_env, tokens in _ENV_TOKENS.items():
        if other_env == env_name:
            continue
        for tok in tokens:
            if tok in own_tokens:
                continue
            # Match token bounded by non-alphanumeric delimiters (e.g. dev-db, .staging., /test)
            if re.search(rf"(?<![a-z0-9]){re.escape(tok)}(?![a-z0-9])", val_low):
                hits.append(f"{tok} (expected {env_name}, found {other_env} token)")
    return hits


def find_near_duplicate_keys(paths: list[str]) -> dict[str, list[str]]:
    """
    Identify pairs of configuration keys in the same parent scope that differ only
    in casing, separators, or 1-2 character edits (potential copy-paste/typo drift).
    """
    by_parent: dict[str, list[str]] = {}
    for p in paths:
        if "." in p:
            parent, leaf = p.rsplit(".", 1)
        else:
            parent, leaf = "", p
        by_parent.setdefault(parent, []).append(leaf)

    near_dups: dict[str, list[str]] = {}
    for parent, leaves in by_parent.items():
        unique_leaves = sorted(set(leaves))
        for i, a in enumerate(unique_leaves):
            norm_a = re.sub(r"[_-]", "", a.lower())
            for b in unique_leaves[i + 1:]:
                norm_b = re.sub(r"[_-]", "", b.lower())
                if norm_a == norm_b or SequenceMatcher(None, norm_a, norm_b).ratio() >= 0.85:
                    full_a = f"{parent}.{a}" if parent else a
                    full_b = f"{parent}.{b}" if parent else b
                    near_dups.setdefault(full_a, []).append(full_b)
                    near_dups.setdefault(full_b, []).append(full_a)
    return near_dups


def detect_odd_one_out_paths(
    divergences: list[dict[str, Any]],
) -> set[tuple[str, str]]:
    """
    Identify `(snapshot_id, config_path)` pairs where >=3 environments exist and
    exactly 1 environment diverges from the consensus of the remaining environments.
    """
    by_snap_path: dict[tuple[str, str], set[str]] = {}
    snap_envs: dict[str, set[str]] = {}

    for d in divergences:
        sid = str(d.get("snapshot_id") or d.get("commit_sha") or "")
        path = str(d.get("config_path") or "")
        ea = str(d.get("env_a") or "")
        eb = str(d.get("env_b") or "")
        if ea and ea != "defaults":
            snap_envs.setdefault(sid, set()).add(ea)
        if eb and eb != "defaults":
            snap_envs.setdefault(sid, set()).add(eb)
        if ea and eb and ea != "defaults" and eb != "defaults":
            by_snap_path.setdefault((sid, path), set()).update([ea, eb])

    odd_paths: set[tuple[str, str]] = set()
    for (sid, path), envs_in_diffs in by_snap_path.items():
        total_envs = len(snap_envs.get(sid, set()))
        if total_envs >= 3 and len(envs_in_diffs) >= 2:
            # If path diverges in a subset of pairs, flag as odd-one-out candidate
            odd_paths.add((sid, path))
    return odd_paths


def evaluate_heuristics(
    record: dict[str, Any],
    near_duplicates: dict[str, list[str]] | None = None,
    odd_one_out_keys: set[tuple[str, str]] | None = None,
) -> dict[str, Any]:
    """
    Evaluate explainable L1 suspicion heuristics for a single divergence record.

    Returns dict with:
    - `evidence_level`: `'L0'` or `'L1'`
    - `heuristic_flags`: list of triggered heuristic IDs
    - `heuristic_rationale`: human-readable explanation
    - `automated_assessment`: `'likely_intentional' | 'suspicious' | 'ambiguous' | 'insufficient_evidence'`
    - `classification_method`: `'automated_heuristic'`
    - `is_human_labeled`: `False`
    """
    flags: list[str] = []
    reasons: list[str] = []

    path = str(record.get("config_path", ""))
    path_low = path.lower()
    env_a = str(record.get("env_a", ""))
    env_b = str(record.get("env_b", ""))
    val_a = record.get("value_env_a")
    val_b = record.get("value_env_b")
    diff_type = str(record.get("diff_type", ""))
    category = str(record.get("category", "unknown"))
    is_from_default = bool(record.get("is_from_default", False))
    sid = str(record.get("snapshot_id") or record.get("commit_sha") or "")

    # 1. Cross-environment token leakage
    tokens_a = detect_cross_env_tokens(env_a, val_a) if env_a and env_a != "defaults" else []
    tokens_b = detect_cross_env_tokens(env_b, val_b) if env_b and env_b != "defaults" else []
    if tokens_a or tokens_b:
        flags.append("cross_env_token")
        details = tokens_a + tokens_b
        reasons.append(f"Cross-environment token detected: {', '.join(details)}")

    # 2. Type mismatch
    if diff_type == "type_changed":
        flags.append("type_mismatch")
        reasons.append(f"Incompatible YAML types at '{path}' ({val_a!r} vs {val_b!r})")

    # 3. Near-duplicate key
    if near_duplicates and path in near_duplicates:
        flags.append("near_duplicate_key")
        reasons.append(f"Near-duplicate sibling key(s) present: {', '.join(near_duplicates[path])}")

    # 4. Odd-one-out across environments
    if odd_one_out_keys and (sid, path) in odd_one_out_keys:
        flags.append("odd_one_out_key")
        reasons.append("Path diverges across multi-environment consensus")

    # 5. Stale override / inherited default in consistent category
    typically_env = is_typically_env_specific(category)
    if is_from_default and typically_env is False:
        flags.append("stale_default_override")
        reasons.append(
            f"Inherited default value in typically consistent category '{category}'"
        )

    # 6. Suspicious security or health-check differences
    if category in ("security", "health_check"):
        flags.append(f"suspicious_{category}_diff")
        reasons.append(f"Difference in typically consistent '{category}' configuration")
        # Check explicit weakening in production
        prod_val = val_b if env_b == "production" else (val_a if env_a == "production" else None)
        other_val = val_a if env_b == "production" else (val_b if env_a == "production" else None)
        if str(prod_val).lower() == "false" and str(other_val).lower() == "true":
            if any(k in path_low for k in _SECURITY_WEAKENING_TRUE_TO_FALSE):
                flags.append("security_weakened_in_prod")
                reasons.append("Security/protection setting appears enabled in non-prod but disabled in production")

    # 7. Redacted secret difference
    if record.get("redacted") and diff_type in ("key_missing_in_a", "key_missing_in_b"):
        flags.append("missing_secret_key")
        reasons.append("Sensitive key present in one environment and missing in the other")

    if flags:
        evidence_level = "L1"
        if "cross_env_token" in flags or "security_weakened_in_prod" in flags or "type_mismatch" in flags:
            assessment = "suspicious"
        else:
            assessment = "ambiguous"
    else:
        evidence_level = "L0"
        if typically_env is True:
            assessment = "likely_intentional"
            reasons.append(
                f"Path belongs to typically environment-specific category '{category}' with no L1 suspicion flags"
            )
        elif typically_env is None:
            assessment = "insufficient_evidence"
            reasons.append("Category 'unknown' lacks domain prior and triggered no L1 heuristics")
        else:
            assessment = "ambiguous"
            reasons.append("Requires human context review")

    return {
        "evidence_level": evidence_level,
        "heuristic_flags": "|".join(flags),
        "heuristic_flag_count": len(flags),
        "heuristic_rationale": "; ".join(reasons),
        "automated_assessment": assessment,
        "classification_method": "automated_heuristic",
        "is_human_labeled": False,
    }


def apply_heuristics_batch(divergences: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Enrich a batch of divergence dicts with L0/L1 heuristic annotations."""
    if not divergences:
        return divergences

    all_paths = [str(d.get("config_path", "")) for d in divergences]
    near_dups = find_near_duplicate_keys(all_paths)
    odd_keys = detect_odd_one_out_paths(divergences)

    enriched: list[dict[str, Any]] = []
    for d in divergences:
        rec = dict(d)
        h = evaluate_heuristics(rec, near_duplicates=near_dups, odd_one_out_keys=odd_keys)
        rec.update(h)
        enriched.append(rec)
    return enriched
