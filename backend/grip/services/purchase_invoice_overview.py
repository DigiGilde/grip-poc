"""A purchase invoice as the screen reads it: names, approver, budget fit, the
course of the invoice and its document.

The course comes from the facts of the chronicle (who, when); reasons and
arguments come from the row, never from a fact.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from typing import Any
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from grip import calc
from grip.chronicle.writer import SUBJECT_KIND, fact_of
from grip.core import clock
from grip.mandates import approval
from grip.models.cost import InvoiceLine
from grip.models.person import Person
from grip.models.purchase_invoice import PurchaseInvoice
from grip.models.stored_document import StoredDocument
from grip.models.stream_event import StreamEvent
from grip.repositories.purchase_invoice import PurchaseInvoiceRepository
from grip.services import costs, purchase_invoices, stored_documents
from grip.services.errors import NotFoundError
from grip.services.pricing import to_calc_cost_item, to_calc_invoice_line
from grip.services.stored_documents import PURCHASE_INVOICE

NO_RESPONSIBLE = purchase_invoices.NO_RESPONSIBLE
_OPEN = ("awaiting", "rejected")
_MAY_CARRY_PERFORMANCE = ("inkoopfactuur_goedgekeurd", "afkeuring_overruled")
_NO_APPROVER = {
    "beyond_organisation": (
        "Het bedrag valt buiten wat iemand in de organisatie mag goedkeuren."
    ),
    "joint_required": purchase_invoices.JOINT_REQUIRED,
    "unavailable": purchase_invoices.UNAVAILABLE,
}


@dataclass(frozen=True)
class CourseEntry:
    fact: str
    on: datetime
    by_name: str | None
    reason: str | None = None
    argument: str | None = None
    substitutes_for_name: str | None = None
    # An approval or overrule that also stood for the performance statement.
    with_performance: bool = False


@dataclass(frozen=True)
class InvoiceView:
    invoice: PurchaseInvoice
    colleague_id: UUID | None
    # The responsible colleague, their manager and so on, up to and including
    # the approver.
    line: tuple[UUID, ...]
    # Those in the line above whoever rejected the invoice: they may overrule.
    above_rejector: tuple[UUID, ...]
    approver_name: str | None
    approver_reason: str | None
    fits_budget: bool
    course: tuple[CourseEntry, ...]
    document: StoredDocument | None


def _uuid(value: Any) -> UUID | None:
    try:
        return UUID(str(value)) if value else None
    except ValueError:
        return None


async def get_invoice(
    session: AsyncSession, cost_item_id: UUID, invoice_id: UUID
) -> PurchaseInvoice:
    """The invoice, only when it is an invoice of this cost item."""
    invoice = await PurchaseInvoiceRepository(session).get(invoice_id)
    if invoice is None or invoice.cost_item_id != cost_item_id:
        raise NotFoundError("Factuur", invoice_id)
    return invoice


async def _names(session: AsyncSession, ids: set[UUID | None]) -> dict[UUID, str]:
    wanted = {i for i in ids if i is not None}
    if not wanted:
        return {}
    rows = await session.execute(
        select(Person.id, Person.name).where(Person.id.in_(wanted))
    )
    return dict(rows.all())


async def _fits(session: AsyncSession, invoice: PurchaseInvoice) -> bool:
    item = await costs.get_cost_item(session, invoice.cost_item_id)
    rows = await session.scalars(
        select(InvoiceLine).where(
            InvoiceLine.cost_item_id == item.id,
            InvoiceLine.purchase_invoice_id.is_distinct_from(invoice.id),
        )
    )
    return calc.fits_budget(
        to_calc_cost_item(item),
        [to_calc_invoice_line(line) for line in rows],
        invoice.amount_cents,
    )


async def _approver_and_line(
    session: AsyncSession, invoice: PurchaseInvoice, colleague_id: UUID
) -> tuple[UUID | None, str | None, list[UUID], list[UUID]]:
    """Who approves (or did), why nobody can, the whole line and the line up to
    the approver."""
    whole = line = await approval.line_of(session, colleague_id)
    if invoice.status in _OPEN:
        found = await purchase_invoices.derived_approver(
            session, invoice, clock.today()
        )
        approver, why = found.person_id, _NO_APPROVER.get(found.reason)
    else:
        approver, why = invoice.approved_by_id or invoice.first_approver_id, None
    if approver in line:
        line = line[: line.index(approver) + 1]
    return approver, why, whole, line


async def colleague_and_line(
    session: AsyncSession, invoice: PurchaseInvoice
) -> tuple[UUID | None, tuple[UUID, ...]]:
    """The responsible colleague and the line up to and including the
    approver, as a decision about reading the invoice needs them."""
    colleague_id = await purchase_invoices.responsible_id(session, invoice)
    if colleague_id is None:
        return None, ()
    _, _, _, line = await _approver_and_line(session, invoice, colleague_id)
    return colleague_id, tuple(line)


async def _course(
    session: AsyncSession, invoice: PurchaseInvoice
) -> tuple[CourseEntry, ...]:
    events = (
        await session.scalars(
            select(StreamEvent)
            .where(
                StreamEvent.subject_kind == SUBJECT_KIND,
                StreamEvent.subject_id == str(invoice.id),
            )
            .order_by(StreamEvent.seq)
        )
    ).all()
    detail: list[dict[str, Any]] = [
        (event.new_value or {}).get("fields", {}) for event in events
    ]
    names = await _names(
        session,
        {event.actor_person_id for event in events}
        | {_uuid(fields.get("substitutes_for")) for fields in detail},
    )
    last_rejection = max(
        (
            index
            for index, event in enumerate(events)
            if fact_of(event.type) == "inkoopfactuur_afgekeurd"
        ),
        default=None,
    )
    entries = []
    for index, (event, fields) in enumerate(zip(events, detail, strict=True)):
        fact = fact_of(event.type)
        reason = argument = None
        if fact == "inkoopfactuur_afgekeurd" and index == last_rejection:
            reason = invoice.rejection_reason
        elif fact == "inkoopfactuur_ingetrokken":
            reason = invoice.withdrawal_reason
        elif fact == "afkeuring_overruled":
            argument = invoice.overrule_reason
        substitutes = _uuid(fields.get("substitutes_for"))
        entries.append(
            CourseEntry(
                fact=fact,
                on=event.occurred_at,
                by_name=names.get(event.actor_person_id)
                if event.actor_person_id
                else None,
                reason=reason,
                argument=argument,
                substitutes_for_name=names.get(substitutes) if substitutes else None,
                with_performance=fact in _MAY_CARRY_PERFORMANCE
                and fields.get("performance") is True,
            )
        )
    return tuple(entries)


async def invoice_document(
    session: AsyncSession, invoice_id: UUID, *, with_content: bool = False
) -> StoredDocument:
    documents = (
        await stored_documents.documents_of(session, PURCHASE_INVOICE, [invoice_id])
    ).get(invoice_id)
    if not documents:
        raise NotFoundError("Bijlage", invoice_id)
    return await stored_documents.owned_document(
        session,
        PURCHASE_INVOICE,
        invoice_id,
        documents[0].id,
        with_content=with_content,
    )


async def view_of(session: AsyncSession, invoice: PurchaseInvoice) -> InvoiceView:
    colleague_id = await purchase_invoices.responsible_id(session, invoice)
    approver: UUID | None = None
    why: str | None = NO_RESPONSIBLE
    whole: list[UUID] = []
    line: list[UUID] = []
    if colleague_id is not None:
        approver, why, whole, line = await _approver_and_line(
            session, invoice, colleague_id
        )
    rejector = purchase_invoices.rejected_in_place_of(invoice)
    above = whole[whole.index(rejector) + 1 :] if rejector in whole else []
    names = await _names(session, {approver})
    documents = await stored_documents.documents_of(
        session, PURCHASE_INVOICE, [invoice.id]
    )
    found = documents.get(invoice.id)
    return InvoiceView(
        invoice=invoice,
        colleague_id=colleague_id,
        line=tuple(line),
        above_rejector=tuple(above),
        approver_name=names.get(approver) if approver else None,
        approver_reason=why,
        fits_budget=await _fits(session, invoice),
        course=await _course(session, invoice),
        document=found[0] if found else None,
    )


async def views_of(session: AsyncSession, cost_item_id: UUID) -> list[InvoiceView]:
    invoices = await session.scalars(
        select(PurchaseInvoice)
        .where(PurchaseInvoice.cost_item_id == cost_item_id)
        .order_by(PurchaseInvoice.recorded_at.desc(), PurchaseInvoice.id)
    )
    return [await view_of(session, invoice) for invoice in invoices]
