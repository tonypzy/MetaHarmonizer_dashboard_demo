from __future__ import annotations

import io
import zipfile

import pandas as pd

from api_contracts import ExportArtifact
from cbioportal_formatter import build_audit_tsv, build_clinical_files, build_warning_json
from constants import EXPORT_REQUIRED_FIELDS, MAPPED_ONTOLOGY_COLUMN, RESOLVED_STATES, REVIEW_STATE_COLUMN


def evaluate_export_readiness(source_df: pd.DataFrame, review_df: pd.DataFrame) -> dict[str, object]:
    unresolved = review_df[review_df[REVIEW_STATE_COLUMN].isin(["Needs Review", "Rejected"])]
    resolved = review_df[review_df[REVIEW_STATE_COLUMN].isin(RESOLVED_STATES)]
    resolved_targets = set(resolved[MAPPED_ONTOLOGY_COLUMN].astype(str).tolist())
    missing_required = [field for field in EXPORT_REQUIRED_FIELDS if field not in resolved_targets]

    clean_blockers = []
    warning_blockers = []
    if not unresolved.empty:
        clean_blockers.append(f"Clean export is blocked because {len(unresolved)} unresolved row(s) remain in the queue.")
    if missing_required:
        message = "Required identifiers are not mapped yet: " + ", ".join(missing_required)
        clean_blockers.append(message)
        warning_blockers.append(message)

    clean_ready = not clean_blockers
    warning_ready = not warning_blockers
    info_lines = []
    if clean_ready:
        info_lines.append("Clean export is ready.")
    else:
        info_lines.extend(clean_blockers)
    if warning_ready and unresolved.empty:
        info_lines.append("Warning export would match the clean bundle because no unresolved rows remain.")
    elif warning_ready:
        info_lines.append("Warning export is available and will include only resolved mappings plus an unresolved-row artifact.")
    else:
        info_lines.extend(warning_blockers)

    return {
        "clean_ready": clean_ready,
        "warning_ready": warning_ready,
        "clean_blockers": tuple(clean_blockers),
        "warning_blockers": tuple(warning_blockers),
        "unresolved_count": int(len(unresolved.index)),
        "info_lines": tuple(info_lines),
    }


def create_export_artifact(
    source_df: pd.DataFrame,
    review_df: pd.DataFrame,
    study_name: str,
    job_id: str,
    mode: str,
) -> ExportArtifact:
    readiness = evaluate_export_readiness(source_df, review_df)
    if mode == "clean" and not readiness["clean_ready"]:
        warnings = tuple(readiness["clean_blockers"])
        return ExportArtifact(
            mode=mode,
            bundle_name="",
            bundle_bytes=b"",
            audit_name="mapping_audit.tsv",
            audit_bytes=b"",
            warnings_name="export_warnings.json",
            warnings_bytes=str(list(warnings)).encode("utf-8"),
            ready=False,
            warnings=warnings,
        )
    if mode == "warnings" and not readiness["warning_ready"]:
        warnings = tuple(readiness["warning_blockers"])
        return ExportArtifact(
            mode=mode,
            bundle_name="",
            bundle_bytes=b"",
            audit_name="mapping_audit.tsv",
            audit_bytes=b"",
            warnings_name="export_warnings.json",
            warnings_bytes=str(list(warnings)).encode("utf-8"),
            ready=False,
            warnings=warnings,
        )

    audit_text = build_audit_tsv(review_df, job_id)
    warnings = list(readiness["clean_blockers"]) if mode == "warnings" else []
    warning_json = build_warning_json(review_df, mode, warnings)
    files = build_clinical_files(source_df, review_df, study_name)

    bundle = io.BytesIO()
    with zipfile.ZipFile(bundle, "w", compression=zipfile.ZIP_DEFLATED) as archive:
        for filename, text in files.items():
            archive.writestr(filename, text)
        archive.writestr("mapping_audit.tsv", audit_text)
        archive.writestr("export_warnings.json", warning_json)

    bundle_name = f"{study_name.lower()}_{mode}_export.zip"
    return ExportArtifact(
        mode=mode,
        bundle_name=bundle_name,
        bundle_bytes=bundle.getvalue(),
        audit_name="mapping_audit.tsv",
        audit_bytes=audit_text.encode("utf-8"),
        warnings_name="export_warnings.json",
        warnings_bytes=warning_json.encode("utf-8"),
        ready=True,
        warnings=tuple(warnings),
    )
