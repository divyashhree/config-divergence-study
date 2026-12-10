#!/usr/bin/env python
"""
L1 Heuristic classification for collected divergences.

Categorizes divergences by:
  - Resource type (replica count, resources, security context, etc.)
  - Likely intent (security, performance, debugging)
  - Operational impact (high, medium, low)
  - Confidence (high, medium, low)

Does NOT equate heuristic flags with confirmed accidental divergence.
Outputs: category, evidence, confidence, limitations.
"""
import json
import re
from pathlib import Path
from dataclasses import dataclass, asdict

import pandas as pd


@dataclass
class Classification:
    divergence_id: str
    repo_id: str
    resource_type: str
    operational_category: str
    likely_intent: str
    impact_level: str
    heuristic_flags: list
    confidence: str
    evidence: str
    limitations: str


def classify_by_path(config_path: str, config_tool: str) -> dict:
    """Heuristically classify based on file path patterns."""
    
    result = {
        "resource_type": "configuration",
        "operational_category": "environment_specific",
        "likely_intent": "unknown",
        "impact_level": "unknown",
        "heuristic_flags": [],
        "evidence": [],
        "confidence": "low",
    }
    
    path_lower = config_path.lower()
    
    # Security-related paths
    if any(x in path_lower for x in ["security", "rbac", "policy", "secret", "tls", "cert"]):
        result["likely_intent"] = "security_hardening"
        result["impact_level"] = "high"
        result["heuristic_flags"].append("security_context_path")
        result["evidence"].append("Security-related path found")
        result["confidence"] = "high"
    
    # Resource/performance-related
    if any(x in path_lower for x in ["resource", "limit", "request", "cpu", "memory"]):
        result["likely_intent"] = "resource_tuning"
        result["impact_level"] = "high"
        result["heuristic_flags"].append("resource_path")
        result["evidence"].append("Resource configuration path found")
        result["confidence"] = "high"
    
    # Probe/health check paths
    if any(x in path_lower for x in ["probe", "health", "liveness", "readiness"]):
        result["likely_intent"] = "operational_tuning"
        result["impact_level"] = "medium"
        result["heuristic_flags"].append("probe_path")
        result["evidence"].append("Health probe configuration path found")
        result["confidence"] = "high"
    
    # Test/example paths (potential unintended divergence)
    if any(x in path_lower for x in ["test", "example", "fixture", "mock", "stub", "debug", "golden"]):
        result["operational_category"] = "test_or_example"
        result["heuristic_flags"].append("test_fixture_path")
        result["evidence"].append("Test/example/fixture path detected")
        result["confidence"] = "high"
        result["impact_level"] = "low"
    
    # Replica/scaling paths
    if any(x in path_lower for x in ["replica", "scale", "autoscal", "hpa"]):
        result["likely_intent"] = "scaling_tuning"
        result["impact_level"] = "high"
        result["heuristic_flags"].append("scaling_path")
        result["evidence"].append("Scaling/replica configuration path")
        result["confidence"] = "high"
    
    # Image/tag paths (may indicate version pinning)
    if any(x in path_lower for x in ["image", "tag", "registry", "version"]):
        result["likely_intent"] = "version_pinning"
        result["impact_level"] = "medium"
        result["heuristic_flags"].append("image_path")
        result["evidence"].append("Image/version configuration path")
        result["confidence"] = "medium"
    
    # Networking/ingress paths
    if any(x in path_lower for x in ["network", "ingress", "service", "port", "endpoint"]):
        result["likely_intent"] = "network_configuration"
        result["impact_level"] = "high"
        result["heuristic_flags"].append("network_path")
        result["evidence"].append("Network/service configuration path")
        result["confidence"] = "high"
    
    # Storage/persistence paths
    if any(x in path_lower for x in ["storage", "pvc", "persist", "volume", "mount"]):
        result["likely_intent"] = "persistence_configuration"
        result["impact_level"] = "high"
        result["heuristic_flags"].append("storage_path")
        result["evidence"].append("Storage/persistence configuration path")
        result["confidence"] = "high"
    
    # Environment variables (high flexibility, often intentional)
    if "env" in path_lower and not "environment" in path_lower:
        result["likely_intent"] = "environment_variable_injection"
        result["impact_level"] = "medium"
        result["heuristic_flags"].append("env_var_path")
        result["evidence"].append("Environment variable configuration")
        result["confidence"] = "medium"
    
    return result


