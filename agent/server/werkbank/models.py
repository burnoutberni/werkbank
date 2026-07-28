from __future__ import annotations

from datetime import datetime
from typing import Any, Literal

from pydantic import BaseModel, Field


class ToolResult(BaseModel):
    ok: bool
    result: dict[str, Any] | None = None
    error: dict[str, Any] | None = None


class CalendarEventInput(BaseModel):
    title: str
    start: datetime
    end: datetime | None = None
    timezone: str
    calendar: str
    location: str | None = None
    description: str | None = None


class CalendarPreview(BaseModel):
    token: str
    expires_at: datetime
    event: CalendarEventInput
    warnings: list[str] = Field(default_factory=list)


class AuditRecord(BaseModel):
    tool: str
    operation: str
    timestamp: datetime
    success: bool
    calendar_alias: str | None = None
    error_category: str | None = None
    event_identifier: str | None = None


class Manifest(BaseModel):
    name: str
    version: int
    status: Literal["enabled", "disabled"]
    description: str
    risk: str
    confirmation: str
    timeout_seconds: int = Field(gt=0, le=300)
    working_directory: str
    permissions: dict[str, list[str]] = Field(default_factory=dict)
    arguments: dict[str, dict[str, Any]] = Field(default_factory=dict)
