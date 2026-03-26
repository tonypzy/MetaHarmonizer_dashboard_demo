from __future__ import annotations

import time

import streamlit as st

from constants import PAGE_SIZE, SERVICE_BOUNDARY_NOTES, SHORTCUT_MAP
from data_logic import build_demo_upload_file, infer_study_name, validate_upload_bytes
from export_service import create_export_artifact, evaluate_export_readiness
from metaharmonizer_adapter import build_review_rows, search_ontology_catalog
from progress_service import advance_job, create_mapping_job, is_complete
from review_service import (
    apply_bulk_preview,
    apply_filters,
    apply_override,
    apply_selection_updates,
    approve_rows,
    build_bulk_preview,
    build_similarity_preview,
    clear_selection,
    compute_metrics,
    get_active_row,
    get_selected_ids,
    next_visible_record_id,
    reject_rows,
    save_notes,
)
from state_manager import (
    bootstrap_session,
    clear_last_export_artifact,
    clear_pending_bulk_preview,
    clear_pending_upload,
    consume_flash,
    get_current_job_id,
    get_job,
    get_last_export_artifact,
    get_pending_bulk_preview,
    get_pending_upload,
    get_review_frame,
    get_upload_source_frame,
    list_jobs,
    load_filter_state,
    load_resume_row,
    pop_undo_snapshot,
    push_undo_snapshot,
    reset_prototype_state,
    save_filter_state,
    save_job,
    save_resume_row,
    save_review_frame,
    save_upload_record,
    set_current_job_id,
    set_flash,
    set_last_export_artifact,
    set_pending_bulk_preview,
    set_pending_upload,
)
from ui_components import (
    render_action_bar,
    render_bulk_preview_panel,
    render_detail_panel,
    render_header,
    render_job_timeline,
    render_review_queue,
    render_sidebar,
    render_upload_panel,
)
from ui_utils import inject_keyboard_shortcuts, inject_styles


st.set_page_config(page_title="MetaHarmonizer Review Dashboard", layout="wide")


def _show_flash() -> None:
    flash = consume_flash()
    if not flash:
        return
    message, level = flash
    level_map = {
        "success": st.success,
        "warning": st.warning,
        "error": st.error,
        "info": st.info,
    }
    level_map.get(level, st.info)(message)


def _focus_after_change(job_id: str, frame, filter_state: dict[str, object], current_record_id: int | None) -> None:
    visible_after = apply_filters(frame, filter_state)
    next_id = next_visible_record_id(visible_after, current_record_id, "next")
    save_resume_row(job_id, next_id)


def _materialize_upload(upload_name: str, file_bytes: bytes) -> None:
    preview, source_frame = validate_upload_bytes(file_bytes, upload_name)
    set_pending_upload(preview, source_frame)
    clear_last_export_artifact()
    if preview.validation_errors:
        set_flash("Upload preview generated with validation errors. Fix the file before mapping.", "warning")
    else:
        set_flash("Upload validated and previewed successfully.", "success")


def _start_mapping_job() -> None:
    pending_upload = get_pending_upload()
    if pending_upload is None:
        set_flash("Upload a file or load the demo study before starting a mapping job.", "warning")
        return
    preview = pending_upload["preview"]
    source_frame = pending_upload["source_frame"]
    if preview.validation_errors:
        set_flash("The upload has validation errors and cannot start mapping yet.", "error")
        return

    save_upload_record(preview, source_frame)
    study_name = infer_study_name(preview.filename)
    review_frame = build_review_rows(source_frame)
    job = create_mapping_job(preview.upload_id, preview.filename, study_name, len(review_frame.index))
    save_job(job)
    save_review_frame(job["job_id"], review_frame)
    save_resume_row(job["job_id"], None)
    clear_pending_upload()
    clear_pending_bulk_preview()
    clear_last_export_artifact()
    set_flash("Mapping job created. The review queue will unlock after the simulated worker completes.", "success")
    st.rerun()


