"""
Integration tests for Phase 2 pipeline stages:
  - Divergence validation and deduplication
  - L1 heuristic classification
  - Annotation task generation
  - Maintenance mining (placeholder)
  - Research analysis
"""
import json
from pathlib import Path
from unittest import TestCase

import pandas as pd
import pytest


class TestDivergenceValidation(TestCase):
    """Test divergence validation stage."""
    
    @pytest.fixture(autouse=True)
    def setup(self):
        """Load divergence data."""
        self.div_csv = Path("data/multi_repo_collection_v2/divergences.csv")
        self.df = pd.read_csv(self.div_csv)
    
    def test_no_exact_duplicates(self):
        """Verify no exact duplicate divergences."""
        dups = self.df.duplicated(
            subset=["repo_id", "config_tool", "environment", "config_path"]
        )
        assert not dups.any(), f"Found {dups.sum()} exact duplicates"
    
    def test_all_records_valid_structure(self):
        """Verify all divergence records are structurally valid."""
        for _, row in self.df.iterrows():
            # Format: repo:tool:env:index
            parts = row["divergence_id"].rsplit(":", 1)
            assert len(parts) == 2, f"Invalid format: {row['divergence_id']}"
            assert parts[1].isdigit(), f"Non-numeric index: {row['divergence_id']}"
            
            # Repo in ID matches repo column
            div_repo = row["divergence_id"].split(":")[0]
            assert div_repo == row["repo_id"], f"Repo mismatch in {row['divergence_id']}"
    
    def test_environment_diversity(self):
        """Verify multiple distinct environments detected."""
        environments = self.df["environment"].unique()
        assert len(environments) >= 5, "Expected at least 5 distinct environments"
    
    def test_tool_distribution_balanced(self):
        """Verify balanced representation of configuration tools."""
        helm_count = (self.df["config_tool"] == "helm").sum()
        kustomize_count = (self.df["config_tool"] == "kustomize").sum()
        
        # Should be reasonably balanced (not perfectly required)
        assert helm_count > 0 and kustomize_count > 0, "Missing tool representation"
        ratio = max(helm_count, kustomize_count) / min(helm_count, kustomize_count)
        assert ratio <= 2.0, f"Tools too imbalanced: {ratio:.1f}x"


class TestClassification(TestCase):
    """Test L1 heuristic classification."""
    
    @pytest.fixture(autouse=True)
    def setup(self):
        """Load classification results."""
        self.class_json = Path("data/divergence_classification/classifications.json")
        with open(self.class_json) as f:
            self.classifications = json.load(f)
    
    def test_all_divergences_classified(self):
        """Verify all divergences have classification results."""
        div_csv = Path("data/multi_repo_collection_v2/divergences.csv")
        df = pd.read_csv(div_csv)
        
        assert len(self.classifications) == len(
            df
        ), f"Divergence count mismatch: {len(self.classifications)} vs {len(df)}"
    
    def test_classification_schema_valid(self):
        """Verify classification schema."""
        required_fields = {
            "divergence_id",
            "repo_id",
            "resource_type",
            "operational_category",
            "likely_intent",
            "impact_level",
            "confidence",
            "evidence",
            "limitations",
        }
        
        for classification in self.classifications:
            missing = required_fields - set(classification.keys())
            assert not missing, f"Missing fields in {classification.get('divergence_id')}: {missing}"
    
    def test_valid_confidence_values(self):
        """Verify confidence values are from allowed set."""
        valid_confidences = {"high", "medium", "low"}
        
        for c in self.classifications:
            assert c["confidence"] in valid_confidences, f"Invalid confidence: {c['confidence']}"
    
    def test_valid_impact_levels(self):
        """Verify impact levels are from allowed set."""
        valid_impacts = {"high", "medium", "low", "unknown"}
        
        for c in self.classifications:
            assert c["impact_level"] in valid_impacts, f"Invalid impact: {c['impact_level']}"
    
    def test_evidence_provided(self):
        """Verify evidence is provided for classifications."""
        for c in self.classifications:
            assert len(c.get("evidence", "")) > 0, f"No evidence for {c['divergence_id']}"
    
    def test_limitations_documented(self):
        """Verify limitations are documented."""
        for c in self.classifications:
            assert len(c.get("limitations", "")) > 0, f"No limitations for {c['divergence_id']}"


