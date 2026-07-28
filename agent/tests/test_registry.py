from __future__ import annotations

from pathlib import Path

import pytest

from werkbank.registry import ProgramRegistry, RegistryError


def write(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


def test_registry_loads_only_enabled(tmp_path: Path) -> None:
    write(tmp_path / "a" / "manifest.yaml", """
name: a
version: 1
status: enabled
description: A
risk: low
confirmation: never
timeout_seconds: 5
working_directory: .
permissions: {}
arguments: {}
""")
    write(tmp_path / "b" / "manifest.yaml", """
name: b
version: 1
status: disabled
description: B
risk: low
confirmation: never
timeout_seconds: 5
working_directory: .
permissions: {}
arguments: {}
""")
    registry = ProgramRegistry(tmp_path)
    registry.load()
    assert list(registry.manifests) == ["a"]


def test_registry_rejects_workdir_traversal(tmp_path: Path) -> None:
    write(tmp_path / "evil" / "manifest.yaml", """
name: evil
version: 1
status: enabled
description: Evil
risk: high
confirmation: always
timeout_seconds: 5
working_directory: ../outside
permissions: {}
arguments: {}
""")
    registry = ProgramRegistry(tmp_path)
    with pytest.raises(RegistryError):
        registry.load()
