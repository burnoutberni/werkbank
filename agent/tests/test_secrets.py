from __future__ import annotations

from pathlib import Path

import pytest

from werkbank.secrets import SecretBroker, SecretError


def test_tool_cannot_access_undeclared_secret(tmp_path: Path) -> None:
    (tmp_path / "caldav_private_username").write_text("user", encoding="utf-8")
    (tmp_path / "caldav_private_password").write_text("pass", encoding="utf-8")
    broker = SecretBroker(tmp_path)
    with pytest.raises(SecretError):
        broker.caldav_credential("caldav_private", declared=[])


def test_secret_values_not_in_exception(tmp_path: Path) -> None:
    broker = SecretBroker(tmp_path)
    with pytest.raises(SecretError) as exc:
        broker.caldav_credential("missing", declared=["missing"])
    assert "password" not in str(exc.value).lower()
