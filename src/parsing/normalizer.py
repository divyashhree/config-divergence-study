"""
YAML and Kubernetes configuration normalizer & semantic structural diff engine.

Supports:
- Single and multi-document YAML parsing
- Key-ordering, comment, and whitespace normalization
- Safe Kubernetes quantity normalization (512Mi == 0.5Gi, 1000m == 1 on CPU paths)
- Named list element matching by `name` (e.g., containers, env, volumeMounts)
- Explicit null vs missing vs false distinction
- Empty dict / empty list handling without spurious parent-child duplicates
"""
import re
from decimal import Decimal, InvalidOperation
from typing import Any

import yaml

from src.utils.logging_config import get_logger

logger = get_logger("normalizer")

_MEMORY_UNITS: dict[str, Decimal] = {
    "Ki": Decimal(1024),
    "Mi": Decimal(1024 ** 2),
    "Gi": Decimal(1024 ** 3),
    "Ti": Decimal(1024 ** 4),
    "Pi": Decimal(1024 ** 5),
    "Ei": Decimal(1024 ** 6),
    "K": Decimal(1000),
    "M": Decimal(1000 ** 2),
    "G": Decimal(1000 ** 3),
    "T": Decimal(1000 ** 4),
    "P": Decimal(1000 ** 5),
    "E": Decimal(1000 ** 6),
}

_QTY_RE = re.compile(r"^([+-]?\d+(?:\.\d+)?)(Ki|Mi|Gi|Ti|Pi|Ei|K|M|G|T|P|E|m)?$")


class YAMLParseError(Exception):
    """Raised when YAML parsing fails."""
    pass


class _EmptyContainer:
    """Sentinel distinguishing explicit empty {} or [] from missing keys."""

    def __init__(self, kind: str):
        self.kind = kind  # "dict" or "list"

    def __eq__(self, other: object) -> bool:
        return isinstance(other, _EmptyContainer) and self.kind == other.kind

    def __repr__(self) -> str:
        return "{}" if self.kind == "dict" else "[]"


def parse_yaml(content: str, source: str = "<unknown>") -> dict[str, Any]:
    """Parse a single YAML mapping document into a Python dict."""
    try:
        result = yaml.safe_load(content)
        if result is None:
            return {}
        if not isinstance(result, dict):
            raise YAMLParseError(
                f"Expected mapping at top level of {source}, got {type(result).__name__}"
            )
        return result
    except yaml.YAMLError as e:
        raise YAMLParseError(f"Failed to parse YAML from {source}: {e}") from e


def parse_multi_yaml(content: str, source: str = "<unknown>") -> list[dict[str, Any]]:
    """Parse a multi-document YAML stream into a list of mapping dicts."""
    docs: list[dict[str, Any]] = []
    try:
        for doc in yaml.safe_load_all(content):
            if doc is None:
                continue
            if not isinstance(doc, dict):
                raise YAMLParseError(
                    f"Expected mapping document in {source}, got {type(doc).__name__}"
                )
            docs.append(doc)
        return docs
    except yaml.YAMLError as e:
        raise YAMLParseError(f"Failed to parse multi-document YAML from {source}: {e}") from e


def _can_match_by_name(items: list[Any]) -> bool:
    """Return True if every item is a dict with a unique non-empty string `name`."""
    if not items or not all(isinstance(it, dict) and isinstance(it.get("name"), str) and it["name"] for it in items):
        return False
    names = [it["name"] for it in items]
    return len(names) == len(set(names))


def flatten_config(
    tree: dict[str, Any],
    prefix: str = "",
    separator: str = ".",
    match_named_lists: bool = False,
    preserve_empty_containers: bool = False,
) -> dict[str, Any]:
    """
    Flatten a nested configuration tree into dot-delimited paths.

    By default (`match_named_lists=False`), lists are indexed with `[n]` for
    backward compatibility. When `match_named_lists=True`, lists of dicts with
    unique `name` keys use `[name=<val>]` to avoid order-sensitive false diffs.
    """
    flat: dict[str, Any] = {}
    for key, value in tree.items():
        full_key = f"{prefix}{separator}{key}" if prefix else str(key)
        if isinstance(value, dict):
            if not value:
                if preserve_empty_containers:
                    flat[full_key] = _EmptyContainer("dict")
            else:
                flat.update(
                    flatten_config(
                        value,
                        full_key,
                        separator,
                        match_named_lists=match_named_lists,
                        preserve_empty_containers=preserve_empty_containers,
                    )
                )
        elif isinstance(value, list):
            if not value:
                if preserve_empty_containers:
                    flat[full_key] = _EmptyContainer("list")
            else:
                flat.update(
                    _flatten_list(
                        value,
                        full_key,
                        separator,
                        match_named_lists=match_named_lists,
                        preserve_empty_containers=preserve_empty_containers,
                    )
                )
        else:
            flat[full_key] = value
    return flat


