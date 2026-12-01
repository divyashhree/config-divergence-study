"""
Semantic divergence extractor for Helm charts and Kustomize overlays.

Produces structured, deduplicated, deterministically identified divergence records
with provenance, salted secret redaction, unified taxonomy categories, and L0/L1
automated heuristic signals (never claiming developer intent).
"""
import json
import uuid
from datetime import datetime, timezone
from typing import Any

from src.classification.heuristics import apply_heuristics_batch
from src.divergence.taxonomy import (
    classify_path,
    classify_research_category,
    is_typically_env_specific,
)
from src.parsing.helm import HelmChart
from src.parsing.kustomize import KustomizeOverlay, resources_to_identity_map
from src.parsing.normalizer import compute_comparable_paths, structural_diff
from src.utils.config import get_section
from src.utils.logging_config import get_logger
from src.utils.secrets import redact_value

logger = get_logger("extractor")

_NAMESPACE = uuid.UUID("6ba7b810-9dad-11d1-80b4-00c04fd430c8")


def deterministic_divergence_id(
    repo_id: str,
    commit_sha: str,
    env_pair: str,
    comparison_layer: str,
    resource_id: str,
    config_path: str,
) -> str:
    """Compute a deterministic UUID5 divergence ID stable across re-runs."""
    key = (
        f"configdrift:div:{repo_id}:{commit_sha}:{env_pair}:"
        f"{comparison_layer}:{resource_id}:{config_path}"
    )
    return str(uuid.uuid5(_NAMESPACE, key))


def extract_divergences(
    chart: HelmChart,
    repo_id: str,
    commit_sha: str,
    commit_date: str | None = None,
    snapshot_id: str = "",
    compare_effective: bool = True,
    redact: bool = True,
    include_rendered: bool = True,
) -> list[dict[str, Any]]:
    """
    Extract divergence records from a parsed HelmChart (values + optional rendered K8s objects).
    """
    divergences: list[dict[str, Any]] = []
    envs = chart.environments

    if len(envs) < 2 and not chart.default_values:
        logger.warning(f"Chart {chart.name}: insufficient environments for comparison")
        return divergences

    env_pairs: list[tuple[str, str]] = []
    for i, env_a in enumerate(envs):
        for env_b in envs[i + 1:]:
            env_pairs.append((env_a, env_b))

    if len(envs) == 1 and chart.default_values:
        env_pairs.append(("_defaults", envs[0]))

    for env_a, env_b in env_pairs:
        divergences.extend(
            _compare_helm_values_pair(
                chart=chart,
                env_a=env_a,
                env_b=env_b,
                repo_id=repo_id,
                commit_sha=commit_sha,
                commit_date=commit_date,
                snapshot_id=snapshot_id,
                compare_effective=compare_effective,
                redact=redact,
            )
        )
        if (
            include_rendered
            and env_a != "_defaults"
            and env_a in chart.rendered_manifests
            and env_b in chart.rendered_manifests
        ):
            divergences.extend(
                _compare_rendered_manifests_pair(
                    manifests_a=chart.rendered_manifests[env_a],
                    manifests_b=chart.rendered_manifests[env_b],
                    env_a=env_a,
                    env_b=env_b,
                    file_a=chart.env_file_map.get(env_a, ""),
                    file_b=chart.env_file_map.get(env_b, ""),
                    repo_id=repo_id,
                    commit_sha=commit_sha,
                    commit_date=commit_date,
                    snapshot_id=snapshot_id,
                    config_tool="helm",
                    comparison_layer="helm_rendered",
                    render_status=f"{chart.render_status.get(env_a, '')}/{chart.render_status.get(env_b, '')}",
                    redact=redact,
                )
            )

    divergences = _deduplicate_records(divergences)
    divergences = apply_heuristics_batch(divergences)
    for d in divergences:
        flags = [f for f in str(d.get("heuristic_flags", "")).split("|") if f]
        d["research_category"] = classify_research_category(
            path=d["config_path"],
            diff_type=d["diff_type"],
            path_category=d["category"],
            is_from_default=bool(d.get("is_from_default", False)),
            heuristic_flags=flags,
        )

    logger.info(
        f"Chart '{chart.name}': extracted {len(divergences)} divergences "
        f"across {len(env_pairs)} environment pairs"
    )
    return divergences


