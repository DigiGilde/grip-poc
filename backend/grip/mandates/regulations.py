"""Mandate regulations: dated RegelRecht YAML files in the regels folder."""

from __future__ import annotations

import hashlib
from dataclasses import dataclass
from datetime import date
from pathlib import Path

from grip.core.config import get_settings


def regulations_dir(configured: str) -> Path:
    if configured:
        return Path(configured)
    return Path(__file__).resolve().parents[3] / "regels"


REGULATIONS_DIR = regulations_dir(get_settings().REGULATIONS_DIR)


@dataclass(frozen=True)
class RegulationVersion:
    regulation_id: str
    layer: str
    valid_from: date
    yaml: str
    sha256: str


def _directories() -> dict[str, list[tuple[str, Path]]]:
    found: dict[str, list[tuple[str, Path]]] = {}
    root = REGULATIONS_DIR / "nl"
    if not root.is_dir():
        return found
    for layer in sorted(root.iterdir()):
        if not layer.is_dir():
            continue
        for folder in sorted(layer.iterdir()):
            if folder.is_dir() and any(folder.glob("*.yaml")):
                found.setdefault(folder.name, []).append((layer.name, folder))
    return found


def _location(regulation_id: str) -> tuple[str, Path] | None:
    places = _directories().get(regulation_id, [])
    if len(places) > 1:
        layers = ", ".join(layer for layer, _ in places)
        raise ValueError(f"{regulation_id} exists in more than one layer: {layers}")
    return places[0] if places else None


def directory_of(regulation_id: str) -> Path | None:
    place = _location(regulation_id)
    return place[1] if place else None


def available() -> list[str]:
    return sorted(_directories())


def versions(regulation_id: str) -> list[RegulationVersion]:
    place = _location(regulation_id)
    if place is None:
        return []
    layer, folder = place
    found = []
    for path in sorted(folder.glob("*.yaml")):
        raw = path.read_bytes()
        found.append(
            RegulationVersion(
                regulation_id=regulation_id,
                layer=layer,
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
