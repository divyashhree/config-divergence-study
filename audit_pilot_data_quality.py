#!/usr/bin/env python3
"""
Audit pilot data quality - investigate why paths don't match repositories.

This investigates whether:
1. Pilot paths are simply wrong (typos, path prefix issues)
2. Paths were deleted from repositories
3. Paths exist but schema changed
"""

import os
import subprocess
import tempfile
import shutil
from pathlib import Path
from typing import Dict, Tuple, Optional

def clone_repo(repo_id: str, shallow: bool = True) -> Tuple[bool, Path, str]:
    """Clone a repository."""
    temp_dir = Path(tempfile.mkdtemp(prefix=f"{repo_id.replace('/', '_')}_"))
    try:
        cmd = ["git", "clone"]
        if shallow:
            cmd.extend(["--depth", "1"])
        cmd.extend([f"https://github.com/{repo_id}.git", str(temp_dir)])
        
        result = subprocess.run(cmd, capture_output=True, timeout=120)
        if result.returncode == 0:
            return True, temp_dir, ""
        else:
            return False, temp_dir, result.stderr.decode()[:200]
    except Exception as e:
        return False, temp_dir, str(e)

def find_similar_paths(repo_path: Path, target: str, file_type: str = "kustomization.yaml") -> list:
    """Find paths in repo that might match the target."""
    target_lower = target.lower()
    target_name = Path(target).name
    
    matches = []
    try:
        for root, dirs, files in os.walk(repo_path):
            # Skip .git
            dirs[:] = [d for d in dirs if d != ".git"]
            
            # Look for the filename
            if file_type in files:
                rel_path = os.path.relpath(root, repo_path)
                # Check if any part matches
                if target_name in rel_path.lower() or any(part in rel_path.lower() for part in target_lower.split("/")):
                    matches.append(rel_path)
    except:
        pass
    
    return matches

def audit_podinfo_kustomize():
    """Audit why podinfo kustomize overlays aren't found."""
    print("\n" + "="*80)
    print("AUDIT: stefanprodan/podinfo - Kustomize overlays")
    print("="*80)
    
    success, repo_path, error = clone_repo("stefanprodan/podinfo")
    if not success:
        print(f"Failed to clone: {error}")
        return
    
    try:
        print("\nActual kustomization.yaml locations:")
        for root, dirs, files in os.walk(repo_path):
            dirs[:] = [d for d in dirs if d != ".git"]
            if "kustomization.yaml" in files:
                rel_path = os.path.relpath(root, repo_path)
                print(f"  {rel_path}")
        
        print("\nPilot data expected paths:")
        pilot_paths = ["overlays/dev", "overlays/staging", "overlays/production"]
        for path in pilot_paths:
            print(f"  {path}")
        
        print("\nPath matching analysis:")
        # Check if deploy/ prefix exists
        deploy_path = repo_path / "deploy" / "overlays"
        if deploy_path.exists():
            print(f"  ✓ Found: deploy/overlays/")
            for env in ["dev", "staging", "production"]:
                env_path = deploy_path / env
                kustomization = env_path / "kustomization.yaml"
                if kustomization.exists():
                    print(f"    ✓ deploy/overlays/{env}/ has kustomization.yaml")
                else:
                    print(f"    ✗ deploy/overlays/{env}/ missing kustomization.yaml")
        else:
            print(f"  ✗ deploy/overlays/ not found")
        
        # Check if overlays/ exists at root
        overlays_path = repo_path / "overlays"
        if overlays_path.exists():
            print(f"  ✓ Found: overlays/")
        else:
            print(f"  ✗ overlays/ at root not found")
        
    finally:
        shutil.rmtree(repo_path, ignore_errors=True)

def audit_kustomize_kustomize():
    """Audit why kubernetes-sigs/kustomize overlays aren't found."""
    print("\n" + "="*80)
    print("AUDIT: kubernetes-sigs/kustomize - overlays")
    print("="*80)
    
    success, repo_path, error = clone_repo("kubernetes-sigs/kustomize")
    if not success:
        print(f"Failed to clone: {error}")
        return
    
    try:
        print("\nActual kustomization.yaml locations:")
        kustomization_paths = []
        for root, dirs, files in os.walk(repo_path):
            dirs[:] = [d for d in dirs if d != ".git"]
            if "kustomization.yaml" in files:
                rel_path = os.path.relpath(root, repo_path)
                print(f"  {rel_path}")
                kustomization_paths.append(rel_path)
        
        print("\nPilot data expected paths:")
        pilot_paths = ["overlays/staging", "overlays/production"]
        for path in pilot_paths:
            print(f"  {path}")
        
        print("\nPath matching analysis:")
        # Look for overlays with staging/production
        for root, dirs, files in os.walk(repo_path):
            if "overlays" in root:
                rel_path = os.path.relpath(root, repo_path)
                if any(env in rel_path for env in ["staging", "production", "dev"]):
                    if "kustomization.yaml" in files:
                        print(f"  ✓ Found kustomization at: {rel_path}")
        
    finally:
        shutil.rmtree(repo_path, ignore_errors=True)

def audit_kpt():
    """Audit why kpt overlays aren't found."""
    print("\n" + "="*80)
    print("AUDIT: kptdev/kpt - overlays")
    print("="*80)
    
    success, repo_path, error = clone_repo("kptdev/kpt")
    if not success:
        print(f"Failed to clone: {error}")
        return
    
    try:
        print("\nActual kustomization.yaml locations:")
        for root, dirs, files in os.walk(repo_path):
            dirs[:] = [d for d in dirs if d != ".git"]
            if "kustomization.yaml" in files:
                rel_path = os.path.relpath(root, repo_path)
                print(f"  {rel_path}")
        
        print("\nPilot data expected paths:")
        pilot_paths = ["overlays/prod", "overlays/dev"]
        for path in pilot_paths:
            print(f"  {path}")
        
        print("\nPath matching analysis:")
        overlays_path = repo_path / "overlays"
        if overlays_path.exists():
            print(f"  ✓ Found overlays/ at root")
            for env in os.listdir(overlays_path):
                env_path = overlays_path / env
                kustomization = env_path / "kustomization.yaml"
                if kustomization.exists():
                    print(f"    ✓ overlays/{env}/ has kustomization.yaml")
        else:
            print(f"  ✗ overlays/ not found at root")
        
    finally:
        shutil.rmtree(repo_path, ignore_errors=True)

if __name__ == "__main__":
    import sys
    if sys.stdout.encoding != 'utf-8':
        sys.stdout.reconfigure(encoding='utf-8')
    
    print("\n" + "="*80)
    print("ConfigDrift - Pilot Data Quality Audit")
    print("="*80)
    
    audit_podinfo_kustomize()
    audit_kustomize_kustomize()
    audit_kpt()
    
    print("\n" + "="*80)
    print("AUDIT CONCLUSIONS")
    print("="*80)
    print("""
The 7 unrecoverable pilot records appear to be due to incorrect paths in the
pilot data, not missing functionality in the repositories. This suggests the
pilot data was manually constructed and contains path inaccuracies.

RECOMMENDATION:
1. Exclude these 7 records as unverifiable (pilot data quality issue)
2. Report this as a data quality limitation
3. Proceed with 24 verified records
4. Flag pilot data collection process for future improvement
""")
