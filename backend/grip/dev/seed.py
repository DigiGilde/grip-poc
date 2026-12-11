"""Fictional example data for a local development instance.

Run from ``backend/``::

    uv run python -m grip.dev.seed            # fill an empty database
    uv run python -m grip.dev.seed --reset    # empty the database first
    uv run python -m grip.dev.seed --dataset programma

or ``just seed`` and ``just seed --reset`` from the repo root.

This module holds the default dataset, ``voorbeeld``. Another dataset is a
module in ``grip.dev.datasets``, chosen with ``SEED_DATASET`` or
``--dataset``; an example instance loads the one ``SEED_DATASET`` names.

Everything is invented and meant to look invented: the assignments carry the
names of the domain description (Opdracht Alfa 2026 and so on), people have
a surname that says what they are for, organisations and email addresses use
the reserved ``.example`` domain, and the amounts follow the worked examples
(category D bills 18,000 per month in 2026).

The data goes in through the service layer, so it is valid by construction
and the audit log is filled. Two things have no service yet and are written
directly, each with an audit row: creating a person and granting a function.

Acting as an example person
---------------------------
Local development has no identity provider (``DEV_NO_AUTH=1``). Every request
then runs as the first active beheerder, unless the browser sends the cookie
``grip_dev_person`` with the id of a person. The seed prints the ids. In the
browser console, on the frontend origin::

    document.cookie = "grip_dev_person=<id>; path=/"

and reload. Remove the cookie to be the beheerder again::

    document.cookie = "grip_dev_person=; path=/; max-age=0"

With curl: ``curl -b grip_dev_person=<id> http://localhost:8010/api/auth/status``.

The seed refuses to run when the database already holds assignments (pass
``reset=True`` or ``--reset`` to empty it first) and when the settings do not
describe a local development instance.
"""

from __future__ import annotations

import argparse
import asyncio
import importlib
from collections.abc import Awaitable, Callable
from dataclasses import dataclass, field
from datetime import UTC, date, datetime, timedelta
from decimal import Decimal
from typing import Any
from uuid import UUID

from sqlalchemy import func, select, text
from sqlalchemy.ext.asyncio import AsyncSession

from grip.calc import Month
from grip.core import clock
from grip.core.audit import CREATE, DELETE, UPDATE, record_audit
from grip.core.bootstrap import (
    DEV_BEHEERDER_EMAIL,
    DEV_BEHEERDER_NAME,
    ensure_beheerder,
)
from grip.core.config import Settings, get_settings
from grip.core.database import Base
from grip.dev import corpus_standin, datasets
from grip.dev.datasets import chain
from grip.federation.contract_loader import SERVICE_CORPUS_CONTEXT
from grip.federation.models import PEER_ROLE_CORPUS, Peer
from grip.integrations import regelrecht
from grip.mandates import grants, regulations, sub_mandates
from grip.mandates import owner as mandate_owner
from grip.mandates import service as mandates
from grip.mandates.sub_mandates import Consent
from grip.models.assignment import Allocation, Assignment, BudgetLine
from grip.models.cost import CostItem
from grip.models.organisation import Organisation
from grip.models.person import Person
from grip.models.purchase_invoice import PurchaseInvoice
from grip.models.quote import Quote
from grip.models.role import (
    AANVRAGER,
    ADMINISTRATIE,
    BEHEERDER,
    HR,
    LEZER,
    OFFERTEGOEDKEURDER,
    PLANNER,
    TEKENBEVOEGDE,
    PersonRole,
)
from grip.services import (
    absences,
    assignments,
    costs,
    function_titles,
    month_close,
    purchase_invoices,
    quotes,
    rates,
)
from grip.services.purchase_invoices import UploadedDocument
from grip.services.vacancies import service as vacancies

EMAIL_DOMAIN = "voorbeeld.example"
# Example organisations carry an identifier in the shape the contract asks
# for (a TOOI URI), with codes that no real organisation has.
EXAMPLE_TOOI = "https://identifier.overheid.nl/tooi/id"

# Monthly rate per FTE in cents. Category D in 2026 is the worked example.
RATES: dict[int, dict[str, int]] = {
    2025: {"A": 1000000, "B": 1200000, "C": 1450000, "D": 1750000, "E": 2050000},
    2026: {"A": 1050000, "B": 1250000, "C": 1500000, "D": 1800000, "E": 2150000},
    2027: {"A": 1102500, "B": 1312500, "C": 1575000, "D": 1890000, "E": 2257500},
}
# Every category covers two scales.
SCALES: dict[int, str] = {
    8: "A",
    9: "A",
    10: "B",
    11: "B",
    12: "C",
    13: "C",
    14: "D",
    15: "D",
    16: "E",
    17: "E",
}
DRAFT_YEAR = 2028
DEFAULT_DATASET = "voorbeeld"

# The mandate decrees (regels/ at the repo root), the decree first and then the
# regulations it refers to, as the setting mandate.regulations takes them.
BZK_REGULATIONS = ("mandaatbesluit_bzk_2025",)
EZK_REGULATIONS = (
    "besluit_mandaat_volmacht_machtiging_ezk",
    "ondermandaatbesluit_dg_economie_en_digitalisering_2026",
    "tijdelijk_besluit_digitale_zaken_ezk_2026",
    "mandaatbesluit_bzk_2025",
)
ODI_PART = "ODI"
BZK_CORE_PART = "BZK Kerndepartement en ABD"
DSO_PART = "DG Digitale Samenleving en Overheid"


@dataclass(frozen=True)
class ExamplePerson:
    key: str
    name: str
    # None for someone who is in grip for a client-side right only: such a
    # person is not staffed and has no rate.
    scale: int | None
    manager: str | None = None
    functions: tuple[str, ...] = ()
    target_pct: int | None = None
    note: str = ""
    # Held from 2025-01-01. The owner records a title with mandate from the
    # decree, the HR person of the same instance every other one.
    function_title: str | None = None

    @property
    def email(self) -> str:
        return f"{self.key}@{EMAIL_DOMAIN}"


@dataclass(frozen=True)
class ExampleSubMandate:
    giver: str
    receiver: str
    reference: str
    # None: the receiver's row in the decree's annex is the limit.
    maximum_cents: int | None = None
    may_pass_on: bool = False
    # The function that consented, where the decree asks for consent.
    consent: str | None = None


@dataclass(frozen=True)
class MandateSetup:
    """What the platform sets up for an example instance (`just
    mandaat-inrichten`), and the sub-mandates of its people."""

    regulations: tuple[str, ...]
    organisation_part: str
    head_function: str
    sub_mandates: tuple[ExampleSubMandate, ...] = ()
    sub_mandates_from: date = date(2025, 7, 1)


# DigiGilde is a brand of ODI: the directeur of ODI heads it in the decree.
MANDATE = MandateSetup(
    BZK_REGULATIONS,
    ODI_PART,
    "directeur",
    sub_mandates=(
        ExampleSubMandate(
            "arjan.agentschap",
            "dana.directie",
            "ODI-OM-2025-03",
            may_pass_on=True,
            consent="directeur-generaal",
        ),
    ),
)


