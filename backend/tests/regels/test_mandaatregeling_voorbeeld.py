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


def test_mag_vaststellen():
    assert (
        run("directeur agentschap", "offerte_aanvaarden", 1)["mag_vaststellen"] is True
    )
    assert run("directeur", "offerte_aanvaarden", 1)["mag_vaststellen"] is False
