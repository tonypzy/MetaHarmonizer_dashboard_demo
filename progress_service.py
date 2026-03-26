from __future__ import annotations

import time

from constants import MAPPING_PHASES


def _timestamp() -> str:
    return time.strftime("%Y-%m-%d %H:%M:%S UTC", time.gmtime())


def create_mapping_job(upload_id: str, filename: str, study_name: str, row_count: int) -> dict[str, object]:
    now = _timestamp()
    return {
        "job_id": f"job_{upload_id.split('_', maxsplit=1)[-1]}",
        "upload_id": upload_id,
        "filename": filename,
        "study_name": study_name,
        "row_count": row_count,
        "status": "queued",
        "step": MAPPING_PHASES[0]["code"],
        "progress": 0,
        "created_at": now,
        "updated_at": now,
        "started_at_epoch": time.time(),
        "message": "Mapping job created.",
        "event_feed": [
            f"Validated upload {filename}.",
            f"Queued review generation for {row_count} source columns.",
        ],
    }


def build_timeline(active_step: str) -> list[dict[str, str]]:
    active_index = 0
    phase_codes = [phase["code"] for phase in MAPPING_PHASES]
    if active_step in phase_codes:
        active_index = phase_codes.index(active_step)

    items = []
    for index, phase in enumerate(MAPPING_PHASES):
        status = "pending"
        if index < active_index:
            status = "complete"
        elif index == active_index:
            status = "active"
        items.append({"label": phase["label"], "status": status})
    return items


def advance_job(job: dict[str, object]) -> dict[str, object]:
    if job.get("status") == "completed":
        return job

    elapsed = max(0.0, time.time() - float(job["started_at_epoch"]))
    cumulative = 0.0
    previous_progress = 0
    selected_phase = MAPPING_PHASES[-1]
    phase_progress = 100

    for phase in MAPPING_PHASES:
        duration = float(phase["duration"])
        if duration == 0.0:
            selected_phase = phase
            phase_progress = int(phase["progress"])
            break
        if elapsed <= cumulative + duration:
            fraction = (elapsed - cumulative) / duration if duration else 1.0
            selected_phase = phase
            phase_progress = int(previous_progress + (phase["progress"] - previous_progress) * fraction)
            break
        cumulative += duration
        previous_progress = int(phase["progress"])
    else:
        selected_phase = MAPPING_PHASES[-1]
        phase_progress = 100

    updated = dict(job)
    previous_step = str(job.get("step"))
    updated["step"] = selected_phase["code"]
    updated["progress"] = min(100, max(int(job.get("progress", 0)), phase_progress))
    updated["status"] = "completed" if selected_phase["code"] == "completed" else "running"
    updated["message"] = selected_phase["label"]
    updated["updated_at"] = _timestamp()

    if previous_step != selected_phase["code"]:
        event_feed = list(updated.get("event_feed", []))
        event_feed.append(str(selected_phase["event"]))
        updated["event_feed"] = event_feed[-8:]

    return updated


def is_complete(job: dict[str, object] | None) -> bool:
    return bool(job) and str(job.get("status")) == "completed"
