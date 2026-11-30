"""The example purchase invoices, the absence and what waits on it."""

from __future__ import annotations

from datetime import timedelta

import pytest
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from grip.core import clock
from grip.dev.seed import SeedRefusedError, seed
from grip.integrations import regelrecht
from grip.models.absence import Absence
from grip.models.cost import CostItem, InvoiceLine
from grip.models.person import Person
from grip.models.purchase_invoice import INVOICE_STATUSES, PurchaseInvoice
from grip.models.role import ADMINISTRATIE, PersonRole
from grip.models.sub_mandate import SubMandate
from grip.models.vacancy import Vacancy, VacancyDecision
from grip.services import absences, events, purchase_invoices


@pytest.fixture(autouse=True)
def _no_event_handlers():
    events.clear_handlers()
    yield
    events.clear_handlers()


async def _invoices(db: AsyncSession) -> dict[str, PurchaseInvoice]:
    rows = (await db.execute(select(PurchaseInvoice))).scalars().all()
    return {row.invoice_number: row for row in rows}


async def _person(db: AsyncSession, key: str) -> Person:
    return (
        await db.execute(select(Person).where(Person.email.like(f"{key}@%")))
    ).scalar_one()


async def test_the_seed_refuses_without_the_engine(db_session, monkeypatch):
    monkeypatch.setattr(regelrecht, "engine_available", lambda binary=None: False)
    for dataset in ("voorbeeld", "odi"):
        with pytest.raises(SeedRefusedError, match="RegelRecht"):
            await seed(db_session, dataset=dataset)


@pytest.mark.needs_regelrecht
async def test_example_invoices_cover_every_state(db_session):
    states: set[str] = set()
    for dataset in ("odi", "voorbeeld"):
        await seed(db_session, dataset=dataset, reset=True)
        found = {row.status for row in (await _invoices(db_session)).values()}
        assert found, dataset
        states |= found
    assert states == set(INVOICE_STATUSES)


@pytest.mark.needs_regelrecht
async def test_every_example_cost_item_has_a_responsible_colleague(db_session):
    for dataset in ("voorbeeld", "odi", "programma"):
        await seed(db_session, dataset=dataset, reset=True)
        items = (await db_session.execute(select(CostItem))).scalars().all()
        assert items, dataset
        for item in items:
            if item.executor_organisation_id is None:
                assert item.responsible_id is not None, item.description


@pytest.mark.needs_regelrecht
async def test_the_manual_lines_stay_on_the_items_that_got_a_responsible(db_session):
    await seed(db_session, dataset="voorbeeld", reset=True)
    refs = {
        row.reference
        for row in (await db_session.execute(select(InvoiceLine))).scalars().all()
    }
    assert {"HOST-26-01", "HOST-26-02", "LIC-26-01", "RB-2026-0077"} <= refs


@pytest.mark.needs_regelrecht
async def test_the_voorbeeld_absence_and_its_sub_mandates(db_session):
    await seed(db_session, dataset="voorbeeld", reset=True)
    arjan = await _person(db_session, "arjan.agentschap")
    dana = await _person(db_session, "dana.directie")
    today = clock.today()
    (absence,) = (await db_session.execute(select(Absence))).scalars().all()
    assert absence.person_id == arjan.id
    assert absence.substitute_id == dana.id
    assert absence.starts_on == today
    assert absence.ends_on == today + timedelta(days=13)
    temporary = (
        (
            await db_session.execute(
                select(SubMandate).where(SubMandate.effective_until.is_not(None))
            )
        )
        .scalars()
        .all()
    )
    assert {row.giver_id for row in temporary} == {arjan.id}
    assert len({row.receiver_id for row in temporary}) == 2
    assert sorted(row.maximum_cents or 0 for row in temporary) == [0, 2_500_000]
    assert all(row.effective_until == absence.ends_on for row in temporary)
    # Arjan heads the organisation: no manager in grip, so no approval needed.
    assert arjan.manager_id is None
    assert not any(row.needs_approval for row in temporary)


