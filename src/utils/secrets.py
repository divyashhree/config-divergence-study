"""
Secret detection and redaction for configuration values.

Uses salted HMAC-SHA256 hashing by default so that:
- Plaintext secrets never appear in logs, datasets, or dashboard outputs.
- Identical secrets across environments produce identical redaction tokens (no false diffs).
- Differing secrets across environments produce distinct redaction tokens (real diffs preserved).
- Missing values (`None`) remain `None` so missing vs existing secrets remain distinct.
"""
import hashlib
import hmac
import os
import re
from typing import Any

from src.utils.config import get_section
from src.utils.logging_config import get_logger

logger = get_logger("secrets")

DEFAULT_SENSITIVE_KEY_PATTERNS = [
    r"password",
    r"passwd",
    r"secret",
    r"token",
    r"apikey",
    r"api[_-]?key",
    r"credential",
    r"private[_-]?key",
    r"auth",
    r"connection[_-]?string",
    r"access[_-]?key",
    r"client[_-]?secret",
    r"signing[_-]?key",
    r"tls\.key",
]

SENSITIVE_VALUE_PATTERNS = [
    re.compile(r"^[0-9a-fA-F]{32,}$"),
    re.compile(r"^[A-Za-z0-9+/]{24,}={0,2}$"),
    re.compile(r"^AKIA[0-9A-Z]{16}$"),
    re.compile(r"^-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----"),
    re.compile(r"^gh[pousr]_[A-Za-z0-9]{20,}$"),
]

REDACTED = "[REDACTED]"


def _get_salt() -> bytes:
    cfg = get_section("secrets")
    salt = os.environ.get("CONFIGDRIFT_REDACT_SALT") or cfg.get("default_salt", "configdrift-study-v1")
    return str(salt).encode("utf-8")


def is_sensitive_key(key: str, patterns: list[str] | None = None) -> bool:
    """Check whether a configuration key or path suggests it holds a secret."""
    if not key:
        return False
    if patterns is None:
        patterns = DEFAULT_SENSITIVE_KEY_PATTERNS
    key_lower = key.lower()
    for pat in patterns:
        if re.search(pat, key_lower):
            return True
    return False


def is_sensitive_value(value: Any) -> bool:
    """Heuristic check whether a string value matches common secret formats."""
    if not isinstance(value, str):
        return False
    if value.startswith("[REDACTED"):
        return False
    if len(value) < 16:
        return False
    for pattern in SENSITIVE_VALUE_PATTERNS:
        if pattern.match(value):
            return True
    return False


def _salted_hash_token(value: Any, prefix_len: int = 12) -> str:
    """Compute a deterministic salted HMAC-SHA256 placeholder for a secret value."""
    canonical = repr(value) if not isinstance(value, str) else value
    digest = hmac.new(_get_salt(), canonical.encode("utf-8"), hashlib.sha256).hexdigest()
    return f"[REDACTED:sha256:{digest[:prefix_len]}]"


def redact_value(
    value: Any,
    key: str = "",
    patterns: list[str] | None = None,
    mode: str | None = None,
) -> Any:
    """
    Redact a non-None value if its key or content suggests it is sensitive.

    Missing/None values are NEVER redacted so missing vs present secrets remain distinguishable.
    """
    if value is None:
        return None
    if isinstance(value, str) and value.startswith("[REDACTED"):
        return value

    if is_sensitive_key(key, patterns) or is_sensitive_value(value):
        cfg = get_section("secrets")
        resolved_mode = mode or cfg.get("redaction_mode", "salted_hash")
        if resolved_mode == "salted_hash":
            prefix_len = int(cfg.get("hash_prefix_length", 12))
            return _salted_hash_token(value, prefix_len=prefix_len)
        return REDACTED
    return value


def redact_config_tree(
    tree: dict[str, Any],
    parent_path: str = "",
    patterns: list[str] | None = None,
    mode: str | None = None,
) -> dict[str, Any]:
    """Recursively redact sensitive values in a configuration tree."""
    result: dict[str, Any] = {}
    for key, value in tree.items():
        full_path = f"{parent_path}.{key}" if parent_path else str(key)
        if isinstance(value, dict):
            result[key] = redact_config_tree(value, full_path, patterns, mode=mode)
        elif isinstance(value, list):
            new_list = []
            for i, item in enumerate(value):
                if isinstance(item, dict):
                    new_list.append(redact_config_tree(item, f"{full_path}[{i}]", patterns, mode=mode))
                else:
                    new_list.append(redact_value(item, full_path, patterns, mode=mode))
            result[key] = new_list
        else:
            result[key] = redact_value(value, full_path, patterns, mode=mode)
    return result
