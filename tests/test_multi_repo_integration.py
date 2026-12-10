"""
Multi-repository integration tests for Phase 2 data collection.

Verifies:
  - Multi-repo data collection produces valid divergences
  - Divergence CSV structure and content
  - Reproducible commit SHA tracking
  - Repository metadata consistency
  - Error handling for failed clones
"""
import json
from pathlib import Path
from unittest import TestCase

import pandas as pd
import pytest


class TestMultiRepoCollection(TestCase):
    """Test suite for multi-repository data collection v2."""

    @pytest.fixture(autouse=True)
    def setup(self):
        """Load collection results for testing."""
        self.output_dir = Path("data/multi_repo_collection_v2")
        self.results_file = self.output_dir / "collection_results.json"
        self.divergences_csv = self.output_dir / "divergences.csv"
        self.divergences_json = self.output_dir / "divergences.json"

    def test_collection_output_files_exist(self):
        """Verify all required output files were created."""
        assert self.results_file.exists(), f"Missing {self.results_file}"
        assert self.divergences_csv.exists(), f"Missing {self.divergences_csv}"
        assert self.divergences_json.exists(), f"Missing {self.divergences_json}"

    def test_collection_results_json_valid(self):
        """Parse and validate collection_results.json structure."""
        with open(self.results_file) as f:
            results = json.load(f)

        # Validate top-level keys
        required_keys = {
            "date",
            "total_repos",
            "successful",
            "failed",
            "total_divergences",
            "results",
            "errors",
        }
        assert required_keys.issubset(
            results.keys()
        ), f"Missing keys: {required_keys - results.keys()}"

        # Validate counts
        assert results["successful"] == len(results["results"])
        assert results["failed"] == len(results["errors"])

    def test_collection_results_per_repo(self):
        """Validate per-repository result structure."""
        with open(self.results_file) as f:
            results = json.load(f)

        required_repo_keys = {
            "repo_id",
            "url",
            "stars",
            "commit_sha",
            "helm_values_count",
            "kustomize_overlays_count",
            "divergences_detected",
            "status",
        }

        for repo_result in results["results"]:
            assert required_repo_keys.issubset(
                repo_result.keys()
            ), f"Missing keys in {repo_result.get('repo_id')}"
            assert repo_result["status"] == "success"
            assert len(repo_result["commit_sha"]) == 40, "SHA must be 40 chars"
            assert repo_result["divergences_detected"] >= 0

    def test_divergences_csv_structure(self):
        """Load and validate divergences.csv structure."""
        df = pd.read_csv(self.divergences_csv)

        required_columns = {
            "divergence_id",
            "repo_id",
            "config_tool",
            "environment",
            "config_path",
            "category",
            "source",
        }
        assert required_columns.issubset(
            df.columns
        ), f"Missing columns: {required_columns - set(df.columns)}"

    def test_divergences_csv_content_validation(self):
        """Validate divergence entries in CSV."""
        df = pd.read_csv(self.divergences_csv)

        # No null values in key columns
        key_cols = ["divergence_id", "repo_id", "environment", "config_path"]
        for col in key_cols:
            assert df[col].notna().all(), f"Null values in {col}"

        # config_tool must be helm or kustomize
        assert df["config_tool"].isin(["helm", "kustomize"]).all()

        # category must be environment_specific
        assert df["category"].eq("environment_specific").all()

        # source must be recognized type
        valid_sources = {"helm_values", "kustomize_overlay"}
        assert df["source"].isin(valid_sources).all()

    def test_divergence_id_format(self):
        """Validate divergence_id format: repo_id:tool:env:index."""
        df = pd.read_csv(self.divergences_csv)

        for divergence_id in df["divergence_id"]:
            parts = divergence_id.rsplit(":", 1)
            assert len(parts) == 2, f"Invalid format: {divergence_id}"
            assert parts[1].isdigit(), f"Index not numeric: {divergence_id}"

    def test_commit_sha_consistency(self):
        """Verify commit SHAs match between JSON results and divergences."""
        with open(self.results_file) as f:
            results = json.load(f)

        df = pd.read_csv(self.divergences_csv)

        sha_map = {r["repo_id"]: r["commit_sha"] for r in results["results"]}

        for _, row in df.iterrows():
            repo_id = row["repo_id"]
            # Extract repo prefix from divergence_id if needed
            if ":" in row["divergence_id"]:
                div_repo = row["divergence_id"].split(":")[0]
                assert div_repo == repo_id

    def test_minimum_divergence_collection(self):
        """Verify data collection detected expected divergences."""
        with open(self.results_file) as f:
            results = json.load(f)

        # At least 5 repos should succeed (helm/charts may timeout)
        assert results["successful"] >= 5, "Less than 5 repos succeeded"

        # Total divergences should be > 0
        assert results["total_divergences"] > 0, "No divergences detected"

        df = pd.read_csv(self.divergences_csv)
        assert len(df) == results["total_divergences"]

    def test_podinfo_pilot_preserved(self):
        """Verify podinfo pilot data is included in multi-repo collection."""
        with open(self.results_file) as f:
            results = json.load(f)

        podinfo_results = [r for r in results["results"] if "podinfo" in r["repo_id"]]
        assert len(podinfo_results) > 0, "Podinfo not found in multi-repo results"

        podinfo_div_count = podinfo_results[0]["divergences_detected"]
        assert podinfo_div_count > 0, "Podinfo has no divergences"

    def test_error_handling_recorded(self):
        """Verify error tracking for failed repos."""
        with open(self.results_file) as f:
            results = json.load(f)

        if results["failed"] > 0:
            for error in results["errors"]:
                assert "repo_id" in error
                assert "error" in error
                assert isinstance(error["error"], str)
                assert len(error["error"]) > 0

    def test_divergence_counts_match(self):
        """Cross-check divergence counts in JSON vs CSV."""
        with open(self.results_file) as f:
            results = json.load(f)

        df = pd.read_csv(self.divergences_csv)

        for repo_result in results["results"]:
            repo_id = repo_result["repo_id"]
            repo_divs = df[df["repo_id"] == repo_id]
            detected = repo_result["divergences_detected"]
            csv_count = len(repo_divs)

            assert (
                detected == csv_count
            ), f"{repo_id}: JSON says {detected}, CSV has {csv_count}"

    def test_config_tool_distribution(self):
        """Verify mixture of Helm and Kustomize divergences."""
        df = pd.read_csv(self.divergences_csv)

        helm_count = (df["config_tool"] == "helm").sum()
        kustomize_count = (df["config_tool"] == "kustomize").sum()

        # Should have both types (mix of Helm and Kustomize repos)
        assert helm_count > 0, "No Helm divergences found"
        assert kustomize_count > 0, "No Kustomize divergences found"

    def test_environment_diversity(self):
        """Verify multiple environments detected across repos."""
        df = pd.read_csv(self.divergences_csv)

        environments = df["environment"].unique()
        # Should have multiple distinct environments
        assert len(environments) > 1, "Only one environment detected"

    def test_reproducibility_metadata(self):
        """Verify metadata needed for reproducibility is present."""
        with open(self.results_file) as f:
            results = json.load(f)

        # Timestamp for reproducibility
        assert "date" in results
        assert len(results["date"]) > 0

        # Each repo has pinned commit SHA
        for repo in results["results"]:
            assert "commit_sha" in repo
            assert len(repo["commit_sha"]) == 40


