from __future__ import annotations

import json

import pandas as pd

from constants import (
    AI_RECOMMENDATION_COLUMN,
    AUDIT_HISTORY_COLUMN,
    CONFIDENCE_COLUMN,
    MAPPED_ONTOLOGY_COLUMN,
    ONTOLOGY_LIBRARY,
    ORIGINAL_COLUMN,
    RECORD_ID_COLUMN,
    RESOLVED_STATES,
    REVIEWER_COLUMN,
    REVIEW_NOTES_COLUMN,
    REVIEW_STATE_COLUMN,
    STATUS_COLUMN,
)


def _sanitize(value: object) -> str:
    return str(value).replace("\t", " ").replace("\n", " ").strip()


def _resolved_rows(review_df: pd.DataFrame) -> pd.DataFrame:
    resolved = review_df[review_df[REVIEW_STATE_COLUMN].isin(RESOLVED_STATES)].copy()
    if resolved.empty:
        return resolved
    resolved["_priority"] = resolved[REVIEW_STATE_COLUMN].map({"Overridden": 0, "Approved": 1, "Auto-approved": 2})
    resolved = resolved.sort_values(by=["_priority", CONFIDENCE_COLUMN], ascending=[True, False])
    return resolved.drop(columns=["_priority"])


def _mapping_frame(source_df: pd.DataFrame, review_df: pd.DataFrame) -> pd.DataFrame:
    resolved = _resolved_rows(review_df)
    if resolved.empty:
        return pd.DataFrame()
    resolved = resolved.drop_duplicates(subset=[MAPPED_ONTOLOGY_COLUMN], keep="first")
    rename_map = {
        str(row[ORIGINAL_COLUMN]): str(row[MAPPED_ONTOLOGY_COLUMN])
        for _, row in resolved.iterrows()
        if str(row[ORIGINAL_COLUMN]) in source_df.columns
    }
    if not rename_map:
        return pd.DataFrame()
    mapped_df = source_df[list(rename_map.keys())].copy().rename(columns=rename_map)
    mapped_df = mapped_df.loc[:, ~mapped_df.columns.duplicated()]
    return mapped_df


def _ordered_columns(columns: list[str]) -> list[str]:
    identifiers = [column for column in ["PATIENT_ID", "SAMPLE_ID"] if column in columns]
    other_columns = [column for column in columns if column not in identifiers]
    other_columns.sort(key=lambda item: (int(ONTOLOGY_LIBRARY[item]["priority"]), ONTOLOGY_LIBRARY[item]["display"], item))
    return identifiers + other_columns


def _metadata_row(values: list[str]) -> str:
    if not values:
        return ""
    row_values = list(values)
    row_values[0] = "#" + row_values[0]
    return "\t".join(row_values)


def _clinical_tsv(frame: pd.DataFrame) -> str:
    if frame.empty:
        return ""
    columns = _ordered_columns(list(frame.columns))
    frame = frame[columns].copy()
    frame = frame.fillna("").astype(str).map(_sanitize)
    display_names = [ONTOLOGY_LIBRARY[column]["display"] for column in columns]
    descriptions = [ONTOLOGY_LIBRARY[column]["description"] for column in columns]
    datatypes = [ONTOLOGY_LIBRARY[column]["datatype"] for column in columns]
    priorities = [ONTOLOGY_LIBRARY[column]["priority"] for column in columns]
    lines = [
        _metadata_row(display_names),
        _metadata_row(descriptions),
        _metadata_row(datatypes),
        _metadata_row(priorities),
        "\t".join(columns),
    ]
    lines.extend("\t".join(_sanitize(value) for value in row) for row in frame.itertuples(index=False, name=None))
    return "\n".join(lines) + "\n"


def _meta_file(level: str, study_name: str) -> str:
    datatype = "SAMPLE_ATTRIBUTES" if level == "sample" else "PATIENT_ATTRIBUTES"
    filename = f"data_clinical_{level}.txt"
    return (
        f"cancer_study_identifier: {study_name}\n"
        "genetic_alteration_type: CLINICAL\n"
        f"datatype: {datatype}\n"
        f"data_filename: {filename}\n"
    )


def build_clinical_files(source_df: pd.DataFrame, review_df: pd.DataFrame, study_name: str) -> dict[str, str]:
    mapped_df = _mapping_frame(source_df, review_df)
    if mapped_df.empty:
        return {}

    patient_columns = [column for column in mapped_df.columns if ONTOLOGY_LIBRARY[column]["level"] == "patient"]
    sample_columns = [column for column in mapped_df.columns if ONTOLOGY_LIBRARY[column]["level"] == "sample"]

    sample_export_columns = [column for column in ["SAMPLE_ID", "PATIENT_ID"] if column in mapped_df.columns]
    sample_export_columns += [column for column in sample_columns if column not in sample_export_columns]
    sample_frame = mapped_df[sample_export_columns].copy() if sample_export_columns else pd.DataFrame()

    patient_export_columns = [column for column in ["PATIENT_ID"] if column in mapped_df.columns]
    patient_export_columns += [column for column in patient_columns if column not in patient_export_columns]
    patient_frame = mapped_df[patient_export_columns].copy() if patient_export_columns else pd.DataFrame()
    if not patient_frame.empty and "PATIENT_ID" in patient_frame.columns:
        patient_frame = patient_frame.drop_duplicates(subset=["PATIENT_ID"], keep="first")

    files = {}
    if not sample_frame.empty:
        files["data_clinical_sample.txt"] = _clinical_tsv(sample_frame)
        files["meta_clinical_sample.txt"] = _meta_file("sample", study_name)
    if len(patient_frame.columns) > 1:
        files["data_clinical_patient.txt"] = _clinical_tsv(patient_frame)
        files["meta_clinical_patient.txt"] = _meta_file("patient", study_name)
    return files


def build_audit_tsv(review_df: pd.DataFrame, job_id: str) -> str:
    rows = []
    for record in review_df.to_dict(orient="records"):
        for event in record[AUDIT_HISTORY_COLUMN]:
            rows.append(
                {
                    "job_id": job_id,
                    "record_id": record[RECORD_ID_COLUMN],
                    "original_column": record[ORIGINAL_COLUMN],
                    "ai_recommendation": record[AI_RECOMMENDATION_COLUMN],
                    "final_mapping": record[MAPPED_ONTOLOGY_COLUMN],
                    "review_state": record[REVIEW_STATE_COLUMN],
                    "status": record[STATUS_COLUMN],
                    "reviewer": record[REVIEWER_COLUMN],
                    "notes": record[REVIEW_NOTES_COLUMN],
                    "actor": event["actor"],
                    "action": event["action"],
                    "timestamp": event["timestamp"],
                    "detail": event["detail"],
                    "bulk_scope": event.get("bulk_scope", ""),
                }
            )
    audit_frame = pd.DataFrame(rows)
    return audit_frame.to_csv(sep="\t", index=False)


def build_warning_json(review_df: pd.DataFrame, mode: str, warnings: list[str]) -> str:
    unresolved = review_df[review_df[REVIEW_STATE_COLUMN].isin(["Needs Review", "Rejected"])]
    payload = {
        "mode": mode,
        "warnings": warnings,
        "unresolved_rows": unresolved[
            [RECORD_ID_COLUMN, ORIGINAL_COLUMN, MAPPED_ONTOLOGY_COLUMN, REVIEW_STATE_COLUMN]
        ].to_dict(orient="records"),
    }
    return json.dumps(payload, indent=2)
