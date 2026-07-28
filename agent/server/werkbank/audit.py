from __future__ import annotations

import json
from datetime import UTC, datetime
from pathlib import Path

from .models import AuditRecord


class AuditLog:
    def __init__(self, path: Path):
        self.path = path
        self.path.parent.mkdir(parents=True, exist_ok=True)

    def write(
        self,
        *,
        tool: str,
        operation: str,
        success: bool,
        calendar_alias: str | None = None,
        error_category: str | None = None,
        event_identifier: str | None = None,
    ) -> None:
        record = AuditRecord(
            tool=tool,
            operation=operation,
            timestamp=datetime.now(UTC),
            success=success,
            calendar_alias=calendar_alias,
            error_category=error_category,
            event_identifier=event_identifier,
        )
        with self.path.open("a", encoding="utf-8") as fh:
            fh.write(json.dumps(record.model_dump(mode="json"), separators=(",", ":")) + "\n")