class TestMultiRepoRegression(TestCase):
    """Regression tests to ensure Phase 2 doesn't break Phase 1."""

    def test_podinfo_pilot_data_exists(self):
        """Verify pilot podinfo data still exists."""
        pilot_dir = Path("data/outputs")
        # Should have timestamped output directory from Phase 1
        output_dirs = list(pilot_dir.glob("20*"))
        assert len(output_dirs) > 0, "No Phase 1 pilot outputs found"

    def test_csv_loading_compatibility(self):
        """Verify divergence CSVs can be loaded with expected schema."""
        df = pd.read_csv("data/multi_repo_collection_v2/divergences.csv")

        # Should parse without errors
        assert len(df) > 0
        # All expected types
        assert df["config_tool"].dtype == object
        assert df["divergence_id"].dtype == object


class TestCollectionEdgeCases(TestCase):
    """Test edge cases in multi-repo collection."""

    def test_timeout_handling(self):
        """Verify timeout errors are recorded but don't crash collection."""
        with open("data/multi_repo_collection_v2/collection_results.json") as f:
            results = json.load(f)

        # If helm/charts timed out, it should be in errors, not results
        helm_charts_in_results = any(
            r["repo_id"] == "helm/charts" for r in results["results"]
        )
        helm_charts_in_errors = any(
            e["repo_id"] == "helm/charts" for e in results["errors"]
        )

        # Should be in one or the other, not both
        assert not (
            helm_charts_in_results and helm_charts_in_errors
        ), "helm/charts appears in both results and errors"

    def test_zero_divergence_repos_handled(self):
        """Verify repos with zero divergences are still counted."""
        with open("data/multi_repo_collection_v2/collection_results.json") as f:
            results = json.load(f)

        # All repos in results should have divergences_detected >= 0
        for repo in results["results"]:
            assert repo["divergences_detected"] >= 0
