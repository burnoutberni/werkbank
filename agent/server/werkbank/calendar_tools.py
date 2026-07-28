from __future__ import annotations

from pathlib import Path
from typing import Any

from .audit import AuditLog
from .caldav import CalDAVClient, CalDAVError
from .calendar_validation import ClarificationNeeded, validate_event
from .config import default_timezone, load_yaml
from .redaction import public_error
from .secrets import SecretBroker
from .tokens import ConfirmationStore


class CalendarTools:
    def __init__(
        self,
        *,
        calendars_path: Path,
        audit: AuditLog,
        secrets: SecretBroker,
        tokens: ConfirmationStore,
        declared_secrets: list[str],
    ):
        self.calendars_path = calendars_path
        self.audit = audit
        self.secrets = secrets
        self.tokens = tokens
        self.declared_secrets = declared_secrets

    @property
    def config(self) -> dict[str, Any]:
        return load_yaml(self.calendars_path)

    def list_calendars(self) -> dict[str, Any]:
        calendars = self.config.get("calendars", {})
        result = [
            {"alias": alias, "display_name": cfg.get("display_name", alias), "writable": True}
            for alias, cfg in sorted(calendars.items())
        ]
        self.audit.write(tool="list_calendars", operation="list", success=True)
        return {"calendars": result}

    def preview_calendar_event(self, payload: dict[str, Any]) -> dict[str, Any]:
        try:
            event = validate_event(payload, self.config.get("calendars", {}), default_timezone())
            preview = self.tokens.issue(event)
            self.audit.write(tool="preview_calendar_event", operation="preview", success=True, calendar_alias=event.calendar)
            return {
                "confirmation_required": True,
                "confirmation_token": preview.token,
                "expires_at": preview.expires_at.isoformat(),
                "event": event.model_dump(mode="json"),
                "warnings": preview.warnings,
            }
        except ClarificationNeeded as exc:
            self.audit.write(tool="preview_calendar_event", operation="preview", success=False, error_category="clarification")
            return {"clarification_required": True, "fields": exc.fields, "message": str(exc)}

    async def create_calendar_event(self, payload: dict[str, Any]) -> dict[str, Any]:
        token = payload.get("confirmation_token")
        if not isinstance(token, str) or not token:
            return {"clarification_required": True, "fields": ["confirmation_token"], "message": "Confirmation token is required."}
        try:
            preview = self.tokens.consume(token)
            event = preview.event
            cfg = self.config
            cal_cfg = cfg["calendars"][event.calendar]
            account_name = cal_cfg["account"]
            account = cfg["accounts"][account_name]
            credential = self.secrets.caldav_credential(account["secret"], self.declared_secrets)
            client = CalDAVClient(
                server_url=account["server_url"],
                username=credential.username,
                password=credential.password,
                timeout=30,
            )
            identifier, etag = await client.create_event(cal_cfg["collection_url"], event)
            del credential
            self.audit.write(
                tool="create_calendar_event",
                operation="create",
                success=True,
                calendar_alias=event.calendar,
                event_identifier=identifier,
            )
            return {
                "created": True,
                "event_identifier": identifier,
                "etag": etag,
                "summary": f"Created {event.title} in {event.calendar}.",
            }
        except CalDAVError as exc:
            category = getattr(exc, "category", "caldav_error")
            self.audit.write(tool="create_calendar_event", operation="create", success=False, error_category=category)
            return {"created": False, "error": public_error(category, str(exc))}
        except Exception as exc:
            self.audit.write(tool="create_calendar_event", operation="create", success=False, error_category="failed")
            return {"created": False, "error": public_error("failed", str(exc))}
