#!/usr/bin/env python
"""Shallow-scan candidate repositories for real multi-environment deployment config.

This is a screening step, not an eligibility assessment. It clones each candidate
at depth 1, removes test/example/vendor paths, and reports which Helm charts or
Kustomize roots expose at least two deployment environments. Only repositories
that pass this screen are worth a full-history clone and formal assessment.

No GitHub token is required. Clones are temporary; results are checkpointed so
an interrupted scan can resume.
"""
from __future__ import annotations

import argparse
import json
import shutil
import subprocess
import sys
import tempfile
from datetime import datetime, timezone
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from src.parsing.filters import filter_deployment_files
from src.parsing.helm import discover_chart_directories, discover_env_values_files
from src.parsing.kustomize import discover_kustomize_structures

DEFAULT_CANDIDATES = [
    "stefanprodan/podinfo",
    "khuedoan/homelab",
    "verdaccio/verdaccio",
    "mikel-brostrom/boxmot",
    "goharbor/harbor",
    "kubevela/kubevela",
    "learning-cloud-native-go/myapp",
    "argoproj/argo-cd",
    "fluxcd/flux2",
    "kubernetes-sigs/kustomize",
    "kptdev/kpt",
    "ever-co/gauzy",
    "TwiN/gatus",
    "julep-ai/julep",
    "iflytek/skillhub",
]


def scan_repo(repo_id: str, timeout: int = 180) -> dict:
    """Clone at depth 1 and inspect deployment-context environment structure."""
    record = {
        "repo_id": repo_id,
        "scanned_at": datetime.now(timezone.utc).isoformat(),
        "status": "error",
        "head_sha": None,
        "default_branch": None,
        "deployment_file_count": 0,
        "excluded_file_count": 0,
        "helm_charts": [],
        "kustomize_roots": [],
        "environments": [],
        "multi_environment": False,
        "error": None,
    }
    tmpdir = tempfile.mkdtemp(prefix="configdrift-scan-")
    dest = Path(tmpdir) / repo_id.split("/")[-1]
    try:
        url = f"https://github.com/{repo_id}.git"
        clone = subprocess.run(
            ["git", "clone", "--depth", "1", "--single-branch", url, str(dest)],
            capture_output=True,
            text=True,
            timeout=timeout,
        )
        if clone.returncode != 0:
            record["error"] = (clone.stderr or "clone failed").strip()[:300]
            return record

        def git(*args: str) -> str:
            out = subprocess.run(
                ["git", *args], cwd=dest, capture_output=True, text=True, timeout=30
            )
            return out.stdout.strip() if out.returncode == 0 else ""

        record["head_sha"] = git("rev-parse", "HEAD") or None
        record["default_branch"] = git("rev-parse", "--abbrev-ref", "HEAD") or None

        all_files = []
        for path in dest.rglob("*"):
            if path.is_file() and ".git" not in path.parts:
                all_files.append(str(path.relative_to(dest)).replace("\\", "/"))
        deployment_files = filter_deployment_files(all_files)
        record["deployment_file_count"] = len(deployment_files)
        record["excluded_file_count"] = len(all_files) - len(deployment_files)

        chart_dirs = discover_chart_directories(dest, deployment_files)
        helm = []
        envs: set[str] = set()
        for chart_dir in chart_dirs:
            env_files = discover_env_values_files(deployment_files, chart_dir)
            if not env_files:
                continue
            helm.append({"chart": chart_dir or "root", "environments": sorted(env_files)})
            envs.update(env_files)

        structures = discover_kustomize_structures(deployment_files)
        kustomize = []
        for overlay in structures:
            if len(overlay.environments) < 2:
                continue
            kustomize.append(
                {"root": overlay.root_name, "environments": overlay.environments}
            )
            envs.update(overlay.environments)

        record["helm_charts"] = helm
        record["kustomize_roots"] = kustomize
        record["environments"] = sorted(envs)
        record["multi_environment"] = bool(
            any(len(item["environments"]) >= 2 for item in helm) or kustomize
        )
        record["status"] = "scanned"
        return record
    except subprocess.TimeoutExpired:
        record["error"] = f"clone timed out after {timeout}s"
        return record
    except Exception as exc:  # noqa: BLE001 - record and continue the screen
        record["error"] = f"{type(exc).__name__}: {exc}"[:300]
        return record
    finally:
        shutil.rmtree(tmpdir, ignore_errors=True)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--candidates", default=None, help="JSON list of repo IDs")
    parser.add_argument("--out", default="data/cohort_scan/screen.json")
    parser.add_argument("--timeout", type=int, default=180)
    parser.add_argument("--limit", type=int, default=15)
    args = parser.parse_args()

    if args.candidates:
        candidates = json.loads(Path(args.candidates).read_text(encoding="utf-8"))
    else:
        candidates = DEFAULT_CANDIDATES
    candidates = candidates[: args.limit]

    out_path = Path(args.out)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    records: list[dict] = []
    if out_path.exists():
        records = json.loads(out_path.read_text(encoding="utf-8"))
    done = {r["repo_id"] for r in records}

    for index, repo_id in enumerate(candidates, 1):
        if repo_id in done:
            print(f"[{index}/{len(candidates)}] {repo_id}: cached")
            continue
        print(f"[{index}/{len(candidates)}] {repo_id}: scanning...", flush=True)
        record = scan_repo(repo_id, timeout=args.timeout)
        records.append(record)
        out_path.write_text(json.dumps(records, indent=2), encoding="utf-8")
        if record["status"] == "scanned":
            print(
                f"    multi_env={record['multi_environment']} "
                f"envs={record['environments']} helm={len(record['helm_charts'])} "
                f"kustomize={len(record['kustomize_roots'])}"
            )
        else:
            print(f"    ERROR: {record['error']}")

    print(f"\nWrote {len(records)} records to {out_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