class TestAnnotationTasks(TestCase):
    """Test annotation task generation."""
    
    @pytest.fixture(autouse=True)
    def setup(self):
        """Load annotation tasks."""
        self.tasks_json = Path("data/annotation_tasks/annotation_tasks.json")
        with open(self.tasks_json) as f:
            self.tasks = json.load(f)
    
    def test_tasks_generated_for_all_divergences(self):
        """Verify one task per divergence."""
        div_csv = Path("data/multi_repo_collection_v2/divergences.csv")
        df = pd.read_csv(div_csv)
        
        assert len(self.tasks) == len(
            df
        ), f"Task count mismatch: {len(self.tasks)} vs {len(df)}"
    
    def test_task_schema_valid(self):
        """Verify annotation task schema."""
        required_fields = {
            "item_id",
            "original_id",
            "repository",
            "configuration_tool",
            "environment_name",
            "config_path",
            "label_options",
            "annotator_instructions",
        }
        
        for task in self.tasks:
            missing = required_fields - set(task.keys())
            assert not missing, f"Missing fields in task: {missing}"
    
    def test_valid_label_options(self):
        """Verify label options available."""
        valid_labels = {"intentional", "accidental", "undetermined"}
        
        for task in self.tasks:
            labels = set(task["label_options"].keys())
            assert labels == valid_labels, f"Invalid label options: {labels}"
    
    def test_anonymized_item_ids(self):
        """Verify item IDs are anonymized (not direct divergence IDs)."""
        for task in self.tasks:
            item_id = task["item_id"]
            # Item ID should be in format ITEM_XXXXXXXX
            assert item_id.startswith("ITEM_"), f"Non-anonymized ID: {item_id}"
            assert len(item_id) == 13, f"Invalid ID format: {item_id}"  # ITEM_8hexdigits
    
    def test_instruction_completeness(self):
        """Verify annotation instructions are provided."""
        for task in self.tasks:
            instructions = task["annotator_instructions"]
            assert len(instructions) > 50, f"Instructions too brief for {task['item_id']}"
            assert any(
                word in instructions.lower() for word in ["intentional", "accidental", "undetermined"]
            ), "Instructions missing label definitions"


class TestAnnotationResults(TestCase):
    """Test annotation result handling."""
    
    @pytest.fixture(autouse=True)
    def setup(self):
        """Load simulated annotations."""
        self.results_json = Path("data/annotation_results/simulated_annotations.json")
        if self.results_json.exists():
            with open(self.results_json) as f:
                self.results = json.load(f)
        else:
            self.results = None
    
    def test_simulated_annotations_valid(self):
        """Verify simulated annotations are valid if present."""
        if self.results is None:
            pytest.skip("Simulated annotations not yet generated")
        
        required_fields = {"annotations", "metadata"}
        assert required_fields.issubset(
            self.results.keys()
        ), f"Missing fields: {required_fields - set(self.results.keys())}"
        
        annotations = self.results["annotations"]
        assert len(annotations) > 0, "No annotations in results"
        
        for ann in annotations:
            assert "item_id" in ann and "label" in ann, f"Incomplete annotation: {ann}"
            valid_labels = {"intentional", "accidental", "undetermined"}
            assert ann["label"] in valid_labels, f"Invalid label: {ann['label']}"


