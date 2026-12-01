"""
Kustomize base & overlay discovery, rendering (`kustomize` / `kubectl kustomize`),
and multi-document Kubernetes YAML resource extraction.
"""
import shutil
import subprocess
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import yaml

from src.utils.config import get_section
from src.utils.logging_config import get_logger
from src.utils.secrets import redact_config_tree

logger = get_logger("kustomize")

KUSTOMIZATION_FILENAMES = ("kustomization.yaml", "kustomization.yml", "Kustomization")


@dataclass
class KustomizeOverlay:
    """Represents a Kustomize base + environment overlay structure."""
    root_name: str
    base_dir: str | None
    env_overlays: dict[str, str]  # {canonical_env: overlay_dir}
    env_files: dict[str, str]     # {canonical_env: kustomization_file}
    rendered_manifests: dict[str, list[dict[str, Any]]] = field(default_factory=dict)
    render_status: dict[str, str] = field(default_factory=dict)
    render_errors: dict[str, str] = field(default_factory=dict)
    raw_kustomizations: dict[str, dict[str, Any]] = field(default_factory=dict)

    @property
    def environments(self) -> list[str]:
        return sorted(self.env_overlays.keys())


def detect_kustomize_tool() -> list[str] | None:
    """Detect available Kustomize CLI (`kustomize` or `kubectl kustomize`)."""
    if shutil.which("kustomize"):
        return ["kustomize", "build"]
    if shutil.which("kubectl"):
        return ["kubectl", "kustomize"]
    return None


def discover_kustomization_dirs(file_list: list[str]) -> list[str]:
    """Find all directories containing a kustomization file."""
    dirs = []
    for f in file_list:
        name = Path(f).name
        if name in KUSTOMIZATION_FILENAMES:
            d = str(Path(f).parent).replace("\\", "/")
            dirs.append("" if d == "." else d)
    return sorted(set(dirs))


def _match_env_from_path(path: str, env_patterns: dict[str, list[str]]) -> str | None:
    """Identify canonical environment name from path segments."""
    parts = [p.lower() for p in path.replace("\\", "/").split("/") if p]
    for env_name, variants in env_patterns.items():
        for variant in variants:
            v = variant.lower()
            if v in parts:
                return env_name
    return None


def discover_kustomize_structures(
    file_list: list[str],
    env_patterns: dict[str, list[str]] | None = None,
) -> list[KustomizeOverlay]:
    """
    Group Kustomize overlay directories by root application and map environments.

    Supports common patterns such as:
    - overlays/{env}/kustomization.yaml
    - deploy/overlays/{env}/kustomization.yaml
    - environments/{env}/kustomization.yaml
    - {app}/overlays/{env}/kustomization.yaml
    """
    if env_patterns is None:
        env_cfg = get_section("environments")
        env_patterns = env_cfg.get("name_patterns", {
            "production": ["prod", "production", "prd", "live"],
            "staging": ["staging", "stg", "stage", "preprod", "pre-prod"],
            "development": ["dev", "development", "local"],
            "testing": ["test", "testing", "qa", "uat"],
        })

    kust_dirs = discover_kustomization_dirs(file_list)
    if not kust_dirs:
        return []

    kust_file_map: dict[str, str] = {}
    for f in file_list:
        name = Path(f).name
        if name in KUSTOMIZATION_FILENAMES:
            d = str(Path(f).parent).replace("\\", "/")
            d = "" if d == "." else d
            kust_file_map.setdefault(d, f)

    grouped: dict[str, dict[str, Any]] = {}
    for d in kust_dirs:
        env_name = _match_env_from_path(d, env_patterns)
        parts = [p for p in d.split("/") if p]
        # Determine logical root (parent of 'overlays'/'environments'/'envs' or parent dir)
        root = ""
        for marker in ("overlays", "environments", "envs"):
            if marker in parts:
                idx = parts.index(marker)
                root = "/".join(parts[:idx])
                break
        else:
            if len(parts) >= 2:
                root = "/".join(parts[:-1])
            else:
                root = ""

        entry = grouped.setdefault(root, {
            "base_dir": None,
            "env_overlays": {},
            "env_files": {},
        })

        if parts and parts[-1].lower() == "base":
            entry["base_dir"] = d
        elif env_name:
            entry["env_overlays"][env_name] = d
            entry["env_files"][env_name] = kust_file_map[d]

    overlays: list[KustomizeOverlay] = []
    for root, info in sorted(grouped.items()):
        if info["env_overlays"]:
            overlays.append(KustomizeOverlay(
                root_name=root or "root",
                base_dir=info["base_dir"],
                env_overlays=info["env_overlays"],
                env_files=info["env_files"],
            ))
    return overlays