def extract_kustomize_divergences(
    overlay: KustomizeOverlay,
    repo_id: str,
    commit_sha: str,
    commit_date: str | None = None,
    snapshot_id: str = "",
    redact: bool = True,
) -> list[dict[str, Any]]:
    """
    Extract divergences across Kustomize environment overlays.

    Prefers rendered Kubernetes objects from `kustomize build` / `kubectl kustomize`.
    Falls back explicitly to `kustomization_raw` comparison (with render status logged)
    when rendering is unavailable or fails.
    """
    envs = overlay.environments
    if len(envs) < 2:
        return []

    divergences: list[dict[str, Any]] = []
    for i, env_a in enumerate(envs):
        for env_b in envs[i + 1:]:
            file_a = overlay.env_files.get(env_a, "")
            file_b = overlay.env_files.get(env_b, "")
            st_a = overlay.render_status.get(env_a, "not_rendered")
            st_b = overlay.render_status.get(env_b, "not_rendered")

            if env_a in overlay.rendered_manifests and env_b in overlay.rendered_manifests:
                divergences.extend(
                    _compare_rendered_manifests_pair(
                        manifests_a=overlay.rendered_manifests[env_a],
                        manifests_b=overlay.rendered_manifests[env_b],
                        env_a=env_a,
                        env_b=env_b,
                        file_a=file_a,
                        file_b=file_b,
                        repo_id=repo_id,
                        commit_sha=commit_sha,
                        commit_date=commit_date,
                        snapshot_id=snapshot_id,
                        config_tool="kustomize",
                        comparison_layer="kustomize_rendered",
                        render_status=f"{st_a}/{st_b}",
                        redact=redact,
                    )
                )
            elif env_a in overlay.raw_kustomizations and env_b in overlay.raw_kustomizations:
                parsing_cfg = get_section("parsing")
                diffs = structural_diff(
                    overlay.raw_kustomizations[env_a],
                    overlay.raw_kustomizations[env_b],
                    env_a,
                    env_b,
                    match_named_lists=bool(parsing_cfg.get("match_named_list_elements", True)),
                    normalize_quantities=bool(parsing_cfg.get("normalize_quantities", True)),
                )
                comparable = compute_comparable_paths(
                    overlay.raw_kustomizations[env_a],
                    overlay.raw_kustomizations[env_b],
                    match_named_lists=bool(parsing_cfg.get("match_named_list_elements", True)),
                )
                now_iso = datetime.now(timezone.utc).isoformat()
                for diff in diffs:
                    path = diff["path"]
                    cat = classify_path(path)
                    val_a, val_b, was_redacted = _redact_pair(diff["value_a"], diff["value_b"], path, redact)
                    env_pair = f"{env_a}::{env_b}"
                    divergences.append({
                        "divergence_id": deterministic_divergence_id(
                            repo_id, commit_sha, env_pair, "kustomization_raw", overlay.root_name, path
                        ),
                        "snapshot_id": snapshot_id,
                        "repo_id": repo_id,
                        "commit_sha": commit_sha,
                        "commit_date": commit_date,
                        "detected_at": now_iso,
                        "env_a": env_a,
                        "env_b": env_b,
                        "env_pair": env_pair,
                        "config_tool": "kustomize",
                        "comparison_layer": "kustomization_raw",
                        "resource_kind": "Kustomization",
                        "resource_name": overlay.root_name,
                        "resource_namespace": "",
                        "config_path": path,
                        "diff_type": diff["type"],
                        "category": cat,
                        "value_env_a": _safe_str(val_a),
                        "value_env_b": _safe_str(val_b),
                        "source_file_a": file_a,
                        "source_file_b": file_b,
                        "is_from_default": False,
                        "default_value": None,
                        "provenance": "kustomization_overlay",
                        "confidence": "medium",
                        "typically_env_specific": is_typically_env_specific(cat),
                        "total_comparable_paths": len(comparable),
                        "evidence_notes": (
                            f"Raw kustomization.yaml comparison (render_status={st_a}/{st_b}); "
                            + _build_evidence_notes(diff, False, cat)
                        ),
                        "redacted": was_redacted,
                        "render_status": f"{st_a}/{st_b}",
                    })

    divergences = _deduplicate_records(divergences)
    divergences = apply_heuristics_batch(divergences)
    for d in divergences:
        flags = [f for f in str(d.get("heuristic_flags", "")).split("|") if f]
        d["research_category"] = classify_research_category(
            path=d["config_path"],
            diff_type=d["diff_type"],
            path_category=d["category"],
            is_from_default=False,
            heuristic_flags=flags,
        )
    return divergences


