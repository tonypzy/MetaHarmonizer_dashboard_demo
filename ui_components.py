from __future__ import annotations

import html

import pandas as pd
import streamlit as st

from constants import (
    APP_SUBTITLE,
    APP_TAGLINE,
    APP_TITLE,
    CONFIDENCE_COLUMN,
    DOMAIN_OPTIONS,
    MATCH_SOURCE_OPTIONS,
    PAGE_SIZE,
    PROTOTYPE_POLICY_NOTE,
    REVIEW_STATE_COLUMN,
    REVIEW_STATES,
    SAMPLE_VALUES_COLUMN,
    SELECTION_COLUMN,
)
from progress_service import build_timeline
from ui_utils import badge, confidence_markup, job_label, metric_card, render_keycap


def render_header(current_job: dict[str, object] | None, metrics: dict[str, int], readiness: dict[str, object] | None) -> None:
    if current_job:
        chips = (
            f'<span class="mh-chip">Study: {html.escape(str(current_job["study_name"]))}</span>'
            f'<span class="mh-chip">Source: {html.escape(str(current_job["filename"]))}</span>'
            f'<span class="mh-chip">Job: {html.escape(str(current_job["job_id"]))}</span>'
            f'<span class="mh-chip">Status: {html.escape(str(current_job["status"]).title())}</span>'
        )
    else:
        chips = '<span class="mh-chip">Awaiting validated upload</span>'

    st.markdown(
        f"""
        <div class="mh-hero">
            <div class="mh-eyebrow">{html.escape(APP_TAGLINE)}</div>
            <h1>{html.escape(APP_TITLE)}</h1>
            <p>{html.escape(APP_SUBTITLE)}</p>
            <div class="mh-chip-row">{chips}</div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    if not current_job:
        return

    left, right = st.columns([2.6, 1.0], gap="large")
    with left:
        st.progress(
            int(current_job["progress"]) / 100.0,
            text=f'{current_job["progress"]}% complete | {metrics["resolved"]} of {metrics["total"]} rows resolved',
        )
    with right:
        export_text = "Blocked" if readiness and not readiness["clean_ready"] else "Ready"
        unresolved = 0 if readiness is None else int(readiness["unresolved_count"])
        st.markdown(
            f"""
            <div class="mh-callout">
                <div class="mh-section-title">Export Readiness</div>
                <div style="font-size:1.15rem;font-weight:700;color:#153b4a;">{export_text}</div>
                <div style="color:#566970;font-size:0.88rem;margin-top:0.25rem;">
                    {unresolved} unresolved row(s) remain in the queue.
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )

    metric_columns = st.columns(5)
    payload = [
        ("Total Fields", metrics["total"], "Source columns in the parsed upload"),
        ("Needs Review", metrics["needs_review"], "Rows still waiting for curator action"),
        ("Auto-approved", metrics["auto_approved"], "Rows above the > 90 confidence threshold"),
        ("Overridden", metrics["overridden"], "Rows where the curator replaced the AI target"),
        ("Rejected", metrics["rejected"], "Rows that still block clean export"),
    ]
    for column, item in zip(metric_columns, payload, strict=False):
        column.markdown(metric_card(*item), unsafe_allow_html=True)


def render_job_timeline(current_job: dict[str, object]) -> None:
    st.markdown("### Mapping Job Progress")
    timeline = build_timeline(str(current_job["step"]))
    columns = st.columns(len(timeline))
    for column, item in zip(columns, timeline, strict=False):
        column.markdown(
            f"""
            <div class="mh-timeline-item">
                <div class="mh-timeline-label">{html.escape(item["status"])}</div>
                <div class="mh-timeline-state">{html.escape(item["label"])}</div>
            </div>
            """,
            unsafe_allow_html=True,
        )
    if current_job.get("event_feed"):
        st.caption("Latest events")
        for line in list(current_job["event_feed"])[-4:]:
            st.write(f"- {line}")


