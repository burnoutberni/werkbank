from __future__ import annotations

from pathlib import Path

import yaml

from .models import Manifest


class RegistryError(ValueError):
    pass


class ProgramRegistry:
    def __init__(self, programs_root: Path):
        self.programs_root = programs_root.resolve()
        self._manifests: dict[str, Manifest] = {}

    @property
    def manifests(self) -> dict[str, Manifest]:
        return dict(self._manifests)

    def load(self) -> None:
        self._manifests.clear()
        for manifest_path in self.programs_root.glob("*/manifest.yaml"):
            manifest = self._load_manifest(manifest_path)
            if manifest.status == "enabled":
                if manifest.name in self._manifests:
                    raise RegistryError(f"duplicate manifest name: {manifest.name}")
                self._manifests[manifest.name] = manifest

    def _load_manifest(self, manifest_path: Path) -> Manifest:
        real = manifest_path.resolve()
        if self.programs_root not in real.parents:
            raise RegistryError("manifest path escapes programs root")
        with real.open("r", encoding="utf-8") as fh:
            raw = yaml.safe_load(fh) or {}
        manifest = Manifest.model_validate(raw)
        workdir = (real.parent / manifest.working_directory).resolve()
        if real.parent not in workdir.parents and workdir != real.parent:
            raise RegistryError(f"working directory escapes program directory: {manifest.name}")
        return manifest

    def get(self, name: str) -> Manifest:
        try:
            return self._manifests[name]
        except KeyError as exc:
            raise RegistryError(f"tool is not enabled: {name}") from exc
