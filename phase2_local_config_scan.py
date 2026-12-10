#!/usr/bin/env python
"""
Phase 2: Local Configuration Structure Scanning

For repositories we can clone, scan local filesystem for multi-environment configs.
Focus on key Helm and Kustomize patterns.
"""
import json
import subprocess
import tempfile
import shutil
from pathlib import Path
from datetime import datetime

def clone_and_scan(repo_id, branch="main", timeout=30):
    """Clone repository and scan for config files."""
    
    with tempfile.TemporaryDirectory() as tmpdir:
        repo_url = f"https://github.com/{repo_id}.git"
        clone_path = Path(tmpdir) / repo_id.split("/")[1]
        
        try:
            # Clone with shallow depth to reduce time
            cmd = [
                "git", "clone",
                "--depth", "1",
                "--branch", branch,
                repo_url,
                str(clone_path)
            ]
            
            result = subprocess.run(cmd, capture_output=True, timeout=timeout, text=True)
            if result.returncode != 0:
                return None, f"Clone failed: {result.stderr[:100]}"
            
            # Scan for config patterns
            configs = {
                "helm_values": [],
                "kustomize_overlays": [],
                "other_configs": []
            }
            
            # Find values-*.yaml files
            for f in clone_path.glob("**/values-*.yaml"):
                configs["helm_values"].append(str(f.relative_to(clone_path)))
            
            for f in clone_path.glob("**/values-*.yml"):
                configs["helm_values"].append(str(f.relative_to(clone_path)))
            
            # Find kustomization.yaml in overlays
            for f in clone_path.glob("**/overlays/*/kustomization.yaml"):
                overlay_dir = f.parent.name
                configs["kustomize_overlays"].append(overlay_dir)
            
            # Find other config management
            for f in clone_path.glob("**/helmfile.yaml"):
                configs["other_configs"].append("helmfile.yaml")
            
            for f in clone_path.glob("**/Chart.yaml"):
                configs["other_configs"].append("Chart.yaml")
            
            return configs, None
            
        except subprocess.TimeoutExpired:
            return None, "Clone timeout"
        except Exception as e:
            return None, str(e)

def main():
    # Load validated repos
    validated_file = Path("data/phase2_validated_repos.json")
    if not validated_file.exists():
        print("✗ No validated repos found.")
        return 1
    
    with open(validated_file) as f:
        data = json.load(f)
    
    repos = data.get("validated_repos", [])
    
    print("\n" + "="*70)
    print("Phase 2: Local Configuration Structure Scanning")
    print("="*70)
    print("Note: Focusing on representative repositories due to scan time")
    print()
    
    # Priority: scan repos with most activity + different ecosystems
    priority_repos = [
        "stefanprodan/podinfo",           # Pilot (baseline)
        "khuedoan/homelab",               # Likely multi-env
        "prometheus-community/helm-charts",  # Helm-focused
        "kubernetes-sigs/kustomize",      # Kustomize reference
        "bitnami/charts",                 # Major chart repo
        "komodorio/helm-dashboard",       # Helm tooling
        "fluxcd/flux2",                   # GitOps CD
        "argoproj/argo-cd",               # CD platform
    ]
    
    scanned_repos = []
    scan_errors = []
    
    for i, repo in enumerate(repos):
        if repo["repo_id"] not in priority_repos:
            continue
        
        print(f"\n[{len(scanned_repos)+1}] Scanning: {repo['repo_id']}")
        
        branch = repo.get("default_branch", "main")
        configs, error = clone_and_scan(repo["repo_id"], branch=branch)
        
        if error:
            print(f"  ✗ Scan failed: {error}")
            scan_errors.append({
                "repo_id": repo["repo_id"],
                "error": error
            })
            continue
        
        print(f"  ✓ Scan complete")
        
        # Analyze results
        helm_count = len(configs.get("helm_values", []))
        kustomize_count = len(configs.get("kustomize_overlays", []))
        other_count = len(configs.get("other_configs", []))
        
        print(f"    Helm values files: {helm_count}")
        if helm_count > 0:
            for f in configs["helm_values"][:3]:
                print(f"      - {f}")
        
        print(f"    Kustomize overlays: {kustomize_count}")
        if kustomize_count > 0:
            for o in configs["kustomize_overlays"][:3]:
                print(f"      - overlays/{o}")
        
        print(f"    Other configs: {other_count}")
        
        scanned_repos.append({
            "repo": repo,
            "configs": configs,
            "helm_values_count": helm_count,
            "kustomize_overlays_count": kustomize_count,
            "has_multi_env": helm_count >= 2 or kustomize_count >= 2
        })
    
    # Save results
    output_file = Path("data/phase2_config_scan_results.json")
    output_file.parent.mkdir(parents=True, exist_ok=True)
    
    results = {
        "phase": 2,
        "stage": "config_scan",
        "date": datetime.now().isoformat(),
        "repos_scanned": len(scanned_repos),
        "scan_errors": len(scan_errors),
        "scanned_repos": scanned_repos,
        "errors": scan_errors,
        "note": "Scanned representative repositories for efficiency"
    }
    
    with open(output_file, "w") as f:
        json.dump(results, f, indent=2)
    
    # Print summary
    print("\n" + "="*70)
    print("Configuration Scan Summary")
    print("="*70)
    print(f"Repositories scanned: {len(scanned_repos)}")
    print(f"Scan errors: {len(scan_errors)}")
    
    multi_env = [r for r in scanned_repos if r["has_multi_env"]]
    print(f"Multi-environment confirmed: {len(multi_env)}")
    
    if multi_env:
        print(f"\nMulti-Environment Repositories:")
        for item in multi_env:
            repo = item["repo"]
            print(f"  {repo['repo_id']}")
            print(f"    Helm values: {item['helm_values_count']}")
            print(f"    Kustomize overlays: {item['kustomize_overlays_count']}")
    
    print(f"\nOutput: {output_file}")
    
    return 0

if __name__ == "__main__":
    import sys
    sys.exit(main())
