from __future__ import annotations

import json
from dataclasses import asdict
from pathlib import Path

import pandas as pd
import streamlit as st

from api_contracts import BulkPreview, ExportArtifact, UploadPreview
from constants import DEFAULT_FILTER_STATE


STATE_DIR = Path(__file__).resolve().parent / ".prototype_state"
STORE_PATH = STATE_DIR / "dashboard_state.json"


def _default_store() -> dict[str, object]:
    return {
        "uploads": {},
        "jobs": {},
        "reviews": {},
        "filters": {},
        "resume": {},
        "undo": {},
        "last_job_id": None,
    }


def _frame_to_payload(frame: pd.DataFrame) -> dict[str, object]:
    return {"columns": list(frame.columns), "records": frame.to_dict(orient="records")}


def _payload_to_frame(payload: dict[str, object] | None) -> pd.DataFrame:
    if not payload:
        return pd.DataFrame()
    frame = pd.DataFrame(payload.get("records", []))
    columns = list(payload.get("columns", []))
    if columns:
        frame = frame.reindex(columns=columns)
    return frame


def _write_store(store: dict[str, object]) -> None:
    STATE_DIR.mkdir(parents=True, exist_ok=True)
    STORE_PATH.write_text(json.dumps(store, indent=2), encoding="utf-8")


def _read_store() -> dict[str, object]:
    if not STORE_PATH.exists():
        return _default_store()
    try:
        return json.loads(STORE_PATH.read_text(encoding="utf-8"))
    except json.JSONDecodeError:
        return _default_store()


def bootstrap_session() -> None:
    if "mh_store" not in st.session_state:
        st.session_state["mh_store"] = _read_store()
    st.session_state.setdefault("mh_current_job_id", st.session_state["mh_store"].get("last_job_id"))
    st.session_state.setdefault("mh_pending_upload", None)
    st.session_state.setdefault("mh_pending_bulk", None)
    st.session_state.setdefault("mh_last_export", None)
    st.session_state.setdefault("mh_flash", None)


def reset_prototype_state() -> None:
    st.session_state["mh_store"] = _default_store()
    st.session_state["mh_current_job_id"] = None
    st.session_state["mh_pending_upload"] = None
    st.session_state["mh_pending_bulk"] = None
    st.session_state["mh_last_export"] = None
    st.session_state["mh_flash"] = None
    _write_store(st.session_state["mh_store"])


def set_flash(message: str, level: str = "success") -> None:
    st.session_state["mh_flash"] = (message, level)


def consume_flash() -> tuple[str, str] | None:
    flash = st.session_state.get("mh_flash")
    st.session_state["mh_flash"] = None
    return flash


def set_pending_upload(preview: UploadPreview, source_frame: pd.DataFrame) -> None:
    st.session_state["mh_pending_upload"] = {
        "preview": asdict(preview),
        "source_frame": _frame_to_payload(source_frame),
    }


def get_pending_upload() -> dict[str, object] | None:
    payload = st.session_state.get("mh_pending_upload")
    if not payload:
        return None
    preview_dict = dict(payload["preview"])
    preview_dict["preview_rows"] = tuple(preview_dict.get("preview_rows", []))
    preview_dict["column_summary"] = tuple(preview_dict.get("column_summary", []))
    preview_dict["validation_errors"] = tuple(preview_dict.get("validation_errors", []))
    return {
        "preview": UploadPreview(**preview_dict),
        "source_frame": _payload_to_frame(payload["source_frame"]),
    }


def clear_pending_upload() -> None:
    st.session_state["mh_pending_upload"] = None


def save_upload_record(preview: UploadPreview, source_frame: pd.DataFrame) -> None:
    store = st.session_state["mh_store"]
    store["uploads"][preview.upload_id] = {
        "preview": asdict(preview),
        "source_frame": _frame_to_payload(source_frame),
    }
    _write_store(store)


def get_upload_source_frame(upload_id: str) -> pd.DataFrame:
    store = st.session_state["mh_store"]
    payload = store["uploads"].get(upload_id)
    if not payload:
        return pd.DataFrame()
    return _payload_to_frame(payload.get("source_frame"))


def save_job(job: dict[str, object]) -> None:
    store = st.session_state["mh_store"]
    store["jobs"][job["job_id"]] = dict(job)
    store["last_job_id"] = job["job_id"]
    st.session_state["mh_current_job_id"] = job["job_id"]
    _write_store(store)


def get_job(job_id: str | None) -> dict[str, object] | None:
    if not job_id:
        return None
    store = st.session_state["mh_store"]
    job = store["jobs"].get(job_id)
    return dict(job) if job else None


