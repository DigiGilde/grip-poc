import hashlib
from datetime import date

import pytest

from grip.mandates import regulations


def test_available_lists_the_example_regulation():
    assert "mandaatregeling_voorbeeld" in regulations.available()


def test_version_hashes_the_file_bytes():
    found = regulations.version("mandaatregeling_voorbeeld", date(2026, 1, 1))
    path = regulations.REGULATIONS_DIR / "mandaatregeling_voorbeeld" / "2026-01-01.yaml"
    assert found.sha256 == hashlib.sha256(path.read_bytes()).hexdigest()
    assert found.valid_from == date(2026, 1, 1)


def test_versions_ascending():
    found = regulations.versions("mandaatregeling_voorbeeld")
    assert [v.valid_from for v in found] == sorted(v.valid_from for v in found)


def test_unknown_version_raises():
    with pytest.raises(KeyError):
        regulations.version("mandaatregeling_voorbeeld", date(1999, 1, 1))
