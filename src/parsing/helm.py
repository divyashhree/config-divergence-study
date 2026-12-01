"""
Helm chart values parser and `helm template` renderer.

Handles:
- Chart.yaml metadata extraction
- Default values.yaml parsing
- Environment-specific values file discovery
- Helm-accurate deep merge (lists replaced, `null` unsets/deletes inherited keys)
- Provenance tracking: `explicit_override`, `inherited_default`, `deleted_by_null`
- `helm template` execution when Helm CLI is available (recording status & errors)
"""
import shutil
import subprocess
import tempfile
from pathlib import Path
from typing import Any

from src.parsing.kustomize import parse_multi_document_yaml
from src.parsing.normalizer import YAMLParseError, flatten_config, parse_yaml
from src.utils.config import get_section
from src.utils.logging_config import get_logger
from src.utils.secrets import redact_config_tree

logger = get_logger("helm")


class HelmChart:
    """
    Represents a parsed Helm chart with its default values, environment-specific
    overrides, and optional rendered Kubernetes manifests.
    """

    def __init__(
        self,
        chart_path: str,
        chart_meta: dict[str, Any],
        default_values: dict[str, Any],
        env_values: dict[str, dict[str, Any]],
        env_file_map: dict[str, str],
        parse_warnings: list[str],
        rendered_manifests: dict[str, list[dict[str, Any]]] | None = None,
        render_status: dict[str, str] | None = None,
        render_errors: dict[str, str] | None = None,
    ):
        self.chart_path = chart_path
        self.chart_meta = chart_meta
        self.default_values = default_values
        self.env_values = env_values
        self.env_file_map = env_file_map
        self.parse_warnings = parse_warnings
        self.rendered_manifests = rendered_manifests or {}
        self.render_status = render_status or {}
        self.render_errors = render_errors or {}

    @property
    def name(self) -> str:
        return self.chart_meta.get("name", "unknown")

    @property
    def environments(self) -> list[str]:
        return sorted(self.env_values.keys())

    def get_effective_config(
        self,
        env_name: str,
        treat_null_as_missing: bool | None = None,
    ) -> dict[str, Any]:
        """Compute the effective configuration for an environment (defaults + env overrides)."""
        if env_name not in self.env_values:
            raise ValueError(f"Unknown environment: {env_name}")
        if treat_null_as_missing is None:
            treat_null_as_missing = bool(get_section("parsing").get("treat_null_as_missing", True))
        return deep_merge(
            self.default_values,
            self.env_values[env_name],
            treat_null_as_missing=treat_null_as_missing,
        )

    def get_override_tracking(self, env_name: str) -> dict[str, dict[str, Any]]:
        """
        Track provenance (`explicit_override`, `inherited_default`, `deleted_by_null`)
        for each configuration path in an environment.
        """
        if env_name not in self.env_values:
            raise ValueError(f"Unknown environment: {env_name}")

        flat_defaults = flatten_config(self.default_values, preserve_empty_containers=True)
        flat_env = flatten_config(self.env_values[env_name], preserve_empty_containers=True)
        effective = flatten_config(self.get_effective_config(env_name), preserve_empty_containers=True)

        tracking: dict[str, dict[str, Any]] = {}
        for path, value in effective.items():
            if path in flat_env:
                source = "explicit_override"
                default_val = flat_defaults.get(path)
            elif path in flat_defaults:
                source = "inherited_default"
                default_val = flat_defaults[path]
            else:
                # Could be inside an overridden/replaced list or sub-mapping
                source = "explicit_override"
                default_val = flat_defaults.get(path)

            tracking[path] = {
                "value": value,
                "source": source,
                "default_value": default_val,
                "is_from_default": source == "inherited_default",
            }

        # Track keys deleted by explicit `null` in env values
        for path, env_val in flat_env.items():
            if env_val is None and path in flat_defaults and path not in tracking:
                tracking[path] = {
                    "value": None,
                    "source": "deleted_by_null",
                    "default_value": flat_defaults[path],
                    "is_from_default": False,
                }

        return tracking


def deep_merge(
    base: dict[str, Any],
    override: dict[str, Any],
    treat_null_as_missing: bool = True,
) -> dict[str, Any]:
    """
    Deep merge two dicts following Helm values merging semantics:
    - Nested dicts are merged recursively.
    - Lists and scalars in `override` replace `base` completely.
    - When `treat_null_as_missing=True`, setting a key to `None` (`null`) in
      `override` deletes/unsets that key from `base` (Helm `--values` behavior).
    """
    result = dict(base)
    for key, value in override.items():
        if value is None and treat_null_as_missing:
            result.pop(key, None)
        elif (
            key in result
            and isinstance(result[key], dict)
            and isinstance(value, dict)
        ):
            result[key] = deep_merge(result[key], value, treat_null_as_missing=treat_null_as_missing)
        else:
            result[key] = value
    return result