PEOPLE: tuple[ExamplePerson, ...] = (
    ExamplePerson("bente.beheer", "Bente Beheer", 13, functions=(BEHEERDER,)),
    ExamplePerson(
        "hedy.personeelszaken", "Hedy Personeelszaken", None, functions=(HR,)
    ),
    ExamplePerson(
        "adri.administratie", "Adri Administratie", None, functions=(ADMINISTRATIE,)
    ),
    ExamplePerson(
        "pim.planner",
        "Pim Planner",
        13,
        functions=(PLANNER,),
        target_pct=50,
        function_title="teamleider",
    ),
    ExamplePerson(
        "lotte.leiding",
        "Lotte Leiding",
        14,
        manager="dana.directie",
        target_pct=50,
        function_title="afdelingshoofd",
    ),
    # Approves requests for vacancies; holds no right in grip of her own.
    ExamplePerson(
        "dana.directie",
        "Dana Directie",
        16,
        manager="arjan.agentschap",
        note="merkmanager DigiGilde; geeft akkoord op vacatures",
        function_title="manager organisatie-eenheid",
    ),
    ExamplePerson(
        "arjan.agentschap",
        "Arjan Agentschap",
        None,
        functions=(LEZER,),
        note="directeur van ODI; eigenaar van de organisatie",
        function_title="directeur",
    ),
    ExamplePerson("lars.lezer", "Lars Lezer", 11, functions=(LEZER,)),
    ExamplePerson("anouk.aanvraag", "Anouk Aanvraag", None, functions=(AANVRAGER,)),
    # A guest of the client: she signs on the invitation, with a mandate of
    # her own organisation, and holds no function at ODI.
    ExamplePerson(
        "tess.teken",
        "Tess Teken",
        None,
        functions=(TEKENBEVOEGDE,),
    ),
    ExamplePerson(
        "priya.product",
        "Priya Product",
        14,
        manager="lotte.leiding",
        target_pct=80,
    ),
    ExamplePerson(
        "daan.developer", "Daan Developer", 11, manager="pim.planner", target_pct=90
    ),
    ExamplePerson(
        "dewi.developer",
        "Dewi Developer",
        11,
        manager="pim.planner",
        target_pct=90,
        note="schaal 12 vanaf juli 2026: declareert dan in een andere categorie",
    ),
    ExamplePerson(
        "olaf.ontwerp", "Olaf Ontwerp", 12, manager="pim.planner", target_pct=90
    ),
    ExamplePerson(
        "anna.analist", "Anna Analist", 12, manager="pim.planner", target_pct=90
    ),
    ExamplePerson(
        "sem.senior",
        "Sem Senior",
        15,
        manager="lotte.leiding",
        target_pct=90,
        # Approves quotes internally where the instance asks for that.
        functions=(OFFERTEGOEDKEURDER,),
    ),
    ExamplePerson(
        "ilse.inhuur",
        "Ilse Inhuur",
        13,
        manager="lotte.leiding",
        target_pct=90,
        note="ingehuurd",
    ),
    # On the assignments of NLDD voorbeeld.
    ExamplePerson("cas.cloud", "Cas Cloud", 12, manager="pim.planner", target_pct=90),
    ExamplePerson(
        "pleun.platform", "Pleun Platform", 13, manager="pim.planner", target_pct=90
    ),
    ExamplePerson(
        "joost.jurist", "Joost Jurist", 12, manager="lotte.leiding", target_pct=90
    ),
    ExamplePerson("kim.kode", "Kim Kode", 11, manager="pim.planner", target_pct=90),
    ExamplePerson(
        "erik.extern",
        "Erik Extern",
        13,
        manager="lotte.leiding",
        target_pct=90,
        note="ingehuurd",
    ),
)


class SeedRefusedError(RuntimeError):
    """The seed will not run in this situation. The message says why."""


class EngineMissingError(SeedRefusedError):
    """The seed needs the RegelRecht engine and there is none."""


@dataclass
class SeedResult:
    people: dict[str, Person] = field(default_factory=dict)
    assignments: dict[str, Assignment] = field(default_factory=dict)
    # Budget lines the tests and the listing refer to, by a short key.
    lines: dict[str, UUID] = field(default_factory=dict)
    counts: dict[str, int] = field(default_factory=dict)
    relations: dict[str, list[str]] = field(default_factory=dict)
    examples: tuple[ExamplePerson, ...] = PEOPLE

    def relate(self, key: str, what: str) -> None:
        self.relations.setdefault(key, []).append(what)


def ensure_local_instance(settings: Settings) -> None:
    """Refuse anything that is not meant to hold example data.

    That is a local development instance, or an instance that was deployed
    as an example (``INSTANCE_MODE=voorbeeld``, see grip.core.example).
    """
    if not settings.may_hold_example_data:
        raise SeedRefusedError(
            "Voorbeeldgegevens kunnen alleen in een lokale ontwikkelinstantie "
            "(DEV_NO_AUTH=1, zonder PUBLIC_HOST en zonder OIDC_ISSUER) of in "
            "een voorbeeldinstantie (INSTANCE_MODE=voorbeeld)."
        )


async def _assignment_count(db: AsyncSession) -> int:
    return (await db.execute(select(func.count()).select_from(Assignment))).scalar_one()


async def reset_database(db: AsyncSession, *, keep: tuple[str, ...] = ()) -> None:
    """Empty every table except the functions that the migration seeded and
    the tables in ``keep``."""
    kept = {"role", *keep}
    tables = [t.name for t in Base.metadata.sorted_tables if t.name not in kept]
    quoted = ", ".join(f'"{name}"' for name in tables)
    await db.execute(text(f"TRUNCATE {quoted} RESTART IDENTITY CASCADE"))


def _d(value: str) -> Decimal:
    return Decimal(value)


def _at(day: date) -> datetime:
    return datetime(day.year, day.month, day.day, 12, 0, tzinfo=UTC)


async def _rate_card(db: AsyncSession, year: int, actor: Person) -> None:
    await rates.create_rate_card(db, year, actor=actor)
    for category, cents in RATES[year].items():
        await rates.set_rate_band(db, year, category, cents, actor=actor)
    for scale, category in SCALES.items():
        await rates.set_scale_band(db, year, scale, category, actor=actor)
    await rates.set_rate_card_status(db, year, "active", actor=actor)


async def _people(
    db: AsyncSession,
    result: SeedResult,
    people: tuple[ExamplePerson, ...] = PEOPLE,
    mandate: MandateSetup = MANDATE,
) -> Person:
    """Create the example persons, their functions and their mandate.

    There is no service for persons and rights yet, so these rows are written
    here, with an audit row each. The platform sets up the mandate first and
    the holder of the head's function becomes the owner (ADR 0063). Returns
    the first beheerder, who grants the rights; the right HR is the owner's
    to grant.
    """
    for example in people:
        person = Person(name=example.name, email=example.email)
        db.add(person)
        await db.flush()
        record_audit(
            db,
            actor=None,
            action=CREATE,
            entity="person",
            entity_id=person.id,
            new_value={"email": example.email, "source": "seed"},
        )
        result.people[example.key] = person
    beheerder = result.people[
        next(example.key for example in people if BEHEERDER in example.functions)
    ]
    for example in people:
        if example.manager is not None:
            result.people[example.key].manager_id = result.people[example.manager].id
            result.relate(example.manager, f"leidinggevende van {example.name}")
    owner = await _mandate_setup(db, result, people, mandate)
    for example in people:
        person = result.people[example.key]
        for function in example.functions:
            granter = owner if function == HR else beheerder
            grant = PersonRole(
                person_id=person.id,
                role_id=function,
                start_date=date(2025, 1, 1),
                granted_by_id=None if person is granter else granter.id,
            )
            db.add(grant)
            await db.flush()
            record_audit(
                db,
                actor=None if person is granter else granter,
                action=CREATE,
                entity="person_role",
                entity_id=grant.id,
                new_value={
                    "person_id": str(person.id),
                    "role_id": function,
                    "source": "seed",
                },
            )
    await db.flush()
    await _function_titles(db, result, people, owner)
    await _sub_mandates(db, result, people, mandate, owner)
    return beheerder


async def _mandate_setup(
    db: AsyncSession,
    result: SeedResult,
    people: tuple[ExamplePerson, ...],
    mandate: MandateSetup,
) -> Person:
    """Do what the platform does: set up the mandate, make the holder of the
    head's function the first owner and adopt every version of each
    regulation from its own date. Returns the owner."""
    head = next((e for e in people if e.function_title == mandate.head_function), None)
    if head is None:
        raise ValueError(f"no example person is {mandate.head_function}")
    await mandates.configure(
        db,
        organisation_part=mandate.organisation_part,
        head_function=mandate.head_function,
        regulation_ids=list(mandate.regulations),
    )
    owner = result.people[head.key]
    await mandate_owner._establish(db, owner, mandate.head_function, date(2025, 1, 1))
    for regulation_id in mandate.regulations:
        for version in regulations.versions(regulation_id):
            await mandates.adopt(
                db, regulation_id, version.valid_from, version.valid_from
            )
    return owner


