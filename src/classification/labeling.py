"""
Genuine two-reviewer human annotation and third-reviewer adjudication workflow.

CRITICAL INTEGRITY GUARANTEES:
- NEVER generates synthetic/simulated reviewer labels.
- Enforces blind independent review (peer labels are hidden while annotating).
- Prevents accidental overwriting of completed annotations for (divergence_id, reviewer_id).
- Preserves original independent reviewer labels separately from third-reviewer adjudications.
- Supports export/import of annotation task packets and completed CSV/Parquet files.
"""
import csv
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import pandas as pd

from src.divergence.taxonomy import get_all_categories, get_all_research_categories
from src.storage.duckdb_store import save_table
from src.utils.logging_config import get_logger

logger = get_logger("labeling")

VALID_LABELS = {"intentional", "accidental", "suspicious", "undetermined"}
VALID_CONFIDENCES = {"high", "medium", "low"}


def generate_annotation_tasks(
    divergences_path: Path,
    output_path: Path,
    sample_size: int | None = None,
    random_seed: int = 42,
    stratify_by: str = "category",
) -> pd.DataFrame:
    """
    Generate blind human annotation task packets from divergence records.

    Stratifies evenly across `stratify_by` when sampling is requested.
    """
    df = pd.read_csv(divergences_path)
    logger.info(f"Loaded {len(df)} divergence records for annotation task export")

    if df.empty:
        tasks = pd.DataFrame(columns=[
            "case_number", "divergence_id", "snapshot_id", "repo_id", "commit_sha",
            "commit_date", "env_pair", "resource_kind", "resource_name", "config_path",
            "diff_type", "category", "research_category", "value_env_a", "value_env_b",
            "source_file_a", "source_file_b", "is_from_default", "evidence_level",
            "heuristic_flags", "heuristic_rationale", "evidence_notes", "confidence",
            "typically_env_specific",
        ])
        output_path.parent.mkdir(parents=True, exist_ok=True)
        tasks.to_csv(output_path, index=False)
        return tasks

    if sample_size and sample_size < len(df):
        if stratify_by in df.columns and df[stratify_by].nunique() > 0:
            n_strata = df[stratify_by].nunique()
            per_stratum = max(1, sample_size // n_strata)
            chunks = []
            for _, grp in df.groupby(stratify_by, sort=True):
                chunks.append(grp.sample(n=min(len(grp), per_stratum), random_state=random_seed))
            sampled = pd.concat(chunks, ignore_index=True) if chunks else df.iloc[0:0]
            if len(sampled) < sample_size:
                remaining = df[~df["divergence_id"].isin(sampled["divergence_id"])]
                if not remaining.empty:
                    extra = remaining.sample(
                        n=min(sample_size - len(sampled), len(remaining)),
                        random_state=random_seed,
                    )
                    sampled = pd.concat([sampled, extra], ignore_index=True)
            df = sampled.head(sample_size).reset_index(drop=True)
        else:
            df = df.sample(n=sample_size, random_state=random_seed).reset_index(drop=True)

    desired_cols = [
        "divergence_id", "snapshot_id", "repo_id", "commit_sha", "commit_date",
        "env_pair", "resource_kind", "resource_name", "config_path", "diff_type",
        "category", "research_category", "value_env_a", "value_env_b",
        "source_file_a", "source_file_b", "is_from_default", "evidence_level",
        "heuristic_flags", "heuristic_rationale", "evidence_notes", "confidence",
        "typically_env_specific",
    ]
    present_cols = [c for c in desired_cols if c in df.columns]
    tasks = df[present_cols].copy()
    tasks.insert(0, "case_number", range(1, len(tasks) + 1))

    output_path.parent.mkdir(parents=True, exist_ok=True)
    tasks.to_csv(output_path, index=False)
    save_table(tasks, schema="annotations", table_name="annotation_tasks")
    logger.info(f"Generated {len(tasks)} annotation tasks -> {output_path}")
    return tasks


def export_reviewer_worksheet(
    tasks_path: Path,
    reviewer_id: str,
    output_path: Path,
) -> Path:
    """
    Export a blank, blind annotation worksheet CSV for an independent reviewer.
    No peer labels are included.
    """
    tasks = pd.read_csv(tasks_path)
    worksheet = tasks.copy()
    worksheet["reviewer_id"] = reviewer_id
    worksheet["assigned_category"] = worksheet.get("research_category", worksheet.get("category", ""))
    worksheet["label"] = ""  # intentional | accidental | suspicious | undetermined
    worksheet["reviewer_confidence"] = ""  # high | medium | low
    worksheet["reasoning"] = ""
    worksheet["evidence_refs"] = ""
    output_path.parent.mkdir(parents=True, exist_ok=True)
    worksheet.to_csv(output_path, index=False)
    return output_path


def get_tasks_for_reviewer(
    tasks_df: pd.DataFrame,
    annotations_df: pd.DataFrame,
    reviewer_id: str,
) -> pd.DataFrame:
    """
    Return pending annotation tasks for `reviewer_id` WITHOUT exposing any other
    reviewer's labels (blind review guarantee).
    """
    if tasks_df.empty:
        return tasks_df
    if annotations_df.empty:
        return tasks_df.copy()
    completed_ids = set(
        annotations_df[annotations_df["reviewer_id"] == reviewer_id]["divergence_id"].astype(str)
    )
    return tasks_df[~tasks_df["divergence_id"].astype(str).isin(completed_ids)].copy()


def record_annotation(
    annotations_path: Path,
    divergence_id: str,
    reviewer_id: str,
    label: str,
    reasoning: str,
    evidence_refs: str = "",
    assigned_category: str = "",
    confidence: str = "medium",
    allow_overwrite: bool = False,
) -> dict[str, Any]:
    """
    Record a single human reviewer's annotation for a divergence case.

    Prevents accidental overwriting of an existing completed annotation for
    `(divergence_id, reviewer_id)` unless `allow_overwrite=True`.
    """
    if label not in VALID_LABELS:
        raise ValueError(f"Invalid label '{label}'. Must be one of: {sorted(VALID_LABELS)}")
    if confidence not in VALID_CONFIDENCES:
        raise ValueError(f"Invalid confidence '{confidence}'. Must be one of: {sorted(VALID_CONFIDENCES)}")
    if not reasoning or not str(reasoning).strip():
        raise ValueError("Human annotation requires a non-empty reasoning explanation")

    valid_cats = set(get_all_categories()) | set(get_all_research_categories()) | {""}
    if assigned_category and assigned_category not in valid_cats:
        raise ValueError(f"Unknown taxonomy category '{assigned_category}'")

    annotations_path = Path(annotations_path)
    existing = load_annotations(annotations_path)
    if not existing.empty:
        dup_mask = (
            (existing["divergence_id"].astype(str) == str(divergence_id))
            & (existing["reviewer_id"].astype(str) == str(reviewer_id))
        )
        if dup_mask.any():
            if not allow_overwrite:
                raise ValueError(
                    f"Annotation already exists for divergence_id={divergence_id}, "
                    f"reviewer_id={reviewer_id}. Pass allow_overwrite=True to replace."
                )
            existing = existing[~dup_mask].copy()

    annotation = {
        "annotation_id": str(uuid.uuid4()),
        "divergence_id": str(divergence_id),
        "reviewer_id": str(reviewer_id),
        "assigned_category": assigned_category,
        "label": label,
        "confidence": confidence,
        "reasoning": str(reasoning).strip(),
        "evidence_refs": str(evidence_refs).strip(),
        "annotated_at": datetime.now(timezone.utc).isoformat(),
        "source_type": "human",
    }

    annotations_path.parent.mkdir(parents=True, exist_ok=True)
    if existing.empty and not annotations_path.exists():
        with open(annotations_path, "w", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(f, fieldnames=list(annotation.keys()))
            writer.writeheader()
            writer.writerow(annotation)
    else:
        updated = pd.concat([existing, pd.DataFrame([annotation])], ignore_index=True)
        updated.to_csv(annotations_path, index=False)

    logger.info(f"Recorded human annotation by {reviewer_id} for {divergence_id}: {label}")
    return annotation


def import_annotations_csv(
    import_csv_path: Path,
    annotations_path: Path,
    reviewer_id: str | None = None,
) -> int:
    """
    Import completed human annotations from a reviewer worksheet CSV into the
    canonical annotations store, skipping blank rows and enforcing validation.
    """
    incoming = pd.read_csv(import_csv_path)
    imported_count = 0
    for _, row in incoming.iterrows():
        lbl = str(row.get("label", "")).strip().lower()
        if not lbl or lbl == "nan":
            continue
        rid = str(reviewer_id or row.get("reviewer_id", "")).strip()
        if not rid or rid == "nan":
            raise ValueError("reviewer_id is required in imported annotation rows")
        cat = str(row.get("assigned_category", "")).strip()
        if cat == "nan":
            cat = ""
        conf = str(row.get("reviewer_confidence", row.get("confidence", "medium"))).strip().lower()
        if conf not in VALID_CONFIDENCES:
            conf = "medium"
        reasoning = str(row.get("reasoning", "")).strip()
        if not reasoning or reasoning == "nan":
            raise ValueError(f"Missing reasoning for divergence_id={row.get('divergence_id')}")
        refs = str(row.get("evidence_refs", "")).strip()
        if refs == "nan":
            refs = ""

        record_annotation(
            annotations_path=annotations_path,
            divergence_id=str(row["divergence_id"]),
            reviewer_id=rid,
            label=lbl,
            reasoning=reasoning,
            evidence_refs=refs,
            assigned_category=cat,
            confidence=conf,
        )
        imported_count += 1

    if imported_count > 0:
        save_table(load_annotations(annotations_path), schema="annotations", table_name="human_annotations")
    return imported_count


def record_adjudication(
    adjudications_path: Path,
    divergence_id: str,
    adjudicated_label: str,
    adjudicator_id: str,
    reasoning: str,
    adjudicated_category: str = "",
    evidence_refs: str = "",
    allow_overwrite: bool = False,
) -> dict[str, Any]:
    """
    Record a third-reviewer adjudication resolving a disagreement without
    modifying or deleting original independent reviewer labels.
    """
    if adjudicated_label not in VALID_LABELS:
        raise ValueError(f"Invalid label '{adjudicated_label}'")
    if not reasoning or not str(reasoning).strip():
        raise ValueError("Adjudication requires a reasoning explanation")

    adjudications_path = Path(adjudications_path)
    existing = load_adjudications(adjudications_path)
    if not existing.empty:
        dup_mask = existing["divergence_id"].astype(str) == str(divergence_id)
        if dup_mask.any():
            if not allow_overwrite:
                raise ValueError(f"Adjudication already recorded for {divergence_id}")
            existing = existing[~dup_mask].copy()

    record = {
        "divergence_id": str(divergence_id),
        "adjudicated_label": adjudicated_label,
        "adjudicated_category": adjudicated_category,
        "adjudicator_id": str(adjudicator_id),
        "adjudication_reasoning": str(reasoning).strip(),
        "evidence_refs": str(evidence_refs).strip(),
        "adjudicated_at": datetime.now(timezone.utc).isoformat(),
    }

    adjudications_path.parent.mkdir(parents=True, exist_ok=True)
    if existing.empty and not adjudications_path.exists():
        with open(adjudications_path, "w", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(f, fieldnames=list(record.keys()))
            writer.writeheader()
            writer.writerow(record)
    else:
        updated = pd.concat([existing, pd.DataFrame([record])], ignore_index=True)
        updated.to_csv(adjudications_path, index=False)

    save_table(load_adjudications(adjudications_path), schema="annotations", table_name="adjudications")
    logger.info(f"Adjudicated {divergence_id}: {adjudicated_label} by {adjudicator_id}")
    return record


def load_annotations(annotations_path: Path) -> pd.DataFrame:
    """Load human annotations from CSV (filtering out any legacy non-human records)."""
    annotations_path = Path(annotations_path)
    if not annotations_path.exists():
        return pd.DataFrame(columns=[
            "annotation_id", "divergence_id", "reviewer_id", "assigned_category",
            "label", "confidence", "reasoning", "evidence_refs", "annotated_at", "source_type",
        ])
    df = pd.read_csv(annotations_path)
    if "source_type" in df.columns:
        df = df[df["source_type"] == "human"].copy()
    return df


def load_adjudications(adjudications_path: Path) -> pd.DataFrame:
    """Load third-reviewer adjudications from CSV."""
    adjudications_path = Path(adjudications_path)
    if not adjudications_path.exists():
        return pd.DataFrame(columns=[
            "divergence_id", "adjudicated_label", "adjudicated_category",
            "adjudicator_id", "adjudication_reasoning", "evidence_refs", "adjudicated_at",
        ])
    return pd.read_csv(adjudications_path)


def find_disagreements(annotations: pd.DataFrame) -> pd.DataFrame:
    """Identify divergence cases where independent reviewers disagree."""
    if annotations.empty:
        return pd.DataFrame()

    pivot = annotations.pivot_table(
        index="divergence_id",
        columns="reviewer_id",
        values="label",
        aggfunc="first",
    )
    if pivot.shape[1] < 2:
        logger.warning("Need at least 2 independent reviewers to detect disagreements")
        return pd.DataFrame()

    reviewer_cols = pivot.columns.tolist()
    pivot["labels_agree"] = pivot.apply(
        lambda row: len(set(row[reviewer_cols].dropna())) <= 1, axis=1
    )
    return pivot[~pivot["labels_agree"]].reset_index()


def build_final_resolved_labels(
    annotations: pd.DataFrame,
    adjudications: pd.DataFrame,
) -> pd.DataFrame:
    """
    Combine independent reviewer labels (when unanimous) with third-reviewer
    adjudications (when reviewers disagreed) WITHOUT modifying original annotations.
    """
    if annotations.empty:
        return pd.DataFrame(columns=["divergence_id", "final_label", "resolution_method"])

    pivot = annotations.pivot_table(
        index="divergence_id",
        columns="reviewer_id",
        values="label",
        aggfunc="first",
    )
    reviewer_cols = pivot.columns.tolist()
    adj_map = {}
    if not adjudications.empty:
        adj_map = dict(zip(adjudications["divergence_id"].astype(str), adjudications["adjudicated_label"]))

    rows = []
    for did, row in pivot.iterrows():
        labels = [str(row[c]) for c in reviewer_cols if pd.notna(row[c])]
        if len(set(labels)) == 1 and len(labels) >= 2:
            rows.append({
                "divergence_id": str(did),
                "final_label": labels[0],
                "resolution_method": "reviewer_consensus",
            })
        elif str(did) in adj_map:
            rows.append({
                "divergence_id": str(did),
                "final_label": adj_map[str(did)],
                "resolution_method": "third_reviewer_adjudication",
            })
        else:
            rows.append({
                "divergence_id": str(did),
                "final_label": "unresolved",
                "resolution_method": "pending_adjudication",
            })
    return pd.DataFrame(rows)
