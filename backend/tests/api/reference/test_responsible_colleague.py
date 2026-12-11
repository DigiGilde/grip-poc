"""The responsible colleague on a cost item, and no manual actual amount on it."""

from datetime import date
from uuid import uuid4

import pytest
from sqlalchemy import select

from grip.models.audit_log import AuditLog
from grip.models.cost import InvoiceLine
from grip.models.purchase_invoice import PurchaseInvoice
from grip.services import costs
from grip.services.errors import DomainValidationError

REFUSED = (
    "Deze kostenpost krijgt facturen. "
    "Het werkelijke bedrag komt uit goedgekeurde facturen."
)


async def _item(db, world, **kwargs):
    return await costs.create_cost_item(
        db, description="Hostingcontract", actor=world.beheerder, **kwargs
    )


async def test_set_responsible_writes_audit(client, world, as_person, db_session):
    item = await _item(db_session, world)
    as_person(world.beheerder)
    resp = await client.patch(
        f"/api/costs/{item.id}", json={"responsible_id": str(world.owner.id)}
    )
    assert resp.status_code == 200
    body = resp.json()
    assert body["responsible_id"] == str(world.owner.id)
    assert body["responsible_name"] == "Olga Opdrachteigenaar"
    rows = (
        (
            await db_session.execute(
                select(AuditLog).where(
                    AuditLog.entity == "cost_item",
                    AuditLog.entity_id == str(item.id),
                    AuditLog.action == "update",
                )
            )
        )
        .scalars()
        .all()
    )
    assert [r.new_value["responsible_id"] for r in rows] == [str(world.owner.id)]
    assert rows[0].old_value["responsible_id"] is None


async def test_responsible_must_be_active(client, world, as_person, db_session):
    item = await _item(db_session, world)
    world.hired.is_active = False
    await db_session.flush()
    as_person(world.beheerder)
    resp = await client.patch(
        f"/api/costs/{item.id}", json={"responsible_id": str(world.hired.id)}
    )
    assert resp.status_code == 422


async def test_manual_actual_refused_with_responsible(
    client, world, as_person, db_session
):
    item = await _item(db_session, world, responsible_id=world.owner.id)
    estimate = await costs.add_invoice_line(
        db_session, item.id, kind="estimate", amount_cents=100, actor=world.beheerder
    )
    as_person(world.beheerder)
    resp = await client.post(
        f"/api/costs/{item.id}/invoice-lines",
        json={"kind": "actual", "amount_cents": 5000},
    )
    assert resp.status_code == 422
    assert REFUSED in resp.text
    resp = await client.patch(
        f"/api/costs/{item.id}/invoice-lines/{estimate.id}", json={"kind": "actual"}
    )
    assert resp.status_code == 422
    assert REFUSED in resp.text


async def test_estimate_allowed_with_responsible(client, world, as_person, db_session):
    item = await _item(db_session, world, responsible_id=world.owner.id)
    as_person(world.beheerder)
    resp = await client.post(
        f"/api/costs/{item.id}/invoice-lines",
        json={"kind": "estimate", "amount_cents": 5000},
    )
    assert resp.status_code == 201
    line_id = resp.json()["created_invoice_line_id"]
    resp = await client.patch(
        f"/api/costs/{item.id}/invoice-lines/{line_id}", json={"amount_cents": 6000}
    )
    assert resp.status_code == 200
    resp = await client.delete(f"/api/costs/{item.id}/invoice-lines/{line_id}")
    assert resp.status_code == 200


async def test_line_from_invoice_is_locked(client, world, as_person, db_session):
    item = await _item(db_session, world, responsible_id=world.owner.id)
    invoice = PurchaseInvoice(
        cost_item_id=item.id,
        supplier="Voorbeeld Leverancier",
        invoice_number="F-1",
        invoice_date=date(2026, 3, 1),
        amount_cents=5000,
        obligation_kind="overig",
        status="approved",
    )
    db_session.add(invoice)
    await db_session.flush()
    line = InvoiceLine(
        cost_item_id=item.id,
        kind="actual",
        amount_cents=5000,
        purchase_invoice_id=invoice.id,
    )
    db_session.add(line)
    await db_session.flush()
    as_person(world.beheerder)
    path = f"/api/costs/{item.id}/invoice-lines/{line.id}"
    resp = await client.patch(path, json={"amount_cents": 1})
    assert resp.status_code == 422
    assert "Deze regel komt uit een factuur." in resp.text
    resp = await client.delete(path)
    assert resp.status_code == 422
    assert "Deze regel komt uit een factuur." in resp.text
    body = (await client.get(f"/api/costs/{item.id}")).json()
    assert body["invoice_lines"][0]["purchase_invoice_id"] == str(invoice.id)


