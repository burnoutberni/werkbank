from __future__ import annotations

import secrets
from datetime import UTC, datetime, timedelta

from .models import CalendarEventInput, CalendarPreview


class ConfirmationStore:
    def __init__(self, ttl_seconds: int = 600):
        self.ttl = timedelta(seconds=ttl_seconds)
        self._items: dict[str, CalendarPreview] = {}

    def issue(self, event: CalendarEventInput, warnings: list[str] | None = None) -> CalendarPreview:
        token = secrets.token_urlsafe(32)
        preview = CalendarPreview(
            token=token,
            expires_at=datetime.now(UTC) + self.ttl,
            event=event,
            warnings=warnings or [],
        )
        self._items[token] = preview
        return preview

    def consume(self, token: str) -> CalendarPreview:
        preview = self._items.pop(token, None)
        if preview is None:
            raise ValueError("invalid or already used confirmation token")
        if preview.expires_at < datetime.now(UTC):
            raise ValueError("expired confirmation token")
        return preview
