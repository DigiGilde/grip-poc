from __future__ import annotations

from datetime import date

from grip.mandates import insight, regulations

REGULATION = "mandaatregeling_voorbeeld"
VALID_FROM = date(2026, 1, 1)


def _example() -> regulations.RegulationVersion:
    return regulations.version(REGULATION, VALID_FROM)


def test_named_functions_are_the_values_functie_is_compared_with_in_order():
    assert insight.named_functions(_example()) == [
        "directeur-generaal",
        "directeur agentschap",
        "directeur",
        "manager organisatie-eenheid",
        "productmanager",
        "programmadirecteur",
        "afdelingshoofd",
        "teamleider",
    ]


def test_articles_give_number_and_text():
    [article] = insight.articles(_example())
    assert article.number == "1"
    assert article.text.startswith("Fictieve voorbeeldregeling")


def test_regulation_name_is_the_name_in_the_file():
    assert insight.regulation_name(_example()) == "Mandaatregeling (voorbeeld)"