def discover_chart_directories(
    repo_path: Path,
    file_list: list[str] | None = None,
) -> list[str]:
    """Find directories containing Helm charts (`Chart.yaml` or `Chart.yml`)."""
    chart_dirs = []
    if file_list is not None:
        for f in file_list:
            name = Path(f).name
            if name in ("Chart.yaml", "Chart.yml"):
                chart_dir = str(Path(f).parent).replace("\\", "/")
                if chart_dir == ".":
                    chart_dir = ""
                chart_dirs.append(chart_dir)
    else:
        for pattern in ("Chart.yaml", "Chart.yml"):
            for chart_file in Path(repo_path).rglob(pattern):
                rel = chart_file.parent.relative_to(repo_path)
                rel_str = str(rel).replace("\\", "/")
                chart_dirs.append("" if rel_str == "." else rel_str)
    return sorted(set(chart_dirs))


def discover_env_values_files(
    file_list: list[str],
    chart_dir: str,
    env_patterns: dict[str, list[str]] | None = None,
) -> dict[str, str]:
    """Discover environment-specific values files for a chart."""
    if env_patterns is None:
        env_cfg = get_section("environments")
        env_patterns = env_cfg.get("name_patterns", {
            "production": ["prod", "production", "prd", "live"],
            "staging": ["staging", "stg", "stage", "preprod", "pre-prod"],
            "development": ["dev", "development", "local"],
            "testing": ["test", "testing", "qa", "uat"],
        })

    discovered: dict[str, str] = {}
    chart_prefix = chart_dir.rstrip("/") + "/" if chart_dir else ""
    file_set = set(file_list)

    for env_name, variants in env_patterns.items():
        for variant in variants:
            candidates = [
                f"{chart_prefix}values-{variant}.yaml",
                f"{chart_prefix}values-{variant}.yml",
                f"{chart_prefix}values.{variant}.yaml",
                f"{chart_prefix}values.{variant}.yml",
                f"{chart_prefix}{variant}/values.yaml",
                f"{chart_prefix}{variant}/values.yml",
                f"{chart_prefix}environments/{variant}/values.yaml",
                f"{chart_prefix}envs/{variant}/values.yaml",
                f"{chart_prefix}deploy/{variant}/values.yaml",
            ]
            if chart_dir:
                parent = str(Path(chart_dir).parent).replace("\\", "/")
                if parent != ".":
                    candidates.extend([
                        f"{parent}/values-{variant}.yaml",
                        f"{parent}/values-{variant}.yml",
                        f"{parent}/{variant}/values.yaml",
                        f"{parent}/environments/{variant}/values.yaml",
                    ])

            for candidate in candidates:
                if candidate in file_set:
                    discovered[env_name] = candidate
                    break
            if env_name in discovered:
                break

    return discovered


def render_helm_template(
    repo_path: Path,
    chart_dir: str,
    values_file: str | None = None,
    release_name: str = "configdrift",
    values_override_content: str | None = None,
    timeout_seconds: int = 60,
) -> tuple[list[dict[str, Any]], str, str]:
    """
    Execute `helm template` for a chart + environment values file when `helm` is installed.

    Returns `(rendered_docs, status, error_message)` where status is
    `'rendered'`, `'unavailable'`, or `'error'`.
    """
    if not shutil.which("helm"):
        return [], "unavailable", "helm CLI binary is not installed"

    chart_path = Path(repo_path) / chart_dir if chart_dir else Path(repo_path)
    if not chart_path.exists():
        return [], "error", f"Chart path does not exist: {chart_path}"

    cmd = ["helm", "template", release_name, str(chart_path)]
    tmp_file = None
    try:
        if values_override_content is not None:
            tmp_file = tempfile.NamedTemporaryFile("w", suffix=".yaml", delete=False, encoding="utf-8")
            tmp_file.write(values_override_content)
            tmp_file.close()
            cmd.extend(["-f", tmp_file.name])
        elif values_file:
            vf_path = Path(repo_path) / values_file
            if vf_path.exists():
                cmd.extend(["-f", str(vf_path)])

        res = subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            timeout=timeout_seconds,
            encoding="utf-8",
            errors="replace",
        )
        if res.returncode != 0:
            return [], "error", res.stderr.strip() or f"helm exited with code {res.returncode}"

        docs = parse_multi_document_yaml(res.stdout, source=str(chart_path))
        return docs, "rendered", ""
    except subprocess.TimeoutExpired:
        return [], "error", f"helm template timed out after {timeout_seconds}s"
    except Exception as e:
        return [], "error", str(e)
    finally:
        if tmp_file is not None:
            Path(tmp_file.name).unlink(missing_ok=True)