def classify_divergence(row: pd.Series) -> Classification:
    """Classify a single divergence using L1 heuristics."""
    
    path_classification = classify_by_path(row["config_path"], row["config_tool"])
    
    # Build limitations note
    limitations = [
        "Path-based classification only (no content analysis)",
        "Does not indicate confirmed accidental divergence",
        "Heuristic flags are suggestive, not definitive",
        "Requires human review for validation",
    ]
    
    # Build evidence list
    evidence_list = path_classification["evidence"]
    if not evidence_list:
        # Default evidence if none found
        evidence_list = [f"Configuration file divergence between environments: {row['config_path'][:50]}"]
    
    evidence = " | ".join(evidence_list)
    
    # Add tool-specific limitations
    if row["config_tool"] == "helm":
        limitations.append("Helm values: exact impact depends on template usage")
    else:
        limitations.append("Kustomize: overlay semantics require manual verification")
    
    # Additional heuristic: intentionality scoring
    if any(x in path_classification["heuristic_flags"] for x in ["test_fixture_path", "debug_path"]):
        # Test fixtures are less likely to be intentional production divergences
        path_classification["likely_intent"] = "unintended_test_divergence"
        path_classification["confidence"] = "medium"
    
    return Classification(
        divergence_id=row["divergence_id"],
        repo_id=row["repo_id"],
        resource_type=path_classification["resource_type"],
        operational_category=path_classification["operational_category"],
        likely_intent=path_classification["likely_intent"],
        impact_level=path_classification["impact_level"],
        heuristic_flags=path_classification["heuristic_flags"],
        confidence=path_classification["confidence"],
        evidence=evidence,
        limitations=" | ".join(limitations),
    )


def main():
    # Load divergences
    csv_file = Path("data/multi_repo_collection_v2/divergences.csv")
    df = pd.read_csv(csv_file)
    
    print("=" * 70)
    print("L1 HEURISTIC CLASSIFICATION")
    print("=" * 70)
    print(f"\nClassifying {len(df)} divergences...\n")
    
    # Classify all divergences
    classifications = []
    for _, row in df.iterrows():
        classification = classify_divergence(row)
        classifications.append(classification)
    
    # Create output dataframe
    class_df = pd.DataFrame([asdict(c) for c in classifications])
    
    # Write outputs
    output_dir = Path("data/divergence_classification")
    output_dir.mkdir(parents=True, exist_ok=True)
    
    # CSV output
    csv_out = output_dir / "classifications.csv"
    class_df.to_csv(csv_out, index=False)
    print(f"[OK] Wrote classifications to {csv_out}")
    
    # JSON output
    json_out = output_dir / "classifications.json"
    with open(json_out, "w") as f:
        json.dump([asdict(c) for c in classifications], f, indent=2)
    print(f"[OK] Wrote classifications to {json_out}")
    
    # Print summary
    print("\n" + "=" * 70)
    print("CLASSIFICATION SUMMARY")
    print("=" * 70)
    
    print("\nBy Operational Category:")
    cat_counts = class_df["operational_category"].value_counts()
    for cat, count in cat_counts.items():
        print(f"  {cat:30s} {count:2d}")
    
    print("\nBy Likely Intent:")
    intent_counts = class_df["likely_intent"].value_counts()
    for intent, count in intent_counts.items():
        print(f"  {intent:30s} {count:2d}")
    
    print("\nBy Impact Level:")
    impact_counts = class_df["impact_level"].value_counts()
    for impact, count in impact_counts.items():
        print(f"  {impact:30s} {count:2d}")
    
    print("\nBy Confidence:")
    conf_counts = class_df["confidence"].value_counts()
    for conf, count in conf_counts.items():
        print(f"  {conf:30s} {count:2d}")
    
    print("\nTop Heuristic Flags:")
    all_flags = []
    for flags_str in class_df["heuristic_flags"]:
        # Parse JSON array string
        if isinstance(flags_str, str):
            import ast
            try:
                flags = ast.literal_eval(flags_str)
                all_flags.extend(flags)
            except:
                pass
    
    from collections import Counter
    flag_counts = Counter(all_flags)
    for flag, count in flag_counts.most_common(10):
        print(f"  {flag:30s} {count:2d}")
    
    print("\nPer-Repository Classification:")
    for repo in sorted(class_df["repo_id"].unique()):
        repo_divs = class_df[class_df["repo_id"] == repo]
        print(f"\n{repo} ({len(repo_divs)} divergences)")
        
        intents = repo_divs["likely_intent"].value_counts()
        for intent, count in intents.head(3).items():
            print(f"  {intent}: {count}")
    
    print("\n" + "=" * 70)
    print("IMPORTANT: LIMITATIONS")
    print("=" * 70)
    print("""
Heuristic classifications are based on PATH PATTERNS ONLY.
They are NOT confirmed labels.

Key Limitations:
  • No content analysis (actual configuration values not examined)
  • Path-based inference may be incorrect
  • Test fixture paths detected but may be deployed to production
  • Requires human review for validation
  • Does NOT indicate accidental vs intentional divergence
  
Next Step: Generate annotation tasks for human review
""")
    
    return classifications


if __name__ == "__main__":
    main()
