from __future__ import annotations

import csv
import hashlib
import io
import re

import pandas as pd

from api_contracts import UploadPreview
from constants import PREVIEW_ROW_COUNT, SAMPLE_VALUE_LIMIT


def sample_values_for_series(series: pd.Series, limit: int = SAMPLE_VALUE_LIMIT) -> list[str]:
    cleaned = series.fillna("").astype(str).str.strip()
    cleaned = cleaned[cleaned != ""]
    if cleaned.empty:
        return ["Missing"]
    values = []
    for value in cleaned.tolist():
        if value not in values:
            values.append(value)
        if len(values) >= limit:
            break
    return values


def build_demo_clinical_frame(row_count: int = 28) -> pd.DataFrame:
    rows = []
    stage_cycle = ["Stage IIA", "Stage IIIB", "Stage IA", "Stage IV"]
    t_cycle = ["T1c", "T2", "T3", "TX"]
    n_cycle = ["N0", "N1a", "N2", "NX"]
    m_cycle = ["M0", "M0", "M1", "MX"]
    er_cycle = ["Positive", "Negative", "Equivocal", "Positive"]
    pr_cycle = ["Positive", "Negative", "Negative", "Positive"]
    her2_cycle = ["0", "1+", "2+", "3+"]
    sex_cycle = ["Female", "Male", "Female", "Female"]
    race_cycle = ["White", "Asian", "Black", "White"]
    ethnic_cycle = ["Non-Hispanic", "Hispanic", "Unknown", "Non-Hispanic"]
    smoking_cycle = ["Never", "Former", "Current", "Never"]
    menopause_cycle = ["Post", "Pre", "Post", "Unknown"]
    vital_cycle = ["LIVING", "DECEASED", "LIVING", "DECEASED"]
    dfs_cycle = ["DiseaseFree", "Recurred", "DiseaseFree", "Recurred"]
    site_cycle = ["Breast", "Breast", "Breast", "Lymph Node"]
    biopsy_cycle = ["Breast mass", "Axillary node", "Bone", "Chest wall"]
    histology_cycle = [
        "Invasive ductal carcinoma",
        "Lobular carcinoma",
        "Invasive ductal carcinoma",
        "Mixed carcinoma",
    ]
    response_cycle = ["PR", "SD", "CR", "Unknown"]
    gender_cycle = ["Woman", "Man", "Woman", "Non-binary"]

    for index in range(1, row_count + 1):
        patient_id = f"P-{index:03d}"
        sample_id = f"S-{index:03d}-T"
        rows.append(
            {
                "patient_barcode": patient_id,
                "sample_barcode": sample_id,
                "age_dx": str(37 + (index % 31)),
                "stage_desc": stage_cycle[index % len(stage_cycle)],
                "t_stage_txt": t_cycle[index % len(t_cycle)],
                "n_stage_path": n_cycle[index % len(n_cycle)],
                "m_stage_path": m_cycle[index % len(m_cycle)],
                "er_status": er_cycle[index % len(er_cycle)],
                "pr_status": pr_cycle[index % len(pr_cycle)],
                "her2_ihc": her2_cycle[index % len(her2_cycle)],
                "sex": sex_cycle[index % len(sex_cycle)],
                "gender_identity": gender_cycle[index % len(gender_cycle)],
                "race_cat": race_cycle[index % len(race_cycle)],
                "ethnicity_group": ethnic_cycle[index % len(ethnic_cycle)],
                "smoking_status": smoking_cycle[index % len(smoking_cycle)],
                "menopausal_state": menopause_cycle[index % len(menopause_cycle)],
                "vital_status": vital_cycle[index % len(vital_cycle)],
                "dfs_status": dfs_cycle[index % len(dfs_cycle)],
                "os_months": f"{12.5 + index * 1.8:.1f}",
                "primary_site": site_cycle[index % len(site_cycle)],
                "biopsy_site_desc": biopsy_cycle[index % len(biopsy_cycle)],
                "histology_text": histology_cycle[index % len(histology_cycle)],
                "grade_value": ["G1", "G2", "G3", "GX"][index % 4],
                "response_best": response_cycle[index % len(response_cycle)],
            }
        )

    return pd.DataFrame(rows)


def build_demo_upload_file(delimiter: str = "\t") -> tuple[str, bytes]:
    demo_df = build_demo_clinical_frame()
    filename = "demo_brca_clinical.tsv" if delimiter == "\t" else "demo_brca_clinical.csv"
    return filename, demo_df.to_csv(index=False, sep=delimiter).encode("utf-8")


def infer_study_name(filename: str) -> str:
    stem = filename.rsplit(".", maxsplit=1)[0]
    normalized = re.sub(r"[^A-Za-z0-9]+", "_", stem).strip("_")
    return normalized.upper() or "METAHARMONIZER_STUDY"


def _decode_bytes(file_bytes: bytes) -> str:
    for encoding in ("utf-8-sig", "utf-8", "latin-1"):
        try:
            return file_bytes.decode(encoding)
        except UnicodeDecodeError:
            continue
    return file_bytes.decode("utf-8", errors="ignore")


