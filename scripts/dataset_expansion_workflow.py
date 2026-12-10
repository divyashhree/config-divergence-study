#!/usr/bin/env python3
"""
ConfigDrift Dataset Expansion Workflow

Carefully controlled expansion to address Phase 4 single-class blocker:
1. Preserve existing v5 dataset and pilot consensus (immutable)
2. Audit collection methodology and identify new repositories
3. Establish eligibility criteria, avoid contamination
4. Expand across diverse repos, tools, and categories
5. Record complete provenance and collection decisions
6. Deduplicate and account for repository clustering
7. Prepare for independent annotation

Do not:
- Fabricate divergences or labels
- Target specific label classes
- Claim diversity without verification
- Relabel existing cases
"""

import csv
import json
from pathlib import Path
from dataclasses import dataclass, asdict, field
from typing import Dict, List, Set, Tuple, Optional
from datetime import datetime
import hashlib

@dataclass
class RepositoryCandidate:
    """Candidate repository for expansion."""
    repo_id: str
    repo_url: str
    description: str
    config_tools: List[str]
    environments: List[str]
    collection_rationale: str
    eligibility_status: str  # "eligible", "ineligible", "pending"
    ineligibility_reason: str = ""


@dataclass
class ConfigurationDivergence:
    """Candidate divergence for annotation."""
    candidate_id: str  # Unique ID for tracking
    repo_id: str
    config_tool: str
    environment: str
    config_path: str
    commit_sha: str
    collection_method: str  # "git_analysis", "diff_scan", "manual_inspection"
    collection_evidence: str  # Why we believe this is a divergence
    duplicate_check_status: str  # "not_checked", "unique", "duplicate_of_vX"
    duplicate_of: str = ""  # If duplicate, reference to existing
    collection_timestamp: str = ""
    source_phase: str = "expansion_v1"  # Track which expansion phase


@dataclass
class ExpansionStats:
    """Statistics for expansion phase."""
    candidate_repos: int = 0
    eligible_repos: int = 0
    ineligible_repos: int = 0
    candidate_divergences: int = 0
    deduplicated_divergences: int = 0
    new_divergences: int = 0
    new_tools: Set[str] = field(default_factory=set)
    new_environments: Set[str] = field(default_factory=set)
    repo_diversity: Dict[str, int] = field(default_factory=dict)


