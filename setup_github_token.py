#!/usr/bin/env python
"""
Configure GITHUB_TOKEN for the ConfigDrift pipeline.

This script helps set up GitHub authentication for API access.
Supports:
  - Reading from .env file
  - Reading from environment variable
  - Validating the token with a test API call
  - Secure handling (no logging of token value)
"""
import os
import sys
from pathlib import Path
import requests

def check_token_in_env():
    """Check if GITHUB_TOKEN is already set in environment."""
    token = os.environ.get("GITHUB_TOKEN") or os.environ.get("GH_TOKEN")
    if token:
        print(f"✓ GITHUB_TOKEN found in environment (length: {len(token)})")
        return token
    return None

def load_token_from_env_file():
    """Load GITHUB_TOKEN from .env file if it exists."""
    env_file = Path(".env")
    if env_file.exists():
        try:
            with open(env_file) as f:
                for line in f:
                    if line.startswith("GITHUB_TOKEN="):
                        token = line.split("=", 1)[1].strip().strip("'\"")
                        print(f"✓ GITHUB_TOKEN loaded from .env file (length: {len(token)})")
                        return token
        except Exception as e:
            print(f"✗ Error reading .env file: {e}")
    return None

def validate_token(token):
    """Test the token with a GitHub API call."""
    print(f"\nValidating token with GitHub API...")
    headers = {
        "Authorization": f"Bearer {token}",
        "Accept": "application/vnd.github.v3+json",
        "User-Agent": "ConfigDrift-Research-Pipeline/0.2",
    }
    try:
        response = requests.get("https://api.github.com/user", headers=headers, timeout=10)
        if response.status_code == 200:
            data = response.json()
            login = data.get("login", "unknown")
            print(f"✓ Token valid. Authenticated as: {login}")
            return True
        else:
            print(f"✗ Token validation failed (HTTP {response.status_code})")
            if response.status_code == 401:
                print("  Error: Invalid or expired token")
            elif response.status_code == 403:
                print("  Error: Token scope insufficient or rate-limited")
            return False
    except Exception as e:
        print(f"✗ Error validating token: {e}")
        return False

def create_env_file():
    """Guide user to create .env file."""
    print("\n" + "="*70)
    print("GITHUB_TOKEN CONFIGURATION")
    print("="*70)
    
    print("\nTo configure GITHUB_TOKEN, choose one option:")
    print("\nOPTION 1: Set environment variable directly (temporary)")
    print("  Windows (PowerShell):")
    print("    $env:GITHUB_TOKEN='your_token_here'")
    print("  Windows (Command Prompt):")
    print("    set GITHUB_TOKEN=your_token_here")
    print("  Linux/macOS (Bash):")
    print("    export GITHUB_TOKEN='your_token_here'")
    
    print("\nOPTION 2: Create .env file in project root (persistent)")
    print("  1. Create file: .env")
    print("  2. Add line: GITHUB_TOKEN=your_token_here")
    print("  3. The pipeline will read it automatically")
    print("  NOTE: .env is in .gitignore—it won't be committed")
    
    print("\nOPTION 3: Use PowerShell (Windows)")
    print("  Run this in the project directory:")
    print("    echo 'GITHUB_TOKEN=your_token_here' | Out-File .env -Encoding utf8")

    print("\n" + "="*70)
    print("Getting your token:")
    print("="*70)
    print("1. Go to: https://github.com/settings/tokens")
    print("2. Click: 'Generate new token (classic)'")
    print("3. Grant scope: 'public_repo' (read-only public repos)")
    print("4. Copy the token value")
    print("5. Use one of the options above to set GITHUB_TOKEN")

def main():
    print("\n" + "="*70)
    print("ConfigDrift GitHub Token Setup")
    print("="*70)
    
    # Check existing token
    print("\nChecking for existing token...")
    token = check_token_in_env()
    if not token:
        token = load_token_from_env_file()
    
    if token:
        # Validate existing token
        if validate_token(token):
            print("\n✓ Configuration complete. GitHub API access ready.")
            return 0
        else:
            print("\n✗ Token validation failed. Please create a new token.")
            create_env_file()
            return 1
    else:
        print("✗ No GITHUB_TOKEN found in environment or .env file")
        create_env_file()
        return 1

if __name__ == "__main__":
    sys.exit(main())