class TestResearchAnalysis(TestCase):
    """Test research analysis outputs."""
    
    @pytest.fixture(autouse=True)
    def setup(self):
        """Load research analysis."""
        self.analysis_json = Path("data/research_analysis/phase2_research_summary.json")
        if self.analysis_json.exists():
            with open(self.analysis_json) as f:
                self.analysis = json.load(f)
        else:
            self.analysis = None
    
    def test_research_summary_exists(self):
        """Verify research analysis was generated."""
        assert self.analysis is not None, "Research analysis not found"
    
    def test_analysis_schema_valid(self):
        """Verify analysis schema."""
        required_fields = {
            "phase",
            "total_divergences",
            "repositories",
            "environments",
            "configuration_tools",
            "sample_adequacy",
            "research_questions",
        }
        
        missing = required_fields - set(self.analysis.keys())
        assert not missing, f"Missing fields in analysis: {missing}"
    
    def test_sample_size_documented(self):
        """Verify sample size limitations are addressed."""
        adequacy = self.analysis["sample_adequacy"]
        assert "by_repository" in adequacy, "Missing sample adequacy by repository"
        assert "limitations" in adequacy["by_repository"], "Missing limitations"


class TestPipelineReproducibility(TestCase):
    """Test reproducibility of multi-repository pipeline."""
    
    def test_collection_commit_shas_recorded(self):
        """Verify all repository commit SHAs are recorded."""
        collection_json = Path("data/multi_repo_collection_v2/collection_results.json")
        with open(collection_json) as f:
            results = json.load(f)
        
        for repo_result in results["results"]:
            sha = repo_result.get("commit_sha")
            assert sha is not None and len(sha) == 40, f"Invalid SHA for {repo_result['repo_id']}"
    
    def test_collection_timestamp_recorded(self):
        """Verify collection timestamp for reproducibility."""
        collection_json = Path("data/multi_repo_collection_v2/collection_results.json")
        with open(collection_json) as f:
            results = json.load(f)
        
        assert "date" in results and len(results["date"]) > 0, "Missing collection timestamp"
    
    def test_divergence_to_repository_linkage(self):
        """Verify divergences can be linked back to repositories."""
        div_csv = Path("data/multi_repo_collection_v2/divergences.csv")
        collection_json = Path("data/multi_repo_collection_v2/collection_results.json")
        
        df = pd.read_csv(div_csv)
        with open(collection_json) as f:
            collection = json.load(f)
        
        repo_ids = {r["repo_id"] for r in collection["results"]}
        div_repo_ids = set(df["repo_id"].unique())
        
        # All divergence repos should be in collection
        assert div_repo_ids.issubset(repo_ids), f"Unknown repos in divergences: {div_repo_ids - repo_ids}"


class TestE2EWorkflow(TestCase):
    """End-to-end workflow tests."""
    
    def test_complete_pipeline_artifacts_exist(self):
        """Verify all major pipeline outputs exist."""
        required_files = [
            Path("data/multi_repo_collection_v2/divergences.csv"),
            Path("data/divergence_classification/classifications.json"),
            Path("data/annotation_tasks/annotation_tasks.json"),
            Path("data/annotation_results/simulated_annotations.json"),
            Path("data/research_analysis/phase2_research_summary.json"),
        ]
        
        for file_path in required_files:
            assert file_path.exists(), f"Missing pipeline artifact: {file_path}"
    
    def test_data_consistency_across_stages(self):
        """Verify data consistency across pipeline stages."""
        div_csv = Path("data/multi_repo_collection_v2/divergences.csv")
        class_json = Path("data/divergence_classification/classifications.json")
        
        df = pd.read_csv(div_csv)
        with open(class_json) as f:
            classifications = json.load(f)
        
        # Same number of divergences through pipeline
        assert len(df) == len(
            classifications
        ), f"Divergence count mismatch between stages: {len(df)} vs {len(classifications)}"
        
        # All divergence IDs in classifications
        div_ids = set(df["divergence_id"])
        class_ids = {c["divergence_id"] for c in classifications}
        assert div_ids == class_ids, f"Divergence ID mismatch"