def list_jobs() -> list[dict[str, object]]:
    store = st.session_state["mh_store"]
    jobs = list(store["jobs"].values())
    return sorted(jobs, key=lambda item: item.get("created_at", ""), reverse=True)


def set_current_job_id(job_id: str | None) -> None:
    st.session_state["mh_current_job_id"] = job_id
    store = st.session_state["mh_store"]
    store["last_job_id"] = job_id
    _write_store(store)


def get_current_job_id() -> str | None:
    return st.session_state.get("mh_current_job_id") or st.session_state["mh_store"].get("last_job_id")


def save_review_frame(job_id: str, frame: pd.DataFrame) -> None:
    store = st.session_state["mh_store"]
    store["reviews"][job_id] = _frame_to_payload(frame)
    _write_store(store)


def get_review_frame(job_id: str | None) -> pd.DataFrame:
    if not job_id:
        return pd.DataFrame()
    store = st.session_state["mh_store"]
    return _payload_to_frame(store["reviews"].get(job_id))


def load_filter_state(job_id: str | None) -> dict[str, object]:
    if not job_id:
        return dict(DEFAULT_FILTER_STATE)
    store = st.session_state["mh_store"]
    saved = dict(store["filters"].get(job_id, {}))
    merged = dict(DEFAULT_FILTER_STATE)
    merged.update(saved)
    merged["review_states"] = list(merged["review_states"])
    merged["match_sources"] = list(merged["match_sources"])
    merged["domains"] = list(merged["domains"])
    merged["confidence_range"] = tuple(merged["confidence_range"])
    return merged


def save_filter_state(job_id: str, filter_state: dict[str, object]) -> None:
    store = st.session_state["mh_store"]
    store["filters"][job_id] = {
        "search_text": str(filter_state["search_text"]),
        "confidence_range": list(filter_state["confidence_range"]),
        "review_states": list(filter_state["review_states"]),
        "match_sources": list(filter_state["match_sources"]),
        "domains": list(filter_state["domains"]),
        "similarity_only": bool(filter_state["similarity_only"]),
        "unresolved_only": bool(filter_state["unresolved_only"]),
        "resume_last_row": bool(filter_state["resume_last_row"]),
    }
    _write_store(store)


def load_resume_row(job_id: str | None) -> int | None:
    if not job_id:
        return None
    store = st.session_state["mh_store"]
    value = store["resume"].get(job_id)
    return int(value) if value is not None else None


def save_resume_row(job_id: str, record_id: int | None) -> None:
    store = st.session_state["mh_store"]
    store["resume"][job_id] = None if record_id is None else int(record_id)
    _write_store(store)


def push_undo_snapshot(job_id: str, label: str, frame: pd.DataFrame, active_record_id: int | None) -> None:
    store = st.session_state["mh_store"]
    stack = list(store["undo"].get(job_id, []))
    stack.append({"label": label, "frame": _frame_to_payload(frame), "active_record_id": active_record_id})
    store["undo"][job_id] = stack[-15:]
    _write_store(store)


def pop_undo_snapshot(job_id: str) -> dict[str, object] | None:
    store = st.session_state["mh_store"]
    stack = list(store["undo"].get(job_id, []))
    if not stack:
        return None
    snapshot = stack.pop()
    store["undo"][job_id] = stack
    _write_store(store)
    return {
        "label": snapshot["label"],
        "frame": _payload_to_frame(snapshot["frame"]),
        "active_record_id": snapshot.get("active_record_id"),
    }


def set_pending_bulk_preview(preview: BulkPreview | None) -> None:
    if preview is None:
        st.session_state["mh_pending_bulk"] = None
        return
    st.session_state["mh_pending_bulk"] = asdict(preview)


def get_pending_bulk_preview() -> BulkPreview | None:
    payload = st.session_state.get("mh_pending_bulk")
    if not payload:
        return None
    return BulkPreview(
        action=str(payload["action"]),
        record_ids=tuple(payload.get("record_ids", [])),
        proposed_mapping=payload.get("proposed_mapping"),
        group_name=str(payload.get("group_name", "")),
        description=str(payload.get("description", "")),
        affected_rows=tuple(payload.get("affected_rows", [])),
        warning=str(payload.get("warning", "")),
    )


def clear_pending_bulk_preview() -> None:
    st.session_state["mh_pending_bulk"] = None


def set_last_export_artifact(artifact: ExportArtifact | None) -> None:
    st.session_state["mh_last_export"] = artifact


def get_last_export_artifact() -> ExportArtifact | None:
    return st.session_state.get("mh_last_export")


def clear_last_export_artifact() -> None:
    st.session_state["mh_last_export"] = None
