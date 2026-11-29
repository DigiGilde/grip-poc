import hashlib
from datetime import date

import pytest

from grip.mandates import regulations


@pytest.mark.usefixtures("example_regulation")
def test_available_lists_the_example_regulation():
    assert "mandaatregeling_voorbeeld" in regulations.available()


@pytest.mark.usefixtures("example_regulation")
def test_version_hashes_the_file_bytes():
    found = regulations.version("mandaatregeling_voorbeeld", date(2026, 1, 1))
    path = regulations.directory_of("mandaatregeling_voorbeeld") / "2026-01-01.yaml"
    assert found.sha256 == hashlib.sha256(path.read_bytes()).hexdigest()
    assert found.valid_from == date(2026, 1, 1)


@pytest.mark.usefixtures("example_regulation")
def test_versions_ascending():
    found = regulations.versions("mandaatregeling_voorbeeld")
    assert [v.valid_from for v in found] == sorted(v.valid_from for v in found)


@pytest.mark.usefixtures("example_regulation")
def test_unknown_version_raises():
    with pytest.raises(KeyError):
        regulations.version("mandaatregeling_voorbeeld", date(1999, 1, 1))


def test_finds_a_regulation_under_its_layer(tmp_path, monkeypatch):
    folder = tmp_path / "nl" / "ministeriele_regeling" / "x"
    folder.mkdir(parents=True)
    (folder / "2025-07-01.yaml").write_text("a: 1\n", encoding="utf-8")
    monkeypatch.setattr(regulations, "REGULATIONS_DIR", tmp_path)
    assert regulations.available() == ["x"]
    assert regulations.versions("x")[0].layer == "ministeriele_regeling"
    assert regulations.directory_of("x") == folder
    assert regulations.directory_of("y") is None


def test_scenarios_are_not_versions(tmp_path, monkeypatch):
    folder = tmp_path / "nl" / "wet" / "x"
    (folder / "scenarios").mkdir(parents=True)
    (folder / "scenarios" / "a.feature").write_text("", encoding="utf-8")
    (folder / "scenarios" / "2025-01-01.yaml").write_text("a: 1\n", encoding="utf-8")
    monkeypatch.setattr(regulations, "REGULATIONS_DIR", tmp_path)
    assert regulations.available() == []
    assert regulations.versions("x") == []


def test_two_layers_with_the_same_id_is_an_error(tmp_path, monkeypatch):
    for layer in ("wet", "ministeriele_regeling"):
        folder = tmp_path / "nl" / layer / "x"
        folder.mkdir(parents=True)
        (folder / "2025-07-01.yaml").write_text("a: 1\n", encoding="utf-8")
    monkeypatch.setattr(regulations, "REGULATIONS_DIR", tmp_path)
    with pytest.raises(ValueError, match="more than one layer"):
        regulations.versions("x")


def test_regulations_dir_follows_the_setting(tmp_path, monkeypatch):
    folder = tmp_path / "nl" / "wet" / "x"
    folder.mkdir(parents=True)
    (folder / "2025-07-01.yaml").write_text("a: 1\n", encoding="utf-8")
    assert regulations.regulations_dir(str(tmp_path)) == tmp_path
    configured = regulations.regulations_dir(str(tmp_path))
    monkeypatch.setattr(regulations, "REGULATIONS_DIR", configured)
    assert regulations.available() == ["x"]


def test_default_is_regels_in_the_repo_root():
    assert regulations.REGULATIONS_DIR.name == "regels"
    assert (regulations.REGULATIONS_DIR.parent / "backend").is_dir()
