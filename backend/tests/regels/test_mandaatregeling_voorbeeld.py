from datetime import date

import pytest

from grip.integrations.regelrecht import evaluate
from grip.mandates import regulations

pytestmark = pytest.mark.needs_regelrecht

REGULATION = "mandaatregeling_voorbeeld"
OUTPUTS = ["maximum", "mandaat_dekt", "mag_vaststellen"]


def run(functie, handeling, bedrag):
    law = regulations.version(REGULATION, date(2026, 1, 1))
    result = evaluate(
        law.yaml,
        OUTPUTS,
        {"functie": functie, "handeling": handeling, "bedrag": bedrag},
        date(2026, 6, 1),
    )
    return result.outputs


@pytest.mark.parametrize(
    ("functie", "handeling", "bedrag", "maximum", "dekt"),
    [
        ("afdelingshoofd", "offerte_aanvaarden", 3_000_000, 3_000_000, True),
        ("afdelingshoofd", "offerte_aanvaarden", 3_000_001, 3_000_000, False),
        ("teamleider", "offerte_aanvaarden", 1_500_000, 1_500_000, True),
        ("onbekend", "offerte_aanvaarden", 1, 0, False),
        ("directeur", "iets_anders", 1, 0, False),
    ],
)
def test_mandate_covers(functie, handeling, bedrag, maximum, dekt):
    outputs = run(functie, handeling, bedrag)
    assert outputs["maximum"] == maximum
    assert outputs["mandaat_dekt"] is dekt


# Every function of article 1, with its maximum in cents and whether it adopts.
FUNCTIONS = [
    ("directeur-generaal", 1_000_000_000, True),
    ("directeur agentschap", 500_000_000, True),
    ("directeur", 200_000_000, False),
    ("manager organisatie-eenheid", 50_000_000, False),
    ("productmanager", 14_500_000, False),
    ("programmadirecteur", 5_000_000, False),
    ("afdelingshoofd", 3_000_000, False),
    ("teamleider", 1_500_000, False),
]


@pytest.mark.parametrize(("functie", "maximum", "adopts"), FUNCTIONS)
def test_every_function_at_its_boundary(functie, maximum, adopts):
    at = run(functie, "offerte_aanvaarden", maximum)
    assert at["maximum"] == maximum
    assert at["mandaat_dekt"] is True
    assert run(functie, "offerte_aanvaarden", maximum + 1)["mandaat_dekt"] is False
    assert at["mag_vaststellen"] is adopts


def test_mag_vaststellen():
    assert (
        run("directeur agentschap", "offerte_aanvaarden", 1)["mag_vaststellen"] is True
    )
    assert run("directeur", "offerte_aanvaarden", 1)["mag_vaststellen"] is False
    assert run("onbekend", "offerte_aanvaarden", 1)["mag_vaststellen"] is False
