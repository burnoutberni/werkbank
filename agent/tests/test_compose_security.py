from __future__ import annotations

from pathlib import Path

import yaml


def test_only_werkbank_receives_caldav_secrets() -> None:
    compose = yaml.safe_load(Path("compose.yaml").read_text(encoding="utf-8"))
    services = compose["services"]
    assert "secrets" in services["werkbank"]
    assert "secrets" not in services["open-webui"]
    assert "secrets" not in services["searxng"]


def test_services_bound_to_localhost_or_internal_only() -> None:
    compose = yaml.safe_load(Path("compose.yaml").read_text(encoding="utf-8"))
    assert compose["services"]["open-webui"]["ports"][0].startswith("127.0.0.1:")
    assert compose["services"]["werkbank"]["ports"][0].startswith("127.0.0.1:")
    assert "ports" not in compose["services"]["searxng"]
