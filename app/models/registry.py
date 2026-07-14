"""Thread-safe in-memory model-version registry."""

from __future__ import annotations

from dataclasses import dataclass
from threading import RLock


@dataclass(frozen=True)
class ModelVersion:
    name: str
    version: str
    stage: str
    artifact_uri: str | None = None


class InMemoryModelRegistry:
    def __init__(self) -> None:
        self._versions: list[ModelVersion] = []
        self._lock = RLock()

    def register(self, version: ModelVersion) -> None:
        with self._lock:
            if any(
                existing.name == version.name and existing.version == version.version
                for existing in self._versions
            ):
                raise ValueError("model name and version must be unique")
            self._versions.append(version)

    def latest(self, name: str) -> ModelVersion | None:
        with self._lock:
            matches = [version for version in self._versions if version.name == name]
            return matches[-1] if matches else None