async def _function_titles(
    db: AsyncSession,
    result: SeedResult,
    people: tuple[ExamplePerson, ...],
    owner: Person,
) -> None:
    hr = result.people[
        next(example.key for example in people if HR in example.functions)
    ]
    for example in people:
        person = result.people[example.key]
        if not example.function_title or person is owner:
            continue
        # The decree decides; without the engine only the owner may.
        needs_owner = await mandates.title_needs_owner(db, example.function_title)
        await function_titles.record(
            db,
            person.id,
            example.function_title,
            date(2025, 1, 1),
            None,
            actor=owner if needs_owner else hr,
        )


async def _sub_mandates(
    db: AsyncSession,
    result: SeedResult,
    people: tuple[ExamplePerson, ...],
    mandate: MandateSetup,
    owner: Person,
) -> None:
    """Record the sub-mandates as the owner does for one from before today.

    The seed does not ask the engine; the seed tests prove that every chain
    fits the decree.
    """
    titles = {example.key: example.function_title or "" for example in people}
    names = {example.key: example.name for example in people}
    for sub in mandate.sub_mandates:
        await sub_mandates.record_grant(
            db,
            giver=result.people[sub.giver],
            giver_function=titles[sub.giver],
            receiver=result.people[sub.receiver],
            receiver_function=titles[sub.receiver],
            organisation_part=mandate.organisation_part,
            maximum_cents=sub.maximum_cents,
            may_pass_on=sub.may_pass_on,
            effective_from=mandate.sub_mandates_from,
            decision_reference=sub.reference,
            consent=(
                Consent(
                    function=sub.consent,
                    on=mandate.sub_mandates_from,
                    reference=f"{sub.reference}-I",
                )
                if sub.consent
                else None
            ),
            recorded_by=owner,
        )
        result.relate(sub.giver, f"gaf ondermandaat aan {names[sub.receiver]}")


async def _person_details(db: AsyncSession, result: SeedResult, actor: Person) -> None:
    for example in PEOPLE:
        person = result.people[example.key]
        if example.key == "dewi.developer":
            # A promotion halfway through the year: category B until June,
            # category C from July.
            await rates.set_person_scale(
                db,
                person.id,
                date(2025, 1, 1),
                11,
                actor=actor,
                valid_to=date(2026, 6, 30),
            )
            await rates.set_person_scale(
                db, person.id, date(2026, 7, 1), 12, actor=actor
            )
        elif example.scale is not None:
            await rates.set_person_scale(
                db, person.id, date(2025, 1, 1), example.scale, actor=actor
            )
        if example.target_pct is not None:
            for year in (2026, 2027):
                await rates.set_billability_target(
                    db, person.id, year, Decimal(example.target_pct), actor=actor
                )
    await rates.add_hire(
        db,
        result.people["ilse.inhuur"].id,
        supplier="Voorbeeld Detachering B.V.",
        cost_monthly_rate_cents=1350000,
        valid_from=date(2026, 3, 1),
        valid_to=date(2026, 12, 31),
        contract_reference="INH-26-001",
        notes="Fictieve inhuur voor Opdracht Beta 2026.",
        actor=actor,
    )
    await rates.add_hire(
        db,
        result.people["erik.extern"].id,
        supplier="Voorbeeld Detachering B.V.",
        cost_monthly_rate_cents=1400000,
        valid_from=date(2026, 8, 1),
        valid_to=date(2027, 7, 31),
        contract_reference="INH-26-002",
        notes="Fictieve inhuur voor RegelRecht 2026-2027.",
        actor=actor,
    )


async def _roles(
    db: AsyncSession,
    result: SeedResult,
    assignment: Assignment,
    *,
    owner: str,
    manager: str | None,
    actor: Person,
) -> None:
    await assignments.set_assignment_role(
        db, assignment.id, result.people[owner].id, "owner", actor=actor
    )
    result.relate(owner, f"eigenaar van {assignment.name}")
    if manager is not None:
        await assignments.set_assignment_role(
            db, assignment.id, result.people[manager].id, "manager", actor=actor
        )
        result.relate(manager, f"manager van {assignment.name}")


async def _personnel(
    db: AsyncSession,
    assignment: Assignment,
    description: str,
    role: str,
    fte: str,
    category: str,
    start: date,
    end: date,
    actor: Person,
) -> BudgetLine:
    return await assignments.add_budget_line(
        db,
        assignment.id,
        description=description,
        kind="personnel",
        role=role,
        fte=_d(fte),
        rate_category=category,
        start_date=start,
        end_date=end,
        actor=actor,
    )


async def _fixed(
    db: AsyncSession,
    assignment: Assignment,
    description: str,
    amount_cents: int,
    year: int,
    actor: Person,
) -> BudgetLine:
    return await assignments.add_budget_line(
        db,
        assignment.id,
        description=description,
        kind="fixed",
        amount_cents=amount_cents,
        year=year,
        actor=actor,
    )


async def _allocate(
    db: AsyncSession,
    result: SeedResult,
    line: BudgetLine,
    person: str,
    start: date,
    end: date,
    pct: str,
    actor: Person,
) -> Allocation:
    result.counts["allocations"] = result.counts.get("allocations", 0) + 1
    return await assignments.add_allocation(
        db,
        line.id,
        result.people[person].id,
        start_date=start,
        end_date=end,
        fte_pct=_d(pct),
        actor=actor,
    )


async def _accept_by_pdf(
    db: AsyncSession,
    quote: Quote,
    organisation: dict,
    signer: str,
    day: date,
    actor: Person,
) -> None:
    await quotes.accept_quote(
        db,
        quote.id,
        quote_hash=quote.snapshot_hash,
        signer_name=signer,
        signer_email=f"opdrachtgever@{EMAIL_DOMAIN}",
        signer_function="Opdrachtgever (fictief)",
        organisation=organisation,
        form="uploaded_pdf",
        # Stands in for the hash of a signed document; there is no document.
        document_sha256="0" * 64,
        document_ref="voorbeeld/getekende-offerte.pdf",
        signed_at=_at(day),
        actor=actor,
    )


def require_engine() -> None:
    """Refuse the example without the RegelRecht engine."""
    if not regelrecht.engine_available():
        raise EngineMissingError(
            "De voorbeeldfacturen vragen de RegelRecht-engine. Bouw ze met "
            "`just regelrecht` en zet REGELRECHT_EVALUATE."
        )


def invoice_pdf(number: str) -> UploadedDocument:
    """A one-page PDF with the invoice number on it."""
    stream = f"BT /F1 14 Tf 72 760 Td (Factuur {number}, fictief) Tj ET".encode()
    objects = [
        b"<< /Type /Catalog /Pages 2 0 R >>",
        b"<< /Type /Pages /Kids [3 0 R] /Count 1 >>",
        (
            b"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 595 842] /Contents 4 0 R "
            b"/Resources << /Font << /F1 5 0 R >> >> >>"
        ),
        b"<< /Length %d >>\nstream\n" % len(stream) + stream + b"\nendstream",
        b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>",
    ]
    out = bytearray(b"%PDF-1.4\n")
    offsets = []
    for number_, body in enumerate(objects, 1):
        offsets.append(len(out))
        out += b"%d 0 obj\n" % number_ + body + b"\nendobj\n"
    start = len(out)
    out += b"xref\n0 %d\n0000000000 65535 f \n" % (len(objects) + 1)
    for offset in offsets:
        out += b"%010d 00000 n \n" % offset
    out += b"trailer\n<< /Size %d /Root 1 0 R >>\nstartxref\n%d\n%%%%EOF\n" % (
        len(objects) + 1,
        start,
    )
    return UploadedDocument(bytes(out), f"factuur-{number}.pdf", "application/pdf")