def _flatten_list(
    items: list[Any],
    prefix: str,
    separator: str,
    match_named_lists: bool = False,
    preserve_empty_containers: bool = False,
) -> dict[str, Any]:
    flat: dict[str, Any] = {}
    use_names = match_named_lists and _can_match_by_name(items)
    for i, item in enumerate(items):
        if use_names and isinstance(item, dict):
            key_token = f"{prefix}[name={item['name']}]"
        else:
            key_token = f"{prefix}[{i}]"
        if isinstance(item, dict):
            if not item and preserve_empty_containers:
                flat[key_token] = _EmptyContainer("dict")
            else:
                flat.update(
                    flatten_config(
                        item,
                        key_token,
                        separator,
                        match_named_lists=match_named_lists,
                        preserve_empty_containers=preserve_empty_containers,
                    )
                )
        elif isinstance(item, list):
            if not item and preserve_empty_containers:
                flat[key_token] = _EmptyContainer("list")
            else:
                flat.update(
                    _flatten_list(
                        item,
                        key_token,
                        separator,
                        match_named_lists=match_named_lists,
                        preserve_empty_containers=preserve_empty_containers,
                    )
                )
        else:
            flat[key_token] = item
    return flat


def normalize_k8s_quantity(value: Any, path: str = "") -> tuple[bool, Any]:
    """
    Safely normalize Kubernetes resource quantities (memory & CPU).

    - Memory suffixes (`Ki`, `Mi`, `Gi`, `Ti`, `Pi`, `Ei`, `K`, `M`, `G`, `T`) are
      normalized to exact bytes (`Decimal`) whenever unambiguous.
    - CPU quantities (`"1000m"` vs `"1"` vs `1`) are normalized to millicores ONLY
      when `path` clearly refers to CPU (e.g., contains `cpu`), avoiding conflating
      plain numeric strings (`"3"` vs `3`) or durations (`"1m"`).

    Returns `(was_normalized, canonical_value)`.
    """
    path_lower = path.lower()
    is_cpu_path = "cpu" in path_lower

    if is_cpu_path and isinstance(value, (int, float)) and not isinstance(value, bool):
        return True, ("cpu_millicores", Decimal(str(value)) * Decimal(1000))

    if not isinstance(value, str):
        return False, value

    s = value.strip()
    m = _QTY_RE.match(s)
    if not m:
        return False, value

    num_str, unit = m.group(1), m.group(2)
    try:
        num = Decimal(num_str)
    except InvalidOperation:
        return False, value

    if unit is None:
        if is_cpu_path:
            return True, ("cpu_millicores", num * Decimal(1000))
        return False, value

    if unit == "m":
        if is_cpu_path:
            return True, ("cpu_millicores", num)
        return False, value

    if unit in _MEMORY_UNITS:
        return True, ("bytes", num * _MEMORY_UNITS[unit])

    return False, value


def normalize_value(value: Any) -> Any:
    """
    Normalize a configuration value for comparison purposes.

    - Strips leading/trailing whitespace on strings
    - Preserves None, bool, int, float types distinctly
    - Recursively sorts dict keys
    """
    if isinstance(value, str):
        return value.strip()
    if isinstance(value, dict):
        return {k: normalize_value(v) for k, v in sorted(value.items())}
    if isinstance(value, list):
        return [normalize_value(item) for item in value]
    return value


def normalize_tree(tree: dict[str, Any]) -> dict[str, Any]:
    """Produce a canonical form of a configuration tree with sorted keys."""
    return {k: normalize_value(v) for k, v in sorted(tree.items())}


