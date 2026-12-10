#!/usr/bin/env python
"""
Complete configuration scan for all 24 remaining repositories.
Identifies multi-environment configuration patterns.
Builds verified final cohort.
"""
import json
import subprocess
import tempfile
from pathlib import Path
from datetime import datetime
import sys

def clone_and_scan_fast(repo_id, branch="main", timeout=20):
    """Fast clone and scan with minimal clone."""
    with tempfile.TemporaryDirectory() as tmpdir:
        repo_url = f"https://github.com/{repo_id}.git"
        clone_path = Path(tmpdir) / repo_id.split("/")[1]
        
        try:
            cmd = ["git", "clone", "--depth", "1", "--branch", branch, repo_url, str(clone_path)]
            result = subprocess.run(cmd, capture_output=True, timeout=timeout, text=True)
            if result.returncode != 0:
                return None, f"Clone failed"
            
            configs = {
                "helm_values": [],
                "helm_values_count": 0,
                "kustomize_overlays": [],
                "kustomize_overlays_count": 0,
                "has_chart": False,
                "has_helmfile": False
            }
            
            # Helm values files
            for f in clone_path.glob("**/values-*.yaml"):
                configs["helm_values"].append(str(f.relative_to(clone_path)))
            for f in clone_path.glob("**/values-*.yml"):
                configs["helm_values"].append(str(f.relative_to(clone_path)))
            configs["helm_values_count"] = len(configs["helm_values"])
            
            # Kustomize overlays
            overlay_dirs = set()
            for f in clone_path.glob("**/overlays/*/kustomization.yaml"):
                overlay_dir = f.parent.name
                overlay_dirs.add(overlay_dir)
            configs["kustomize_overlays"] = list(overlay_dirs)
            configs["kustomize_overlays_count"] = len(overlay_dirs)
            
            # Other patterns
            if list(clone_path.glob("**/Chart.yaml")):
                configs["has_chart"] = True
            if list(clone_path.glob("**/helmfile.yaml")):
                configs["has_helmfile"] = True
            
            return configs, None
            
        except subprocess.TimeoutExpired:
            return None, "Timeout"
        except Exception as e:
            return None, str(e)

def main():
    # Load validated repos
    validated_file = Path("data/phase2_validated_repos.json")
    if not validated_file.exists():
        print("✗ No validated repos. Run phase2_validate_repos.py first.")
        return 1
    
    with open(validated_file) as f:
        data = json.load(f)
    
    repos = data.get("validated_repos", [])
    
    print("\n" + "="*70)
    print("Complete Configuration Scan: All Remaining Repositories")
    print("="*70)
    
    scanned = []
    errors = []
    
    for i, repo in enumerate(repos, 1):
        repo_id = repo["repo_id"]
        branch = repo.get("default_branch", "main")
        
        # Progress indicator
        pct = int((i / len(repos)) * 100)
        print(f"\r[{i:2d}/{len(repos)}] {pct:3d}% {repo_id:<40}", end="", flush=True)
        
        configs, error = clone_and_scan_fast(repo_id, branch=branch)
        
        if error:
            errors.append({"repo_id": repo_id, "error": error})
            continue
        
        # Classify
        multi_env = (configs["helm_values_count"] >= 2 or 
                     configs["kustomize_overlays_count"] >= 2)
        
        scanned.append({
            "repo_id": repo_id,
            "url": repo["url"],
            "stars": repo.get("stars"),
            "language": repo.get("language"),
            "configs": configs,
            "multi_env": multi_env,
            "helm_values": configs["helm_values_count"],
            "kustomize_overlays": configs["kustomize_overlays_count"],
        })
    
    print()  # Newline after progress
    
    # Classify cohort
    suitable = [r for r in scanned if r["multi_env"]]
    unsuitable = [r for r in scanned if not r["multi_env"] and not any(e["repo_id"] == r["repo_id"] for e in errors)]
    
    # Save results
    output_file = Path("data/phase2_complete_scan.json")
    output_file.parent.mkdir(parents=True, exist_ok=True)
    
    results = {
        "phase": 2,
        "stage": "complete_config_scan",
        "date": datetime.now().isoformat(),
        "total_repos": len(repos),
        "successfully_scanned": len(scanned),
        "scan_errors": len(errors),
        "multi_env_repos": len(suitable),
        "single_env_repos": len(unsuitable),
        "suitable_repos": suitable,
        "unsuitable_repos": unsuitable,
        "errors": errors,
    }
    
    with open(output_file, "w") as f:
        json.dump(results, f, indent=2)
    
    # Print results
    print("\n" + "="*70)
    print("Complete Scan Results")
    print("="*70)
    print(f"Total repositories: {len(repos)}")
    print(f"Successfully scanned: {len(scanned)}")
    print(f"Scan errors: {len(errors)}")
    print(f"\nMulti-environment repos (suitable): {len(suitable)}")
    print(f"Single/no-environment repos: {len(unsuitable)}")
    
    if suitable:
        print(f"\nSuitable Repositories for Divergence Analysis:")
        for r in sorted(suitable, key=lambda x: -x["stars"]):
            print(f"  {r['repo_id']:<35} {r['stars']:>6} ⭐ H:{r['helm_values']} K:{r['kustomize_overlays']}")
    
    if unsuitable and len(unsuitable) <= 10:
        print(f"\nSingle/No-Environment Repositories:")
        for r in unsuitable:
            print(f"  {r['repo_id']:<35} H:{r['helm_values']} K:{r['kustomize_overlays']}")
    
    print(f"\nOutput: {output_file}")
    
    return 0

if __name__ == "__main__":
    sys.exit(main())