async def test_responsible_does_not_leak(client, world, as_person, db_session):
    item = await _item(db_session, world, responsible_id=world.owner.id)
    for person in (world.hired, world.outsider):
        as_person(person)
        assert (await client.get(f"/api/costs/{item.id}")).status_code == 404
        text = (await client.get("/api/costs")).text
        assert "responsible" not in text
        assert "Olga Opdrachteigenaar" not in text
    as_person(world.lezer)
    assert (await client.get(f"/api/costs/{item.id}")).json()["responsible_name"]


async def test_actual_amount_change_refused_with_responsible(
    client, world, as_person, db_session
):
    item = await _item(db_session, world)
    line = await costs.add_invoice_line(
        db_session, item.id, kind="actual", amount_cents=5000, actor=world.beheerder
    )
    as_person(world.beheerder)
    resp = await client.patch(
        f"/api/costs/{item.id}", json={"responsible_id": str(world.owner.id)}
    )
    assert resp.status_code == 200
    path = f"/api/costs/{item.id}/invoice-lines/{line.id}"
    for change in ({"amount_cents": 6000}, {"period": "2026-04-01"}):
        resp = await client.patch(path, json=change)
        assert resp.status_code == 422
        assert REFUSED in resp.text
    resp = await client.patch(path, json={"description": "Toelichting"})
    assert resp.status_code == 200
    assert (await client.delete(path)).status_code == 200


async def test_reference_refuses_a_responsible(db_session, world):
    with pytest.raises(DomainValidationError, match="geen verantwoordelijke"):
        await costs.create_cost_item(
            db_session,
            description="Zaal",
            actor=world.beheerder,
            executor_organisation_id=uuid4(),
            responsible_id=world.owner.id,
            require_connection=False,
        )


async def test_executor_with_responsible_refused(client, world, as_person, db_session):
    item = await _item(db_session, world)
    as_person(world.beheerder)
    resp = await client.patch(
        f"/api/costs/{item.id}",
        json={
            "executor_organisation_id": str(uuid4()),
            "responsible_id": str(world.owner.id),
        },
    )
    assert resp.status_code == 422
    assert "geen verantwoordelijke" in resp.text
    await db_session.refresh(item)
    assert (item.executor_organisation_id, item.responsible_id) == (None, None)


async def test_executor_on_item_with_responsible_refused(
    client, world, as_person, db_session
):
    item = await _item(db_session, world, responsible_id=world.owner.id)
    as_person(world.beheerder)
    resp = await client.patch(
        f"/api/costs/{item.id}", json={"executor_organisation_id": str(uuid4())}
    )
    assert resp.status_code == 422
    assert "Een kostenpost met een verantwoordelijke collega" in resp.text
    await db_session.refresh(item)
    assert item.executor_organisation_id is None
    assert item.responsible_id == world.owner.id


async def test_executor_on_item_with_purchase_invoice_refused(
    client, world, as_person, db_session
):
    item = await _item(db_session, world, responsible_id=world.owner.id)
    db_session.add(
        PurchaseInvoice(
            cost_item_id=item.id,
            supplier="Voorbeeld Leverancier",
            invoice_number="F-1",
            invoice_date=date(2026, 3, 1),
            amount_cents=5000,
            obligation_kind="overig",
            status="awaiting",
        )
    )
    await db_session.flush()
    as_person(world.beheerder)
    # Clearing the colleague in the same save does not lift it: the invoice stays.
    resp = await client.patch(
        f"/api/costs/{item.id}",
        json={"executor_organisation_id": str(uuid4()), "responsible_id": None},
    )
    assert resp.status_code == 422
    assert "Een kostenpost met inkoopfacturen" in resp.text
    await db_session.refresh(item)
    assert item.executor_organisation_id is None
