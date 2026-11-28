"""Mandate regulations as dated RegelRecht YAML files under ``backend/regels``."""

from __future__ import annotations

import hashlib
from dataclasses import dataclass
from datetime import date
from pathlib import Path

REGULATIONS_DIR = Path(__file__).resolve().parents[2] / "regels"


@dataclass(frozen=True)
class RegulationVersion:
    regulation_id: str
    valid_from: date
    yaml: str
    sha256: str


def _files(regulation_id: str) -> list[Path]:
    return sorted((REGULATIONS_DIR / regulation_id).glob("*.yaml"))


def available() -> list[str]:
    if not REGULATIONS_DIR.is_dir():
        return []
    return sorted(
        folder.name
        for folder in REGULATIONS_DIR.iterdir()
        if folder.is_dir() and _files(folder.name)
    )


def versions(regulation_id: str) -> list[RegulationVersion]:
    found = []
    for path in _files(regulation_id):
        raw = path.read_bytes()
        found.append(
            RegulationVersion(
                regulation_id=regulation_id,
                valid_from=date.fromisoformat(path.stem),
                yaml=raw.decode("utf-8"),
                sha256=hashlib.sha256(raw).hexdigest(),
            )
        )
    return sorted(found, key=lambda v: v.valid_from)


def version(regulation_id: str, valid_from: date) -> RegulationVersion:
    for candidate in versions(regulation_id):
        if candidate.valid_from == valid_from:
            return candidate
    raise KeyError(f"{regulation_id} has no version of {valid_from}")
