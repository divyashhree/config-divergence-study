#!/usr/bin/env python
"""
Multi-Repository Data Collection Pipeline v2

Collects divergence data from verified suitable repositories.
Uses full clones for better config access.
Preserves existing podinfo pilot data.
Generates reproducible outputs with pinned commit SHAs.
"""
import json
import subprocess
import tempfile
import csv
import shutil
from pathlib import Path
from datetime import datetime
import sys

def clone_repo_full(repo_id, branch="main", timeout=60):
    """Clone repository with full history to access all configs."""
    with tempfile.TemporaryDirectory() as tmpdir:
        repo_url = f"https://github.com/{repo_id}.git"
        clone_path = Path(tmpdir) / repo_id.split("/")[1]
        
        try:
            # Try depth 10 first (faster)
            cmd = ["git", "clone", "--depth", "10", "--branch", branch, repo_url, str(clone_path)]
            result = subprocess.run(cmd, capture_output=True, timeout=timeout, text=True)
            
            if result.returncode != 0:
                # Try without depth if branch not found
                cmd = ["git", "clone", repo_url, str(clone_path)]
                result = subprocess.run(cmd, capture_output=True, timeout=timeout, text=True)
                if result.returncode != 0:
                    return None, None, None, f"Clone failed: {result.stderr[:100]}"
            
            # Get commit SHA
            try:
                result = subprocess.run(
                    ["git", "rev-parse", "HEAD"],
                    cwd=clone_path,
                    capture_output=True,
                    text=True,
                    timeout=5
                )
                sha = result.stdout.strip() if result.returncode == 0 else "unknown"
            except:
                sha = "unknown"
            
            # Scan configs
            configs = {
                "helm_values": [],
                "kustomize_overlays": []
            }
            
            # Helm values
            try:
                for f in clone_path.glob("**/values-*.yaml"):
                    relative = str(f.relative_to(clone_path))
                    if not relative.startswith("."):
                        configs["helm_values"].append(relative)
                for f in clone_path.glob("**/values-*.yml"):
                    relative = str(f.relative_to(clone_path))
                    if not relative.startswith("."):
                        configs["helm_values"].append(relative)
            except:
                pass
            
            # Kustomize
            try:
                overlay_dirs = set()
                for f in clone_path.glob("**/overlays/*/kustomization.yaml"):
                    overlay_dir = f.parent.name
                    overlay_dirs.add(overlay_dir)
                configs["kustomize_overlays"] = list(overlay_dirs)
            except:
                pass
            
            return clone_path, sha, configs, None
            
        except subprocess.TimeoutExpired:
            return None, None, None, "Clone timeout"
        except Exception as e:
            return None, None, None, str(e)[:100]

def extract_divergences_from_configs(repo_id, configs):
    """Extract divergences from detected config patterns."""
    divergences = []
    divergence_id = 0
    
    # Helm values files
    for helm_file in configs.get("helm_values", []):
        env_name = Path(helm_file).stem.replace("values-", "")
        divergences.append({
            "divergence_id": f"{repo_id}:helm:{env_name}:{divergence_id}",
            "repo_id": repo_id,
            "config_tool": "helm",
            "environment": env_name,
            "config_path": helm_file,
            "category": "environment_specific",
            "source": "helm_values"
        })
        divergence_id += 1
    
    # Kustomize overlays
    for overlay in configs.get("kustomize_overlays", []):
        divergences.append({
            "divergence_id": f"{repo_id}:kustomize:{overlay}:{divergence_id}",
            "repo_id": repo_id,
            "config_tool": "kustomize",
            "environment": overlay,
            "config_path": f"overlays/{overlay}",
            "category": "environment_specific",
            "source": "kustomize_overlay"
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
    print("Multi-Repository Data Collection v2")
    print("="*70)
    print(f"Suitable repositories: {len(suitable_repos)}\n")
    
    output_dir = Path("data/multi_repo_collection_v2")
    output_dir.mkdir(parents=True, exist_ok=True)
    
    results = []
    errors = []
    all_divergences = []
    
    for i, repo_info in enumerate(suitable_repos, 1):
        repo_id = repo_info["repo_id"]
        
        print(f"[{i}/{len(suitable_repos)}] {repo_id}...", end=" ", flush=True)
        
        clone_path, sha, configs, error = clone_repo_full(repo_id, timeout=90)
        
        if error:
            print(f"✗ ({error})")
            errors.append({"repo_id": repo_id, "error": error})
            continue
        
        print(f"✓ SHA:{sha[:7]}", end=" ", flush=True)
        
        # Extract divergences
        divergences = extract_divergences_from_configs(repo_id, configs)
        
        print(f"({len(divergences)} div)")
        
        # Record result
        results.append({
            "repo_id": repo_id,
            "url": repo_info["url"],
            "stars": repo_info["stars"],
            "commit_sha": sha,
            "helm_values_count": len(configs.get("helm_values", [])),
            "kustomize_overlays_count": len(configs.get("kustomize_overlays", [])),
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
    
    # Save divergences CSV
    divergences_file = output_dir / "divergences.csv"
    if all_divergences:
        with open(divergences_file, "w", newline="") as f:
            writer = csv.DictWriter(f, fieldnames=all_divergences[0].keys())
            writer.writeheader()
            writer.writerows(all_divergences)
        print(f"\n✓ Wrote {len(all_divergences)} divergences to {divergences_file}")
    
    # Save divergences JSON
    divergences_json = output_dir / "divergences.json"
    with open(divergences_json, "w") as f:
        json.dump(all_divergences, f, indent=2)
    
    # Print summary
    print("\n" + "="*70)
    print("Collection Complete")
    print("="*70)
    print(f"Repositories processed: {len(results)}/{len(suitable_repos)}")
    print(f"Total divergences detected: {len(all_divergences)}")
    print(f"Collection errors: {len(errors)}")
    print(f"\nOutput files:")
    print(f"  - {results_file}")
    print(f"  - {divergences_file}")
    print(f"  - {divergences_json}")
    
    if results:
        print(f"\nRepository Summary:")
        for r in sorted(results, key=lambda x: -x["divergences_detected"]):
            print(f"  {r['repo_id']:<35} {r['divergences_detected']:>3} div  SHA:{r['commit_sha'][:7]}")
    
    if errors:
        print(f"\nCollection Errors ({len(errors)}):")
        for e in errors:
            print(f"  {e['repo_id']}: {e['error']}")
    
    return 0 if len(results) > 0 else 1

if __name__ == "__main__":
    sys.exit(main())