def render_upload_panel(pending_upload: dict[str, object] | None) -> dict[str, object]:
    st.markdown("## Upload and Validation")
    left, right = st.columns([1.15, 1.0], gap="large")
    with left:
        uploaded_file = st.file_uploader(
            "Upload a CSV or TSV clinical file",
            type=["csv", "tsv", "txt"],
            help="The upload is parsed immediately for delimiter, header, duplicate-header, and empty-file validation.",
        )
        demo_clicked = st.button("Load Demo Clinical Study", use_container_width=True)
        start_clicked = st.button(
            "Start Mapping Job",
            use_container_width=True,
            disabled=(pending_upload is None or bool(pending_upload["preview"].validation_errors)),
        )
        if pending_upload is None:
            st.info("Upload a file or load the demo study to generate a validated preview.")
        else:
            preview = pending_upload["preview"]
            if preview.validation_errors:
                for error in preview.validation_errors:
                    st.error(error)
            else:
                st.success(
                    f"Validated {preview.filename} as {preview.delimiter} "
                    f"with {preview.column_count} columns and {preview.row_count} rows."
                )
            summary_frame = pd.DataFrame(list(preview.column_summary))
            if not summary_frame.empty:
                st.dataframe(summary_frame, use_container_width=True, hide_index=True)

    with right:
        st.markdown(
            """
            <div class="mh-section">
                <div class="mh-section-title">Prototype Contract</div>
                <div style="color:#445861;line-height:1.55;">
                    The prototype mirrors the documented service boundaries. Upload validation runs from
                    parsed input, the mapping phase is presented as a tracked job, and review state is
                    persisted outside the immediate widget tree.
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )
        if pending_upload and not pending_upload["preview"].validation_errors:
            st.markdown("#### Preview Rows")
            preview_rows = pd.DataFrame(list(pending_upload["preview"].preview_rows))
            st.dataframe(preview_rows, use_container_width=True, hide_index=True)
        else:
            st.caption("A validated preview appears here before the mapping job can start.")

    return {"uploaded_file": uploaded_file, "demo_clicked": demo_clicked, "start_clicked": start_clicked}


def render_sidebar(
    jobs: list[dict[str, object]],
    current_job: dict[str, object] | None,
    filter_state: dict[str, object] | None,
    readiness: dict[str, object] | None,
    last_export_artifact,
    service_notes: tuple[str, ...],
) -> dict[str, object]:
    with st.sidebar:
        st.markdown("## Review Controls")
        selected_job_id = None
        if jobs:
            job_ids = [job["job_id"] for job in jobs]
            current_id = current_job["job_id"] if current_job else job_ids[0]
            selected_job_id = st.selectbox(
                "Active job",
                options=job_ids,
                index=job_ids.index(current_id),
                format_func=lambda job_id: job_label(next(job for job in jobs if job["job_id"] == job_id)),
            )
        else:
            st.caption("No mapping job has been started yet.")

        reset_clicked = st.button("Reset Prototype State", use_container_width=True)

        filter_payload = None
        if current_job and filter_state is not None:
            prefix = f'mh_{current_job["job_id"]}'
            search_text = st.text_input("Search queue", value=filter_state["search_text"], key=f"{prefix}_search")
            confidence_range = st.slider(
                "Confidence range",
                min_value=0,
                max_value=100,
                value=tuple(filter_state["confidence_range"]),
                key=f"{prefix}_confidence",
            )
            review_states = st.multiselect(
                "Review states",
                options=REVIEW_STATES,
                default=list(filter_state["review_states"]),
                key=f"{prefix}_states",
            )
            match_sources = st.multiselect(
                "Match sources",
                options=MATCH_SOURCE_OPTIONS,
                default=list(filter_state["match_sources"]),
                key=f"{prefix}_sources",
            )
            domains = st.multiselect(
                "Domains",
                options=DOMAIN_OPTIONS,
                default=list(filter_state["domains"]),
                key=f"{prefix}_domains",
            )
            similarity_only = st.checkbox(
                "Similarity groups only",
                value=bool(filter_state["similarity_only"]),
                key=f"{prefix}_similarity",
            )
            unresolved_only = st.checkbox(
                "Unresolved only",
                value=bool(filter_state["unresolved_only"]),
                key=f"{prefix}_unresolved",
            )
            resume_last_row = st.checkbox(
                "Resume last row",
                value=bool(filter_state["resume_last_row"]),
                key=f"{prefix}_resume",
            )
            filter_payload = {
                "search_text": search_text,
                "confidence_range": tuple(confidence_range),
                "review_states": review_states,
                "match_sources": match_sources,
                "domains": domains,
                "similarity_only": similarity_only,
                "unresolved_only": unresolved_only,
                "resume_last_row": resume_last_row,
            }

        st.divider()
        st.markdown("### Export")
        if readiness is None:
            st.caption("Export controls become active once a mapping job is complete.")
            clean_clicked = False
            warning_clicked = False
        else:
            for line in readiness["info_lines"]:
                if "blocked" in line.lower() or "required identifiers" in line.lower():
                    st.warning(line)
                else:
                    st.caption(line)
            st.caption(PROTOTYPE_POLICY_NOTE)
            clean_clicked = st.button(
                "Export Clean Bundle",
                use_container_width=True,
                disabled=not readiness["clean_ready"],
            )
            warning_clicked = st.button(
                "Export With Warnings",
                use_container_width=True,
                disabled=not readiness["warning_ready"],
            )

        if last_export_artifact and last_export_artifact.ready:
            st.download_button(
                "Download Export Bundle",
                data=last_export_artifact.bundle_bytes,
                file_name=last_export_artifact.bundle_name,
                mime="application/zip",
                use_container_width=True,
            )
            st.download_button(
                "Download Audit Report",
                data=last_export_artifact.audit_bytes,
                file_name=last_export_artifact.audit_name,
                mime="text/tab-separated-values",
                use_container_width=True,
            )
            st.download_button(
                "Download Warning Artifact",
                data=last_export_artifact.warnings_bytes,
                file_name=last_export_artifact.warnings_name,
                mime="application/json",
                use_container_width=True,
            )

        with st.expander("Architecture Mirror", expanded=False):
            for line in service_notes:
                st.write(f"- {line}")

    return {
        "selected_job_id": selected_job_id,
        "filter_state": filter_payload,
        "reset_clicked": reset_clicked,
        "clean_export_clicked": clean_clicked,
        "warning_export_clicked": warning_clicked,
    }


def render_action_bar(selected_count: int) -> dict[str, bool]:
    shortcut_text = (
        "Keyboard shortcuts: "
        f"{render_keycap('A')} approve current "
        f"{render_keycap('R')} reject current "
        f"{render_keycap('O')} override current "
        f"{render_keycap('B')} bulk preview "
        f"{render_keycap('N')} next unresolved "
        f"{render_keycap('P')} previous unresolved "
        f"{render_keycap('U')} undo"
    )
    st.markdown(f'<div class="mh-shortcuts">{shortcut_text}</div>', unsafe_allow_html=True)
    st.caption("Batch buttons open a preview panel before they mutate any rows.")
    columns = st.columns(4)
    approve_selected = columns[0].button("Approve Selected", use_container_width=True, disabled=selected_count == 0)
    reject_selected = columns[1].button("Reject Selected", use_container_width=True, disabled=selected_count == 0)
    clear_selected = columns[2].button("Clear Selection", use_container_width=True, disabled=selected_count == 0)
    undo_clicked = columns[3].button("Undo Last Action", use_container_width=True, key="shortcut_undo_last_action")
    return {
        "approve_selected": approve_selected,
        "reject_selected": reject_selected,
        "clear_selected": clear_selected,
        "undo_clicked": undo_clicked,
    }


def render_review_queue(page_frame: pd.DataFrame, active_record_id: int | None, total_visible_rows: int) -> dict[str, object]:
    st.markdown("### Review Queue")
    st.caption("The queue is ordered unresolved-first and keeps the required Sample Values and per-row quick actions inline.")

    pager_left, pager_right = st.columns([1.0, 4.0])
    pager_left.markdown(
        f"""
        <div class="mh-callout">
            <div class="mh-section-title">Visible Rows</div>
            <div style="font-size:1.1rem;font-weight:700;color:#153b4a;">{total_visible_rows}</div>
        </div>
        """,
        unsafe_allow_html=True,
    )
    pager_right.caption(f"Page size: {PAGE_SIZE} rows")

    events = {
        "selection_updates": {},
        "approve_record_id": None,
        "reject_record_id": None,
        "override_record_id": None,
        "override_target": None,
        "focus_record_id": None,
    }

    if page_frame.empty:
        st.info("No rows match the current filters.")
        return events

    header = st.columns([0.7, 1.7, 2.1, 2.0, 1.2, 1.2, 1.0, 1.3], gap="small")
    labels = ["Select", "Original Column", "Sample Values", "Mapped Ontology", "Confidence", "Match Source", "Group", "Status"]
    for column, label in zip(header, labels, strict=False):
        column.markdown(f"**{label}**")

    for row in page_frame.to_dict(orient="records"):
        record_id = int(row["Record ID"])
        active_class = " mh-row-active" if active_record_id == record_id else ""
        st.markdown(f'<div class="mh-row{active_class}">', unsafe_allow_html=True)
        row_columns = st.columns([0.7, 1.7, 2.1, 2.0, 1.2, 1.2, 1.0, 1.3], gap="small")
        row_columns[0].checkbox("Select row", value=bool(row[SELECTION_COLUMN]), key=f"select_{record_id}", label_visibility="collapsed")
        events["selection_updates"][record_id] = bool(st.session_state.get(f"select_{record_id}", False))
        row_columns[1].markdown(
            f'<div class="mh-row-label">Field</div><div class="mh-row-value"><strong>{html.escape(str(row["Original Column"]))}</strong></div>',
            unsafe_allow_html=True,
        )
        row_columns[2].markdown(
            f'<div class="mh-row-label">Samples</div><div class="mh-row-value">{html.escape(str(row[SAMPLE_VALUES_COLUMN]))}</div>',
            unsafe_allow_html=True,
        )
        row_columns[3].markdown(
            f'<div class="mh-row-label">Current Mapping</div><div class="mh-row-value"><code>{html.escape(str(row["Mapped Ontology"]))}</code></div>',
            unsafe_allow_html=True,
        )
        row_columns[4].markdown(confidence_markup(int(row[CONFIDENCE_COLUMN])), unsafe_allow_html=True)
        row_columns[5].markdown(
            f'<div class="mh-row-label">Source</div><div class="mh-row-value">{badge(str(row["Match Source"]), kind="status")}</div>',
            unsafe_allow_html=True,
        )
        row_columns[6].markdown(
            f'<div class="mh-row-label">Similar</div><div class="mh-row-value">{int(row["Similar Group Count"])}</div>',
            unsafe_allow_html=True,
        )
        row_columns[7].markdown(
            f'<div class="mh-row-label">Queue State</div><div class="mh-row-value">{badge(str(row["Status"]), kind="status")}{badge(str(row[REVIEW_STATE_COLUMN]))}</div>',
            unsafe_allow_html=True,
        )

        action_columns = st.columns([1.0, 1.0, 2.2, 1.0, 1.0], gap="small")
        if action_columns[0].button("Approve", key=f"row_approve_{record_id}", use_container_width=True):
            events["approve_record_id"] = record_id
        if action_columns[1].button("Reject", key=f"row_reject_{record_id}", use_container_width=True):
            events["reject_record_id"] = record_id
        override_options = [str(row["Mapped Ontology"])]
        for alternative in list(row["Alternatives"]):
            ontology = str(alternative["ontology"])
            if ontology not in override_options:
                override_options.append(ontology)
        selected_override = action_columns[2].selectbox(
            "Override target",
            options=override_options,
            index=0,
            label_visibility="collapsed",
            key=f"row_override_target_{record_id}",
        )
        if action_columns[3].button("Override", key=f"row_override_{record_id}", use_container_width=True):
            events["override_record_id"] = record_id
            events["override_target"] = selected_override
        if action_columns[4].button("Inspect", key=f"row_focus_{record_id}", use_container_width=True):
            events["focus_record_id"] = record_id
        st.markdown("</div>", unsafe_allow_html=True)

    return events


def render_bulk_preview_panel(preview) -> dict[str, bool]:
    st.markdown("### Bulk Preview")
    if preview.warning:
        st.warning(preview.warning)
    else:
        st.info(preview.description)
        preview_frame = pd.DataFrame(list(preview.affected_rows))
        st.dataframe(preview_frame, use_container_width=True, hide_index=True)
    columns = st.columns(2)
    confirm = columns[0].button("Confirm Bulk Apply", use_container_width=True, disabled=bool(preview.warning))
    cancel = columns[1].button("Cancel Preview", use_container_width=True)
    return {"confirm": confirm, "cancel": cancel}


def render_detail_panel(current_row: pd.Series | None, similarity_preview: pd.DataFrame, search_results: list[dict[str, str]]) -> dict[str, object]:
    events = {
        "approve_clicked": False,
        "reject_clicked": False,
        "override_clicked": False,
        "override_target": None,
        "save_notes_clicked": False,
        "notes_text": "",
        "previous_clicked": False,
        "next_clicked": False,
        "preview_group_clicked": False,
        "search_text": "",
    }
    st.markdown("### Detail Sidebar")
    if current_row is None:
        st.info("Select a row to inspect evidence, alternatives, and audit history.")
        return events

    record_id = int(current_row["Record ID"])
    top_actions = st.columns(4)
    events["approve_clicked"] = top_actions[0].button("Approve", key="shortcut_approve_current", use_container_width=True)
    events["reject_clicked"] = top_actions[1].button("Reject", key="shortcut_reject_current", use_container_width=True)
    events["previous_clicked"] = top_actions[2].button("Previous", key="shortcut_previous_unresolved", use_container_width=True)
    events["next_clicked"] = top_actions[3].button("Next", key="shortcut_next_unresolved", use_container_width=True)

    st.markdown(
        f"""
        <div class="mh-section">
            <div class="mh-section-title">Selected Row</div>
            <div style="font-size:1.25rem;font-weight:700;color:#153b4a;">{html.escape(str(current_row["Original Column"]))}</div>
            <div style="margin-top:0.55rem;">{badge(str(current_row["Review State"]))}{badge(str(current_row["Status"]), kind="status")}</div>
            <div style="margin-top:0.8rem;color:#445861;line-height:1.5;">
                <strong>AI recommendation:</strong> {html.escape(str(current_row["AI Recommendation"]))}<br>
                <strong>Current mapping:</strong> {html.escape(str(current_row["Mapped Ontology"]))}<br>
                <strong>Match source:</strong> {html.escape(str(current_row["Match Source"]))}<br>
                <strong>Sample values:</strong> {html.escape(str(current_row["Sample Values"]))}
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    evidence_tab, override_tab, audit_tab = st.tabs(["Evidence", "Override", "Audit"])
    with evidence_tab:
        st.write(str(current_row["Explanation"]))
        alternatives = pd.DataFrame(list(current_row["Alternatives"]))
        if not alternatives.empty:
            st.dataframe(alternatives, use_container_width=True, hide_index=True)
        events["notes_text"] = st.text_area(
            "Curator notes",
            value=str(current_row["Review Notes"]),
            key=f"notes_{record_id}",
            height=120,
        )
        events["save_notes_clicked"] = st.button("Save Notes", use_container_width=True)

    with override_tab:
        events["search_text"] = st.text_input(
            "Search ontology catalog",
            key=f"override_search_{record_id}",
            placeholder="Search canonical clinical targets",
        )
        override_options = [str(current_row["Mapped Ontology"])]
        for alternative in list(current_row["Alternatives"]):
            ontology = str(alternative["ontology"])
            if ontology not in override_options:
                override_options.append(ontology)
        if search_results:
            st.dataframe(pd.DataFrame(search_results), use_container_width=True, hide_index=True)
        for item in search_results:
            ontology = str(item["ontology"])
            if ontology not in override_options:
                override_options.append(ontology)
        events["override_target"] = st.selectbox(
            "Override target",
            options=override_options,
            index=0,
            key=f"detail_override_target_{record_id}",
        )
        events["override_clicked"] = st.button("Apply Override", key="shortcut_override_current", use_container_width=True)
        st.markdown("#### Similar Rows Preview")
        if similarity_preview.empty:
            st.caption("This row does not share a similarity group with any other visible field.")
        else:
            st.dataframe(similarity_preview, use_container_width=True, hide_index=True)
        events["preview_group_clicked"] = st.button(
            "Preview Similar Fix",
            key="shortcut_bulk_preview_current",
            use_container_width=True,
            disabled=similarity_preview.empty,
        )

    with audit_tab:
        for event in reversed(list(current_row["Audit History"])):
            st.markdown(
                f"""
                <div class="mh-history-item">
                    <div class="mh-history-meta">{html.escape(str(event["timestamp"]))} | {html.escape(str(event["actor"]))} | {html.escape(str(event["action"]))}</div>
                    <div class="mh-history-text">{html.escape(str(event["detail"]))}</div>
                </div>
                """,
                unsafe_allow_html=True,
            )

    return events
