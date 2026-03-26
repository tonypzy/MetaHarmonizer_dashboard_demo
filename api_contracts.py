from dataclasses import dataclass, field
from typing import Any


@dataclass(frozen=True)
class UploadPreview:
    upload_id: str
    filename: str
    delimiter: str
    row_count: int
    column_count: int
    file_hash: str
    preview_rows: tuple[dict[str, Any], ...] = field(default_factory=tuple)
    column_summary: tuple[dict[str, Any], ...] = field(default_factory=tuple)
    validation_errors: tuple[str, ...] = field(default_factory=tuple)


@dataclass(frozen=True)
class BulkPreview:
    action: str
    record_ids: tuple[int, ...]
    proposed_mapping: str | None
    group_name: str
    description: str
    affected_rows: tuple[dict[str, Any], ...] = field(default_factory=tuple)
    warning: str = ""


@dataclass(frozen=True)
class ExportArtifact:
    mode: str
    bundle_name: str
    bundle_bytes: bytes
    audit_name: str
    audit_bytes: bytes
    warnings_name: str
    warnings_bytes: bytes
    ready: bool
    warnings: tuple[str, ...] = field(default_factory=tuple)
