from __future__ import annotations

import pytest

from werkbank.calendar_validation import ClarificationNeeded, validate_event


CALENDARS = {"personal": {"display_name": "Personal"}}


def test_valid_event_requires_absolute_times() -> None:
    event = validate_event(
        {
            "title": "Concert",
            "start": "2026-08-01T20:00:00+02:00",
            "end": "2026-08-01T22:00:00+02:00",
            "timezone": "Europe/Vienna",
            "calendar": "personal",
        },
        CALENDARS,
        "Europe/Vienna",
    )
    assert event.calendar == "personal"


def test_missing_material_fields_request_clarification() -> None:
    with pytest.raises(ClarificationNeeded) as exc:
        validate_event({"title": "Concert"}, CALENDARS, "Europe/Vienna")
    assert "start" in exc.value.fields
    assert "calendar" in exc.value.fields


def test_unknown_calendar_rejected() -> None:
    with pytest.raises(ClarificationNeeded):
        validate_event(
            {
                "title": "Concert",
                "start": "2026-08-01T20:00:00+02:00",
                "end": "2026-08-01T22:00:00+02:00",
                "timezone": "Europe/Vienna",
                "calendar": "random",
            },
            CALENDARS,
            "Europe/Vienna",
        )


def test_naive_datetime_rejected() -> None:
    with pytest.raises(ClarificationNeeded):
        validate_event(
            {
                "title": "Concert",
                "start": "2026-08-01T20:00:00",
                "end": "2026-08-01T22:00:00+02:00",
                "timezone": "Europe/Vienna",
                "calendar": "personal",
            },
            CALENDARS,
            "Europe/Vienna",
        )
