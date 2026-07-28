from __future__ import annotations

import hashlib
import uuid
from dataclasses import dataclass
from datetime import UTC, datetime
from urllib.parse import urljoin, urlparse
from zoneinfo import ZoneInfo

import httpx

from .models import CalendarEventInput


class CalDAVError(RuntimeError):
    category = "caldav_error"


class CalDAVAuthError(CalDAVError):
    category = "authentication"


class CalDAVPermissionError(CalDAVError):
    category = "permission"


class CalDAVConflictError(CalDAVError):
    category = "conflict"


@dataclass(frozen=True)
class CalendarCollection:
    alias: str
    display_name: str
    account: str
    url: str


class CalDAVClient:
    def __init__(self, *, server_url: str, username: str, password: str, timeout: float = 30.0):
        parsed = urlparse(server_url)
        if parsed.scheme != "https" and parsed.hostname not in {"localhost", "127.0.0.1", "::1"}:
            raise ValueError("CalDAV server_url must use HTTPS unless it is localhost")
        self.server_url = server_url.rstrip("/") + "/"
        self.origin = (parsed.scheme, parsed.hostname, parsed.port)
        self.auth = httpx.BasicAuth(username, password)
        self.timeout = timeout

    def collection_url(self, collection_url: str) -> str:
        target = urljoin(self.server_url, collection_url)
        parsed = urlparse(target)
        if (parsed.scheme, parsed.hostname, parsed.port) != self.origin:
            raise ValueError("CalDAV collection URL escapes configured origin")
        return target.rstrip("/") + "/"

    async def create_event(self, collection_url: str, event: CalendarEventInput) -> tuple[str, str | None]:
        base = self.collection_url(collection_url)
        event_id = str(uuid.uuid4())
        href = urljoin(base, f"{event_id}.ics")
        body = vevent(event, event_id)
        async with httpx.AsyncClient(
            auth=self.auth,
            timeout=self.timeout,
            verify=True,
            follow_redirects=False,
            headers={"User-Agent": "Werkbank/0.1"},
        ) as client:
            response = await client.put(
                href,
                content=body.encode("utf-8"),
                headers={"Content-Type": "text/calendar; charset=utf-8", "If-None-Match": "*"},
            )
        if response.status_code in {401, 403}:
            raise CalDAVAuthError("CalDAV authentication failed")
        if response.status_code == 409:
            raise CalDAVConflictError("CalDAV conflict while creating event")
        if response.status_code in {405, 423}:
            raise CalDAVPermissionError("CalDAV calendar is not writable")
        if 300 <= response.status_code < 400:
            raise CalDAVError("CalDAV redirects are refused")
        if response.status_code >= 400:
            raise CalDAVError(f"CalDAV create failed with status {response.status_code}")
        stable_id = response.headers.get("Location", href)
        etag = response.headers.get("ETag")
        return stable_id, etag


def vevent(event: CalendarEventInput, uid: str) -> str:
    def esc(value: str) -> str:
        return value.replace("\\", "\\\\").replace(";", "\\;").replace(",", "\\,").replace("\n", "\\n")

    def dt(value: datetime) -> str:
        return value.astimezone(ZoneInfo(event.timezone)).strftime("%Y%m%dT%H%M%S")

    lines = [
        "BEGIN:VCALENDAR",
        "VERSION:2.0",
        "PRODID:-//Werkbank//Calendar//EN",
        "CALSCALE:GREGORIAN",
        "BEGIN:VEVENT",
        f"UID:{uid}",
        f"DTSTAMP:{datetime.now(UTC).strftime('%Y%m%dT%H%M%SZ')}",
        f"DTSTART;TZID={event.timezone}:{dt(event.start)}",
        f"DTEND;TZID={event.timezone}:{dt(event.end)}",
        f"SUMMARY:{esc(event.title)}",
    ]
    if event.location:
        lines.append(f"LOCATION:{esc(event.location)}")
    if event.description:
        digest = hashlib.sha256(event.description.encode("utf-8")).hexdigest()[:12]
        lines.append(f"DESCRIPTION:{esc(event.description)}")
        lines.append(f"X-WERKBANK-DESCRIPTION-SHA256:{digest}")
    lines.extend(["END:VEVENT", "END:VCALENDAR", ""])
    return "\r\n".join(lines)
