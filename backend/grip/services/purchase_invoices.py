"""Purchase invoices: recorded by the administration, then declared, approved
and paid by others (spec 2026-11-29-inkoopfacturen).

Each step writes the row, one fact in the chronicle, an audit row and a domain
event. Who may take a step is decided elsewhere; this module holds the domain
rules and the separation of duties. Supplier, number and reasons stay in the
row: a fact holds none of them.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date
from typing import Any
from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from grip.chronicle.effects import plain
from grip.chronicle.writer import record_without_rows
from grip.core import clock
from grip.core.audit import CREATE, UPDATE, record_audit
from grip.models.person import Person
from grip.models.purchase_invoice import OBLIGATION_KINDS, PurchaseInvoice
from grip.repositories.purchase_invoice import PurchaseInvoiceRepository
from grip.services import costs, events
from grip.services.errors import DomainValidationError, NotFoundError
from grip.services.stored_documents import PURCHASE_INVOICE, store_document

NO_RESPONSIBLE = "Deze kostenpost heeft geen verantwoordelijke collega."
NOT_OWN_ITEM = "Een factuur kan alleen op een eigen kostenpost."
RECORDER_ON_APPROVAL_SIDE = (
    "Wie de factuur heeft opgevoerd of betaald zet, geeft er geen "
    "prestatieverklaring of akkoord op."
)
APPROVER_PAYS = (
    "Wie de prestatie verklaarde of akkoord gaf, zet de factuur niet op betaald."
)


@dataclass(frozen=True)
class UploadedDocument:
    content: bytes
    filename: str
    content_type: str


def separation_refusal(
    invoice: PurchaseInvoice, person_id: UUID | None, *, paying: bool = False
) -> str | None:
    """Why this person may not take the next step, or None.

    Whoever records or pays does not declare performance or approve; whoever
    declared performance or approved does not pay.
    """
    if person_id is None:
        return None
    if paying:
        if person_id in (invoice.performance_by_id, invoice.approved_by_id):
            return APPROVER_PAYS
        return None
    if person_id in (invoice.recorded_by_id, invoice.paid_by_id):
        return RECORDER_ON_APPROVAL_SIDE
    return None


def _values(invoice: PurchaseInvoice) -> dict[str, Any]:
    """What a fact and an audit row say of the invoice: no typed text."""
    return {
        "cost_item_id": invoice.cost_item_id,
        "invoice_date": invoice.invoice_date,
        "amount_cents": invoice.amount_cents,
        "obligation_kind": invoice.obligation_kind,
        "status": invoice.status,
    }


def _fact(
    session: AsyncSession,
    name: str,
    invoice: PurchaseInvoice,
    actor: Person | None,
    extra: dict[str, Any] | None = None,
) -> None:
    record_without_rows(
        session,
        name,
        subject_id=invoice.id,
        assignment_id=None,
        fields={"id": invoice.id, **_values(invoice), **(extra or {})},
        actor=actor,
    )


def _audit(
    session: AsyncSession,
    invoice: PurchaseInvoice,
    actor: Person | None,
    *,
    action: str,
    old: dict[str, Any] | None = None,
) -> None:
    record_audit(
        session,
        actor=actor,
        action=action,
        entity="purchase_invoice",
        entity_id=invoice.id,
        old_value=plain(old) if old is not None else None,
        new_value=plain(_values(invoice)),
    )


def _payload(
    invoice: PurchaseInvoice, actor: Person | None, **extra: Any
) -> dict[str, Any]:
    return {
        "purchase_invoice_id": str(invoice.id),
        "cost_item_id": str(invoice.cost_item_id),
        "amount_cents": invoice.amount_cents,
        "actor_id": str(actor.id) if actor else None,
        **extra,
    }


def _required(value: str | None, message: str) -> str:
    text = (value or "").strip()
    if not text:
        raise DomainValidationError(message)
    return text


async def record(
    session: AsyncSession,
    *,
    cost_item_id: UUID,
    supplier: str,
    invoice_number: str,
    invoice_date: date,
    amount_cents: int,
    obligation_kind: str,
    document: UploadedDocument,
    actor: Person,
    replaces_id: UUID | None = None,
) -> PurchaseInvoice:
    item = await costs.get_cost_item(session, cost_item_id)
    if item.executor_organisation_id is not None:
        raise DomainValidationError(NOT_OWN_ITEM)
    if item.responsible_id is None:
        raise DomainValidationError(NO_RESPONSIBLE)
    if amount_cents <= 0:
        raise DomainValidationError("Het bedrag moet groter zijn dan nul.")
    supplier = _required(supplier, "Vul de leverancier in.")
    invoice_number = _required(invoice_number, "Vul het factuurnummer in.")
    if obligation_kind not in OBLIGATION_KINDS:
        raise DomainValidationError(f"Onbekende soort verplichting: {obligation_kind}")
    repository = PurchaseInvoiceRepository(session)
    old: PurchaseInvoice | None = None
    if replaces_id is not None:
        old = await repository.get(replaces_id)
        if old is None:
            raise NotFoundError("Factuur", replaces_id)
        if old.status != "rejected" or old.cost_item_id != cost_item_id:
            raise DomainValidationError(
                "Alleen een afgekeurde factuur op dezelfde kostenpost "
                "kan worden vervangen."
            )
    stored = await store_document(
        session,
        use=PURCHASE_INVOICE,
        content=document.content,
        filename=document.filename,
        content_type=document.content_type,
        actor=actor,
    )
    invoice = await repository.add(
        PurchaseInvoice(
            cost_item_id=cost_item_id,
            supplier=supplier,
            invoice_number=invoice_number,
            invoice_date=invoice_date,
            amount_cents=amount_cents,
            obligation_kind=obligation_kind,
            status="awaiting",
            recorded_by_id=actor.id,
            replaces_id=replaces_id,
        )
    )
    stored.owner_kind = PURCHASE_INVOICE.owner_kind
    stored.owner_id = invoice.id
    if old is not None:
        before = _values(old)
        old.status = "replaced"
        await session.flush()
        _fact(session, "inkoopfactuur_vervangen", old, actor)
        _audit(session, old, actor, action=UPDATE, old=before)
        await events.emit(
            session,
            events.PURCHASE_INVOICE_REPLACED,
            _payload(old, actor, replaced_by_id=str(invoice.id)),
        )
    _fact(
        session,
        "inkoopfactuur_opgevoerd",
        invoice,
        actor,
        {"recorded_by_id": actor.id, "replaces_id": replaces_id},
    )
    _audit(session, invoice, actor, action=CREATE)
    await events.emit(
        session,
        events.PURCHASE_INVOICE_RECORDED,
        _payload(
            invoice,
            actor,
            supplier=supplier,
            invoice_number=invoice_number,
            replaces_id=str(replaces_id) if replaces_id else None,
        ),
    )
    return invoice


async def request_approval(
    session: AsyncSession, invoice: PurchaseInvoice, *, actor: Person
) -> None:
    if invoice.status != "awaiting" or invoice.approved_by_id is not None:
        raise DomainValidationError("Voor deze factuur is geen akkoord meer nodig.")
    before = _values(invoice)
    invoice.approval_requested_at = clock.now()
    await session.flush()
    _fact(session, "akkoord_gevraagd", invoice, actor)
    _audit(session, invoice, actor, action=UPDATE, old=before)
    await events.emit(
        session, events.PURCHASE_INVOICE_APPROVAL_REQUESTED, _payload(invoice, actor)
    )


async def withdraw(
    session: AsyncSession, invoice: PurchaseInvoice, *, reason: str, actor: Person
) -> None:
    if invoice.status in ("paid", "withdrawn", "replaced"):
        raise DomainValidationError("Deze factuur kan niet meer worden ingetrokken.")
    reason = _required(reason, "Geef een reden voor het intrekken.")
    before = _values(invoice)
    was_approved = invoice.status == "approved"
    invoice.status = "withdrawn"
    invoice.withdrawn_by_id = actor.id
    invoice.withdrawn_at = clock.now()
    invoice.withdrawal_reason = reason
    await session.flush()
    if was_approved:
        await costs.drop_invoice_line_of(session, invoice.id, actor=actor)
    _fact(
        session,
        "inkoopfactuur_ingetrokken",
        invoice,
        actor,
        {"was_approved": was_approved, "withdrawn_by_id": actor.id},
    )
    _audit(session, invoice, actor, action=UPDATE, old=before)
    await events.emit(
        session,
        events.PURCHASE_INVOICE_WITHDRAWN,
        _payload(invoice, actor, reason=reason),
    )


async def mark_paid(
    session: AsyncSession, invoice: PurchaseInvoice, *, paid_on: date, actor: Person
) -> None:
    if invoice.status != "approved":
        raise DomainValidationError("Alleen een goedgekeurde factuur kan betaald zijn.")
    refusal = separation_refusal(invoice, actor.id, paying=True)
    if refusal:
        raise DomainValidationError(refusal)
    before = _values(invoice)
    invoice.status = "paid"
    invoice.paid_on = paid_on
    invoice.paid_by_id = actor.id
    await session.flush()
    _fact(
        session,
        "inkoopfactuur_betaald",
        invoice,
        actor,
        {"paid_on": paid_on, "paid_by_id": actor.id},
    )
    _audit(session, invoice, actor, action=UPDATE, old=before)
    await events.emit(
        session,
        events.PURCHASE_INVOICE_PAID,
        _payload(invoice, actor, paid_on=paid_on.isoformat()),
    )
