from __future__ import annotations

import os
import json
from pathlib import Path
from typing import Any

from fastapi import FastAPI
from pydantic import BaseModel

from .audit import AuditLog
from .calendar_tools import CalendarTools
from .config import env_path, load_yaml
from .registry import ProgramRegistry
from .secrets import SecretBroker
from .tokens import ConfirmationStore


class MCPRequest(BaseModel):
    jsonrpc: str = "2.0"
    id: int | str | None = None
    method: str
    params: dict[str, Any] | None = None


def build_app() -> FastAPI:
    app = FastAPI(title="Werkbank Tool Server", version="0.1.0")
    config_path = env_path("WERKBANK_CONFIG", "config/werkbank.yaml")
    calendars_path = env_path("WERKBANK_CALENDARS", "config/calendars.yaml")
    programs_root = env_path("WERKBANK_PROGRAMS", "programs")
    audit_path = Path(os.environ.get("WERKBANK_AUDIT_LOG", "logs/audit.jsonl"))
    cfg = load_yaml(config_path) if config_path.exists() else {}

    registry = ProgramRegistry(programs_root)
    registry.load()
    manifest = registry.get("calendar")
    declared_secrets = manifest.permissions.get("secrets", [])
    tools = CalendarTools(
        calendars_path=calendars_path,
        audit=AuditLog(audit_path),
        secrets=SecretBroker(),
        tokens=ConfirmationStore(int(cfg.get("preview_token_ttl_seconds", 600))),
        declared_secrets=declared_secrets,
    )

    @app.get("/health")
    async def health() -> dict[str, str]:
        return {"status": "ok"}

    @app.get("/tools")
    async def list_tools() -> dict[str, Any]:
        return tool_schema()

    @app.post("/tools/{name}")
    async def call_tool(name: str, payload: dict[str, Any]) -> dict[str, Any]:
        return await dispatch(tools, name, payload)

    @app.post("/mcp")
    async def mcp(request: MCPRequest) -> dict[str, Any]:
        if request.method == "initialize":
            return {"jsonrpc": "2.0", "id": request.id, "result": {"protocolVersion": "2024-11-05", "serverInfo": {"name": "werkbank", "version": "0.1.0"}, "capabilities": {"tools": {}}}}
        if request.method == "tools/list":
            return {"jsonrpc": "2.0", "id": request.id, "result": tool_schema()}
        if request.method == "tools/call":
            params = request.params or {}
            result = await dispatch(tools, str(params.get("name")), params.get("arguments") or {})
            return {"jsonrpc": "2.0", "id": request.id, "result": {"content": [{"type": "text", "text": json.dumps(result, separators=(",", ":"))}], "isError": False}}
        return {"jsonrpc": "2.0", "id": request.id, "error": {"code": -32601, "message": "Method not found"}}

    app.state.registry = registry
    app.state.tools = tools
    return app


async def dispatch(tools: CalendarTools, name: str, payload: dict[str, Any]) -> dict[str, Any]:
    if name == "list_calendars":
        return tools.list_calendars()
    if name == "preview_calendar_event":
        return tools.preview_calendar_event(payload)
    if name == "create_calendar_event":
        return await tools.create_calendar_event(payload)
    return {"error": {"category": "unknown_tool", "message": "Tool is not enabled."}}


def tool_schema() -> dict[str, Any]:
    return {
        "tools": [
            {"name": "list_calendars", "description": "List configured writable calendar aliases.", "inputSchema": {"type": "object", "properties": {}}},
            {
                "name": "preview_calendar_event",
                "description": "Validate and preview a calendar event before confirmation.",
                "inputSchema": {
                    "type": "object",
                    "required": ["title", "start", "end", "timezone", "calendar"],
                    "properties": {
                        "title": {"type": "string"},
                        "start": {"type": "string", "format": "date-time"},
                        "end": {"type": "string", "format": "date-time"},
                        "timezone": {"type": "string"},
                        "calendar": {"type": "string"},
                        "location": {"type": "string"},
                        "description": {"type": "string"},
                    },
                },
            },
            {
                "name": "create_calendar_event",
                "description": "Create exactly the previewed event using a confirmation token.",
                "inputSchema": {"type": "object", "required": ["confirmation_token"], "properties": {"confirmation_token": {"type": "string"}}},
            },
        ]
    }


app = build_app()