def parse_multi_document_yaml(content: str, source: str = "<kustomize>") -> list[dict[str, Any]]:
    """Parse a multi-document YAML stream into a list of Kubernetes resource dicts."""
    docs: list[dict[str, Any]] = []
    try:
        for doc in yaml.safe_load_all(content):
            if isinstance(doc, dict) and doc:
                docs.append(doc)
    except yaml.YAMLError as e:
        raise ValueError(f"Invalid YAML in {source}: {e}") from e
    return docs


def resources_to_identity_map(
    docs: list[dict[str, Any]],
    redact_secrets: bool = True,
) -> dict[str, dict[str, Any]]:
    """
    Index Kubernetes manifests by canonical object identity:
    `{apiVersion}/{kind}/{namespace}/{name}` (omitting empty namespace as `_cluster`).
    """
    mapped: dict[str, dict[str, Any]] = {}
    for idx, doc in enumerate(docs):
        clean_doc = redact_config_tree(doc) if redact_secrets else doc
        api_version = str(clean_doc.get("apiVersion", "v1")).replace("/", "_")
        kind = str(clean_doc.get("kind", "Resource"))
        meta = clean_doc.get("metadata") or {}
        if not isinstance(meta, dict):
            meta = {}
        ns = str(meta.get("namespace") or "default")
        name = str(meta.get("name") or f"unnamed-{idx}")
        key = f"{kind}/{ns}/{name}"
        # Handle rare duplicate identities deterministically
        if key in mapped:
            key = f"{api_version}:{key}#{idx}"
        mapped[key] = clean_doc
    return mapped


def render_kustomize_overlay(
    repo_path: Path,
    overlay_dir: str,
    timeout_seconds: int = 60,
) -> tuple[list[dict[str, Any]], str, str]:
    """
    Run `kustomize build` or `kubectl kustomize` on an overlay directory.

    Returns:
        `(rendered_docs, status, error_message)` where status is `'rendered'`,
        `'unavailable'`, or `'error'`.
    """
    tool = detect_kustomize_tool()
    if tool is None:
        return [], "unavailable", "Neither kustomize nor kubectl is installed"

    target = Path(repo_path) / overlay_dir if overlay_dir else Path(repo_path)
    if not target.exists():
        return [], "error", f"Overlay directory does not exist: {target}"

    cmd = tool + [str(target)]
    try:
        res = subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            timeout=timeout_seconds,
            encoding="utf-8",
            errors="replace",
        )
        if res.returncode != 0:
            err = res.stderr.strip() or f"Exited with code {res.returncode}"
            return [], "error", err
        docs = parse_multi_document_yaml(res.stdout, source=str(target))
        return docs, "rendered", ""
    except subprocess.TimeoutExpired:
        return [], "error", f"Kustomize build timed out after {timeout_seconds}s"
    except Exception as e:
        return [], "error", str(e)


def parse_kustomize_overlay(
    repo_path: Path,
    overlay: KustomizeOverlay,
    file_reader=None,
    render: bool = True,
    redact_secrets: bool = True,
) -> KustomizeOverlay:
    """
    Populate raw kustomization files and optionally render each environment overlay.

    If `render=True` and the overlay lives on disk, executes `kustomize build` /
    `kubectl kustomize` and captures rendering status and errors explicitly.
    """
    if file_reader is None:
        def file_reader(p: str) -> str:
            return (Path(repo_path) / p).read_text(encoding="utf-8", errors="replace")

    for env_name, kust_file in overlay.env_files.items():
        try:
            content = file_reader(kust_file)
            parsed = yaml.safe_load(content) or {}
            if isinstance(parsed, dict):
                overlay.raw_kustomizations[env_name] = (
                    redact_config_tree(parsed) if redact_secrets else parsed
                )
        except Exception as e:
            overlay.render_status[env_name] = "error"
            overlay.render_errors[env_name] = f"Failed reading {kust_file}: {e}"

        if render:
            overlay_dir = overlay.env_overlays[env_name]
            docs, status, err = render_kustomize_overlay(repo_path, overlay_dir)
            overlay.render_status[env_name] = status
            if err:
                overlay.render_errors[env_name] = err
            if status == "rendered":
                overlay.rendered_manifests[env_name] = [
                    redact_config_tree(d) if redact_secrets else d for d in docs
                ]

    return overlay
