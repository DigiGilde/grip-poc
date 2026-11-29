"""Example dataset ``gdi``: GDI voorbeeld.

After the Programmeringsraad GDI: it approves the programme MOZa and leaves
the commissioning to the Ministerie van BZK voorbeeld. Grip has no concept of
an approved programme, so the approval is what grip does know: an assignment
from GDI to BZK, on a quote BZK issued and the chair signed. BZK holds the
other half in its own dataset (``grip.dev.datasets.chain``).

Load it with ``SEED_DATASET=gdi`` or ``just seed --dataset gdi``.
"""

from __future__ import annotations

from sqlalchemy.ext.asyncio import AsyncSession

from grip.core.config import Settings
from grip.dev.datasets import chain
from grip.dev.seed import (
    BZK_CORE_PART,
    BZK_REGULATIONS,
    RATES,
    SCALES,
    ExamplePerson,
    ExampleSubMandate,
    MandateSetup,
    SeedResult,
    _people,
)
from grip.models.role import AANVRAGER, BEHEERDER, HR, LEZER, TEKENBEVOEGDE

OWN = "gdi"

PEOPLE: tuple[ExamplePerson, ...] = (
    ExamplePerson("britt.beheer", "Britt Beheer", None, functions=(BEHEERDER,)),
    ExamplePerson(
        "hedy.personeelszaken", "Hedy Personeelszaken", None, functions=(HR,)
    ),
    ExamplePerson(
        "gijs.generaal",
        "Gijs Generaal",
        None,
        functions=(LEZER,),
        note="secretaris-generaal; eigenaar van de organisatie",
        function_title="secretaris-generaal",
    ),
    ExamplePerson(
        "petra.programmering",
        "Petra Programmering",
        None,
        functions=(TEKENBEVOEGDE, LEZER),
        note="programmadirecteur; voorzitter van de Programmeringsraad GDI voorbeeld",
        function_title="directeur",
    ),
    ExamplePerson(
        "stef.stelsel",
        "Stef Stelsel",
        None,
        manager="petra.programmering",
        functions=(AANVRAGER,),
        note="programmamanager; secretaris van de Programmeringsraad GDI voorbeeld",
        function_title="programmamanager",
    ),
)

# Up to EUR 50.000, so without consent of the directeur-generaal (7.8, derde
# lid).
MANDATE = MandateSetup(
    BZK_REGULATIONS,
    BZK_CORE_PART,
    "secretaris-generaal",
    sub_mandates=(
        ExampleSubMandate("petra.programmering", "stef.stelsel", "GDI-OM-2025-01"),
    ),
)


async def fill(db: AsyncSession, settings: Settings) -> SeedResult:
    result = SeedResult(examples=PEOPLE)
    await _people(db, result, PEOPLE, MANDATE)
    rows = await chain.organisations(db, settings, (OWN, "ministerie"), own=OWN)
    delegation = await chain.as_client(
        db,
        settings,
        chain.SHARED["delegation"],
        own=rows[OWN],
        contractor=rows["ministerie"],
        owner=result.people["stef.stelsel"],
        signer=result.people["petra.programmering"],
        signer_function="Voorzitter Programmeringsraad GDI (fictief)",
        book=chain.rate_book(RATES, SCALES),
    )
    result.relate("stef.stelsel", f"eigenaar van {delegation.name}")
    await db.flush()
    result.assignments = {"delegation": delegation}
    result.counts.update(people=len(PEOPLE), assignments=1, organisations=len(rows))
    return result