def detect_delimiter(text: str, filename: str) -> str:
    sample = "\n".join(line for line in text.splitlines()[:5] if line.strip())
    if not sample:
        return "\t" if filename.lower().endswith(".tsv") else ","
    try:
        detected = csv.Sniffer().sniff(sample, delimiters=",\t")
        if detected.delimiter in {",", "\t"}:
            return detected.delimiter
    except csv.Error:
        pass

    comma_count = sample.count(",")
    tab_count = sample.count("\t")
    if tab_count > comma_count:
        return "\t"
    if comma_count > tab_count:
        return ","
    return "\t" if filename.lower().endswith(".tsv") else ","


def _header_errors(columns: list[str]) -> list[str]:
    errors = []
    stripped = [column.strip() for column in columns]
    if not stripped or all(not value for value in stripped):
        errors.append("The uploaded file is missing a usable header row.")
    if any(not value for value in stripped):
        errors.append("One or more header cells are blank.")
    duplicates = sorted({value for value in stripped if value and stripped.count(value) > 1})
    if duplicates:
        errors.append("Duplicate column names were found: " + ", ".join(duplicates))
    if all(re.fullmatch(r"Unnamed: \d+", value) for value in stripped if value):
        errors.append("The header row looks invalid because every column name is unnamed.")
    return errors


def build_column_summary(df: pd.DataFrame) -> list[dict[str, object]]:
    summary = []
    for column in df.columns:
        series = df[column].fillna("").astype(str)
        summary.append(
            {
                "Original Column": column,
                "Sample Values": " | ".join(sample_values_for_series(series)),
                "Non-empty Values": int(series.str.strip().ne("").sum()),
                "Distinct Values": int(series.astype(str).nunique(dropna=True)),
            }
        )
    return summary


def validate_upload_bytes(file_bytes: bytes, filename: str) -> tuple[UploadPreview, pd.DataFrame]:
    file_hash = hashlib.sha1(file_bytes).hexdigest()
    upload_id = f"upload_{file_hash[:12]}"
    errors: list[str] = []

    if not file_bytes or not file_bytes.strip():
        errors.append("The uploaded file is empty.")
        preview = UploadPreview(
            upload_id=upload_id,
            filename=filename,
            delimiter="Unknown",
            row_count=0,
            column_count=0,
            file_hash=file_hash,
            validation_errors=tuple(errors),
        )
        return preview, pd.DataFrame()

    text = _decode_bytes(file_bytes)
    non_empty_lines = [line for line in text.splitlines() if line.strip()]
    if not non_empty_lines:
        errors.append("The uploaded file does not contain any readable rows.")
        preview = UploadPreview(
            upload_id=upload_id,
            filename=filename,
            delimiter="Unknown",
            row_count=0,
            column_count=0,
            file_hash=file_hash,
            validation_errors=tuple(errors),
        )
        return preview, pd.DataFrame()

    delimiter = detect_delimiter(text, filename)
    raw_header = [cell.strip() for cell in non_empty_lines[0].split(delimiter)]
    errors.extend(_header_errors(raw_header))

    try:
        frame = pd.read_csv(io.StringIO(text), sep=delimiter, dtype=str).fillna("")
    except Exception as exc:
        errors.append(f"Failed to parse the uploaded file with the detected delimiter: {exc}")
        frame = pd.DataFrame()

    if frame.empty and not errors:
        errors.append("The uploaded file contains headers but no data rows.")

    if not frame.empty:
        frame.columns = [str(column).strip() for column in frame.columns]
        if len(frame.columns) == 1 and delimiter == "," and "\t" in non_empty_lines[0]:
            errors.append("The delimiter structure looks unreadable because the file may be tab-delimited.")
        if len(frame.columns) == 1 and delimiter == "\t" and "," in non_empty_lines[0]:
            errors.append("The delimiter structure looks unreadable because the file may be comma-delimited.")

    column_summary = build_column_summary(frame) if not frame.empty else []
    preview_rows = frame.head(PREVIEW_ROW_COUNT).to_dict(orient="records") if not frame.empty else []
    preview = UploadPreview(
        upload_id=upload_id,
        filename=filename,
        delimiter="TSV" if delimiter == "\t" else "CSV",
        row_count=int(len(frame.index)),
        column_count=int(len(frame.columns)),
        file_hash=file_hash,
        preview_rows=tuple(preview_rows),
        column_summary=tuple(column_summary),
        validation_errors=tuple(errors),
    )
    return preview, frame


def preview_dataframe(preview: UploadPreview) -> pd.DataFrame:
    if not preview.preview_rows:
        return pd.DataFrame()
    return pd.DataFrame(list(preview.preview_rows))


def column_summary_dataframe(preview: UploadPreview) -> pd.DataFrame:
    if not preview.column_summary:
        return pd.DataFrame()
    return pd.DataFrame(list(preview.column_summary))
