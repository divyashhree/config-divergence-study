#!/usr/bin/env python
"""
Interactive GitHub discovery prompt.
Requests token from user and runs discovery.
"""
import sys
import getpass
from pathlib import Path

def main():
    print("\n" + "="*70)
    print("ConfigDrift GitHub Discovery — Interactive Setup")
    print("="*70)
    
    print("\nThis will run authenticated GitHub discovery for Helm/Kustomize repos.")
    print("Your token will be used only for this session and NOT stored or logged.")
    
    print("\n" + "-"*70)
    print("Provide your GitHub Personal Access Token:")
    print("-"*70)
    print("\nNote: Input will be hidden for security")
    print("Token should start with 'ghp_' and be 36+ characters")
    print()
    
    token = getpass.getpass("Paste your token and press Enter: ")
    
    if not token or len(token) < 36:
        print("\n✗ Invalid token (too short or empty)")
        return 1
    
    if not token.startswith("ghp_"):
        print("\n⚠ Warning: Token doesn't start with 'ghp_' (may still be valid)")
    
    print(f"\n✓ Token received ({len(token)} characters)")
    
    # Test token
    print("\nTesting token...")
    import requests
    headers = {
        "Authorization": f"Bearer {token}",
        "Accept": "application/vnd.github.v3+json",
        "User-Agent": "ConfigDrift-Research-Pipeline/0.2",
    }
    try:
        resp = requests.get("https://api.github.com/user", headers=headers, timeout=10)
        if resp.status_code == 200:
            data = resp.json()
            login = data.get("login", "unknown")
            print(f"✓ Authentication successful: {login}")
        else:
            print(f"✗ Token validation failed (HTTP {resp.status_code})")
            return 1
    except Exception as e:
        print(f"✗ Error: {e}")
        return 1
    
    # Run discovery
    print("\n" + "="*70)
    print("Starting discovery...")
    print("="*70)
    
    import subprocess
    result = subprocess.run(
        [sys.executable, "run_github_discovery.py", "--token", token],
        cwd=Path(__file__).parent
    )
    
    return result.returncode

if __name__ == "__main__":
    sys.exit(main())
