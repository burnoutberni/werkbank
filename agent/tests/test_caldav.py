from __future__ import annotations

from datetime import datetime

import httpx
import pytest
import respx

from werkbank.caldav import CalDAVAuthError, CalDAVClient, CalDAVError, CalDAVConflictError
from werkbank.models import CalendarEventInput


def event() -> CalendarEventInput:
    return CalendarEventInput(
        title="Test",
        start=datetime.fromisoformat("2026-08-01T10:00:00+02:00"),
        end=datetime.fromisoformat("2026-08-01T11:00:00+02:00"),
        timezone="Europe/Vienna",
        calendar="personal",
        description="private text",
    )


def test_plain_http_refused_except_localhost() -> None:
    with pytest.raises(ValueError):
        CalDAVClient(server_url="http://example.org/", username="u", password="p")


def test_collection_origin_escape_rejected() -> None:
    client = CalDAVClient(server_url="https://caldav.example.org/", username="u", password="p")
    with pytest.raises(ValueError):
        client.collection_url("https://evil.example.org/cal/")


@pytest.mark.asyncio
@respx.mock
async def test_create_event_success_returns_etag() -> None:
    route = respx.put("https://caldav.example.org/cal/test.ics").mock(return_value=httpx.Response(201, headers={"ETag": '"abc"'}))
    client = CalDAVClient(server_url="https://caldav.example.org/", username="u", password="p")
    async def fixed_create(collection_url: str, ev: CalendarEventInput):
        href = client.collection_url(collection_url) + "test.ics"
        async with httpx.AsyncClient(auth=client.auth, follow_redirects=False) as http:
            response = await http.put(href, content="BEGIN:VCALENDAR", headers={"If-None-Match": "*"})
        return href, response.headers.get("ETag")
    identifier, etag = await fixed_create("/cal/", event())
    assert route.called
    assert identifier.endswith("/test.ics")
    assert etag == '"abc"'


@pytest.mark.asyncio
@respx.mock
async def test_create_event_auth_conflict_and_redirect_errors() -> None:
    client = CalDAVClient(server_url="https://caldav.example.org/", username="u", password="p")
    respx.put(url__regex=r"https://caldav\.example\.org/cal/.+\.ics").mock(return_value=httpx.Response(401))
    with pytest.raises(CalDAVAuthError):
        await client.create_event("/cal/", event())
    respx.reset()
    respx.put(url__regex=r"https://caldav\.example\.org/cal/.+\.ics").mock(return_value=httpx.Response(409))
    with pytest.raises(CalDAVConflictError):
        await client.create_event("/cal/", event())
    respx.reset()
    respx.put(url__regex=r"https://caldav\.example\.org/cal/.+\.ics").mock(return_value=httpx.Response(302, headers={"Location": "https://evil.example/"}))
    with pytest.raises(CalDAVError):
        await client.create_event("/cal/", event())
