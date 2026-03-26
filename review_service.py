from __future__ import annotations

import copy

import pandas as pd

from api_contracts import BulkPreview
from constants import (
    AI_RECOMMENDATION_COLUMN,
    ALTERNATIVES_COLUMN,
    AUDIT_HISTORY_COLUMN,
    CONFIDENCE_COLUMN,
    DECISION_SOURCE_COLUMN,
    LAST_UPDATED_COLUMN,
    MAPPED_ONTOLOGY_COLUMN,
    MATCH_SOURCE_COLUMN,
    ORIGINAL_COLUMN,
    RECORD_ID_COLUMN,
    REVIEWER_COLUMN,
    REVIEWER_NAME,
    REVIEW_NOTES_COLUMN,
    REVIEW_STATE_COLUMN,
    REVIEW_STATE_TO_STATUS,
    SAMPLE_VALUES_COLUMN,
    SELECTION_COLUMN,
    SIMILARITY_GROUP_COLUMN,
    SIMILARITY_GROUP_COUNT_COLUMN,
    STATUS_COLUMN,
    UNRESOLVED_STATES,
)


def clone_frame(frame: pd.DataFrame) -> pd.DataFrame:
    return copy.deepcopy(frame)


def _timestamp() -> str:
    return pd.Timestamp.utcnow().strftime("%Y-%m-%d %H:%M:%S UTC")


def _row_index(frame: pd.DataFrame, record_id: int) -> int:
    matches = frame.index[frame[RECORD_ID_COLUMN] == int(record_id)].tolist()
    if not matches:
        raise KeyError(f"Record {record_id} is not available.")
    return int(matches[0])


def compute_metrics(frame: pd.DataFrame) -> dict[str, int]:
    if frame.empty:
        return {
            "total": 0,
            "needs_review": 0,
            "rejected": 0,
            "auto_approved": 0,
            "approved": 0,
            "overridden": 0,
            "unresolved": 0,
            "resolved": 0,
            "reviewed": 0,
        }
    metrics = {
        "total": int(len(frame.index)),
        "needs_review": int((frame[REVIEW_STATE_COLUMN] == "Needs Review").sum()),
        "rejected": int((frame[REVIEW_STATE_COLUMN] == "Rejected").sum()),
        "auto_approved": int((frame[REVIEW_STATE_COLUMN] == "Auto-approved").sum()),
        "approved": int((frame[REVIEW_STATE_COLUMN] == "Approved").sum()),
        "overridden": int((frame[REVIEW_STATE_COLUMN] == "Overridden").sum()),
    }
    metrics["unresolved"] = int(frame[REVIEW_STATE_COLUMN].isin(UNRESOLVED_STATES).sum())
    metrics["resolved"] = metrics["total"] - metrics["unresolved"]
    metrics["reviewed"] = metrics["resolved"]
    return metrics


def _sort_queue(frame: pd.DataFrame) -> pd.DataFrame:
    sort_order = {
        "Needs Review": 0,
        "Rejected": 1,
        "Auto-approved": 2,
        "Approved": 3,
        "Overridden": 4,
    }
    sort_frame = frame.assign(
        _unresolved=frame[REVIEW_STATE_COLUMN].isin(UNRESOLVED_STATES).map({True: 0, False: 1}),
        _state_rank=frame[REVIEW_STATE_COLUMN].map(sort_order).fillna(99),
        _confidence_rank=frame.apply(
            lambda row: int(row[CONFIDENCE_COLUMN])
            if row[REVIEW_STATE_COLUMN] in UNRESOLVED_STATES
            else 100 - int(row[CONFIDENCE_COLUMN]),
            axis=1,
        ),
    )
    sort_frame = sort_frame.sort_values(
        by=["_unresolved", "_state_rank", "_confidence_rank", ORIGINAL_COLUMN],
        ascending=[True, True, True, True],
    )
    return sort_frame.drop(columns=["_unresolved", "_state_rank", "_confidence_rank"])


