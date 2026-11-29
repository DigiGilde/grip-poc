"""Example dataset ``ezk``: the Ministerie van EZK voorbeeld.

A small directorate-general and the parent of NLDD voorbeeld. A parent has no
screen in grip yet, so this instance holds its people and the organisations,
and no assignments.

Load it with ``SEED_DATASET=ezk`` or ``just seed --dataset ezk``.
"""

from __future__ import annotations

from datetime import date

from sqlalchemy.ext.asyncio import AsyncSession

from grip.core.config import Settings
from grip.dev.datasets import chain
from grip.dev.seed import (
    DSO_PART,
    EZK_REGULATIONS,
    ExamplePerson,
    ExampleSubMandate,
    MandateSetup,
    SeedResult,
    _people,
)
from grip.models.role import BEHEERDER, HR, LEZER

OWN = "ezk"

PEOPLE: tuple[ExamplePerson, ...] = (
    ExamplePerson("babette.beheer", "Babette Beheer", None, functions=(BEHEERDER,)),
    ExamplePerson(
        "hedy.personeelszaken", "Hedy Personeelszaken", None, functions=(HR,)
    ),
    # Has no mandate in the part: digitale zaken has a head of its own.
    ExamplePerson(
        "sjoerd.staf",
        "Sjoerd Staf",
        None,
        functions=(LEZER,),
        note="secretaris-generaal",
        function_title="secretaris-generaal",
    ),
    ExamplePerson(
        "sabine.samenleving",
        "Sabine Samenleving",
        None,
        manager="sjoerd.staf",
        functions=(LEZER,),
        note=(
            "directeur-generaal Digitale Samenleving en Overheid (kwartiermaker); "
            "eigenaar van de organisatie"
        ),
        function_title="directeur-generaal",
    ),
    ExamplePerson(
        "ruud.richting",
        "Ruud Richting",
        None,
        manager="sabine.samenleving",
        functions=(LEZER,),
        note="directeur Digitale Overheid",
        function_title="directeur",
    ),
    ExamplePerson(
        "mirjam.middelen",
        "Mirjam Middelen",
        None,
        functions=(LEZER,),
        note="controller",
    ),
)

# The DG holds the mandate of the DG Digitalisering en Overheidsorganisatie of
# BZK (tijdelijk besluit, artikel 1); its sub-mandate above EUR 50.000 needs
# the consent of the secretaris-generaal (Mandaatbesluit BZK 2025, 5.9).
MANDATE = MandateSetup(
    EZK_REGULATIONS,
    DSO_PART,
    "directeur-generaal",
    sub_mandates=(
        ExampleSubMandate(
            "sabine.samenleving",
            "ruud.richting",
            "DSO-OM-2026-01",
            consent="secretaris-generaal",
        ),
    ),
    sub_mandates_from=date(2026, 2, 23),
)


async def fill(db: AsyncSession, settings: Settings) -> SeedResult:
    result = SeedResult(examples=PEOPLE)
    await _people(db, result, PEOPLE, MANDATE)
    rows = await chain.organisations(db, settings, (OWN, "nldd"), own=OWN)
    await db.flush()
    result.counts.update(people=len(PEOPLE), assignments=0, organisations=len(rows))
    return result
