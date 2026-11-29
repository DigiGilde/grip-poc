from datetime import date

import pytest
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError

from grip.models.absence import Absence
from grip.models.cost import CostItem
from grip.models.purchase_invoice import PurchaseInvoice
from grip.models.role import ADMINISTRATIE, FUNCTIONS, Role


async def _cost_item(db):
    item = CostItem(description="Hosting", budgeted_cents=100_000)
    db.add(item)
    await db.flush()
    return item


def _invoice(item, amount_cents=12_345):
    return PurchaseInvoice(
        cost_item_id=item.id,
        supplier="Leverancier BV (voorbeeld)",
        invoice_number="2026-001",
        invoice_date=date(2026, 11, 1),
        amount_cents=amount_cents,
        obligation_kind="ict",
        status="awaiting",
    )


async def test_purchase_invoice_round_trip(db_session):
    item = await _cost_item(db_session)
    db_session.add(_invoice(item))
    await db_session.flush()
    row = (await db_session.execute(select(PurchaseInvoice))).scalar_one()
    assert row.amount_cents == 12_345
    assert row.status == "awaiting"
    assert row.version == 1
    assert row.approval_proof is None
    assert row.follow_up is None


async def test_purchase_invoice_zero_amount_refused(db_session):
    item = await _cost_item(db_session)
    db_session.add(_invoice(item, amount_cents=0))
    with pytest.raises(IntegrityError):
        await db_session.flush()


async def test_absence_end_before_start_refused(db_session, create_person):
    person = await create_person("afwezig@example.org", name="Afra Afwezig")
    substitute = await create_person("vervanger@example.org", name="Vera Vervanger")
    db_session.add(
        Absence(
            person_id=person.id,
            starts_on=date(2026, 12, 10),
            ends_on=date(2026, 12, 9),
            substitute_id=substitute.id,
        )
    )
    with pytest.raises(IntegrityError):
        await db_session.flush()


async def test_administratie_is_a_function_with_a_seeded_role(db_session):
    assert ADMINISTRATIE in FUNCTIONS
    role = await db_session.get(Role, ADMINISTRATIE)
    assert role is not None
    assert role.label == "Administratie"