def apply_filters(frame: pd.DataFrame, filter_state: dict[str, object]) -> pd.DataFrame:
    filtered = frame.copy()
    low, high = filter_state["confidence_range"]
    filtered = filtered[filtered[CONFIDENCE_COLUMN].between(int(low), int(high), inclusive="both")]

    review_states = list(filter_state["review_states"])
    if review_states:
        filtered = filtered[filtered[REVIEW_STATE_COLUMN].isin(review_states)]

    match_sources = list(filter_state["match_sources"])
    if match_sources:
        filtered = filtered[filtered[MATCH_SOURCE_COLUMN].isin(match_sources)]

    domains = list(filter_state["domains"])
    if domains:
        filtered = filtered[filtered["Domain"].isin(domains)]

    if filter_state["similarity_only"]:
        filtered = filtered[filtered[SIMILARITY_GROUP_COUNT_COLUMN] > 1]

    if filter_state["unresolved_only"]:
        filtered = filtered[filtered[REVIEW_STATE_COLUMN].isin(UNRESOLVED_STATES)]

    search_text = str(filter_state["search_text"]).strip().lower()
    if search_text:
        searchable = filtered[
            [
                ORIGINAL_COLUMN,
                MAPPED_ONTOLOGY_COLUMN,
                SAMPLE_VALUES_COLUMN,
                REVIEW_NOTES_COLUMN,
                MATCH_SOURCE_COLUMN,
                "Domain",
            ]
        ].fillna("")
        mask = searchable.apply(
            lambda column: column.astype(str).str.lower().str.contains(search_text, regex=False)
        ).any(axis=1)
        filtered = filtered[mask]

    return _sort_queue(filtered).reset_index(drop=True)


def apply_selection_updates(frame: pd.DataFrame, updates: dict[int, bool]) -> pd.DataFrame:
    updated = clone_frame(frame)
    for record_id, selected in updates.items():
        try:
            index = _row_index(updated, int(record_id))
        except KeyError:
            continue
        updated.at[index, SELECTION_COLUMN] = bool(selected)
    return updated


def get_selected_ids(frame: pd.DataFrame) -> list[int]:
    if frame.empty:
        return []
    return frame.loc[frame[SELECTION_COLUMN], RECORD_ID_COLUMN].astype(int).tolist()


def clear_selection(frame: pd.DataFrame) -> pd.DataFrame:
    updated = clone_frame(frame)
    if not updated.empty:
        updated[SELECTION_COLUMN] = False
    return updated


def get_active_row(frame: pd.DataFrame, record_id: int | None) -> pd.Series | None:
    if record_id is None or frame.empty:
        return None
    matches = frame.loc[frame[RECORD_ID_COLUMN] == int(record_id)]
    if matches.empty:
        return None
    return matches.iloc[0]


def next_visible_record_id(visible_frame: pd.DataFrame, current_record_id: int | None, direction: str) -> int | None:
    if visible_frame.empty:
        return None
    visible_ids = visible_frame[RECORD_ID_COLUMN].astype(int).tolist()
    unresolved_ids = (
        visible_frame.loc[visible_frame[REVIEW_STATE_COLUMN].isin(UNRESOLVED_STATES), RECORD_ID_COLUMN]
        .astype(int)
        .tolist()
    )
    target_ids = unresolved_ids or visible_ids
    if current_record_id not in target_ids:
        return int(target_ids[0])
    current_index = target_ids.index(int(current_record_id))
    if direction == "previous":
        return int(target_ids[max(0, current_index - 1)])
    return int(target_ids[min(len(target_ids) - 1, current_index + 1)])


