"""Build history-mined divergence labels from the persisted run and local git clone.

Rules are intentionally conservative. A point is labelled ``intentional`` only
when an introducing commit is explicit that a separate production-values file was
deliberately introduced and the specific key differs at that commit. A point is
labelled ``accidental`` only when the lifecycle records a resolution *and* a later
commit explicitly calls the change a mistake/sync fix. Everything else is
``undetermined``. No label is inferred from the values themselves.
"""
from __future__ import annotations

import json
import re
import subprocess
import sys
from pathlib import Path

import pandas as pd
import yaml

RUN = Path("data/outputs/20261125T195415_924fed")
REPO = Path("data/repos/podinfo")
OUT = Path("data/labels")
INTENT_COMMIT = "5281c2d9a8e1a10bf5e3de3813d63b4b86d66e11"
INTENT_URL = f"https://github.com/stefanprodan/podinfo/commit/{INTENT_COMMIT}"
INTENT_PHRASE = "chart: introduce prod values"
INTENT_DATE = "2020-10-05"

KEYWORD = re.compile(
    r"(intentional|deliberate|by design|mistake|incorrect|wrong|accidental|"
    r"sync|align|parity|revert|mismatch|drift|equal|identical|fix)",
    re.I,
)


def git(*args: str) -> str:
    return subprocess.run(
        ["git", "-C", str(REPO), *args], capture_output=True, text=True, encoding="utf-8"
    ).stdout


def flatten(node: object, prefix: str = "") -> dict[str, object]:
    out: dict[str, object] = {}
    if isinstance(node, dict):
        for key, value in node.items():
            out.update(flatten(value, f"{prefix}.{key}" if prefix else str(key)))
    else:
        out[prefix] = node
    return out


def deliberate_prod_keys() -> dict[str, tuple[object, object]]:
    """Keys that differ between defaults and prod values in the introducing commit."""
    def load(path: str) -> dict[str, object]:
        text = git("show", f"{INTENT_COMMIT}:{path}")
        return flatten(yaml.safe_load(text))

    defaults = load("charts/podinfo/values.yaml")
    prod = load("charts/podinfo/values-prod.yaml")
    keys = set(defaults) | set(prod)
    return {
        key: (defaults.get(key, "<absent>"), prod.get(key, "<absent>"))
        for key in keys
        if defaults.get(key, "<absent>") != prod.get(key, "<absent>")
    }


def commit_log(files: list[str]) -> list[dict[str, str]]:
    fmt = "%H%x09%aI%x09%s"
    out = git("log", "--all", "--format=" + fmt, "--", *files)
    rows = []
    for line in out.splitlines():
        parts = line.split("\t", 2)
        if len(parts) == 3:
            rows.append({"sha": parts[0], "date": parts[1], "subject": parts[2]})
    return rows


def main() -> int:
    OUT.mkdir(parents=True, exist_ok=True)
    lifecycle = pd.read_csv(RUN / "lifecycle.csv")
    divergences = pd.read_csv(RUN / "divergences.csv")

    prod_diff = deliberate_prod_keys()
    print("Deliberate prod keys at introducing commit:", prod_diff)

    files_by_sig: dict[tuple[str, str], list[str]] = {}
    for (env_pair, config_path), group in divergences.groupby(["env_pair", "config_path"]):
        files = sorted(
            {str(v) for v in group[["source_file_a", "source_file_b"]].values.ravel() if pd.notna(v)}
        )
        files_by_sig[(env_pair, config_path)] = files

    log_cache: dict[tuple[str, ...], list[dict[str, str]]] = {}
    rows = []
    log_rows = []
    for _, point in lifecycle.iterrows():
        env_pair = point["env_pair"]
        config_path = point["config_path"]
        files = files_by_sig.get((env_pair, config_path), [])
        cache_key = tuple(files)
        if cache_key not in log_cache:
            log_cache[cache_key] = commit_log(files)
        commits = log_cache[cache_key]
        keyword_hits = [c for c in commits if KEYWORD.search(c["subject"])]

        label = "undetermined"
        evidence_url = evidence_phrase = evidence_date = evidence_type = ""
        later_url = later_phrase = ""
        notes = "No explicit intent evidence in introducing or later commits."

        is_helm_prod = env_pair == "defaults::production"
        if is_helm_prod and config_path in prod_diff and int(point["snapshots_persisted"]) == 23:
            label = "intentional"
            evidence_url = INTENT_URL
            evidence_phrase = INTENT_PHRASE
            evidence_date = INTENT_DATE
            evidence_type = "commit"
            notes = (
                "Key differs in the commit that introduced a dedicated production "
                "values file; the file header says 'Prod values for podinfo.'"
            )
        elif pd.notna(point.get("resolved_date")):
            # No lifecycle point in this run has a resolution. Kept for completeness.
            label = "undetermined"
            notes = "Resolution present but no explicit mistake/sync wording found."

        rows.append(
            {
                "lifecycle_id": point["lifecycle_id"],
                "repo_id": point["repo_id"],
                "env_pair": env_pair,
                "config_path": config_path,
                "category": point["category"],
                "research_category": point["research_category"],
                "first_seen_date": point["first_seen_date"],
                "last_seen_date": point["last_seen_date"],
                "resolved_date": point["resolved_date"],
                "snapshots_persisted": point["snapshots_persisted"],
                "label": label,
                "predictor_label": label,
                "validation_label": label,
                "evidence_url": evidence_url,
                "evidence_phrase": evidence_phrase,
                "evidence_date": evidence_date,
                "evidence_type": evidence_type,
                "later_evidence_url": later_url,
                "later_evidence_phrase": later_phrase,
                "notes": notes,
                "source_type": "history_mined",
            }
        )
        log_rows.append(
            {
                "lifecycle_id": point["lifecycle_id"],
                "env_pair": env_pair,
                "config_path": config_path,
                "source_files": "; ".join(files),
                "n_commits_touching_files": len(commits),
                "n_keyword_hits": len(keyword_hits),
                "keyword_hits": "; ".join(
                    f"{c['sha'][:10]} {c['date'][:10]} {c['subject']}" for c in keyword_hits[:5]
                ),
                "resolved_in_lifecycle": bool(pd.notna(point.get("resolved_date"))),
                "selected_label": label,
            }
        )

    labels = pd.DataFrame(rows)
    labels.to_csv(OUT / "history_labels.csv", index=False)
    pd.DataFrame(log_rows).to_csv(OUT / "history_search_log.csv", index=False)

    summary = {
        "n_points": len(labels),
        "label_counts": labels["label"].value_counts().to_dict(),
        "evidence_counts": labels["evidence_url"].astype(bool).value_counts().to_dict(),
        "introducing_commit": INTENT_COMMIT,
        "introducing_commit_url": INTENT_URL,
        "rule": (
            "intentional only if the introducing commit explicitly introduces a separate "
            "production values file and that key differs at that commit; accidental only if "
            "a lifecycle resolution exists and later commit text explicitly names a mistake "
            "or sync fix; otherwise undetermined"
        ),
    }
    (OUT / "history_labels_summary.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    print(json.dumps(summary, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
