"""Example dataset ``odi``: ODI voorbeeld.

The agentschap and contract party of the programme: the Ministerie van BZK
voorbeeld gives ODI the execution of MOZa, and ODI has it done by DigiGilde
voorbeeld, a brand of ODI and its child instance. How that runs through grip
is a later step; here ODI holds the assignment it received, with a fixed
amount, and no rate card. BZK holds the other half in its own dataset
(``grip.dev.datasets.chain``).

Load it with ``SEED_DATASET=odi`` or ``just seed --dataset odi``.
"""

from __future__ import annotations

from sqlalchemy.ext.asyncio import AsyncSession

from grip.core.config import Settings
from grip.dev.datasets import chain
from grip.dev.seed import (
    BZK_REGULATIONS,
    ODI_PART,
    ExamplePerson,
    ExampleSubMandate,
    MandateSetup,
    SeedResult,
    _people,
)
from grip.models.role import BEHEERDER, HR, LEZER

OWN = "odi"

PEOPLE: tuple[ExamplePerson, ...] = (
    ExamplePerson("benno.beheer", "Benno Beheer", None, functions=(BEHEERDER,)),
    ExamplePerson(
        "hedy.personeelszaken", "Hedy Personeelszaken", None, functions=(HR,)
    ),
    ExamplePerson(
        "arjan.agentschap",
        "Arjan Agentschap",
        None,
        functions=(LEZER,),
        note="algemeen directeur; eigenaar van de organisatie",
        function_title="directeur",
    ),
    ExamplePerson(
        "dilara.digitaal",
        "Dilara Digitaal",
        None,
        manager="arjan.agentschap",
        functions=(LEZER,),
        note="directeur digitalisering",
        function_title="manager organisatie-eenheid",
    ),
    ExamplePerson(
        "bas.bedrijfsvoering",
        "Bas Bedrijfsvoering",
        None,
        manager="arjan.agentschap",
        functions=(LEZER,),
        note="directeur bedrijfsvoering",
        function_title="manager organisatie-eenheid",
    ),
    ExamplePerson(
        "aafke.afdeling",
        "Aafke Afdeling",
        None,
        manager="bas.bedrijfsvoering",
        functions=(LEZER,),
        note="hoofd inkoop",
        function_title="afdelingshoofd",
    ),
    ExamplePerson(
        "teun.team",
        "Teun Team",
        None,
        manager="dilara.digitaal",
        functions=(LEZER,),
        note="teamleider platformen",
        function_title="teamleider",
    ),
    ExamplePerson(
        "bo.begroting", "Bo Begroting", None, functions=(LEZER,), note="controller"
    ),
)

# The directeur gives the two managers a sub-mandate; the one above EUR 50.000
# with consent of the directeur-generaal (7.8, eerste en derde lid). Their
# sub-mandates one link further need the consent of the directeur (7.8,
# tweede lid).
MANDATE = MandateSetup(
    BZK_REGULATIONS,
    ODI_PART,
    "directeur",
    sub_mandates=(
        ExampleSubMandate(
            "arjan.agentschap",
            "dilara.digitaal",
            "ODI-OM-2025-01",
            may_pass_on=True,
            consent="directeur-generaal",
        ),
        ExampleSubMandate(
            "arjan.agentschap",
            "bas.bedrijfsvoering",
            "ODI-OM-2025-02",
            maximum_cents=5_000_000,
            may_pass_on=True,
        ),
        ExampleSubMandate(
            "bas.bedrijfsvoering",
            "aafke.afdeling",
            "ODI-OM-2025-04",
            consent="directeur",
        ),
        ExampleSubMandate(
            "dilara.digitaal",
            "teun.team",
            "ODI-OM-2025-05",
            consent="directeur",
        ),
    ),
)


async def fill(db: AsyncSession, settings: Settings) -> SeedResult:
    result = SeedResult(examples=PEOPLE)
    beheerder = await _people(db, result, PEOPLE, MANDATE)
    rows = await chain.organisations(
        db, settings, (OWN, "digigilde", "ministerie"), own=OWN
    )
    dilara = result.people["dilara.digitaal"]
    execution, _lines = await chain.as_contractor(
        db,
        settings,
        chain.SHARED["execution"],
        own=rows[OWN],
        client=rows["ministerie"],
        owner=dilara,
        manager=None,
        actor=beheerder,
    )
    result.relate("dilara.digitaal", f"eigenaar van {execution.name}")
    await db.flush()
    result.assignments = {"execution": execution}
    result.counts.update(people=len(PEOPLE), assignments=1, organisations=len(rows))
    return result