def parse_helm_chart(
    repo_path: Path,
    chart_dir: str,
    file_list: list[str],
    env_patterns: dict[str, list[str]] | None = None,
    file_reader=None,
    redact_secrets: bool = True,
    render_templates: bool = False,
) -> HelmChart | None:
    """Parse a Helm chart with defaults, env overrides, and optional `helm template` rendering."""
    warnings: list[str] = []
    if file_reader is None:
        def file_reader(path: str) -> str:
            return (Path(repo_path) / path).read_text(encoding="utf-8", errors="replace")

    chart_prefix = chart_dir.rstrip("/") + "/" if chart_dir else ""

    # 1. Chart.yaml / Chart.yml
    chart_meta: dict[str, Any] = {}
    chart_yaml_path = f"{chart_prefix}Chart.yaml"
    if chart_yaml_path not in file_list and f"{chart_prefix}Chart.yml" in file_list:
        chart_yaml_path = f"{chart_prefix}Chart.yml"
    try:
        chart_meta = parse_yaml(file_reader(chart_yaml_path), chart_yaml_path)
    except (YAMLParseError, FileNotFoundError, OSError) as e:
        warnings.append(f"Failed to parse Chart.yaml: {e}")
        logger.warning(f"Chart.yaml parse error at {chart_yaml_path}: {e}")

    # 2. Default values.yaml
    default_values: dict[str, Any] = {}
    defaults_path = f"{chart_prefix}values.yaml"
    try:
        default_values = parse_yaml(file_reader(defaults_path), defaults_path)
    except (YAMLParseError, FileNotFoundError, OSError) as e:
        warnings.append(f"Failed to parse default values.yaml: {e}")
        logger.warning(f"Default values parse error at {defaults_path}: {e}")

    # 3. Environment values
    env_file_map = discover_env_values_files(file_list, chart_dir, env_patterns)
    env_values: dict[str, dict[str, Any]] = {}
    raw_env_contents: dict[str, str] = {}

    for env_name, env_file in env_file_map.items():
        try:
            content = file_reader(env_file)
            raw_env_contents[env_name] = content
            env_values[env_name] = parse_yaml(content, env_file)
            logger.info(f"Parsed {env_name} values from {env_file}")
        except (YAMLParseError, FileNotFoundError, OSError) as e:
            warnings.append(f"Failed to parse {env_name} values ({env_file}): {e}")
            logger.warning(f"Env values parse error: {env_file}: {e}")

    if not env_values:
        logger.info(f"No environment-specific values found for chart at {chart_dir}")
        return None

    if len(env_values) < 2 and not default_values:
        warnings.append("Only one environment found and no defaults — limited comparison possible")

    # 4. Optional `helm template` rendering
    rendered_manifests: dict[str, list[dict[str, Any]]] = {}
    render_status: dict[str, str] = {}
    render_errors: dict[str, str] = {}
    if render_templates:
        for env_name, env_file in env_file_map.items():
            if env_name not in env_values:
                continue
            docs, status, err = render_helm_template(
                repo_path=repo_path,
                chart_dir=chart_dir,
                values_file=env_file,
                values_override_content=raw_env_contents.get(env_name),
            )
            render_status[env_name] = status
            if err:
                render_errors[env_name] = err
                warnings.append(f"helm template ({env_name}): {err}")
            if status == "rendered":
                rendered_manifests[env_name] = [
                    redact_config_tree(d) if redact_secrets else d for d in docs
                ]

    # 5. Apply secret redaction (salted hash preserves diff signal without leaking plaintext)
    if redact_secrets:
        default_values = redact_config_tree(default_values)
        env_values = {
            env: redact_config_tree(vals)
            for env, vals in env_values.items()
        }

    return HelmChart(
        chart_path=chart_dir,
        chart_meta=chart_meta,
        default_values=default_values,
        env_values=env_values,
        env_file_map=env_file_map,
        parse_warnings=warnings,
        rendered_manifests=rendered_manifests,
        render_status=render_status,
        render_errors=render_errors,
    )
