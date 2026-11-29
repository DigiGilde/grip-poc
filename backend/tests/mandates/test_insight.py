from __future__ import annotations

from datetime import date

import pytest

from grip.mandates import insight, regulations

pytestmark = pytest.mark.usefixtures("example_regulation")
REGULATION = "mandaatregeling_voorbeeld"
VALID_FROM = date(2026, 1, 1)


def _example() -> regulations.RegulationVersion:
    return regulations.version(REGULATION, VALID_FROM)


def test_articles_give_number_and_text():
    [article] = insight.articles(_example())
    assert article.number == "1"
    assert article.text.startswith("Fictieve voorbeeldregeling")


def test_regulation_name_is_the_name_in_the_file():
    assert insight.regulation_name(_example()) == "Mandaatregeling (voorbeeld)"


def test_sources_name_the_amendments_the_newest_version_takes_in():
    found = insight.sources(["besluit_mandaat_volmacht_machtiging_ezk"])
    assert {source.regulation for source in found} == {
        "Besluit mandaat, volmacht en machtiging EZK 2026"
    }
    assert [source.label for source in found] == [
        "Staatscourant 2025, 40897",
        "Wijziging in Staatscourant 2026, 11188",
        "Wijziging in Staatscourant 2026, 24094",
        "wetten.overheid.nl (BWBR0052019)",
    ]
    assert found[1].url == (
        "https://zoek.officielebekendmakingen.nl/stcrt-2026-11188.html"
    )
    assert found[0].title == (
        "Besluit mandaat, volmacht en machtiging EZK 2026, Staatscourant 2025, 40897"
    )