async def record_invoice(
    db: AsyncSession,
    item: CostItem,
    *,
    by: Person,
    supplier: str,
    number: str,
    days_ago: int,
    cents: int,
    kind: str = "overig",
    replaces: PurchaseInvoice | None = None,
) -> PurchaseInvoice:
    return await purchase_invoices.record(
        db,
        cost_item_id=item.id,
        supplier=supplier,
        invoice_number=number,
        invoice_date=clock.today() - timedelta(days=days_ago),
        amount_cents=cents,
        obligation_kind=kind,
        document=invoice_pdf(number),
        actor=by,
        replaces_id=replaces.id if replaces is not None else None,
    )


Filler = Callable[[AsyncSession, Settings], Awaitable[SeedResult]]


def dataset_names() -> tuple[str, ...]:
    return (DEFAULT_DATASET, *datasets.NAMES)


def _filler(name: str) -> Filler:
    if name == DEFAULT_DATASET:
        return _seed_voorbeeld
    if name not in datasets.NAMES:
        raise SeedRefusedError(
            f"Er is geen voorbeeldset '{name}'. Kies uit: "
            + ", ".join(dataset_names())
            + "."
        )
    fill: Filler = importlib.import_module(f"grip.dev.datasets.{name}").fill
    return fill


async def seed(
    db: AsyncSession,
    *,
    settings: Settings | None = None,
    reset: bool = False,
    dataset: str | None = None,
) -> SeedResult:
    """Fill the database with an example dataset. The caller commits.

    ``dataset`` defaults to ``SEED_DATASET``.
    """
    settings = settings or get_settings()
    ensure_local_instance(settings)
    fill = _filler(
        (dataset or settings.SEED_DATASET).strip().lower() or DEFAULT_DATASET
    )
    # The peer registry of an example instance is how it is connected to the
    # other examples (ADR 0054), not example data: going back to the
    # starting state keeps it.
    keep = ("peer",) if settings.is_example else ()
    if await _assignment_count(db):
        if not reset:
            raise SeedRefusedError(
                "De database bevat al opdrachten. Gebruik --reset om hem eerst "
                "leeg te maken; daarmee verdwijnen alle gegevens."
            )
        await reset_database(db, keep=keep)
    elif reset:
        await reset_database(db, keep=keep)

    # The stand-in beheerder of dev mode stays the default person. An example
    # instance has a login and no dev mode, so there the stand-in would only
    # be one more name in the list a visitor chooses from.
    if not settings.is_example:
        await ensure_beheerder(db, DEV_BEHEERDER_EMAIL, DEV_BEHEERDER_NAME)
    return await fill(db, settings)