def _redact_pair(val_a: Any, val_b: Any, path: str, redact: bool) -> tuple[Any, Any, bool]:
    if not redact:
        return val_a, val_b, False
    ra = redact_value(val_a, path)
    rb = redact_value(val_b, path)
    was_redacted = (val_a is not None and ra != val_a) or (val_b is not None and rb != val_b)
    return ra, rb, was_redacted


def _compare_helm_values_pair(
    chart: HelmChart,
    env_a: str,
    env_b: str,
    repo_id: str,
    commit_sha: str,
    commit_date: str | None,
    snapshot_id: str,
    compare_effective: bool,
    redact: bool,
) -> list[dict[str, Any]]:
    parsing_cfg = get_section("parsing")
    match_named = bool(parsing_cfg.get("match_named_list_elements", True))
    norm_qty = bool(parsing_cfg.get("normalize_quantities", True))

    if env_a == "_defaults":
        config_a = chart.default_values
        file_a = f"{chart.chart_path}/values.yaml" if chart.chart_path else "values.yaml"
        label_a = "defaults"
    else:
        config_a = chart.get_effective_config(env_a) if compare_effective else chart.env_values[env_a]
        file_a = chart.env_file_map.get(env_a, "")
        label_a = env_a

    config_b = chart.get_effective_config(env_b) if compare_effective else chart.env_values[env_b]
    file_b = chart.env_file_map.get(env_b, "")
    label_b = env_b

    tracking_a = chart.get_override_tracking(env_a) if (compare_effective and env_a != "_defaults") else None
    tracking_b = chart.get_override_tracking(env_b) if compare_effective else None

    diffs = structural_diff(
        config_a,
        config_b,
        label_a,
        label_b,
        match_named_lists=match_named,
        normalize_quantities=norm_qty,
    )
    comparable = compute_comparable_paths(config_a, config_b, match_named_lists=match_named)
    now_iso = datetime.now(timezone.utc).isoformat()
    env_pair = f"{label_a}::{label_b}"

    divergences: list[dict[str, Any]] = []
    for diff in diffs:
        path = diff["path"]
        is_from_default = False
        default_value = None
        provenance = "explicit_override"

        if tracking_a and path in tracking_a and tracking_a[path]["is_from_default"]:
            is_from_default = True
            default_value = tracking_a[path]["default_value"]
            provenance = "inherited_default"
        if tracking_b and path in tracking_b:
            if tracking_b[path]["source"] == "deleted_by_null":
                provenance = "deleted_by_null"
                default_value = tracking_b[path]["default_value"]
            elif tracking_b[path]["is_from_default"]:
                is_from_default = True
                provenance = "inherited_default"
                if default_value is None:
                    default_value = tracking_b[path]["default_value"]

        if env_a == "_defaults":
            provenance = "defaults_vs_env"

        category = classify_path(path)
        confidence = _assess_confidence(diff, is_from_default, category)
        val_a, val_b, was_redacted = _redact_pair(diff["value_a"], diff["value_b"], path, redact)
        if redact and default_value is not None:
            default_value = redact_value(default_value, path)

        div_id = deterministic_divergence_id(
            repo_id=repo_id,
            commit_sha=commit_sha,
            env_pair=env_pair,
            comparison_layer="helm_values",
            resource_id=chart.chart_path or chart.name,
            config_path=path,
        )

        divergences.append({
            "divergence_id": div_id,
            "snapshot_id": snapshot_id,
            "repo_id": repo_id,
            "commit_sha": commit_sha,
            "commit_date": commit_date,
            "detected_at": now_iso,
            "env_a": label_a,
            "env_b": label_b,
            "env_pair": env_pair,
            "config_tool": "helm",
            "comparison_layer": "helm_values",
            "resource_kind": "HelmValues",
            "resource_name": chart.name,
            "resource_namespace": "",
            "config_path": path,
            "diff_type": diff["type"],
            "category": category,
            "value_env_a": _safe_str(val_a),
            "value_env_b": _safe_str(val_b),
            "source_file_a": file_a,
            "source_file_b": file_b,
            "is_from_default": is_from_default,
            "default_value": _safe_str(default_value),
            "provenance": provenance,
            "confidence": confidence,
            "typically_env_specific": is_typically_env_specific(category),
            "total_comparable_paths": len(comparable),
            "evidence_notes": _build_evidence_notes(diff, is_from_default, category),
            "redacted": was_redacted,
            "render_status": chart.render_status.get(env_b, "values_only"),
        })

    return divergences


