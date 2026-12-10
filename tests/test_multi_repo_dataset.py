"""Unit tests for multi-repository dataset construction helpers."""
from __future__ import annotations

import subprocess
import sys
from pathlib import Path

import pytest

PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

import run_pipeline
from scripts.check_dataset_quality import month_gaps
from src.parsing.filters import filter_deployment_files, is_excluded_deployment_path


def test_filter_excludes_fixture_and_example_paths():
    paths = [
        "deploy/overlays/production/kustomization.yaml",
        "deploy/overlays/staging/kustomization.yaml",
        "applicationset/examples/git-generator/values-production.yaml",
        "util/helm/testdata/redis/values-production.yaml",
        "docs/samples/overlays/dev/kustomization.yaml",
        "vendor/chart/values-prod.yaml",
    ]
    filtered = filter_deployment_files(paths)
    assert "deploy/overlays/production/kustomization.yaml" in filtered
    assert "deploy/overlays/staging/kustomization.yaml" in filtered
    assert all("examples" not in p and "testdata" not in p for p in filtered)
    assert all("docs" not in p and "vendor" not in p for p in filtered)


def test_filter_keeps_legitimate_test_environment():
    assert not is_excluded_deployment_path("deploy/overlays/test/kustomization.yaml")
    assert not is_excluded_deployment_path("deploy/overlays/testing/kustomization.yaml")
    assert is_excluded_deployment_path("testdata/deploy/overlays/test/kustomization.yaml")


def test_stage_range_parser_supports_comma_lists():
    assert run_pipeline._parse_stage_range("4-8,12-15") == [4, 5, 6, 7, 8, 12, 13, 14, 15]
    assert run_pipeline._parse_stage_range("5") == [5]
    assert run_pipeline._parse_stage_range("1-3") == [1, 2, 3]


def test_month_gaps_reports_only_interior_missing_months():
    assert month_gaps(["2024-01", "2024-02", "2024-04", "2024-05"]) == ["2024-03"]
    assert month_gaps(["2024-12", "2025-02"]) == ["2025-01"]
    assert month_gaps(["2024-01", "2024-02"]) == []
    assert month_gaps([]) == []


def _git(repo: Path, *args: str) -> str:
    return subprocess.run(
        ["git", *args], cwd=repo, capture_output=True, text=True, check=True
    ).stdout.strip()


@pytest.mark.skipif(
    subprocess.run(["git", "--version"], capture_output=True).returncode != 0,
    reason="git is required",
)
def test_materialized_commit_reads_historical_tree(tmp_path):
    repo = tmp_path / "repo"
    repo.mkdir()
    _git(repo, "init")
    _git(repo, "config", "user.email", "test@example.com")
    _git(repo, "config", "user.name", "Test")
    values = repo / "values.yaml"
    values.write_text("replicas: 1\n", encoding="utf-8")
    _git(repo, "add", "values.yaml")
    _git(repo, "commit", "-m", "first")
    first_sha = _git(repo, "rev-parse", "HEAD")
    values.write_text("replicas: 5\n", encoding="utf-8")
    _git(repo, "add", "values.yaml")
    _git(repo, "commit", "-m", "second")

    from run_pipeline import _materialized_commit

    with _materialized_commit(repo, first_sha) as snapshot:
        assert (snapshot / "values.yaml").read_text(encoding="utf-8") == "replicas: 1\n"
    assert values.read_text(encoding="utf-8") == "replicas: 5\n"