async def _seed_voorbeeld(db: AsyncSession, settings: Settings) -> SeedResult:
    require_engine()
    result = SeedResult()
    beheerder = await _people(db, result, mandate=MANDATE)

    for year in RATES:
        await _rate_card(db, year, beheerder)
    await rates.create_rate_card(db, DRAFT_YEAR, actor=beheerder, copy_from=2027)
    await _person_details(db, result, beheerder)

    ministry = await assignments.upsert_organisation(
        db,
        name="Ministerie van BZK voorbeeld",
        tooi_uri=f"{EXAMPLE_TOOI}/ministerie/mnre9001",
    )
    agency = await assignments.upsert_organisation(
        db,
        name="Voorbeelddienst Uitvoering",
        tooi_uri=f"{EXAMPLE_TOOI}/oorg/oorg99001",
    )
    # The gilde is a brand of ODI voorbeeld, its parent, and the contractor
    # of NLDD voorbeeld.
    chained = await chain.organisations(
        db, settings, ("odi", "digigilde", "nldd"), own="digigilde"
    )
    own = chained["digigilde"]
    ministry_ref = {"name": ministry.name, "tooi_uri": ministry.tooi_uri}
    agency_ref = {"name": agency.name, "tooi_uri": agency.tooi_uri}

    priya = result.people["priya.product"]
    lotte = result.people["lotte.leiding"]

    # -- Opdracht Gamma 2025: completed, in a year that is closed afterwards --
    gamma = await assignments.create_assignment(
        db,
        name="Opdracht Gamma 2025",
        kind="external",
        client_organisation_id=agency.id,
        contractor_organisation_id=own.id,
        client_contact="Contactpersoon Voorbeelddienst",
        start_date=date(2025, 7, 1),
        end_date=date(2025, 12, 31),
        notes="Fictieve opdracht, afgerond in 2025.",
        actor=priya,
    )
    await _roles(
        db, result, gamma, owner="priya.product", manager=None, actor=beheerder
    )
    gamma_adviser = await _personnel(
        db,
        gamma,
        "Adviseur",
        "Adviseur",
        "1",
        "D",
        date(2025, 7, 1),
        date(2025, 12, 31),
        priya,
    )
    await _fixed(db, gamma, "Reiskosten", 250000, 2025, priya)
    quote = await quotes.issue_quote(
        db, gamma.id, actor=priya, issued_at=_at(date(2025, 6, 2))
    )
    await _accept_by_pdf(
        db, quote, agency_ref, "Opdrachtgever Voorbeelddienst", date(2025, 6, 16), priya
    )
    await assignments.transition(db, gamma.id, "in_progress", actor=priya)
    await _allocate(
        db,
        result,
        gamma_adviser,
        "sem.senior",
        date(2025, 7, 1),
        date(2025, 12, 31),
        "100",
        priya,
    )
    for month in range(7, 13):
        await month_close.close_month(
            db,
            gamma.id,
            Month(2025, month),
            actor=priya,
            closed_at=_at(Month(2025, month).next().first_day.replace(day=3)),
        )
    result.counts["closed_months"] = 6
    await assignments.transition(db, gamma.id, "completed", actor=priya)
    await assignments.issue_final_report(
        db,
        gamma.id,
        {
            "delivered": ["Advies over de inrichting van het voorbeeldproces"],
            "not_delivered": [],
            "summary": "Fictief eindrapport: alles is geleverd binnen de begroting.",
        },
        actor=priya,
    )
    await rates.set_rate_card_status(db, 2025, "closed", actor=beheerder)

    # -- Opdracht Alfa 2026 ---------------------------------------------------
    alfa = await assignments.create_assignment(
        db,
        name="Opdracht Alfa 2026",
        kind="external",
        client_organisation_id=ministry.id,
        contractor_organisation_id=own.id,
        client_contact="Contactpersoon Ministerie van BZK voorbeeld",
        start_date=date(2026, 1, 1),
        end_date=date(2026, 12, 31),
        notes="Fictieve opdracht uit de domeinbeschrijving.",
        actor=priya,
    )
    await _roles(
        db, result, alfa, owner="priya.product", manager="pim.planner", actor=beheerder
    )
    year_2026 = (date(2026, 1, 1), date(2026, 12, 31))
    # 0.8 FTE in category D for twelve months: the worked example of R4.
    alfa_pm = await _personnel(
        db, alfa, "Productmanager", "Productmanager", "0.8", "D", *year_2026, priya
    )
    alfa_dev1 = await _personnel(
        db, alfa, "Developer #1", "Developer", "1", "B", *year_2026, priya
    )
    alfa_dev2 = await _personnel(
        db,
        alfa,
        "Developer #2 (vanaf Q2)",
        "Developer",
        "1",
        "B",
        date(2026, 4, 1),
        date(2026, 12, 31),
        priya,
    )
    alfa_design = await _personnel(
        db, alfa, "Ontwerper", "Ontwerper", "0.6", "C", *year_2026, priya
    )
    alfa_fixed = await _fixed(db, alfa, "Hosting en licenties", 3000000, 2026, priya)
    quote = await quotes.issue_quote(
        db,
        alfa.id,
        actor=priya,
        issued_at=_at(date(2025, 12, 8)),
        valid_until=date(2026, 1, 31),
    )
    await _accept_by_pdf(
        db,
        quote,
        ministry_ref,
        "Opdrachtgever Ministerie van BZK voorbeeld",
        date(2025, 12, 18),
        priya,
    )
    await assignments.transition(db, alfa.id, "in_progress", actor=priya)
    await _allocate(db, result, alfa_pm, "priya.product", *year_2026, "80", priya)
    await _allocate(db, result, alfa_dev1, "daan.developer", *year_2026, "100", priya)
    # Dewi moves to category C in July while the line assumes B: an R14 signal.
    await _allocate(
        db,
        result,
        alfa_dev2,
        "dewi.developer",
        date(2026, 4, 1),
        date(2026, 12, 31),
        "100",
        priya,
    )
    # The designer leaves the role at the end of September: unfilled after that.
    olaf_alfa = await _allocate(
        db,
        result,
        alfa_design,
        "olaf.ontwerp",
        date(2026, 1, 1),
        date(2026, 9, 30),
        "60",
        priya,
    )
    await month_close.close_month(
        db, alfa.id, Month(2026, 1), actor=priya, closed_at=_at(date(2026, 2, 3))
    )
    # February deviates from the plan: the designer worked 40 instead of 60 percent.
    await month_close.close_month(
        db,
        alfa.id,
        Month(2026, 2),
        actor=priya,
        established={olaf_alfa.id: Decimal("40")},
        closed_at=_at(date(2026, 3, 3)),
    )
    result.counts["closed_months"] += 2

    # -- Opdracht Beta 2026 ---------------------------------------------------
    beta = await assignments.create_assignment(
        db,
        name="Opdracht Beta 2026",
        kind="external",
        client_organisation_id=agency.id,
        contractor_organisation_id=own.id,
        client_contact="Contactpersoon Voorbeelddienst",
        start_date=date(2026, 3, 1),
        end_date=date(2026, 12, 31),
        notes="Fictieve opdracht uit de domeinbeschrijving.",
        actor=lotte,
    )
    await _roles(
        db, result, beta, owner="lotte.leiding", manager="pim.planner", actor=beheerder
    )
    beta_period = (date(2026, 3, 1), date(2026, 12, 31))
    beta_adviser = await _personnel(
        db, beta, "Adviseur", "Adviseur", "1", "D", *beta_period, lotte
    )
    beta_analyst = await _personnel(
        db, beta, "Analist", "Analist", "0.5", "C", *beta_period, lotte
    )
    beta_hire = await _personnel(
        db, beta, "Developer (inhuur)", "Developer", "1", "C", *beta_period, lotte
    )
    await _fixed(db, beta, "Opleiding en reiskosten", 750000, 2026, lotte)
    quote = await quotes.issue_quote(
        db, beta.id, actor=lotte, issued_at=_at(date(2026, 2, 2))
    )
    await _accept_by_pdf(
        db, quote, agency_ref, "Opdrachtgever Voorbeelddienst", date(2026, 2, 16), lotte
    )
    await assignments.transition(db, beta.id, "in_progress", actor=lotte)
    await _allocate(db, result, beta_adviser, "sem.senior", *beta_period, "100", lotte)
    await _allocate(db, result, beta_analyst, "anna.analist", *beta_period, "50", lotte)
    await _allocate(db, result, beta_hire, "ilse.inhuur", *beta_period, "100", lotte)

    # -- Opdracht Delta 2026-2027: runs across the year boundary --------------
    delta = await assignments.create_assignment(
        db,
        name="Opdracht Delta 2026-2027",
        kind="external",
        client_organisation_id=ministry.id,
        contractor_organisation_id=own.id,
        client_contact="Contactpersoon Ministerie van BZK voorbeeld",
        start_date=date(2026, 7, 1),
        end_date=date(2027, 6, 30),
        notes="Fictieve opdracht die over de jaargrens loopt.",
        actor=priya,
    )
    await _roles(
        db, result, delta, owner="priya.product", manager=None, actor=beheerder
    )
    delta_period = (date(2026, 7, 1), date(2027, 6, 30))
    # Nobody is staffed on this line: the open role that became a vacancy.
    delta_dev = await _personnel(
        db, delta, "Developer", "Developer", "1", "B", *delta_period, priya
    )
    delta_analyst = await _personnel(
        db, delta, "Analist", "Analist", "0.5", "C", *delta_period, priya
    )
    delta_fixed_2026 = await _fixed(db, delta, "Hosting 2026", 1000000, 2026, priya)
    await _fixed(db, delta, "Hosting 2027", 1000000, 2027, priya)
    quote = await quotes.issue_quote(
        db, delta.id, actor=priya, issued_at=_at(date(2026, 6, 1))
    )
    signer_email = f"tekenaar.ministerie@{EMAIL_DOMAIN}"
    await quotes.invite_signer(db, quote.id, signer_email, actor=priya)
    await quotes.accept_quote(
        db,
        quote.id,
        quote_hash=quote.snapshot_hash,
        signer_name="Tekenaar Ministerie van BZK voorbeeld",
        signer_email=signer_email,
        signer_function="Tekenbevoegde (fictief)",
        organisation=ministry_ref,
        form="signing_link",
    )
    await assignments.transition(db, delta.id, "in_progress", actor=priya)
    await _allocate(
        db, result, delta_analyst, "anna.analist", *delta_period, "50", priya
    )

    # -- Internal assignment --------------------------------------------------
    internal = await assignments.create_assignment(
        db,
        name="Interne opdracht Kennisdeling 2026",
        kind="internal",
        contractor_organisation_id=own.id,
        start_date=date(2026, 1, 1),
        end_date=date(2026, 12, 31),
        notes="Fictieve interne opdracht, betaald uit eigen middelen.",
        actor=lotte,
    )
    await _roles(
        db, result, internal, owner="lotte.leiding", manager=None, actor=beheerder
    )
    internal_line = await _personnel(
        db,
        internal,
        "Community en kennisdeling",
        "Ontwerper",
        "0.2",
        "C",
        *year_2026,
        lotte,
    )
    await _fixed(db, internal, "Bijeenkomsten", 500000, 2026, lotte)
    await assignments.transition(db, internal.id, "accepted", actor=lotte)
    await assignments.transition(db, internal.id, "in_progress", actor=lotte)
    await _allocate(db, result, internal_line, "olaf.ontwerp", *year_2026, "20", lotte)

    # -- Opdracht Epsilon 2027: quote issued, waiting for the client ----------
    epsilon = await assignments.create_assignment(
        db,
        name="Opdracht Epsilon 2027",
        kind="external",
        client_organisation_id=agency.id,
        contractor_organisation_id=own.id,
        client_contact="Contactpersoon Voorbeelddienst",
        start_date=date(2027, 1, 1),
        end_date=date(2027, 12, 31),
        notes="Fictieve opdracht: de offerte ligt bij de opdrachtgever.",
        actor=lotte,
    )
    await _roles(
        db,
        result,
        epsilon,
        owner="lotte.leiding",
        manager="pim.planner",
        actor=beheerder,
    )
    year_2027 = (date(2027, 1, 1), date(2027, 12, 31))
    epsilon_pm = await _personnel(
        db, epsilon, "Productmanager", "Productmanager", "0.5", "D", *year_2027, lotte
    )
    await _personnel(
        db, epsilon, "Developer #1", "Developer", "1", "B", *year_2027, lotte
    )
    await _personnel(
        db, epsilon, "Developer #2", "Developer", "1", "B", *year_2027, lotte
    )
    await _fixed(db, epsilon, "Licenties", 600000, 2027, lotte)
    await quotes.issue_quote(
        db,
        epsilon.id,
        actor=lotte,
        issued_at=_at(date(2026, 10, 1)),
        valid_until=date(2026, 11, 30),
    )

    nldd = await _nldd_work(db, settings, result, own, chained["nldd"], beheerder)

    result.assignments = {
        "gamma": gamma,
        "alfa": alfa,
        "beta": beta,
        "delta": delta,
        "internal": internal,
        "epsilon": epsilon,
        **nldd,
    }
    result.lines = {
        "alfa_productmanager": alfa_pm.id,
        "alfa_fixed": alfa_fixed.id,
        "alfa_designer": alfa_design.id,
        "delta_developer": delta_dev.id,
    }

    # -- Costs ----------------------------------------------------------------
    hosting = await costs.create_cost_item(
        db, description="Hostingcontract", budgeted_cents=1500000, actor=priya
    )
    for reference, kind, cents, period in (
        ("HOST-26-01", "actual", 375000, date(2026, 1, 1)),
        ("HOST-26-02", "actual", 375000, date(2026, 4, 1)),
        ("HOST-26-03", "estimate", 750000, date(2026, 10, 1)),
    ):
        await costs.add_invoice_line(
            db,
            hosting.id,
            kind=kind,
            amount_cents=cents,
            reference=reference,
            description="Hosting, fictief",
            period=period,
            actor=priya,
        )
    # 30 percent of a forecast of 15,000 is 4,500: the worked example of R7.
    # The item is covered by lines of two assignments; 20 percent stays uncovered.
    await costs.set_coverage(db, hosting.id, alfa_fixed.id, Decimal("30"), actor=priya)
    await costs.set_coverage(
        db, hosting.id, delta_fixed_2026.id, Decimal("50"), actor=priya
    )
    tooling = await costs.create_cost_item(
        db, description="Licenties ontwerptooling", budgeted_cents=600000, actor=priya
    )
    for reference, kind, cents, period in (
        ("LIC-26-01", "actual", 240000, date(2026, 2, 1)),
        ("LIC-26-02", "estimate", 360000, date(2026, 9, 1)),
    ):
        await costs.add_invoice_line(
            db,
            tooling.id,
            kind=kind,
            amount_cents=cents,
            reference=reference,
            description="Licenties, fictief",
            period=period,
            actor=priya,
        )
    await costs.set_coverage(db, tooling.id, alfa_fixed.id, Decimal("100"), actor=priya)
    result.counts["cost_items"] = 2
    result.counts["invoice_lines"] = 5
    result.counts["coverages"] = 3

    # -- Vacancies --------------------------------------------------------------
    # Who a request is addressed to and who approves it: a director of the own
    # organisation, never someone who is in grip for a client-side right.
    approver = result.people["dana.directie"]

    async def decide(
        vacancy_id: UUID, kind: str, name: str, day: date, **kwargs: Any
    ) -> None:
        await vacancies.record_decision(
            db,
            vacancy_id,
            kind,
            actor=priya,
            person_name=name,
            agreed=True,
            decided_on=day,
            **kwargs,
        )

    async def motivate(vacancy_id: UUID, actor: Person, body: str) -> None:
        """A request needs a settled motivation: it is printed on the form."""
        text = await vacancies.add_text(
            db, vacancy_id, "motivation", actor=actor, body=body
        )
        await vacancies.establish_text(db, text.id, actor=actor)

    # 1. The open role on Delta: approved, with an established human text, open.
    open_role = await vacancies.create_vacancy_from_budget_line(
        db,
        actor=priya,
        budget_line_id=delta_dev.id,
        contract_type="temporary_before_permanent",
        fgr_function_name="Senior Medewerker ICT (fictief)",
        scale=11,
        addressee_name=approver.name,
    )
    await motivate(
        open_role.id,
        priya,
        (
            "Fictief voorbeeld. Op Opdracht Delta 2026-2027 staat een "
            "begrotingsregel voor een developer van 1 FTE die sinds de "
            "start niet is ingevuld. Met deze vacature vullen we die rol "
            "in."
        ),
    )
    await vacancies.submit_request(
        db, open_role.id, actor=priya, requested_on=date(2026, 9, 1)
    )
    await decide(open_role.id, "hr_advice", "Adviseur HR (fictief)", date(2026, 9, 3))
    await decide(
        open_role.id,
        "control_advice",
        "Adviseur concern control (fictief)",
        date(2026, 9, 4),
    )
    await decide(
        open_role.id, "approval", approver.name, date(2026, 9, 8), person_id=approver.id
    )
    vacancy_text = await vacancies.add_text(
        db,
        open_role.id,
        "vacancy_text",
        actor=priya,
        body=(
            "Fictieve vacaturetekst. Als developer bouw je mee aan een "
            "voorbeeldproduct voor het Ministerie van BZK voorbeeld. Je werkt in een "
            "klein team, dicht op de gebruiker, en je hebt ervaring met het "
            "bouwen en beheren van webapplicaties."
        ),
    )
    await vacancies.establish_text(db, vacancy_text.id, actor=priya)
    await vacancies.publish_vacancy(
        db,
        open_role.id,
        actor=priya,
        channels=["internal"],
        opened_on=date(2026, 9, 21),
    )

    # 2. Not declarable, no budget line: requested, control has not decided yet.
    pending = await vacancies.create_vacancy(
        db,
        actor=lotte,
        function_title="Communicatieadviseur",
        fte=Decimal("0.6"),
        declarable=False,
        contract_type="temporary_project",
        fgr_function_name="Adviseur (fictief)",
        scale=11,
        addressee_name=approver.name,
    )
    await motivate(
        pending.id,
        lotte,
        (
            "Fictief voorbeeld. De organisatie heeft een "
            "communicatieadviseur nodig voor het eigen werk; de rol is "
            "niet declarabel."
        ),
    )
    await vacancies.submit_request(
        db, pending.id, actor=lotte, requested_on=date(2026, 10, 1)
    )
    await decide(pending.id, "hr_advice", "Adviseur HR (fictief)", date(2026, 10, 5))
    await vacancies.record_decision(
        db,
        pending.id,
        "control_advice",
        actor=lotte,
        person_name="Adviseur concern control (fictief)",
    )

    # 3. The designer role on Alfa that is unfilled from October: still a draft.
    await vacancies.create_vacancy_from_budget_line(
        db,
        actor=priya,
        budget_line_id=alfa_design.id,
        fgr_function_name="Medewerker Ontwerp (fictief)",
        scale=12,
        addressee_name=approver.name,
    )

    # 4. A ready candidate: approved, and never opened (separate procedure).
    ready = await vacancies.create_vacancy_from_budget_line(
        db,
        actor=lotte,
        budget_line_id=epsilon_pm.id,
        vacancy_type="gerede",
        contract_type="temporary_before_permanent",
        fgr_function_name="Coordinerend Adviseur (fictief)",
        scale=14,
        addressee_name=approver.name,
    )
    await motivate(
        ready.id,
        lotte,
        (
            "Fictief voorbeeld. Voor de rol op Opdracht Epsilon 2027 is "
            "een gerede kandidaat bekend die het werk nu al tijdelijk "
            "doet."
        ),
    )
    await vacancies.submit_request(
        db, ready.id, actor=lotte, requested_on=date(2026, 9, 14)
    )
    await decide(ready.id, "hr_advice", "Adviseur HR (fictief)", date(2026, 9, 16))
    await decide(
        ready.id,
        "control_advice",
        "Adviseur concern control (fictief)",
        date(2026, 9, 17),
    )
    await decide(
        ready.id, "approval", approver.name, date(2026, 9, 22), person_id=approver.id
    )
    # -- An absence, a mandate shared out, and what waits on the absent ------
    # A new absence starts today or later: the example runs from the day it
    # is loaded.
    titles = {example.key: example.function_title for example in PEOPLE}
    arjan = result.people["arjan.agentschap"]
    pim = result.people["pim.planner"]
    adri = result.people["adri.administratie"]
    back = clock.today() + timedelta(days=13)
    await absences.record(
        db,
        person_id=arjan.id,
        starts_on=clock.today(),
        ends_on=back,
        substitute_id=approver.id,
        actor=arjan,
    )
    for receiver, key, maximum, reference in (
        (lotte, "lotte.leiding", 2_500_000, "ODI-OM-2026-T1"),
        (pim, "pim.planner", None, "ODI-OM-2026-T2"),
    ):
        await grants.grant(
            db,
            giver_id=arjan.id,
            giver_function=titles["arjan.agentschap"] or "",
            receiver_id=receiver.id,
            receiver_function=titles[key] or "",
            organisation_part=None,
            maximum_cents=maximum,
            may_pass_on=False,
            effective_from=clock.today(),
            effective_until=back,
            decision_reference=reference,
            consent=None,
            recorded_by=arjan,
        )
    result.relate("arjan.agentschap", f"afwezig tot {back.isoformat()}, Dana vervangt")

    # 5. The request that waits on the approval of Lotte, who is away (see
    # below): Sem, her substitute, sees it but does not decide; Dana, her
    # manager, does.
    waiting = await vacancies.create_vacancy(
        db,
        actor=pim,
        function_title="Beleidsadviseur",
        fte=Decimal("0.8"),
        declarable=False,
        contract_type="temporary_project",
        fgr_function_name="Adviseur (fictief)",
        scale=11,
        addressee_name=lotte.name,
    )
    await motivate(
        waiting.id,
        pim,
        (
            "Fictief voorbeeld. De vakgroep heeft een beleidsadviseur "
            "nodig voor het eigen werk; de rol is niet declarabel."
        ),
    )
    await vacancies.submit_request(
        db, waiting.id, actor=pim, requested_on=clock.today() - timedelta(days=6)
    )
    await decide(
        waiting.id,
        "hr_advice",
        "Adviseur HR (fictief)",
        clock.today() - timedelta(days=4),
    )
    await decide(
        waiting.id,
        "control_advice",
        "Adviseur concern control (fictief)",
        clock.today() - timedelta(days=3),
    )
    await vacancies.record_decision(
        db,
        waiting.id,
        "approval",
        actor=pim,
        person_name=lotte.name,
        person_id=lotte.id,
    )

    # -- Purchase invoices ------------------------------------------------------
    # An approved invoice becomes an actual line, so that one goes on an item
    # of its own: the forecasts of the two items above are worked examples.
    domains = await costs.create_cost_item(
        db,
        description="Domeinnamen en certificaten",
        budgeted_cents=1200000,
        actor=priya,
    )
    await costs.update_cost_item(db, hosting.id, actor=priya, responsible_id=priya.id)
    await costs.update_cost_item(db, tooling.id, actor=priya, responsible_id=lotte.id)
    await costs.update_cost_item(db, domains.id, actor=priya, responsible_id=lotte.id)
    await record_invoice(
        db,
        hosting,
        by=adri,
        supplier="Hostingbedrijf voorbeeld",
        number="HB-2026-0412",
        days_ago=3,
        cents=375_000,
        kind="ict",
    )
    waits_on_dt = await record_invoice(
        db,
        hosting,
        by=adri,
        supplier="Hostingbedrijf voorbeeld",
        number="HB-2026-0398",
        days_ago=9,
        cents=3_000_000,
        kind="ict",
    )
    await purchase_invoices.declare_performance(db, waits_on_dt, actor=priya)
    own_mandate = await record_invoice(
        db,
        domains,
        by=adri,
        supplier="Registratiebedrijf voorbeeld",
        number="RB-2026-0077",
        days_ago=6,
        cents=900_000,
        kind="ict",
    )
    await purchase_invoices.declare_performance(db, own_mandate, actor=lotte)

    # -- Lotte away for a few days, and a sub-mandate that waits ---------------
    # After her approval above: the vacancy waits on her, Sem replaces her.
    sem = result.people["sem.senior"]
    lotte_back = clock.today() + timedelta(days=4)
    await absences.record(
        db,
        person_id=lotte.id,
        starts_on=clock.today(),
        ends_on=lotte_back,
        substitute_id=sem.id,
        actor=lotte,
    )
    result.relate(
        "lotte.leiding", f"afwezig tot {lotte_back.isoformat()}, Sem vervangt"
    )
    # The week after Arjan is back, Dana is away, with Lotte as her
    # substitute, and gives Lotte a temporary sub-mandate for that week. It
    # waits on Arjan, her manager, who is there then; as directeur his
    # approval is also the consent the decree asks one link further (7.8
    # lid 2).
    dana_away = back + timedelta(days=1)
    dana_back = back + timedelta(days=7)
    await absences.record(
        db,
        person_id=approver.id,
        starts_on=dana_away,
        ends_on=dana_back,
        substitute_id=lotte.id,
        actor=approver,
    )
    await grants.grant(
        db,
        giver_id=approver.id,
        giver_function=titles["dana.directie"] or "",
        receiver_id=lotte.id,
        receiver_function=titles["lotte.leiding"] or "",
        organisation_part=None,
        maximum_cents=2_000_000,
        may_pass_on=False,
        effective_from=dana_away,
        effective_until=dana_back,
        decision_reference="ODI-OM-2026-T3",
        consent=Consent(function="directeur", on=None, reference=None),
        recorded_by=approver,
    )
    result.relate(
        "dana.directie",
        f"afwezig van {dana_away.isoformat()} tot {dana_back.isoformat()}, "
        "Lotte vervangt; gaf Lotte daarvoor een tijdelijk ondermandaat dat wacht "
        "op Arjan",
    )
    result.counts["cost_items"] = 3
    result.counts["invoice_lines"] = 6
    result.counts["purchase_invoices"] = 3
    result.counts["absences"] = 3
    result.counts["temporary_sub_mandates"] = 3
    result.counts["vacancies"] = 5

    result.counts.update(
        people=len(PEOPLE),
        rate_cards=len(RATES) + 1,
        assignments=len(result.assignments),
        organisations=5,
        hires=2,
    )
    await db.flush()
    # The roles of the example budget lines became catalogue entries on the
    # way. They are part of the example, not something for a beheerder to
    # look at.
    await db.execute(
        text("UPDATE catalogue_role SET needs_review = false WHERE needs_review")
    )
    result.counts["catalogue_roles"] = (
        await db.execute(text("SELECT count(*) FROM catalogue_role"))
    ).scalar_one()
    extended = await extend(db, settings=settings)
    result.counts.update(corpus_peers=extended["peers"], context_refs=extended["refs"])
    return result


