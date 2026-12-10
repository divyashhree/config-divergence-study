#!/usr/bin/env python
"""
Verify GitHub token configuration is ready.
Run this before cohort discovery to ensure API access is configured.
"""
import os
import sys
from pathlib import Path

def check_gitignore():
    """Verify .env is in .gitignore."""
    gitignore = Path(".gitignore")
    if gitignore.exists():
        content = gitignore.read_text()
        if ".env" in content:
            print("✓ .gitignore properly configured (.env will not be committed)")
            return True
        else:
            print("⚠ .gitignore does not exclude .env files")
            return False
    return True

def check_env_file():
    """Check if .env file exists."""
    env_file = Path(".env")
    if env_file.exists():
        print("✓ .env file exists")
        return True
    else:
        print("ℹ No .env file found (token can be set via environment variable)")
        return False

def check_token_in_environment():
    """Check if GITHUB_TOKEN is set in environment."""
    token = os.environ.get("GITHUB_TOKEN") or os.environ.get("GH_TOKEN")
    if token:
        print(f"✓ GITHUB_TOKEN set in environment (length: {len(token)})")
        return True
    return False

def check_token_in_env_file():
    """Check if GITHUB_TOKEN is in .env file."""
    env_file = Path(".env")
    if env_file.exists():
        try:
            with open(env_file) as f:
                for line in f:
                    if line.startswith("GITHUB_TOKEN="):
                        token = line.split("=", 1)[1].strip().strip("'\"")
                        if token:
                            print(f"✓ GITHUB_TOKEN found in .env file (length: {len(token)})")
                            return True
        except Exception as e:
            print(f"✗ Error reading .env file: {e}")
    return False

def check_pipeline_code():
    """Verify pipeline code reads GITHUB_TOKEN."""
    github_search_py = Path("src/discovery/github_search.py")
    if github_search_py.exists():
        content = github_search_py.read_text()
        if "GITHUB_TOKEN" in content and "os.environ.get" in content:
            print("✓ Pipeline code configured to read GITHUB_TOKEN")
            return True
    return False

def check_setup_script():
    """Verify setup script exists."""
    setup_py = Path("setup_github_token.py")
    if setup_py.exists():
        print("✓ Setup script available (python setup_github_token.py)")
        return True
    return False

def check_documentation():
    """Verify documentation exists."""
    doc = Path("GITHUB_TOKEN_SETUP.md")
    if doc.exists():
        print("✓ Setup documentation available (GITHUB_TOKEN_SETUP.md)")
        return True
    return False

def main():
    print("\n" + "="*70)
    print("GitHub Token Configuration Status")
    print("="*70 + "\n")
    
    print("Infrastructure Check:")
    check_gitignore()
    check_setup_script()
    check_documentation()
    
    print("\nToken Configuration:")
    has_token = False
    if check_token_in_environment():
        has_token = True
    if check_env_file():
        if check_token_in_env_file():
            has_token = True
    
    print("\nPipeline Check:")
    check_pipeline_code()
    
    print("\n" + "="*70)
    if has_token:
        print("STATUS: ✓ READY")
        print("GitHub token is configured. Pipeline can access GitHub API.")
    else:
        print("STATUS: ⚠ NOT CONFIGURED")
        print("No GitHub token found. Run: python setup_github_token.py")
        print("Or see: GITHUB_TOKEN_SETUP.md for manual setup.")
    print("="*70 + "\n")
    
    return 0 if has_token else 1

if __name__ == "__main__":
    sys.exit(main())
