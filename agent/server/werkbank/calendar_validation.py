from __future__ import annotations

from datetime import datetime
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from .models import CalendarEventInput


class ClarificationNeeded(ValueError):
    def __init__(self, fields: list[str], message: str):
        super().__init__(message)
        self.fields = fields


def validate_event(raw: dict, calendars: dict, default_tz: str) -> CalendarEventInput:
    missing: list[str] = []
    for field in ("title", "start", "calendar"):
        if not raw.get(field):
            missing.append(field)
    if missing:
        raise ClarificationNeeded(missing, "Missing required calendar event fields.")

    calendar = str(raw["calendar"])
    if calendar not in calendars:
        raise ClarificationNeeded(["calendar"], "Calendar alias is not configured.")

    timezone = str(raw.get("timezone") or default_tz)
    try:
        ZoneInfo(timezone)
    except ZoneInfoNotFoundError as exc:
        raise ClarificationNeeded(["timezone"], "Timezone is not recognized.") from exc

    start = _parse_datetime(raw["start"], "start")
    end = _parse_datetime(raw.get("end"), "end") if raw.get("end") else None
    if start.tzinfo is None:
        raise ClarificationNeeded(["start", "timezone"], "Start time must be absolute and include a timezone.")
    if end is None:
        raise ClarificationNeeded(["end"], "End time is required for the preview.")
    if end.tzinfo is None:
        raise ClarificationNeeded(["end", "timezone"], "End time must be absolute and include a timezone.")
    if end <= start:
        raise ClarificationNeeded(["end"], "End time must be after start time.")
    if not str(raw["title"]).strip():
        raise ClarificationNeeded(["title"], "Title cannot be empty.")

    return CalendarEventInput(
        title=str(raw["title"]).strip(),
        start=start,
        end=end,
        timezone=timezone,
        calendar=calendar,
        location=_optional(raw.get("location")),
        description=_optional(raw.get("description")),
    )


def _parse_datetime(value: object, field: str) -> datetime:
    if isinstance(value, datetime):
        return value
    if not isinstance(value, str):
        raise ClarificationNeeded([field], f"{field} must be an ISO 8601 datetime.")
    try:
        return datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError as exc:
        raise ClarificationNeeded([field], f"{field} must be an ISO 8601 datetime.") from exc


def _optional(value: object) -> str | None:
    if value is None:
        return None
    text = str(value).strip()
    return text or None
