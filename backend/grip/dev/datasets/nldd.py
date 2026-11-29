"""Example dataset ``nldd``: NLDD voorbeeld.

The Nederlandse Digitale Dienst, a service of the Ministerie van EZK voorbeeld
and the client of two of its own projects at DigiGilde voorbeeld: Fundament
and RegelRecht. NLDD is no contractor: no rate card, no staffing, no quotes of
its own. It holds the assignments it gave, on the quotes it signed; DigiGilde
holds the other half in the default dataset (``grip.dev.datasets.chain``).

Load it with ``SEED_DATASET=nldd`` or ``just seed --dataset nldd``.
"""

from __future__ import annotations

from datetime import date

from sqlalchemy.ext.asyncio import AsyncSession

from grip.core.config import Settings
from grip.dev.datasets import chain
from grip.dev.seed import (
    DSO_PART,
    EZK_REGULATIONS,
    RATES,
    SCALES,
    ExamplePerson,
    ExampleSubMandate,
    MandateSetup,
    SeedResult,
    _people,
)
from grip.models.role import AANVRAGER, BEHEERDER, HR, LEZER, TEKENBEVOEGDE

OWN = "nldd"

PEOPLE: tuple[ExamplePerson, ...] = (
    ExamplePerson("boris.beheer", "Boris Beheer", None, functions=(BEHEERDER,)),
    ExamplePerson(
        "hedy.personeelszaken", "Hedy Personeelszaken", None, functions=(HR,)
    ),
    ExamplePerson(
        "nina.directie",
        "Nina Directie",
        None,
        functions=(LEZER,),
        note=(
            "directeur-generaal Digitale Samenleving en Overheid; "
            "eigenaar van de organisatie"
        ),
        function_title="directeur-generaal",
    ),
    ExamplePerson(
        "daphne.dienst",
        "Daphne Dienst",
        None,
        manager="nina.directie",
        functions=(TEKENBEVOEGDE, LEZER),
        note="directeur NLDD",
        function_title="directeur",
    ),
    ExamplePerson(
        "hanna.hoofd",
        "Hanna Hoofd",
        None,
        manager="daphne.dienst",
        functions=(LEZER,),
        note="hoofd platformen",
        function_title="afdelingshoofd",
    ),
    ExamplePerson(
        "floor.fundament",
        "Floor Fundament",
        None,
        functions=(AANVRAGER,),
        note="trajectleider Fundament",
    ),
    ExamplePerson(
        "romy.recht",
        "Romy Recht",
        None,
        functions=(AANVRAGER,),
        note="trajectleider RegelRecht",
    ),
)

OWNERS = {"fundament": "floor.fundament", "regelrecht": "romy.recht"}

# As at EZK: the DG gives the directeur of NLDD a sub-mandate with consent of
# the secretaris-generaal, and lets him pass it on to a direct report
# (Mandaatbesluit BZK 2025, 5.8 lid 5).
MANDATE = MandateSetup(
    EZK_REGULATIONS,
    DSO_PART,
    "directeur-generaal",
    sub_mandates=(
        ExampleSubMandate(
            "nina.directie",
            "daphne.dienst",
            "DSO-OM-2026-02",
            may_pass_on=True,
            consent="secretaris-generaal",
        ),
        ExampleSubMandate("daphne.dienst", "hanna.hoofd", "NLDD-OM-2026-01"),
    ),
    sub_mandates_from=date(2026, 2, 23),
)


async def fill(db: AsyncSession, settings: Settings) -> SeedResult:
    result = SeedResult(examples=PEOPLE)
    await _people(db, result, PEOPLE, MANDATE)
    rows = await chain.organisations(db, settings, ("ezk", OWN, "digigilde"), own=OWN)
    book = chain.rate_book(RATES, SCALES)
    for key, owner in OWNERS.items():
        given = await chain.as_client(
            db,
            settings,
            chain.SHARED[key],
            own=rows[OWN],
            contractor=rows["digigilde"],
            owner=result.people[owner],
            signer=result.people["daphne.dienst"],
            signer_function="Directeur NLDD (fictief)",
            book=book,
        )
        result.assignments[key] = given
        result.relate(owner, f"eigenaar van {given.name}")
    await db.flush()
    result.counts.update(
        people=len(PEOPLE),
        assignments=len(result.assignments),
        organisations=len(rows),
    )
    return result
