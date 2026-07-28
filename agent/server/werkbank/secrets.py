from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path


class SecretError(PermissionError):
    pass


@dataclass(frozen=True)
class Credential:
    username: str
    password: str


class SecretBroker:
    def __init__(self, root: Path = Path("/run/secrets")):
        self.root = root

    def caldav_credential(self, secret_name: str, declared: list[str]) -> Credential:
        if secret_name not in declared:
            raise SecretError("tool attempted to access undeclared secret")
        username = self._read(f"{secret_name}_username")
        password = self._read(f"{secret_name}_password")
        return Credential(username=username, password=password)

    def _read(self, name: str) -> str:
        path = (self.root / name).resolve()
        if self.root.resolve() not in path.parents:
            raise SecretError("secret path escapes secret root")
        try:
            return path.read_text(encoding="utf-8").strip()
        except FileNotFoundError as exc:
            raise SecretError(f"missing secret: {name}") from exc