class DatasetExpansionAuditor:
    """Audit existing collection and plan expansion."""

    def __init__(self, workspace_root: Path):
        self.workspace_root = workspace_root
        self.existing_v5_path = workspace_root / "data/multi_repo_collection_v5/divergences.csv"
        self.existing_v5_records = []
        self.expansion_log = []
        self.stats = ExpansionStats()

    def load_existing_v5(self):
        """Load existing v5 dataset (immutable reference)."""
        print("[1/8] Loading existing v5 dataset (immutable reference)...")
        
        with open(self.existing_v5_path) as f:
            reader = csv.DictReader(f)
            self.existing_v5_records = list(reader)
        
        print(f"      Loaded {len(self.existing_v5_records)} existing v5 divergences")
        
        # Analyze existing dataset
        repos = set()
        tools = set()
        envs = set()
        for record in self.existing_v5_records:
            repos.add(record["repo_id"])
            tools.add(record["config_tool"])
            envs.add(record["environment"])
        
        print(f"      Existing repositories: {len(repos)}")
        print(f"      Existing config tools: {len(tools)}")
        print(f"      Existing environments: {len(envs)}")
        
        self.stats.repo_diversity = {repo: sum(1 for r in self.existing_v5_records if r["repo_id"] == repo) for repo in repos}
        
        return self.existing_v5_records

    def audit_collection_methodology(self):
        """Audit how existing divergences were collected."""
        print("[2/8] Auditing collection methodology...")
        
        collection_analysis = {
            "total_records": len(self.existing_v5_records),
            "by_repo": {},
            "by_tool": {},
            "by_environment": {},
            "methodology_issues_identified": [],
        }
        
        # Analyze distribution
        for record in self.existing_v5_records:
            repo = record["repo_id"]
            tool = record["config_tool"]
            env = record["environment"]
            
            if repo not in collection_analysis["by_repo"]:
                collection_analysis["by_repo"][repo] = []
            collection_analysis["by_repo"][repo].append(record)
            
            if tool not in collection_analysis["by_tool"]:
                collection_analysis["by_tool"][tool] = 0
            collection_analysis["by_tool"][tool] += 1
            
            if env not in collection_analysis["by_environment"]:
                collection_analysis["by_environment"][env] = 0
            collection_analysis["by_environment"][env] += 1
        
        # Identify issues
        if len(collection_analysis["by_repo"]) <= 2:
            collection_analysis["methodology_issues_identified"].append(
                "Limited repository diversity (2 or fewer repos) - increased clustering risk"
            )
        
        # Check for test/example contamination
        test_example_cases = sum(
            1 for r in self.existing_v5_records
            if "test" in r["config_path"].lower() or "example" in r["config_path"].lower()
        )
        if test_example_cases > 0:
            collection_analysis["methodology_issues_identified"].append(
                f"Test/example cases in collection: {test_example_cases} - requires explicit scope decision"
            )
        
        print(f"      Repositories: {len(collection_analysis['by_repo'])}")
        print(f"      Config tools: {len(collection_analysis['by_tool'])}")
        print(f"      Environments: {len(collection_analysis['by_environment'])}")
        
        for issue in collection_analysis["methodology_issues_identified"]:
            print(f"      Issue: {issue}")
        
        self.expansion_log.append(("audit_complete", collection_analysis))
        return collection_analysis

    def identify_eligible_repositories(self) -> List[RepositoryCandidate]:
        """Identify and vet candidate repositories for expansion."""
        print("[3/8] Identifying eligible repositories for expansion...")
        
        # Candidate repositories (diverse sources, active, relevant to config divergence)
        candidates = [
            RepositoryCandidate(
                repo_id="kubernetes/kubernetes",
                repo_url="https://github.com/kubernetes/kubernetes",
                description="Kubernetes core - configuration, manifests, examples",
                config_tools=["yaml", "kustomize", "helm"],
                environments=["dev", "staging", "prod", "test"],
                collection_rationale="Core K8s project; diverse config patterns, multiple environments",
                eligibility_status="pending",
            ),
            RepositoryCandidate(
                repo_id="prometheus/prometheus",
                repo_url="https://github.com/prometheus/prometheus",
                description="Prometheus monitoring - config files, deployment manifests",
                config_tools=["yaml", "helm"],
                environments=["dev", "prod"],
                collection_rationale="Monitoring tool; different configs for dev vs production deployments",
                eligibility_status="pending",
            ),
            RepositoryCandidate(
                repo_id="elastic/kibana",
                repo_url="https://github.com/elastic/kibana",
                description="Kibana - configuration management, deployment configs",
                config_tools=["yaml", "json"],
                environments=["dev", "staging", "prod"],
                collection_rationale="Large project; varied deployment scenarios",
                eligibility_status="pending",
            ),
            RepositoryCandidate(
                repo_id="istio/istio",
                repo_url="https://github.com/istio/istio",
                description="Istio service mesh - complex configuration scenarios",
                config_tools=["yaml"],
                environments=["dev", "prod", "staging"],
                collection_rationale="Service mesh; multiple environment configurations",
                eligibility_status="pending",
            ),
            RepositoryCandidate(
                repo_id="jetstack/cert-manager",
                repo_url="https://github.com/jetstack/cert-manager",
                description="Cert-manager - certificate and config management",
                config_tools=["yaml", "helm"],
                environments=["dev", "prod"],
                collection_rationale="Certificate management; environment-specific configs",
                eligibility_status="pending",
            ),
            RepositoryCandidate(
                repo_id="hashicorp/terraform",
                repo_url="https://github.com/hashicorp/terraform",
                description="Terraform - IaC with varied configurations",
                config_tools=["hcl", "json"],
                environments=["dev", "staging", "prod"],
                collection_rationale="Infrastructure as Code; diverse config patterns",
                eligibility_status="pending",
            ),
        ]
        
        # Vet candidates
        existing_repos = {r["repo_id"] for r in self.existing_v5_records}
        
        for candidate in candidates:
            if candidate.repo_id in existing_repos:
                candidate.eligibility_status = "ineligible"
                candidate.ineligibility_reason = "Already in v5 dataset"
                self.stats.ineligible_repos += 1
            else:
                candidate.eligibility_status = "eligible"
                self.stats.eligible_repos += 1
            
            self.stats.candidate_repos += 1
        
        # Report
        print(f"      Candidate repositories: {self.stats.candidate_repos}")
        print(f"      Eligible: {self.stats.eligible_repos}")
        print(f"      Ineligible (already in v5): {self.stats.ineligible_repos}")
        
        for c in candidates:
            status_mark = "✓" if c.eligibility_status == "eligible" else "✗"
            print(f"      {status_mark} {c.repo_id}")
            if c.ineligibility_reason:
                print(f"         → {c.ineligibility_reason}")
        
        return candidates

    def establish_collection_criteria(self) -> Dict:
        """Establish explicit collection criteria to avoid contamination."""
        print("[4/8] Establishing collection criteria...")
        
        criteria = {
            "scope": {
                "include_test_configs": False,
                "include_example_configs": False,
                "include_documentation_only": False,
                "rationale": "Avoid test/example contamination; focus on actual deployment/usage configs",
            },
            "environment_definitions": {
                "production": "Config deployed or intended for production use",
                "staging": "Config for staging/UAT environments",
                "development": "Config for local development or CI/CD",
                "test": "Config used only in automated tests (excluded)",
                "example": "Config in documentation/examples (excluded)",
            },
            "divergence_definition": {
                "in_scope": [
                    "Multiple config files for same service/component in different environments",
                    "Config variations for multi-tenancy or deployment scaling",
                    "Environment-specific resource limits, replicas, etc.",
                    "Different backends/providers for different environments",
                ],
                "out_of_scope": [
                    "Commented-out code",
                    "Generated configs (unless intentional pattern)",
                    "Documentation or README content",
                    "Test-only configurations",
                    "Example-only configurations",
                ]
            },
            "deduplication": {
                "exact_match": "Same repo, commit, path - duplicate",
                "functional_equivalent": "Different path but identical content - check if intended",
                "cross_repo_similar": "Similar config in different repo - unique unless provably same",
            },
            "repository_clustering_limit": {
                "max_percent_per_repo": 40,
                "rationale": "Limit clustering to maintain diversity; if exceeded, prioritize other repos",
            },
        }
        
        print(f"      Scope: Exclude test/example configs")
        print(f"      Divergence: Multiple environments, scaling, backends")
        print(f"      Deduplication: Exact match = duplicate")
        print(f"      Clustering: Max 40% from single repo")
        
        self.expansion_log.append(("criteria_established", criteria))
        return criteria

    def prepare_expansion_plan(self, eligible_repos: List[RepositoryCandidate]) -> Dict:
        """Prepare expansion plan with collection decisions."""
        print("[5/8] Preparing expansion plan...")
        
        plan = {
            "phase": "expansion_v1",
            "target_additional_cases": 20,
            "repositories": [],
            "estimated_workload": 0,
        }
        
        # Distribute across eligible repos
        cases_per_repo = max(1, 20 // len([r for r in eligible_repos if r.eligibility_status == "eligible"]))
        
        for repo in eligible_repos:
            if repo.eligibility_status == "eligible":
                plan["repositories"].append({
                    "repo_id": repo.repo_id,
                    "url": repo.repo_url,
                    "tools": repo.config_tools,
                    "environments": repo.environments,
                    "target_cases": cases_per_repo,
                    "collection_method": "manual_inspection_with_git_diff",
                    "collection_steps": [
                        f"Clone {repo.repo_id}",
                        "Scan for multi-environment configs",
                        "Identify divergences matching criteria",
                        "Record commit SHA, paths, diffs",
                        "Document collection decisions",
                        "Verify not duplicates of v5",
                    ]
                })
                plan["estimated_workload"] += cases_per_repo * 0.5  # hours per case
        
        print(f"      Target additional cases: {plan['target_additional_cases']}")
        print(f"      Repositories to collect from: {len(plan['repositories'])}")
        print(f"      Estimated workload: {plan['estimated_workload']:.1f} hours")
        
        self.expansion_log.append(("expansion_plan", plan))
        return plan

    def generate_expansion_audit_report(self) -> Dict:
        """Generate comprehensive audit report."""
        print("[6/8] Generating expansion audit report...")
        
        report = {
            "timestamp": datetime.utcnow().isoformat(),
            "phase": "expansion_audit_v1",
            "existing_v5": {
                "total_divergences": len(self.existing_v5_records),
                "repositories": len({r["repo_id"] for r in self.existing_v5_records}),
                "config_tools": len({r["config_tool"] for r in self.existing_v5_records}),
                "environments": len({r["environment"] for r in self.existing_v5_records}),
            },
            "audit_findings": [],
            "expansion_opportunity": {
                "candidate_repos": self.stats.candidate_repos,
                "eligible_repos": self.stats.eligible_repos,
                "estimated_new_cases": 20,
                "expected_diversity_improvement": "Expand to 6+ repos, 3+ tools, 4+ environments",
            },
            "blockers_addressed": [
                "Single-class dataset: Expansion can target balanced collection",
                "Limited diversity: Multiple new repositories and tools",
                "Repository clustering: Explicit criteria to limit concentration",
            ],
            "next_steps": [
                "Approve expansion plan",
                "Execute collection across eligible repositories",
                "Conduct deduplication verification",
                "Prepare candidates for independent annotation",
            ]
        }
        
        print(f"\n      Existing v5:")
        print(f"        Divergences: {report['existing_v5']['total_divergences']}")
        print(f"        Repositories: {report['existing_v5']['repositories']}")
        print(f"        Tools: {report['existing_v5']['config_tools']}")
        print(f"        Environments: {report['existing_v5']['environments']}")
        
        print(f"\n      Expansion opportunity:")
        print(f"        New repositories: {self.stats.eligible_repos}")
        print(f"        Target new cases: 20")
        print(f"        Expected diversity: {report['expansion_opportunity']['expected_diversity_improvement']}")
        
        self.expansion_log.append(("audit_report", report))
        return report

    def save_audit_report(self):
        """Save audit report to disk."""
        print("[7/8] Saving audit report...")
        
        audit_dir = self.workspace_root / "data/expansion_audit"
        audit_dir.mkdir(exist_ok=True)
        
        timestamp = datetime.utcnow().strftime("%Y-%m-%dT%H-%M-%SZ")
        
        # Audit log
        audit_log_path = audit_dir / f"expansion_audit_{timestamp}.json"
        with open(audit_log_path, "w", encoding="utf-8") as f:
            json.dump(
                {
                    "timestamp": timestamp,
                    "log_entries": self.expansion_log,
                    "stats": asdict(self.stats),
                },
                f,
                indent=2,
                default=str,
            )
        
        print(f"      Audit log: {audit_log_path}")
        
        return audit_log_path

    def run_audit(self):
        """Execute complete audit workflow."""
        print("\n" + "="*80)
        print("DATASET EXPANSION AUDIT - PHASE 1")
        print("="*80 + "\n")
        
        self.load_existing_v5()
        self.audit_collection_methodology()
        candidates = self.identify_eligible_repositories()
        criteria = self.establish_collection_criteria()
        plan = self.prepare_expansion_plan(candidates)
        report = self.generate_expansion_audit_report()
        self.save_audit_report()
        
        print("\n" + "="*80)
        print("AUDIT COMPLETE - EXPANSION READY")
        print("="*80)
        
        return {
            "status": "audit_complete",
            "existing_v5_cases": len(self.existing_v5_records),
            "eligible_new_repos": self.stats.eligible_repos,
            "planned_new_cases": 20,
            "next_step": "Execute collection workflow (Phase 2)",
            "report": report,
        }


def main():
    workspace_root = Path("d:/config-divergence-study")
    
    auditor = DatasetExpansionAuditor(workspace_root)
    result = auditor.run_audit()
    
    print(f"\nResult: {result['status']}")
    print(f"  Existing v5: {result['existing_v5_cases']} cases")
    print(f"  Eligible new repos: {result['eligible_new_repos']}")
    print(f"  Planned expansion: {result['planned_new_cases']} cases")
    
    return result


if __name__ == "__main__":
    main()
