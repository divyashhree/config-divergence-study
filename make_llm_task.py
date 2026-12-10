"""Create the blinded LLM-rater task from history labels and persisted divergences."""
from __future__ import annotations

import json
from pathlib import Path

import pandas as pd

RUN = Path("data/outputs/20261125T195415_924fed")
LABELS = Path("data/labels/history_labels.csv")
OUT = Path("data/labels")
SEED = 20261209
N_UNDETERMINED = 30


def main() -> int:
    labels = pd.read_csv(LABELS)
    divergences = pd.read_csv(RUN / "divergences.csv")

    positives = labels[labels["label"].isin(["accidental", "intentional"])]
    undetermined = labels[labels["label"] == "undetermined"].sample(
        n=min(N_UNDETERMINED, (labels["label"] == "undetermined").sum()),
        random_state=SEED,
    )
    selected = pd.concat([positives, undetermined], ignore_index=True)

    items = []
    for _, point in selected.iterrows():
        rows = divergences[
            (divergences["env_pair"] == point["env_pair"])
            & (divergences["config_path"] == point["config_path"])
        ]
        row = rows.iloc[0]
        items.append(
            {
                "item_id": point["lifecycle_id"],
                "env_pair": point["env_pair"],
                "config_path": point["config_path"],
                "diff_type": row.get("diff_type"),
                "value_env_a": None if pd.isna(row.get("value_env_a")) else str(row.get("value_env_a")),
                "value_env_b": None if pd.isna(row.get("value_env_b")) else str(row.get("value_env_b")),
                "source_file_a": None if pd.isna(row.get("source_file_a")) else str(row.get("source_file_a")),
                "source_file_b": None if pd.isna(row.get("source_file_b")) else str(row.get("source_file_b")),
                "resource_kind": None if pd.isna(row.get("resource_kind")) else str(row.get("resource_kind")),
                "resource_namespace": None
                if pd.isna(row.get("resource_namespace"))
                else str(row.get("resource_namespace")),
                "snapshot_date": point["first_seen_date"],
            }
        )

    task = {
        "seed": SEED,
        "n_items": len(items),
        "items": items,
    }
    (OUT / "llm_task.json").write_text(json.dumps(task, indent=2), encoding="utf-8")

    prompt = (
        "You are an independent code reviewer. For each item below, decide whether the "
        "cross-environment configuration difference is:\n"
        "- intentional: a deliberate environment-specific setting\n"
        "- accidental: a likely mistake or inconsistency, such as one environment "
        "forgetting a value that the other has\n"
        "- suspicious: possibly a mistake, but the supplied evidence is insufficient\n"
        "- undetermined: cannot tell from the supplied evidence\n\n"
        "Use only the supplied path, values, source-file names and snapshot date. Do not "
        "use outside knowledge of this repository and do not try to recall commit history. "
        "Return a JSON array only, with one object per item: "
        '{"item_id": "...", "label": "intentional|accidental|suspicious|undetermined", '
        '"rationale": "one sentence", "evidence_used": "which fields you used"}. '
        "Do not add commentary outside the JSON array.\n\n"
        "Items:\n"
        + json.dumps(items, indent=2)
    )
    (OUT / "llm_prompt.txt").write_text(prompt, encoding="utf-8")
    print(
        json.dumps(
            {
                "n_items": len(items),
                "n_positive_history": len(positives),
                "n_undetermined_sampled": len(undetermined),
                "seed": SEED,
                "prompt_chars": len(prompt),
            },
            indent=2,
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
