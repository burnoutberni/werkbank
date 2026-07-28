from __future__ import annotations

import os
from pathlib import Path
from typing import Any

import yaml


def load_yaml(path: str | Path) -> dict[str, Any]:
    with open(path, "r", encoding="utf-8") as fh:
        data = yaml.safe_load(fh) or {}
    if not isinstance(data, dict):
        raise ValueError(f"YAML file must contain a mapping: {path}")
    return data


def env_path(name: str, default: str) -> Path:
    return Path(os.environ.get(name, default)).resolve()


def default_timezone() -> str:
    return os.environ.get("DEFAULT_TIMEZONE", "Europe/Vienna")
