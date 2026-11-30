from __future__ import annotations

from datetime import date

import pytest
from sqlalchemy import select

from grip.chronicle.writer import SUBJECT_KIND, event_type
from grip.models.cost import CostItem, InvoiceLine
from grip.models.organisation import Organisation
from grip.models.stream_event import StreamEvent
from grip.services import costs, purchase_invoices
from grip.services.errors import DomainValidationError
from grip.services.purchase_invoices import UploadedDocument
from grip.services.stored_documents import PURCHASE_INVOICE, documents_of

PDF = UploadedDocument(b"%PDF-1.4 test", "factuur.pdf", "application/pdf")


async def _setup(db, create_person):
    admin = await create_person("admin@example.org", name="Ada Administratie")
    colleague = await create_person("collega@example.org", name="Coen Collega")
    item = await costs.create_cost_item(
        db, description="Hosting", actor=admin, responsible_id=colleague.id
    )
    return admin, colleague, item


async def _record(db, item, admin, **overrides):
    values = {
        "cost_item_id": item.id,
        "supplier": "Leverancier BV (voorbeeld)",
        "invoice_number": "2026-001",
        "invoice_date": date(2026, 11, 1),
        "amount_cents": 12_345,
        "obligation_kind": "ict",
        "document": PDF,
        "actor": admin,
    }
    values.update(overrides)
    return await purchase_invoices.record(db, **values)


async def _facts(db, name):
    return (
        (
            await db.execute(
                select(StreamEvent).where(
                    StreamEvent.subject_kind == SUBJECT_KIND,
                    StreamEvent.type == event_type(name),
                )
            )
        )
        .scalars()
        .all()
    )


async def test_record_writes_row_fact_and_document(db_session, create_person):
    admin, _, item = await _setup(db_session, create_person)
    invoice = await _record(db_session, item, admin)
    assert invoice.status == "awaiting"
    assert invoice.recorded_by_id == admin.id
    (event,) = await _facts(db_session, "inkoopfactuur_opgevoerd")
    assert str(event.subject_id) == str(invoice.id)
    fields = event.new_value["fields"]
    assert fields["amount_cents"] == 12_345
    assert fields["cost_item_id"] == str(item.id)
    assert fields["obligation_kind"] == "ict"
    assert "supplier" not in fields
    assert "invoice_number" not in fields
    docs = await documents_of(db_session, PURCHASE_INVOICE, [invoice.id])
    assert [d.filename for d in docs[invoice.id]] == ["factuur.pdf"]


async def test_stored_events_hold_no_supplier_number_or_reason(
    db_session, create_person
):
    admin, _, item = await _setup(db_session, create_person)
    invoice = await _record(db_session, item, admin, invoice_number="LB-77-0412")
    await purchase_invoices.withdraw(
        db_session, invoice, reason="Dubbel opgevoerd", actor=admin
    )
    stored = {
        event.type: event
        for event in await db_session.scalars(
            select(StreamEvent).where(
                StreamEvent.type.in_(
                    ("purchase_invoice.recorded", "purchase_invoice.withdrawn")
                )
            )
        )
    }
    assert set(stored) == {"purchase_invoice.recorded", "purchase_invoice.withdrawn"}
    for event in stored.values():
        payload = event.payload or {}
        assert payload["purchase_invoice_id"] == str(invoice.id)
        assert not {"supplier", "invoice_number", "reason"} & set(payload)
        text = str(payload) + str(event.new_value or {}) + str(event.old_value or {})
        for typed in ("Leverancier BV", "LB-77-0412", "Dubbel opgevoerd"):
            assert typed not in text


async def test_record_needs_responsible(db_session, create_person):
    admin = await create_person("admin@example.org", name="Ada Administratie")
    item = await costs.create_cost_item(db_session, description="Hosting", actor=admin)
    with pytest.raises(DomainValidationError, match="geen verantwoordelijke"):
        await _record(db_session, item, admin)


async def test_record_refuses_non_positive_amount(db_session, create_person):
    admin, _, item = await _setup(db_session, create_person)
    for amount in (0, -5):
        with pytest.raises(DomainValidationError):
            await _record(db_session, item, admin, amount_cents=amount)


async def test_record_refuses_reference_item(db_session, create_person):
    admin = await create_person("admin@example.org", name="Ada Administratie")
    organisation = Organisation(name="Elders (voorbeeld)")
    db_session.add(organisation)
    await db_session.flush()
    item = CostItem(executor_organisation_id=organisation.id)
    db_session.add(item)
    await db_session.flush()
    with pytest.raises(DomainValidationError):
        await _record(db_session, item, admin)


async def test_record_refuses_empty_text_and_unknown_kind(db_session, create_person):
    admin, _, item = await _setup(db_session, create_person)
    for overrides in (
        {"supplier": "  "},
        {"invoice_number": ""},
        {"obligation_kind": "anders"},
    ):
        with pytest.raises(DomainValidationError):
            await _record(db_session, item, admin, **overrides)