def _compare_rendered_manifests_pair(
    manifests_a: list[dict[str, Any]],
    manifests_b: list[dict[str, Any]],
    env_a: str,
    env_b: str,
    file_a: str,
    file_b: str,
    repo_id: str,
    commit_sha: str,
    commit_date: str | None,
    snapshot_id: str,
    config_tool: str,
    comparison_layer: str,
    render_status: str,
    redact: bool,
) -> list[dict[str, Any]]:
    """Compare rendered Kubernetes manifests matched by `(kind, namespace, name)`."""
    parsing_cfg = get_section("parsing")
    match_named = bool(parsing_cfg.get("match_named_list_elements", True))
    norm_qty = bool(parsing_cfg.get("normalize_quantities", True))

    map_a = resources_to_identity_map(manifests_a, redact_secrets=redact)
    map_b = resources_to_identity_map(manifests_b, redact_secrets=redact)
    all_keys = sorted(set(map_a.keys()) | set(map_b.keys()))
    env_pair = f"{env_a}::{env_b}"
    now_iso = datetime.now(timezone.utc).isoformat()

    total_paths = 0
    raw_diffs: list[tuple[str, dict[str, Any], dict[str, Any]]] = []

    for res_key in all_keys:
        in_a = res_key in map_a
        in_b = res_key in map_b
        parts = res_key.split("/", 2)
        kind = parts[0] if len(parts) > 0 else "Resource"
        ns = parts[1] if len(parts) > 1 else ""
        name = parts[2] if len(parts) > 2 else res_key

        if in_a and in_b:
            obj_a, obj_b = map_a[res_key], map_b[res_key]
            total_paths += len(compute_comparable_paths(obj_a, obj_b, match_named_lists=match_named))
            for diff in structural_diff(
                obj_a,
                obj_b,
                env_a,
                env_b,
                match_named_lists=match_named,
                normalize_quantities=norm_qty,
            ):
                raw_diffs.append((res_key, {"kind": kind, "ns": ns, "name": name}, diff))
        elif in_a:
            total_paths += 1
            raw_diffs.append((
                res_key,
                {"kind": kind, "ns": ns, "name": name},
                {
                    "path": f"resource:{res_key}",
                    "type": "key_missing_in_b",
                    "value_a": f"{kind}/{name}",
                    "value_b": None,
                    "label_a": env_a,
                    "label_b": env_b,
                },
            ))
        else:
            total_paths += 1
            raw_diffs.append((
                res_key,
                {"kind": kind, "ns": ns, "name": name},
                {
                    "path": f"resource:{res_key}",
                    "type": "key_missing_in_a",
                    "value_a": None,
                    "value_b": f"{kind}/{name}",
                    "label_a": env_a,
                    "label_b": env_b,
                },
            ))

    total_paths = max(total_paths, 1)
    divergences: list[dict[str, Any]] = []
    for res_key, meta, diff in raw_diffs:
        path = diff["path"]
        cat = classify_path(path)
        val_a, val_b, was_redacted = _redact_pair(diff["value_a"], diff["value_b"], path, redact)
        div_id = deterministic_divergence_id(
            repo_id=repo_id,
            commit_sha=commit_sha,
            env_pair=env_pair,
            comparison_layer=comparison_layer,
            resource_id=res_key,
            config_path=path,
        )
        divergences.append({
            "divergence_id": div_id,
            "snapshot_id": snapshot_id,
            "repo_id": repo_id,
            "commit_sha": commit_sha,
            "commit_date": commit_date,
            "detected_at": now_iso,
            "env_a": env_a,
            "env_b": env_b,
            "env_pair": env_pair,
            "config_tool": config_tool,
            "comparison_layer": comparison_layer,
            "resource_kind": meta["kind"],
            "resource_name": meta["name"],
            "resource_namespace": meta["ns"],
            "config_path": path,
            "diff_type": diff["type"],
            "category": cat,
            "value_env_a": _safe_str(val_a),
            "value_env_b": _safe_str(val_b),
            "source_file_a": file_a,
            "source_file_b": file_b,
            "is_from_default": False,
            "default_value": None,
            "provenance": comparison_layer,
            "confidence": "high",
            "typically_env_specific": is_typically_env_specific(cat),
            "total_comparable_paths": total_paths,
            "evidence_notes": _build_evidence_notes(diff, False, cat),
            "redacted": was_redacted,
            "render_status": render_status,
        })

    return divergences


