"""Deployment-context path filtering for configuration discovery.

Git repositories frequently contain Helm values and Kustomize overlays inside
test fixtures, examples, vendored dependencies, and documentation. Those files
are not deployment environments and must not satisfy the multi-environment
eligibility criterion.

The filter is deliberately conservative: it drops only path segments that are
almost never production deployment directories. Names such as ``test`` or
``staging`` are *not* dropped because they are legitimate environment names.
"""
from __future__ import annotations

import re

# Segments that indicate fixture/example/vendor material rather than deployment.
_EXCLUDED_SEGMENTS = {
    "testdata",
    "fixture",
    "fixtures",
    "example",
    "examples",
    "sample",
    "samples",
    "demo",
    "demos",
    "vendor",
    "node_modules",
    "third_party",
    "third-party",
    "docs",
    "documentation",
    ".github",
}


def is_excluded_deployment_path(path: str) -> bool:
    """Return True if a repository-relative path is non-deployment material."""
    normalized = path.replace("\\", "/").strip("/")
    if not normalized:
        return False
    parts = [part.lower() for part in normalized.split("/")]
    for part in parts:
        if part in _EXCLUDED_SEGMENTS:
            return True
        # Catch compound directory names such as ``package-examples`` or
        # ``test_data`` without dropping legitimate environments like ``test``.
        tokens = [token for token in re.split(r"[-_.]+", part) if token]
        if any(token in _EXCLUDED_SEGMENTS for token in tokens):
            return True
    return False


def filter_deployment_files(file_list: list[str]) -> list[str]:
    """Remove test/example/vendor paths from a repository file listing."""
    return [f for f in file_list if not is_excluded_deployment_path(f)]
