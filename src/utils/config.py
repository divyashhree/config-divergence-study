"""
Central configuration loader for ConfigDrift.

Loads `config/study_config.yaml` and provides typed accessor helpers so all
pipeline stages share a single source of truth for parameters and paths.
"""
from functools import lru_cache
from pathlib import Path
from typing import Any

import yaml

PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent
DEFAULT_CONFIG_PATH = PROJECT_ROOT / "config" / "study_config.yaml"


@lru_cache(maxsize=4)
def load_study_config(config_path: str | Path | None = None) -> dict[str, Any]:
    """Load and cache the study YAML configuration."""
    path = Path(config_path) if config_path else DEFAULT_CONFIG_PATH
    if not path.exists():
        return {}
    with open(path, "r", encoding="utf-8") as f:
        data = yaml.safe_load(f) or {}
    return data


def get_section(section: str, config_path: str | Path | None = None) -> dict[str, Any]:
    """Return a top-level section from study_config.yaml."""
    cfg = load_study_config(config_path)
    return dict(cfg.get(section, {}))


def resolve_project_path(rel_or_abs: str | Path) -> Path:
    """Resolve a path relative to PROJECT_ROOT if not already absolute."""
    p = Path(rel_or_abs)
    return p if p.is_absolute() else PROJECT_ROOT / p
