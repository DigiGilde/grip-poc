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
