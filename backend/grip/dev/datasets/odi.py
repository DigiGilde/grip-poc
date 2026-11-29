"""Example dataset ``odi``: ODI voorbeeld.

The agentschap and contract party of the programme: the Ministerie van BZK
voorbeeld gives ODI the execution of MOZa, and ODI has it done by DigiGilde
voorbeeld, a brand of ODI and its child instance. How that runs through grip
is a later step; here ODI holds the assignment it received, with a fixed
amount, and no rate card. BZK holds the other half in its own dataset
(``grip.dev.datasets.chain``).

BZK is the owner of ODI (ADR 0066). So that its overview has something to
show, ODI also holds work for other clients, on paper: for the Ministerie
van EZK voorbeeld and for a foundation that is not in the register of
government organisations, done by ODI itself or by one of two brands
without a grip of their own. One brand stays below the small-group
threshold, so its amounts are hidden and the smallest other brand goes
along.

Load it with ``SEED_DATASET=odi`` or ``just seed --dataset odi``.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date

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
    _accept_by_pdf,
    _at,
    _people,
)
from grip.models.organisation import Organisation
from grip.models.person import Person
from grip.models.role import BEHEERDER, HR, LEZER
from grip.services import assignments, quotes

OWN = "odi"

# Units of ODI without a grip of their own: the TOOI URI of ODI and a key.
BRANDS = {
    "rijksconsultants": "Rijksconsultants voorbeeld",
    "intercoach": "Intercoach voorbeeld",
}
FOUNDATION = "Stichting Publieke Waarde voorbeeld"


@dataclass(frozen=True)
class Work:
    """An assignment of another client, agreed on paper."""

    name: str
    client: str
    contractor: str
    amount_cents: int
    issued: date
    # None: the quote is out and not yet accepted.
    accepted: date | None
    # The assignment runs the whole year.
    year: int = 2026


WORK: tuple[Work, ...] = (
    Work(
        "Inrichting dienstverlening EZK voorbeeld 2026",
        "ezk",
        OWN,
        12_000_000,
        date(2026, 1, 12),
        date(2026, 2, 2),
    ),
    Work(
        "Advies datastrategie EZK voorbeeld 2026",
        "ezk",
        OWN,
        6_500_000,
        date(2026, 2, 9),
        date(2026, 3, 2),
    ),
    Work(
        "Ondersteuning aanbesteding EZK voorbeeld 2026",
        "ezk",
        OWN,
        4_800_000,
        date(2026, 3, 9),
        date(2026, 4, 1),
    ),
    Work(
        "Verandertraject EZK voorbeeld 2026",
        "ezk",
        "rijksconsultants",
        9_000_000,
        date(2026, 1, 19),
        date(2026, 2, 9),
    ),
    Work(
        "Organisatieadvies EZK voorbeeld 2026",
        "ezk",
        "rijksconsultants",
        5_500_000,
        date(2026, 2, 16),
        date(2026, 3, 9),
    ),
    Work(
        "Interimmanagement EZK voorbeeld 2026",
        "ezk",
        "rijksconsultants",
        14_000_000,
        date(2026, 4, 6),
        date(2026, 4, 27),
    ),
    Work(
        "Strategisch advies Publieke Waarde voorbeeld 2026",
        "foundation",
        "rijksconsultants",
        3_000_000,
        date(2026, 5, 4),
        date(2026, 5, 25),
    ),
    Work(
        "Verkenning governance Publieke Waarde voorbeeld 2027",
        "foundation",
        "rijksconsultants",
        2_500_000,
        date(2026, 10, 5),
        None,
        year=2027,
    ),
    Work(
        "Coachingstraject Publieke Waarde voorbeeld 2026",
        "foundation",
        "intercoach",
        1_800_000,
        date(2026, 3, 2),
        date(2026, 3, 23),
    ),
)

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
        db, settings, (OWN, "digigilde", "ministerie", "ezk"), own=OWN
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
    parties = await _parties(db, rows)
    for work in WORK:
        await _on_paper(db, work, parties, owner=dilara)
        result.relate("dilara.digitaal", f"eigenaar van {work.name}")
    await db.flush()
    result.assignments = {"execution": execution}
    result.counts.update(
        people=len(PEOPLE),
        assignments=1 + len(WORK),
        organisations=len(rows) + len(BRANDS) + 1,
    )
    return result


async def _parties(
    db: AsyncSession, rows: dict[str, Organisation]
) -> dict[str, Organisation]:
    """The clients and contractors of ``WORK``, by their key there."""
    odi = rows[OWN]
    parties = {OWN: odi, "ezk": rows["ezk"]}
    for key, name in BRANDS.items():
        parties[key] = await assignments.upsert_organisation(
            db, name=name, tooi_uri=odi.tooi_uri, unit_key=key, parent_id=odi.id
        )
    parties["foundation"] = await assignments.upsert_organisation(db, name=FOUNDATION)
    return parties


async def _on_paper(
    db: AsyncSession,
    work: Work,
    parties: dict[str, Organisation],
    *,
    owner: Person,
) -> None:
    client = parties[work.client]
    year = work.year
    assignment = await assignments.create_assignment(
        db,
        name=work.name,
        kind="external",
        client_organisation_id=client.id,
        contractor_organisation_id=parties[work.contractor].id,
        client_contact=f"Contactpersoon {client.name}",
        start_date=date(year, 1, 1),
        end_date=date(year, 12, 31),
        notes="Fictieve opdracht, op papier overeengekomen.",
        actor=owner,
    )
    await assignments.add_budget_line(
        db,
        assignment.id,
        description=work.name,
        kind="fixed",
        amount_cents=work.amount_cents,
        year=year,
        actor=owner,
    )
    quote = await quotes.issue_quote(
        db, assignment.id, actor=owner, issued_at=_at(work.issued)
    )
    if work.accepted is None:
        return
    await _accept_by_pdf(
        db,
        quote,
        {"name": client.name, "tooi_uri": client.tooi_uri},
        f"Opdrachtgever {client.name}",
        work.accepted,
        owner,
    )
    await assignments.transition(db, assignment.id, "in_progress", actor=owner)