# Who works on the assignments of NLDD voorbeeld: (budget line, person,
# percentage). The period is that of the line.
NLDD_STAFFING: dict[str, tuple[tuple[str, str, str], ...]] = {
    "fundament": (
        ("Productmanager", "priya.product", "20"),
        ("Platformengineer #1", "cas.cloud", "100"),
        ("Platformengineer #2", "pleun.platform", "100"),
    ),
    "regelrecht": (
        ("Juridisch analist", "joost.jurist", "100"),
        ("Developer #1", "kim.kode", "100"),
        ("Developer #2 (inhuur)", "erik.extern", "100"),
    ),
}
NLDD_ROLES = {"fundament": "priya.product", "regelrecht": "lotte.leiding"}


async def _nldd_work(
    db: AsyncSession,
    settings: Settings,
    result: SeedResult,
    own: Organisation,
    client: Organisation,
    actor: Person,
) -> dict[str, Assignment]:
    """The contractor's half of the two assignments of NLDD voorbeeld.

    They came in as requests from NLDD's instance, so they are shared with it;
    August and September are closed. NLDD holds the client's half in its own
    dataset (grip.dev.datasets.nldd).
    """
    made: dict[str, Assignment] = {}
    for key, owner in NLDD_ROLES.items():
        shared = chain.SHARED[key]
        assignment, lines = await chain.as_contractor(
            db,
            settings,
            shared,
            own=own,
            client=client,
            owner=result.people[owner],
            manager=result.people["pim.planner"],
            actor=actor,
        )
        result.relate(owner, f"eigenaar van {assignment.name}")
        result.relate("pim.planner", f"manager van {assignment.name}")
        placed = {}
        for description, person, pct in NLDD_STAFFING[key]:
            placed[person] = await _allocate(
                db,
                result,
                lines[description],
                person,
                shared.start,
                shared.end,
                pct,
                result.people[owner],
            )
        for month in (8, 9):
            # September deviates: a platform engineer worked 80 percent.
            established = (
                {placed["pleun.platform"].id: Decimal("80")}
                if key == "fundament" and month == 9
                else None
            )
            await month_close.close_month(
                db,
                assignment.id,
                Month(2026, month),
                actor=result.people[owner],
                established=established,
                closed_at=_at(date(2026, month + 1, 3)),
            )
        made[key] = assignment
    return made


