from __future__ import annotations

from pathlib import Path

import httpx
import pytest
import respx

from werkbank.audit import AuditLog
from werkbank.calendar_tools import CalendarTools
from werkbank.secrets import SecretBroker
from werkbank.tokens import ConfirmationStore


def write_config(path: Path) -> None:
    path.write_text(
        """
accounts:
  private:
    server_url: https://caldav.example.org/
    secret: caldav_private
calendars:
  personal:
    account: private
    display_name: Personal
    collection_url: /cal/
""",
        encoding="utf-8",
    )


def tools(tmp_path: Path) -> CalendarTools:
    config = tmp_path / "calendars.yaml"
    write_config(config)
    secrets = tmp_path / "secrets"
    secrets.mkdir()
    (secrets / "caldav_private_username").write_text("user", encoding="utf-8")
    (secrets / "caldav_private_password").write_text("super-secret", encoding="utf-8")
    return CalendarTools(
        calendars_path=config,
        audit=AuditLog(tmp_path / "audit.jsonl"),
        secrets=SecretBroker(secrets),
        tokens=ConfirmationStore(),
        declared_secrets=["caldav_private"],
    )


@pytest.mark.asyncio
@respx.mock
async def test_modified_payload_cannot_change_previewed_event(tmp_path: Path) -> None:
    captured: dict[str, str] = {}

    def handler(request: httpx.Request) -> httpx.Response:
        captured["body"] = request.content.decode("utf-8")
        captured["authorization"] = request.headers.get("Authorization", "")
        return httpx.Response(201, headers={"ETag": '"etag"'})

    respx.put(url__regex=r"https://caldav\.example\.org/cal/.+\.ics").mock(side_effect=handler)
    service = tools(tmp_path)
    preview = service.preview_calendar_event(
        {
            "title": "Original Title",
            "start": "2026-08-01T10:00:00+02:00",
            "end": "2026-08-01T11:00:00+02:00",
            "timezone": "Europe/Vienna",
            "calendar": "personal",
            "description": "private event text",
        }
    )
    result = await service.create_calendar_event({"confirmation_token": preview["confirmation_token"], "title": "Tampered"})
    assert result["created"] is True
    assert "Original Title" in captured["body"]
    assert "Tampered" not in captured["body"]
    assert "super-secret" not in str(result)
    assert "super-secret" not in (tmp_path / "audit.jsonl").read_text(encoding="utf-8")


def test_preview_returns_clarification_not_guess(tmp_path: Path) -> None:
    result = tools(tmp_path).preview_calendar_event({"title": "Maybe tomorrow", "calendar": "personal"})
    assert result["clarification_required"] is True
    assert "start" in result["fields"]
