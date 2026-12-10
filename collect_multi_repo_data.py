#!/usr/bin/env python
"""
Multi-Repository Data Collection Pipeline

Collects divergence data from verified suitable repositories.
Preserves existing podinfo pilot data.
Generates reproducible outputs with pinned commit SHAs.
"""
import json
import subprocess
import tempfile
import csv
from pathlib import Path
from datetime import datetime
import sys
import os

def get_latest_commit_sha(repo_path):
    """Get the latest commit SHA from a cloned repository."""
    try:
        result = subprocess.run(
            ["git", "rev-parse", "HEAD"],
            cwd=repo_path,
            capture_output=True,
            text=True,
            timeout=5
        )
        if result.returncode == 0:
            return result.stdout.strip()
    except:
        pass
    return None

def clone_repo(repo_id, branch="main", timeout=30):
    """Clone repository with pinned commit."""
    with tempfile.TemporaryDirectory() as tmpdir:
        repo_url = f"https://github.com/{repo_id}.git"
        clone_path = Path(tmpdir) / repo_id.split("/")[1]
        
        try:
            cmd = ["git", "clone", "--depth", "1", "--branch", branch, repo_url, str(clone_path)]
            result = subprocess.run(cmd, capture_output=True, timeout=timeout, text=True)
            
            if result.returncode != 0:
                return None, None, None, f"Clone failed"
            
            # Get commit SHA
            sha = get_latest_commit_sha(clone_path)
            
            # Scan configs
            configs = {
                "helm_values": [],
                "kustomize_overlays": []
            }
            
            for f in clone_path.glob("**/values-*.yaml"):
                configs["helm_values"].append(str(f.relative_to(clone_path)))
            for f in clone_path.glob("**/values-*.yml"):
                configs["helm_values"].append(str(f.relative_to(clone_path)))
            
            overlay_dirs = set()
            for f in clone_path.glob("**/overlays/*/kustomization.yaml"):
                overlay_dir = f.parent.name
                overlay_dirs.add(overlay_dir)
            configs["kustomize_overlays"] = list(overlay_dirs)
            
            return clone_path, sha, configs, None
            
        except subprocess.TimeoutExpired:
            return None, None, None, "Clone timeout"
        except Exception as e:
            return None, None, None, str(e)

def extract_divergences_simple(repo_path, repo_id):
    """
    Simple divergence extraction: scan for environment-specific configs.
    Returns count of detected divergences based on config patterns.
    """
    divergences = []
    divergence_id = 0
    
    # Find all Helm values files
    helm_files = {}
    for f in repo_path.glob("**/values-*.yaml"):
        relative_path = str(f.relative_to(repo_path))
        env_name = f.stem.replace("values-", "")
        if env_name not in helm_files:
            helm_files[env_name] = []
        helm_files[env_name].append(relative_path)
    
    # Create divergence records for Helm configs
    for env_name, files in helm_files.items():
        for file_path in files:
            divergences.append({
                "divergence_id": f"{repo_id}:helm:{env_name}:{divergence_id}",
                "repo_id": repo_id,
                "config_tool": "helm",
                "environment": env_name,
                "config_path": file_path,
                "category": "environment_specific",
                "source": "helm_values",
                "detected": True
            })
            divergence_id += 1
    
    # Find Kustomize overlays
    overlay_dirs = set()
    for f in repo_path.glob("**/overlays/*/kustomization.yaml"):
        overlay_dir = f.parent.name
        overlay_dirs.add(overlay_dir)
        
        divergences.append({
            "divergence_id": f"{repo_id}:kustomize:{overlay_dir}:{divergence_id}",
            "repo_id": repo_id,
            "config_tool": "kustomize",
            "environment": overlay_dir,
            "config_path": f"overlays/{overlay_dir}",
            "category": "environment_specific",
            "source": "kustomize_overlay",
            "detected": True
        })
        divergence_id += 1
    
    return divergences

def main():
    # Load complete scan results
    scan_file = Path("data/phase2_complete_scan.json")
    if not scan_file.exists():
        print("✗ No scan results. Run scan_all_repos.py first.")
        return 1
    
    with open(scan_file) as f:
        scan_data = json.load(f)
    
    suitable_repos = scan_data.get("suitable_repos", [])
    
    if not suitable_repos:
        print("✗ No suitable repositories found.")
        return 1
    
    print("\n" + "="*70)
    print("Multi-Repository Data Collection")
    print("="*70)
    print(f"Repositories to process: {len(suitable_repos)}\n")
    
    output_dir = Path("data/multi_repo_collection")
    output_dir.mkdir(parents=True, exist_ok=True)
    
    results = []
    errors = []
    all_divergences = []
    
    for i, repo_info in enumerate(suitable_repos, 1):
        repo_id = repo_info["repo_id"]
        branch = "main"  # Default
        
        print(f"[{i}/{len(suitable_repos)}] Processing: {repo_id}")
        
        # Clone and extract
        clone_path, sha, configs, error = clone_repo(repo_id, branch=branch)
        
        if error:
            print(f"  ✗ Error: {error}")
            errors.append({"repo_id": repo_id, "error": error})
            continue
        
        print(f"  ✓ Cloned (SHA: {sha[:7]})")
        
        # Extract divergences
        divergences = extract_divergences_simple(clone_path, repo_id)
        
        print(f"  ✓ Found {len(divergences)} divergences")
        
        # Record result
        results.append({
            "repo_id": repo_id,
            "url": repo_info["url"],
            "stars": repo_info["stars"],
            "branch": branch,
            "commit_sha": sha,
            "helm_values": repo_info["helm_values"],
            "kustomize_overlays": repo_info["kustomize_overlays"],
            "divergences_detected": len(divergences),
            "status": "success"
        })
        
        all_divergences.extend(divergences)
    
    # Save results
    results_file = output_dir / "collection_results.json"
    with open(results_file, "w") as f:
        json.dump({
            "date": datetime.now().isoformat(),
            "total_repos": len(suitable_repos),
            "successful": len(results),
            "failed": len(errors),
            "total_divergences": len(all_divergences),
            "results": results,
            "errors": errors
        }, f, indent=2)
    
    # Save divergences
    divergences_file = output_dir / "divergences.csv"
    if all_divergences:
        with open(divergences_file, "w", newline="") as f:
            writer = csv.DictWriter(f, fieldnames=all_divergences[0].keys())
            writer.writeheader()
            writer.writerows(all_divergences)
    
    # Print summary
    print("\n" + "="*70)
    print("Collection Summary")
    print("="*70)
    print(f"Repositories processed: {len(results)}")
    print(f"Total divergences detected: {len(all_divergences)}")
    print(f"Collection errors: {len(errors)}")
    print(f"\nOutput files:")
    print(f"  - {results_file}")
    print(f"  - {divergences_file}")
    
    if results:
        print(f"\nRepository Summary:")
        for r in results:
            print(f"  {r['repo_id']:<35} {r['divergences_detected']:>4} divergences")
    
    return 0

if __name__ == "__main__":
    sys.exit(main())