def _append_history(
    frame: pd.DataFrame,
    record_id: int,
    actor: str,
    action: str,
    detail: str,
    bulk_scope: str = "",
) -> None:
    index = _row_index(frame, record_id)
    history = list(frame.at[index, AUDIT_HISTORY_COLUMN])
    history.append(
        {
            "timestamp": _timestamp(),
            "actor": actor,
            "action": action,
            "detail": detail,
            "bulk_scope": bulk_scope,
        }
    )
    frame.at[index, AUDIT_HISTORY_COLUMN] = history
    frame.at[index, LAST_UPDATED_COLUMN] = _timestamp()
    frame.at[index, REVIEWER_COLUMN] = actor


def _future_state(row: pd.Series, action: str, proposed_mapping: str | None) -> str:
    if action == "reject":
        return "Rejected"
    if action == "override":
        if proposed_mapping == str(row[AI_RECOMMENDATION_COLUMN]):
            return "Approved"
        return "Overridden"
    if str(row[MAPPED_ONTOLOGY_COLUMN]) != str(row[AI_RECOMMENDATION_COLUMN]):
        return "Overridden"
    return "Approved"


def _apply_row_change(
    frame: pd.DataFrame,
    record_id: int,
    action: str,
    actor: str,
    proposed_mapping: str | None = None,
    bulk_scope: str = "",
) -> None:
    index = _row_index(frame, record_id)
    current_mapping = str(frame.at[index, MAPPED_ONTOLOGY_COLUMN])
    target_mapping = proposed_mapping or current_mapping
    future_state = _future_state(frame.loc[index], action, target_mapping)

    if action == "override":
        frame.at[index, MAPPED_ONTOLOGY_COLUMN] = target_mapping
        detail = f"Changed mapping from {current_mapping} to {target_mapping}."
        decision_source = "Manual override" if not bulk_scope else "Bulk override"
    elif action == "reject":
        detail = f"Rejected {current_mapping} pending follow-up review."
        decision_source = "Manual rejection" if not bulk_scope else "Bulk rejection"
    else:
        detail = f"Accepted {target_mapping} as the final reviewed mapping."
        decision_source = "Manual approval" if not bulk_scope else "Bulk approval"

    frame.at[index, REVIEW_STATE_COLUMN] = future_state
    frame.at[index, STATUS_COLUMN] = REVIEW_STATE_TO_STATUS[future_state]
    frame.at[index, DECISION_SOURCE_COLUMN] = decision_source
    frame.at[index, SELECTION_COLUMN] = False
    _append_history(frame, record_id, actor, future_state if not bulk_scope else "Bulk Apply", detail, bulk_scope)


def approve_rows(frame: pd.DataFrame, record_ids: list[int], actor: str = REVIEWER_NAME) -> tuple[pd.DataFrame, str]:
    updated = clone_frame(frame)
    for record_id in record_ids:
        _apply_row_change(updated, int(record_id), "approve", actor)
    return updated, f"Approved {len(record_ids)} row(s)."


def reject_rows(frame: pd.DataFrame, record_ids: list[int], actor: str = REVIEWER_NAME) -> tuple[pd.DataFrame, str]:
    updated = clone_frame(frame)
    for record_id in record_ids:
        _apply_row_change(updated, int(record_id), "reject", actor)
    return updated, f"Rejected {len(record_ids)} row(s)."


def apply_override(
    frame: pd.DataFrame,
    record_id: int,
    proposed_mapping: str,
    actor: str = REVIEWER_NAME,
) -> tuple[pd.DataFrame, str]:
    updated = clone_frame(frame)
    _apply_row_change(updated, int(record_id), "override", actor, proposed_mapping=proposed_mapping)
    return updated, f"Overrode record {record_id} to {proposed_mapping}."


def save_notes(
    frame: pd.DataFrame,
    record_id: int,
    notes: str,
    actor: str = REVIEWER_NAME,
) -> tuple[pd.DataFrame, str]:
    updated = clone_frame(frame)
    index = _row_index(updated, record_id)
    existing = str(updated.at[index, REVIEW_NOTES_COLUMN] or "")
    if existing.strip() == notes.strip():
        return updated, "Notes were already up to date."
    updated.at[index, REVIEW_NOTES_COLUMN] = notes.strip()
    _append_history(updated, record_id, actor, "Notes updated", "Saved curator notes.")
    return updated, f"Saved notes for record {record_id}."