def _deduplicate_records(records: list[dict[str, Any]]) -> list[dict[str, Any]]:
    seen: set[str] = set()
    out: list[dict[str, Any]] = []
    for r in records:
        did = r["divergence_id"]
        if did not in seen:
            seen.add(did)
            out.append(r)
    return out


def _assess_confidence(diff: dict[str, Any], is_from_default: bool, category: str) -> str:
    if diff["type"] in ("key_missing_in_a", "key_missing_in_b"):
        return "medium" if is_from_default else "high"
    if is_from_default:
        return "medium"
    if "[" in diff["path"] and "[name=" not in diff["path"]:
        return "medium"
    return "high"


def _build_evidence_notes(diff: dict[str, Any], is_from_default: bool, category: str) -> str:
    notes = []
    if diff["type"] == "key_missing_in_a":
        notes.append(f"Key present in {diff['label_b']} but not in {diff['label_a']}")
    elif diff["type"] == "key_missing_in_b":
        notes.append(f"Key present in {diff['label_a']} but not in {diff['label_b']}")
    elif diff["type"] == "type_changed":
        notes.append(f"Type mismatch: {type(diff['value_a']).__name__} vs {type(diff['value_b']).__name__}")
    elif diff["type"] == "null_vs_value":
        notes.append("One environment has null/None where the other has a value")
    else:
        notes.append("Value differs between environments")

    if is_from_default:
        notes.append("At least one value is inherited from chart defaults (not explicitly set)")

    env_specific = is_typically_env_specific(category)
    if env_specific is True:
        notes.append(f"Category '{category}' typically varies by environment")
    elif env_specific is False:
        notes.append(f"Category '{category}' is typically consistent across environments (warrants review)")
    return "; ".join(notes)


def _safe_str(value: Any) -> str | None:
    if value is None:
        return None
    if isinstance(value, (dict, list)):
        return json.dumps(value, default=str, sort_keys=True)
    return str(value)


def compute_snapshot_summary(divergences: list[dict[str, Any]]) -> dict[str, Any]:
    """Compute summary statistics for a set of divergence records."""
    if not divergences:
        return {
            "total_divergences": 0,
            "total_comparable_paths": 0,
            "raw_divergence_density": 0.0,
            "by_category": {},
            "by_env_pair": {},
            "high_confidence_count": 0,
            "from_default_count": 0,
        }

    total_paths = max(int(d.get("total_comparable_paths", 1) or 1) for d in divergences)
    by_category: dict[str, int] = {}
    by_env_pair: dict[str, int] = {}
    high_conf = 0
    from_default = 0

    for d in divergences:
        cat = d.get("category", "unknown")
        by_category[cat] = by_category.get(cat, 0) + 1
        pair = d.get("env_pair", "unknown")
        by_env_pair[pair] = by_env_pair.get(pair, 0) + 1
        if d.get("confidence") == "high":
            high_conf += 1
        if d.get("is_from_default"):
            from_default += 1

    return {
        "total_divergences": len(divergences),
        "total_comparable_paths": total_paths,
        "raw_divergence_density": len(divergences) / max(total_paths, 1),
        "by_category": by_category,
        "by_env_pair": by_env_pair,
        "high_confidence_count": high_conf,
        "from_default_count": from_default,
    }