def _current_filter_state(job_id: str | None, sidebar_actions: dict[str, object]) -> dict[str, object]:
    if sidebar_actions["filter_state"] is None:
        return load_filter_state(job_id)
    filter_state = sidebar_actions["filter_state"]
    if job_id:
        save_filter_state(job_id, filter_state)
    return filter_state


def _paginate(frame, active_record_id: int | None):
    if frame.empty:
        return frame
    page_count = max(1, (len(frame.index) - 1) // PAGE_SIZE + 1)
    if active_record_id is not None:
        matches = frame.index[frame["Record ID"] == int(active_record_id)].tolist()
        default_page = matches[0] // PAGE_SIZE + 1 if matches else 1
    else:
        default_page = 1
    page = st.number_input("Queue page", min_value=1, max_value=page_count, value=default_page, step=1, key="queue_page_number")
    start = (page - 1) * PAGE_SIZE
    stop = start + PAGE_SIZE
    return frame.iloc[start:stop].reset_index(drop=True)


def main() -> None:
    inject_styles()
    bootstrap_session()
    _show_flash()

    pending_upload = get_pending_upload()
    upload_actions = render_upload_panel(pending_upload)

    if upload_actions["demo_clicked"]:
        filename, file_bytes = build_demo_upload_file()
        _materialize_upload(filename, file_bytes)
        st.rerun()

    uploaded_file = upload_actions["uploaded_file"]
    if uploaded_file is not None:
        file_bytes = uploaded_file.getvalue()
        preview_only = pending_upload["preview"] if pending_upload else None
        existing_hash = preview_only.file_hash if preview_only else None
        preview, _ = validate_upload_bytes(file_bytes, uploaded_file.name)
        if existing_hash != preview.file_hash:
            _materialize_upload(uploaded_file.name, file_bytes)
            st.rerun()

    if upload_actions["start_clicked"]:
        _start_mapping_job()

    jobs = list_jobs()
    current_job_id = get_current_job_id()
    current_job = get_job(current_job_id)

    if current_job and not is_complete(current_job):
        updated_job = advance_job(current_job)
        save_job(updated_job)
        current_job = updated_job

    review_frame = get_review_frame(current_job_id)
    source_frame = get_upload_source_frame(current_job["upload_id"]) if current_job else None
    metrics = compute_metrics(review_frame)
    readiness = (
        evaluate_export_readiness(source_frame, review_frame)
        if current_job and is_complete(current_job) and source_frame is not None and not review_frame.empty
        else None
    )

    sidebar_actions = render_sidebar(
        jobs=jobs,
        current_job=current_job,
        filter_state=load_filter_state(current_job_id) if current_job else None,
        readiness=readiness,
        last_export_artifact=get_last_export_artifact(),
        service_notes=SERVICE_BOUNDARY_NOTES,
    )

    if sidebar_actions["reset_clicked"]:
        reset_prototype_state()
        set_flash("Prototype state was cleared.", "info")
        st.rerun()

    selected_job_id = sidebar_actions["selected_job_id"]
    if selected_job_id and selected_job_id != current_job_id:
        set_current_job_id(selected_job_id)
        clear_pending_bulk_preview()
        clear_last_export_artifact()
        st.rerun()

    render_header(current_job, metrics, readiness)

    if current_job and not is_complete(current_job):
        render_job_timeline(current_job)
        st.info("The review workspace will unlock automatically when the simulated mapping job reaches completion.")
        time.sleep(0.35)
        st.rerun()
        return

    if not current_job or review_frame.empty:
        st.caption("Start a mapping job to open the review workspace.")
        return

    filter_state = _current_filter_state(current_job_id, sidebar_actions)
    visible_frame = apply_filters(review_frame, filter_state)
    active_record_id = load_resume_row(current_job_id)
    if active_record_id is None:
        active_record_id = next_visible_record_id(visible_frame, None, "next")
        if filter_state["resume_last_row"]:
            save_resume_row(current_job_id, active_record_id)
    current_row = get_active_row(review_frame, active_record_id)

    if current_row is not None:
        inject_keyboard_shortcuts(SHORTCUT_MAP)

    if sidebar_actions["clean_export_clicked"]:
        with st.spinner("Building the clean cBioPortal export bundle..."):
            artifact = create_export_artifact(
                source_df=source_frame,
                review_df=review_frame,
                study_name=str(current_job["study_name"]),
                job_id=str(current_job["job_id"]),
                mode="clean",
            )
        set_last_export_artifact(artifact)
        if artifact.ready:
            set_flash("Clean export bundle generated successfully.", "success")
        else:
            set_flash("; ".join(artifact.warnings), "warning")
        st.rerun()

    if sidebar_actions["warning_export_clicked"]:
        with st.spinner("Building the warning export bundle..."):
            artifact = create_export_artifact(
                source_df=source_frame,
                review_df=review_frame,
                study_name=str(current_job["study_name"]),
                job_id=str(current_job["job_id"]),
                mode="warnings",
            )
        set_last_export_artifact(artifact)
        if artifact.ready:
            set_flash("Warning export bundle generated successfully.", "success")
        else:
            set_flash("; ".join(artifact.warnings), "warning")
        st.rerun()

    left_column, right_column = st.columns([1.8, 1.0], gap="large")
    with left_column:
        action_events = render_action_bar(len(get_selected_ids(review_frame)))
        paged_frame = _paginate(visible_frame, active_record_id)
        queue_events = render_review_queue(
            page_frame=paged_frame,
            active_record_id=active_record_id,
            total_visible_rows=len(visible_frame.index),
        )
        pending_bulk = get_pending_bulk_preview()
        bulk_events = render_bulk_preview_panel(pending_bulk) if pending_bulk else {"confirm": False, "cancel": False}

    with right_column:
        similarity_preview = build_similarity_preview(review_frame, active_record_id)
        search_query = st.session_state.get(f"override_search_{active_record_id}", "") if active_record_id is not None else ""
        search_results = search_ontology_catalog(search_query)
        detail_events = render_detail_panel(current_row, similarity_preview, search_results)

    updated_selection_frame = apply_selection_updates(review_frame, queue_events["selection_updates"])
    if not updated_selection_frame.equals(review_frame):
        save_review_frame(current_job_id, updated_selection_frame)
        review_frame = updated_selection_frame

    if queue_events["focus_record_id"] is not None:
        save_resume_row(current_job_id, int(queue_events["focus_record_id"]))
        st.rerun()

    if detail_events["previous_clicked"]:
        target = next_visible_record_id(visible_frame, active_record_id, "previous")
        save_resume_row(current_job_id, target)
        st.rerun()

    if detail_events["next_clicked"]:
        target = next_visible_record_id(visible_frame, active_record_id, "next")
        save_resume_row(current_job_id, target)
        st.rerun()

    if action_events["clear_selected"]:
        save_review_frame(current_job_id, clear_selection(review_frame))
        set_flash("Selection was cleared.", "info")
        st.rerun()

    if action_events["undo_clicked"]:
        snapshot = pop_undo_snapshot(current_job_id)
        if snapshot is None:
            set_flash("Nothing is available to undo.", "info")
        else:
            save_review_frame(current_job_id, snapshot["frame"])
            save_resume_row(current_job_id, snapshot["active_record_id"])
            clear_pending_bulk_preview()
            clear_last_export_artifact()
            set_flash(f'Undid "{snapshot["label"]}".', "success")
        st.rerun()

    if action_events["approve_selected"]:
        selected_ids = get_selected_ids(review_frame)
        set_pending_bulk_preview(build_bulk_preview(review_frame, action="approve", record_ids=selected_ids))
        st.rerun()

    if action_events["reject_selected"]:
        selected_ids = get_selected_ids(review_frame)
        set_pending_bulk_preview(build_bulk_preview(review_frame, action="reject", record_ids=selected_ids))
        st.rerun()

    if detail_events["preview_group_clicked"] and active_record_id is not None:
        set_pending_bulk_preview(
            build_bulk_preview(
                review_frame,
                action="override",
                source_record_id=active_record_id,
                proposed_mapping=detail_events["override_target"],
            )
        )
        st.rerun()

    pending_bulk = get_pending_bulk_preview()
    if pending_bulk and bulk_events["cancel"]:
        clear_pending_bulk_preview()
        st.rerun()
    if pending_bulk and bulk_events["confirm"]:
        push_undo_snapshot(current_job_id, "Bulk apply", review_frame, active_record_id)
        updated_frame, message = apply_bulk_preview(review_frame, pending_bulk)
        save_review_frame(current_job_id, updated_frame)
        clear_pending_bulk_preview()
        clear_last_export_artifact()
        _focus_after_change(current_job_id, updated_frame, filter_state, active_record_id)
        set_flash(message, "success")
        st.rerun()

    if queue_events["approve_record_id"] is not None:
        push_undo_snapshot(current_job_id, "Approve row", review_frame, active_record_id)
        updated_frame, message = approve_rows(review_frame, [int(queue_events["approve_record_id"])])
        save_review_frame(current_job_id, updated_frame)
        clear_last_export_artifact()
        _focus_after_change(current_job_id, updated_frame, filter_state, int(queue_events["approve_record_id"]))
        set_flash(message, "success")
        st.rerun()

    if queue_events["reject_record_id"] is not None:
        push_undo_snapshot(current_job_id, "Reject row", review_frame, active_record_id)
        updated_frame, message = reject_rows(review_frame, [int(queue_events["reject_record_id"])])
        save_review_frame(current_job_id, updated_frame)
        clear_last_export_artifact()
        _focus_after_change(current_job_id, updated_frame, filter_state, int(queue_events["reject_record_id"]))
        set_flash(message, "success")
        st.rerun()

    if queue_events["override_record_id"] is not None and queue_events["override_target"]:
        push_undo_snapshot(current_job_id, "Inline override", review_frame, active_record_id)
        updated_frame, message = apply_override(review_frame, int(queue_events["override_record_id"]), str(queue_events["override_target"]))
        save_review_frame(current_job_id, updated_frame)
        clear_last_export_artifact()
        _focus_after_change(current_job_id, updated_frame, filter_state, int(queue_events["override_record_id"]))
        set_flash(message, "success")
        st.rerun()

    if detail_events["approve_clicked"] and active_record_id is not None:
        push_undo_snapshot(current_job_id, "Approve row", review_frame, active_record_id)
        updated_frame, message = approve_rows(review_frame, [int(active_record_id)])
        save_review_frame(current_job_id, updated_frame)
        clear_last_export_artifact()
        _focus_after_change(current_job_id, updated_frame, filter_state, active_record_id)
        set_flash(message, "success")
        st.rerun()

    if detail_events["reject_clicked"] and active_record_id is not None:
        push_undo_snapshot(current_job_id, "Reject row", review_frame, active_record_id)
        updated_frame, message = reject_rows(review_frame, [int(active_record_id)])
        save_review_frame(current_job_id, updated_frame)
        clear_last_export_artifact()
        _focus_after_change(current_job_id, updated_frame, filter_state, active_record_id)
        set_flash(message, "success")
        st.rerun()

    if detail_events["override_clicked"] and active_record_id is not None and detail_events["override_target"]:
        push_undo_snapshot(current_job_id, "Detail override", review_frame, active_record_id)
        updated_frame, message = apply_override(review_frame, int(active_record_id), str(detail_events["override_target"]))
        save_review_frame(current_job_id, updated_frame)
        clear_last_export_artifact()
        _focus_after_change(current_job_id, updated_frame, filter_state, active_record_id)
        set_flash(message, "success")
        st.rerun()

    if detail_events["save_notes_clicked"] and active_record_id is not None:
        push_undo_snapshot(current_job_id, "Save notes", review_frame, active_record_id)
        updated_frame, message = save_notes(review_frame, int(active_record_id), detail_events["notes_text"])
        save_review_frame(current_job_id, updated_frame)
        set_flash(message, "success")
        st.rerun()


if __name__ == "__main__":
    main()