def _drop_shadowed_parent_paths(
    flat_a: dict[str, Any],
    flat_b: dict[str, Any],
) -> tuple[dict[str, Any], dict[str, Any]]:
    """
    Prevent duplicate divergences when a parent path is `None`/empty in one config
    and populated with nested child keys in the other (e.g. `resources.limits: null`
    vs `resources.limits: {memory: 256Mi}`).

    When `p` is in `flat_a` (with None or empty container) and `flat_b` has nested
    descendants `p.*` / `p[*`, remove the parent placeholder so only the actual
    leaf additions/differences are reported (or vice versa).
    """
    a_out = dict(flat_a)
    b_out = dict(flat_b)
    b_keys = list(b_out.keys())
    a_keys = list(a_out.keys())

    for p, val in list(a_out.items()):
        if val is None or isinstance(val, _EmptyContainer):
            has_child_in_b = any(k.startswith(f"{p}.") or k.startswith(f"{p}[") for k in b_keys)
            if has_child_in_b:
                del a_out[p]

    for p, val in list(b_out.items()):
        if val is None or isinstance(val, _EmptyContainer):
            has_child_in_a = any(k.startswith(f"{p}.") or k.startswith(f"{p}[") for k in a_keys)
            if has_child_in_a:
                del b_out[p]

    return a_out, b_out


def compute_comparable_paths(
    config_a: dict[str, Any],
    config_b: dict[str, Any],
    match_named_lists: bool = False,
) -> set[str]:
    """Find all comparable paths across both configurations."""
    flat_a = flatten_config(config_a, match_named_lists=match_named_lists, preserve_empty_containers=True)
    flat_b = flatten_config(config_b, match_named_lists=match_named_lists, preserve_empty_containers=True)
    flat_a, flat_b = _drop_shadowed_parent_paths(flat_a, flat_b)
    return set(flat_a.keys()) | set(flat_b.keys())


def _display_val(v: Any) -> Any:
    if isinstance(v, _EmptyContainer):
        return {} if v.kind == "dict" else []
    return v


def structural_diff(
    config_a: dict[str, Any],
    config_b: dict[str, Any],
    label_a: str = "env_a",
    label_b: str = "env_b",
    match_named_lists: bool = False,
    normalize_quantities: bool = True,
) -> list[dict[str, Any]]:
    """
    Compute structural & semantic differences between two configurations.

    Distinguishes:
    - `value_changed`
    - `key_missing_in_a`
    - `key_missing_in_b`
    - `type_changed` (note: bool vs int is treated as type_changed; "3" vs 3 is type_changed)
    - `null_vs_value`
    """
    flat_a = flatten_config(
        config_a,
        match_named_lists=match_named_lists,
        preserve_empty_containers=True,
    )
    flat_b = flatten_config(
        config_b,
        match_named_lists=match_named_lists,
        preserve_empty_containers=True,
    )
    flat_a, flat_b = _drop_shadowed_parent_paths(flat_a, flat_b)

    all_paths = sorted(set(flat_a.keys()) | set(flat_b.keys()))
    diffs: list[dict[str, Any]] = []

    for path in all_paths:
        in_a = path in flat_a
        in_b = path in flat_b

        if in_a and in_b:
            val_a = flat_a[path]
            val_b = flat_b[path]

            # Semantic Kubernetes quantity equivalence
            if normalize_quantities:
                norm_ok_a, qty_a = normalize_k8s_quantity(val_a, path)
                norm_ok_b, qty_b = normalize_k8s_quantity(val_b, path)
                if norm_ok_a and norm_ok_b and qty_a == qty_b:
                    continue

            norm_a = normalize_value(val_a)
            norm_b = normalize_value(val_b)

            # In Python bool is subclass of int; treat True==1 / False==0 as type mismatch!
            if type(norm_a) is not type(norm_b):
                if norm_a is None or norm_b is None:
                    diff_type = "null_vs_value"
                else:
                    diff_type = "type_changed"
            elif norm_a == norm_b:
                continue
            else:
                diff_type = "value_changed"

            diffs.append({
                "path": path,
                "type": diff_type,
                "value_a": _display_val(val_a),
                "value_b": _display_val(val_b),
                "label_a": label_a,
                "label_b": label_b,
            })
        elif in_a and not in_b:
            diffs.append({
                "path": path,
                "type": "key_missing_in_b",
                "value_a": _display_val(flat_a[path]),
                "value_b": None,
                "label_a": label_a,
                "label_b": label_b,
            })
        else:
            diffs.append({
                "path": path,
                "type": "key_missing_in_a",
                "value_a": None,
                "value_b": _display_val(flat_b[path]),
                "label_a": label_a,
                "label_b": label_b,
            })

    return diffs