def build_similarity_preview(frame: pd.DataFrame, record_id: int | None) -> pd.DataFrame:
    if frame.empty or record_id is None:
        return pd.DataFrame()
    index = _row_index(frame, record_id)
    group_name = frame.at[index, SIMILARITY_GROUP_COLUMN]
    preview = frame.loc[
        frame[SIMILARITY_GROUP_COLUMN] == group_name,
        [
            RECORD_ID_COLUMN,
            ORIGINAL_COLUMN,
            MAPPED_ONTOLOGY_COLUMN,
            REVIEW_STATE_COLUMN,
            CONFIDENCE_COLUMN,
            SAMPLE_VALUES_COLUMN,
        ],
    ].copy()
    return preview.reset_index(drop=True)


def build_bulk_preview(
    frame: pd.DataFrame,
    action: str,
    record_ids: list[int] | None = None,
    source_record_id: int | None = None,
    proposed_mapping: str | None = None,
) -> BulkPreview:
    ids = list(record_ids or [])
    group_name = ""
    description = ""
    if source_record_id is not None:
        source_index = _row_index(frame, source_record_id)
        group_name = str(frame.at[source_index, SIMILARITY_GROUP_COLUMN])
        ids = (
            frame.loc[frame[SIMILARITY_GROUP_COLUMN] == group_name, RECORD_ID_COLUMN]
            .astype(int)
            .tolist()
        )
        if proposed_mapping is None:
            proposed_mapping = str(frame.at[source_index, MAPPED_ONTOLOGY_COLUMN])
        description = f"Previewing {len(ids)} row(s) from the {group_name} similarity group before confirmation."
    elif ids:
        description = f"Previewing a batch action across {len(ids)} selected row(s) before confirmation."
    else:
        description = "No rows are selected for bulk review."

    if not ids:
        return BulkPreview(
            action=action,
            record_ids=tuple(),
            proposed_mapping=proposed_mapping,
            group_name=group_name,
            description=description,
            warning="Select at least one row or choose a similarity group first.",
        )

    affected_rows = []
    for record_id in ids:
        row = frame.loc[frame[RECORD_ID_COLUMN] == int(record_id)].iloc[0]
        next_mapping = proposed_mapping or str(row[MAPPED_ONTOLOGY_COLUMN])
        next_state = _future_state(row, action, next_mapping)
        affected_rows.append(
            {
                "Record ID": int(record_id),
                "Original Column": str(row[ORIGINAL_COLUMN]),
                "Current Mapping": str(row[MAPPED_ONTOLOGY_COLUMN]),
                "Proposed Mapping": next_mapping,
                "Current State": str(row[REVIEW_STATE_COLUMN]),
                "Future State": next_state,
                "Confidence": int(row[CONFIDENCE_COLUMN]),
                "Sample Values": str(row[SAMPLE_VALUES_COLUMN]),
            }
        )

    return BulkPreview(
        action=action,
        record_ids=tuple(int(record_id) for record_id in ids),
        proposed_mapping=proposed_mapping,
        group_name=group_name,
        description=description,
        affected_rows=tuple(affected_rows),
    )


def apply_bulk_preview(
    frame: pd.DataFrame,
    preview: BulkPreview,
    actor: str = REVIEWER_NAME,
) -> tuple[pd.DataFrame, str]:
    updated = clone_frame(frame)
    scope = preview.group_name or f"{len(preview.record_ids)} selected row(s)"
    for record_id in preview.record_ids:
        _apply_row_change(
            updated,
            int(record_id),
            preview.action,
            actor,
            proposed_mapping=preview.proposed_mapping,
            bulk_scope=scope,
        )
    action_label = preview.action.replace("_", " ").title()
    return updated, f"{action_label} applied to {len(preview.record_ids)} row(s)."