# The context of the example assignments: nodes of the fictional corpus that
# the stand-in serves (grip.dev.corpus_standin), as (corpus key, node key).
# The internal assignment has none: empty context is allowed.
CONTEXT: dict[str, tuple[tuple[str, str], ...]] = {
    # An instrument and the goal it implements: one chain.
    "Opdracht Alfa 2026": (
        ("voorbeeldministerie", "opdracht_alfa"),
        ("voorbeeldministerie", "doel_bouwstenen"),
    ),
    "Opdracht Beta 2026": (("voorbeeldministerie", "opdracht_beta"),),
    # One node from each corpus: the multi-corpus case.
    "Opdracht Delta 2026-2027": (
        ("voorbeeldministerie", "maatregel"),
        ("anderministerie", "opdracht_delta"),
    ),
    "Opdracht Epsilon 2027": (("voorbeeldministerie", "voorlichting"),),
}
# A draft left behind in the shared development database by a manual check.
STRAY_DRAFT_NAME = "s"


async def extend(
    db: AsyncSession, *, settings: Settings | None = None
) -> dict[str, int]:
    """Register the stand-in corpora and give the example assignments context.

    Idempotent, and safe on a database that was seeded earlier: it only adds
    what is missing. Part of a fresh seed as well. The caller commits.

    A peer has no service yet, so those rows are written here with an audit
    row; the context goes through ``assignments.update_assignment``.
    """
    settings = settings or get_settings()
    ensure_local_instance(settings)
    counts = {"peers": 0, "refs": 0, "changed": 0, "removed": 0}

    for corpus in corpus_standin.corpora():
        counts["peers"] += 1
        grants = {SERVICE_CORPUS_CONTEXT: corpus.grant_hash}
        peer = (
            await db.execute(select(Peer).where(Peer.peer_id == corpus.peer_id))
        ).scalar_one_or_none()
        if peer is None:
            peer = Peer(
                peer_id=corpus.peer_id,
                name=corpus.name,
                organisation_tooi_uri=corpus.organisation["tooi_uri"],
                base_uri=corpus.base,
                role=PEER_ROLE_CORPUS,
                grant_hashes=grants,
                is_example=settings.is_example,
            )
            db.add(peer)
            await db.flush()
            record_audit(
                db,
                actor=None,
                action=CREATE,
                entity="peer",
                entity_id=peer.id,
                new_value={
                    "peer_id": corpus.peer_id,
                    "role": PEER_ROLE_CORPUS,
                    "base_uri": corpus.base,
                    "source": "seed",
                },
            )
            counts["changed"] += 1
        elif (
            peer.grant_hashes != grants
            or peer.base_uri != corpus.base
            or not peer.is_active
        ):
            peer.grant_hashes = grants
            peer.base_uri = corpus.base
            peer.is_active = True
            await db.flush()
            record_audit(
                db,
                actor=None,
                action=UPDATE,
                entity="peer",
                entity_id=peer.id,
                new_value={"base_uri": corpus.base, "source": "seed"},
            )
            counts["changed"] += 1

    for name, nodes in CONTEXT.items():
        refs = [corpus_standin.node_uri(corpus, node) for corpus, node in nodes]
        counts["refs"] += len(refs)
        assignment = (
            (
                await db.execute(
                    select(Assignment)
                    .where(Assignment.name == name)
                    .order_by(Assignment.created_at)
                )
            )
            .scalars()
            .first()
        )
        if assignment is None or list(assignment.context_refs or []) == refs:
            continue
        await assignments.update_assignment(
            db, assignment.id, actor=None, context_refs=refs
        )
        counts["changed"] += 1

    strays = (
        (
            await db.execute(
                select(Assignment).where(
                    Assignment.name == STRAY_DRAFT_NAME, Assignment.status == "draft"
                )
            )
        )
        .scalars()
        .all()
    )
    for stray in strays:
        record_audit(
            db,
            actor=None,
            action=DELETE,
            entity="assignment",
            entity_id=stray.id,
            old_value={"name": stray.name, "status": stray.status, "source": "seed"},
        )
        await db.delete(stray)
        counts["removed"] += 1
        counts["changed"] += 1
    await db.flush()
    return counts


