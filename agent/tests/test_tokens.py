from __future__ import annotations

from datetime import datetime

import pytest

from werkbank.models import CalendarEventInput
from werkbank.tokens import ConfirmationStore


def event() -> CalendarEventInput:
    return CalendarEventInput(
        title="Meeting",
        start=datetime.fromisoformat("2026-08-01T10:00:00+02:00"),
        end=datetime.fromisoformat("2026-08-01T11:00:00+02:00"),
        timezone="Europe/Vienna",
        calendar="personal",
    )


def test_token_is_single_use() -> None:
    store = ConfirmationStore()
    token = store.issue(event()).token
    assert store.consume(token).event.title == "Meeting"
    with pytest.raises(ValueError):
        store.consume(token)


def test_expired_token_rejected() -> None:
    store = ConfirmationStore(ttl_seconds=-1)
    token = store.issue(event()).token
    with pytest.raises(ValueError):
        store.consume(token)