@pytest.mark.needs_regelrecht
async def test_the_voorbeeld_invoices_wait_where_the_line_says(db_session):
    await seed(db_session, dataset="voorbeeld", reset=True)
    invoices = await _invoices(db_session)
    adri = await _person(db_session, "adri.administratie")
    priya = await _person(db_session, "priya.product")
    lotte = await _person(db_session, "lotte.leiding")
    dana = await _person(db_session, "dana.directie")
    day = clock.today()

    waiting = invoices["HB-2026-0412"]
    assert waiting.status == "awaiting"
    assert waiting.performance_by_id is None
    assert waiting.recorded_by_id == adri.id

    beyond_colleague = invoices["HB-2026-0398"]
    assert beyond_colleague.status == "awaiting"
    assert beyond_colleague.performance_by_id == priya.id
    assert beyond_colleague.approved_by_id is None
    found = await purchase_invoices.derived_approver(db_session, beyond_colleague, day)
    assert found.person_id == dana.id

    own = invoices["RB-2026-0077"]
    assert own.status == "approved"
    assert own.performance_by_id == own.approved_by_id == lotte.id
    assert own.approval_proof["basis"] == "temporary_sub_mandate"
    assert own.approval_proof["substitutes_for"] is not None


@pytest.mark.needs_regelrecht
async def test_the_voorbeeld_vacancy_waits_on_the_absent_approver(db_session):
    await seed(db_session, dataset="voorbeeld", reset=True)
    arjan = await _person(db_session, "arjan.agentschap")
    dana = await _person(db_session, "dana.directie")
    vacancy = (
        await db_session.execute(
            select(Vacancy).where(Vacancy.function_title == "Beleidsadviseur")
        )
    ).scalar_one()
    decisions = {
        row.kind: row
        for row in (
            await db_session.execute(
                select(VacancyDecision).where(VacancyDecision.vacancy_id == vacancy.id)
            )
        )
        .scalars()
        .all()
    }
    assert decisions["approval"].person_id == arjan.id
    assert decisions["approval"].agreed is None
    assert decisions["hr_advice"].agreed
    assert decisions["control_advice"].agreed
    assert arjan.id in await absences.substituted_by(db_session, dana.id, clock.today())


@pytest.mark.needs_regelrecht
async def test_the_odi_invoices_show_every_step(db_session):
    await seed(db_session, dataset="odi", reset=True)
    invoices = await _invoices(db_session)
    ard = await _person(db_session, "ard.administratie")
    teun = await _person(db_session, "teun.team")
    dilara = await _person(db_session, "dilara.digitaal")
    aafke = await _person(db_session, "aafke.afdeling")

    holders = (
        (
            await db_session.execute(
                select(PersonRole.person_id).where(PersonRole.role_id == ADMINISTRATIE)
            )
        )
        .scalars()
        .all()
    )
    assert holders == [ard.id]
    assert {row.recorded_by_id for row in invoices.values()} == {ard.id}

    assert invoices["PL-2026-0501"].status == "awaiting"
    waits = invoices["PL-2026-0488"]
    assert (waits.performance_by_id, waits.approved_by_id) == (teun.id, None)
    approved = invoices["PL-2026-0479"]
    assert approved.status == "approved"
    assert approved.performance_by_id == approved.approved_by_id == teun.id
    paid = invoices["PL-2026-0455"]
    assert paid.status == "paid"
    assert paid.paid_by_id == ard.id
    rejected = invoices["PL-2026-0466"]
    assert rejected.status == "rejected"
    assert rejected.follow_up == "colleague"
    assert rejected.follow_up_person_id == aafke.id
    overruled = invoices["PL-2026-0471"]
    assert overruled.status == "approved"
    assert overruled.overruled_by_id == dilara.id
    assert overruled.overrule_reason
    assert invoices["PL-2026-0460"].status == "replaced"
    corrected = invoices["PL-2026-0460-C"]
    assert corrected.replaces_id == invoices["PL-2026-0460"].id
    assert corrected.status == "awaiting"
    assert invoices["PL-2026-0479-D"].status == "withdrawn"

    lines = {
        row.reference
        for row in (await db_session.execute(select(InvoiceLine))).scalars().all()
    }
    assert {"PL-2026-0479", "PL-2026-0455", "PL-2026-0471"} <= lines
    assert "PL-2026-0479-D" not in lines