def describe(result: SeedResult) -> str:
    """The example persons with their function and relations, for the terminal."""
    lines = ["Voorbeeldgegevens geladen.", ""]
    lines.append(", ".join(f"{k}: {v}" for k, v in sorted(result.counts.items())))
    lines.append("")
    lines.append("Personen (zet het id in de cookie grip_dev_person):")
    for example in result.examples:
        person = result.people[example.key]
        parts = [
            f"functie: {', '.join(example.functions)}" if example.functions else ""
        ]
        parts.extend(result.relations.get(example.key, []))
        if example.note:
            parts.append(example.note)
        detail = "; ".join(p for p in parts if p) or "medewerker"
        lines.append(f"  {person.id}  {example.name:<16} {detail}")
    lines.append("")
    lines.append(
        "Zonder cookie ben je de eerste actieve beheerder. Zie de docstring van "
        "grip.dev.seed voor het zetten van de cookie."
    )
    return "\n".join(lines)


async def _main(reset: bool, extend_only: bool, dataset: str | None) -> int:
    from grip.core.database import async_session, close_db

    try:
        async with async_session() as db:
            try:
                if extend_only:
                    counts = await extend(db)
                else:
                    result = await seed(db, reset=reset, dataset=dataset)
            except SeedRefusedError as exc:
                print(f"Geweigerd: {exc}")
                return 1
            await db.commit()
        if extend_only:
            print(
                "Voorbeeldgegevens aangevuld: "
                f"{counts['peers']} corpora als peer, {counts['refs']} context-URI's "
                f"op de voorbeeldopdrachten, {counts['changed']} wijzigingen "
                f"(waarvan {counts['removed']} verwijderd)."
            )
        else:
            print(describe(result))
        return 0
    finally:
        await close_db()


def main() -> None:
    parser = argparse.ArgumentParser(description="Fictieve voorbeeldgegevens laden.")
    parser.add_argument(
        "--reset",
        action="store_true",
        help="maak de database eerst leeg (alle gegevens verdwijnen)",
    )
    parser.add_argument(
        "--extend",
        action="store_true",
        help=(
            "vul bestaande voorbeeldgegevens aan met het voorbeeldcorpus en de "
            "context van de opdrachten; herhaalbaar, verwijdert niets anders"
        ),
    )
    parser.add_argument(
        "--dataset",
        choices=dataset_names(),
        help="welke voorbeeldset (standaard SEED_DATASET)",
    )
    args = parser.parse_args()
    if args.reset and args.extend:
        parser.error("--reset en --extend gaan niet samen")
    raise SystemExit(asyncio.run(_main(args.reset, args.extend, args.dataset)))


if __name__ == "__main__":
    main()
