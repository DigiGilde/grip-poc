import tomllib
from pathlib import Path

BACKEND = Path(__file__).resolve().parents[2]
ENGINE = BACKEND / "regels" / "engine.toml"


def test_engine_pin_is_one_commit():
    commit = tomllib.loads(ENGINE.read_text())["commit"]
    assert len(commit) == 40

    dockerfile = (BACKEND / "Dockerfile").read_text().splitlines()
    assert f"ARG REGELRECHT_COMMIT={commit}" in dockerfile
    assert sum(line.startswith("ARG REGELRECHT_COMMIT=") for line in dockerfile) == 1

    ci = (BACKEND.parent / ".github" / "workflows" / "ci.yml").read_text()
    assert "backend/regels/engine.toml" in ci