async def test_record_refuses_bad_document(db_session, create_person):
    admin, _, item = await _setup(db_session, create_person)
    bad = UploadedDocument(b"nope", "x.pdf", "application/pdf")
    with pytest.raises(DomainValidationError):
        await _record(db_session, item, admin, document=bad)


async def test_replace_only_rejected(db_session, create_person):
    admin, _, item = await _setup(db_session, create_person)
    old = await _record(db_session, item, admin)
    with pytest.raises(DomainValidationError):
        await _record(db_session, item, admin, replaces_id=old.id)
    old.status = "rejected"
    await db_session.flush()
    new = await _record(
        db_session, item, admin, invoice_number="2026-001b", replaces_id=old.id
    )
    assert new.replaces_id == old.id
    assert old.status == "replaced"
    (replaced,) = await _facts(db_session, "inkoopfactuur_vervangen")
    assert str(replaced.subject_id) == str(old.id)
    assert len(await _facts(db_session, "inkoopfactuur_opgevoerd")) == 2


async def test_request_approval(db_session, create_person):
    admin, _, item = await _setup(db_session, create_person)
    invoice = await _record(db_session, item, admin)
    await purchase_invoices.request_approval(db_session, invoice, actor=admin)
    assert invoice.approval_requested_at is not None
    assert len(await _facts(db_session, "akkoord_gevraagd")) == 1
    invoice.status = "paid"
    with pytest.raises(DomainValidationError):
        await purchase_invoices.request_approval(db_session, invoice, actor=admin)


async def test_withdraw_needs_reason(db_session, create_person):
    admin, _, item = await _setup(db_session, create_person)
    invoice = await _record(db_session, item, admin)
    with pytest.raises(DomainValidationError):
        await purchase_invoices.withdraw(db_session, invoice, reason=" ", actor=admin)
    await purchase_invoices.withdraw(
        db_session, invoice, reason="Dubbel opgevoerd", actor=admin
    )
    assert invoice.status == "withdrawn"
    assert invoice.withdrawal_reason == "Dubbel opgevoerd"
    (event,) = await _facts(db_session, "inkoopfactuur_ingetrokken")
    assert "Dubbel" not in str(event.new_value)
    with pytest.raises(DomainValidationError):
        await purchase_invoices.withdraw(
            db_session, invoice, reason="Nog eens", actor=admin
        )


async def test_withdraw_approved_drops_its_line(db_session, create_person):
    admin, _, item = await _setup(db_session, create_person)
    invoice = await _record(db_session, item, admin)
    invoice.status = "approved"
    db_session.add(
        InvoiceLine(
            cost_item_id=item.id,
            kind="actual",
            amount_cents=invoice.amount_cents,
            purchase_invoice_id=invoice.id,
        )
    )
    await db_session.flush()
    await purchase_invoices.withdraw(db_session, invoice, reason="Fout", actor=admin)
    assert (await db_session.execute(select(InvoiceLine))).scalars().all() == []


async def test_paid_only_when_approved(db_session, create_person):
    admin, _, item = await _setup(db_session, create_person)
    invoice = await _record(db_session, item, admin)
    with pytest.raises(DomainValidationError):
        await purchase_invoices.mark_paid(
            db_session, invoice, paid_on=date(2026, 12, 1), actor=admin
        )
    invoice.status = "approved"
    await purchase_invoices.mark_paid(
        db_session, invoice, paid_on=date(2026, 12, 1), actor=admin
    )
    assert invoice.status == "paid"
    assert invoice.paid_on == date(2026, 12, 1)
    assert invoice.paid_by_id == admin.id
    assert len(await _facts(db_session, "inkoopfactuur_betaald")) == 1


async def test_payer_must_not_have_approved(db_session, create_person):
    admin, colleague, item = await _setup(db_session, create_person)
    invoice = await _record(db_session, item, admin)
    invoice.status = "approved"
    invoice.approved_by_id = colleague.id
    invoice.performance_by_id = admin.id
    for payer in (colleague, admin):
        with pytest.raises(DomainValidationError):
            await purchase_invoices.mark_paid(
                db_session, invoice, paid_on=date(2026, 12, 1), actor=payer
            )


async def test_separation_refusal(db_session, create_person):
    admin, colleague, item = await _setup(db_session, create_person)
    invoice = await _record(db_session, item, admin)
    assert purchase_invoices.separation_refusal(invoice, admin.id) is not None
    assert purchase_invoices.separation_refusal(invoice, colleague.id) is None
    invoice.performance_by_id = colleague.id
    assert purchase_invoices.separation_refusal(invoice, colleague.id) is None
    assert (
        purchase_invoices.separation_refusal(invoice, colleague.id, paying=True)
        is not None
    )
