#!/usr/bin/env python3
"""
Convenience entry-point to execute the complete ConfigDrift 17-stage research pipeline.

Usage:
    # Run full pipeline with default discovery & analysis
    python run_full_pipeline.py

    # Run full pipeline against fixtures (fast smoke test)
    python run_full_pipeline.py --fixtures

    # Run for a specific repository
    python run_full_pipeline.py --repo-path /path/to/repo --repo-id owner/repo
"""
import sys
from pathlib import Path

# Add project root to path
sys.path.insert(0, str(Path(__file__).parent))

from run_pipeline import main as run_pipeline_main

if __name__ == "__main__":
    # If no stage flag is given, default to running all 17 stages
    if not any(arg.startswith("--stage") for arg in sys.argv):
        sys.argv.extend(["--stage", "1-17"])
    sys.exit(run_pipeline_main())
