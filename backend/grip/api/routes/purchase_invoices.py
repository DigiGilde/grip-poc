"""Purchase invoices on a cost item: recorded by the administratie, declared,
approved and paid by others (class B, like the cost item).

Who may do what is decided by ``grip.access.purchase_invoices``; the steps and
the separation of duties by ``grip.services.purchase_invoices``.
"""

from __future__ import annotations

from datetime import date
from typing import Annotated, Any
from uuid import UUID

from fastapi import (
    APIRouter,
    Depends,
    File,
    Form,
    HTTPException,
    Response,
    UploadFile,
    status,
)
from sqlalchemy.ext.asyncio import AsyncSession

from grip.access import (
    Action,
    DataClass,
    Decider,
    Resource,
    Subject,
    build_response,
    permitted_classes,
    schema_classes,
)
from grip.access.deps import AccessDecider, CurrentSubject, require
from grip.access.purchase_invoices import invoice_resource
from grip.api.reference_support import may
from grip.core.auth import CurrentPerson
from grip.core.database import get_db
from grip.models.purchase_invoice import PurchaseInvoice
from grip.schema.people import ColleagueChoiceOut
from grip.schema.purchase_invoices import (
    CourseEntryOut,
    InvoiceDocumentOut,
    OverruleCreate,
    PaymentCreate,
    PurchaseInvoiceOut,
    RejectionCreate,
    WithdrawalCreate,
)
from grip.services import costs, purchase_invoices, stale, stored_documents
from grip.services.errors import DomainValidationError
from grip.services.purchase_invoice_overview import (
    InvoiceView,
    get_invoice,
    invoice_document,
    view_of,
    views_of,
)
from grip.services.purchase_invoices import UploadedDocument

router = APIRouter(prefix="/costs/{cost_item_id}/purchase-invoices", tags=["costs"])

_FIN = DataClass.ASSIGNMENT_FINANCIAL
_ONE = "/{invoice_id}"


def _resource(view: InvoiceView) -> Resource:
    invoice = view.invoice
    return invoice_resource(
        invoice.id,
        invoice.cost_item_id,
        colleague_id=view.colleague_id,
        line=view.line,
        recorded_by_id=invoice.recorded_by_id,
        paid_by_id=invoice.paid_by_id,
        follow_up_person_id=invoice.follow_up_person_id,
        status=invoice.status,
    )


async def _out(
    decider: Decider, subject: Subject, view: InvoiceView
) -> dict[str, Any] | None:
    """The invoice as the subject may see it; ``None`` when not at all."""
    resource = _resource(view)
    permitted = await permitted_classes(
        decider, subject, resource, schema_classes(PurchaseInvoiceOut)
    )
    if _FIN not in permitted:
        return None
    invoice = view.invoice
    me = subject.person_id
    awaiting = invoice.status == "awaiting"

    async def may_do(action: Action) -> bool:
        return await may(decider, subject, action, resource)

    records = await may_do(Action.RECORD_PURCHASE_INVOICE)
    declares = await may_do(Action.DECLARE_PERFORMANCE)
    approves = await may_do(Action.APPROVE_PURCHASE_INVOICE)
    open_for_approval = awaiting and invoice.approved_by_id is None
    value = PurchaseInvoiceOut(
        id=invoice.id,
        version=invoice.version,
        cost_item_id=invoice.cost_item_id,
        supplier=invoice.supplier,
        invoice_number=invoice.invoice_number,
        invoice_date=invoice.invoice_date,
        amount_cents=invoice.amount_cents,
        obligation_kind=invoice.obligation_kind,
        status=invoice.status,
        paid_on=invoice.paid_on,
        fits_budget=view.fits_budget,
        approver_name=view.approver_name,
        approver_reason=view.approver_reason,
        course=[
            CourseEntryOut(
                fact=entry.fact,
                on=entry.on,
                by_name=entry.by_name,
                reason=entry.reason,
                argument=entry.argument,
                substitutes_for_name=entry.substitutes_for_name,
                with_performance=entry.with_performance,
            )
            for entry in view.course
        ],
        document=(
            InvoiceDocumentOut(
                filename=view.document.filename, size_bytes=view.document.size_bytes
            )
            if view.document is not None
            else None
        ),
        may_declare_performance=(
            awaiting and invoice.performance_by_id is None and declares
        ),
        may_approve=open_for_approval and approves,
        may_reject=awaiting and declares,
        may_overrule=(
            invoice.status == "rejected" and approves and me in view.above_rejector
        ),
        may_retract_rejection=(
            invoice.status == "rejected"
            and me in (invoice.rejected_by_id, invoice.rejected_for_id)
            and declares
            and purchase_invoices.separation_refusal(invoice, me) is None
        ),
        may_request_approval=open_for_approval and records,
        may_withdraw=(
            invoice.status not in ("paid", "withdrawn", "replaced") and records
        ),
        may_pay=(
            invoice.status == "approved"
            and records
            and purchase_invoices.separation_refusal(invoice, me, paying=True) is None
        ),
        may_replace=invoice.status == "rejected" and records,
    )
    return build_response(value, permitted)


async def _one(
    db: AsyncSession, decider: Decider, subject: Subject, invoice: PurchaseInvoice
) -> dict[str, Any]:
    item = await _out(decider, subject, await view_of(db, invoice))
    if item is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, detail="Niet gevonden")
    return item


async def _load(
    db: AsyncSession,
    decider: Decider,
    subject: Subject,
    cost_item_id: UUID,
    invoice_id: UUID,
) -> InvoiceView:
    """The invoice, for someone who may read it; anyone else learns nothing."""
    invoice = await get_invoice(db, cost_item_id, invoice_id)
    view = await view_of(db, invoice)
    await require(
        decider, subject, Action.READ, _resource(view), _FIN, hide_existence=True
    )
    return view


async def _act(
    db: AsyncSession,
    decider: Decider,
    subject: Subject,
    cost_item_id: UUID,
    invoice_id: UUID,
    action: Action,
) -> PurchaseInvoice:
    """Load the invoice and require the action; a stale save is refused here."""
    view = await _load(db, decider, subject, cost_item_id, invoice_id)
    if not await may(decider, subject, action, _resource(view)):
        # Say why when it is the separation of duties.
        refusal = (
            purchase_invoices.separation_refusal(view.invoice, subject.person_id)
            if action is not Action.RECORD_PURCHASE_INVOICE
            else None
        )
        if refusal:
            raise DomainValidationError(refusal)
        await require(decider, subject, action, _resource(view))
    await stale.check(db, view.invoice, "deze factuur")
    return view.invoice


async def _document(file: UploadFile) -> UploadedDocument:
    # One byte past the limit, so a file that is too large is refused
    # without loading all of it.
    content = await file.read(stored_documents.MAX_DOCUMENT_BYTES + 1)
    return UploadedDocument(content, file.filename or "", file.content_type or "")


@router.get("", response_model=None)
async def list_purchase_invoices(
    cost_item_id: UUID,
    subject: CurrentSubject,
    decider: AccessDecider,
    db: AsyncSession = Depends(get_db),
) -> dict[str, Any]:
    """The invoices of the cost item the asker may read."""
    await costs.get_cost_item(db, cost_item_id)
    items = []
    for view in await views_of(db, cost_item_id):
        item = await _out(decider, subject, view)
        if item is not None:
            items.append(item)
    return {
        "items": items,
        "may_record": await may(
            decider,
            subject,
            Action.RECORD_PURCHASE_INVOICE,
            invoice_resource(None, cost_item_id),
        ),
    }


@router.post("", response_model=None, status_code=status.HTTP_201_CREATED)
async def record_purchase_invoice(
    cost_item_id: UUID,
    actor: CurrentPerson,
    subject: CurrentSubject,
    decider: AccessDecider,
    supplier: Annotated[str, Form(min_length=1, max_length=200)],
    invoice_number: Annotated[str, Form(min_length=1, max_length=100)],
    invoice_date: Annotated[date, Form()],
    amount_cents: Annotated[int, Form()],
    obligation_kind: Annotated[str, Form(max_length=10)],
    file: UploadFile = File(...),
    db: AsyncSession = Depends(get_db),
) -> dict[str, Any]:
    await require(
        decider,
        subject,
        Action.RECORD_PURCHASE_INVOICE,
        invoice_resource(None, cost_item_id),
    )
    invoice = await purchase_invoices.record(
        db,
        cost_item_id=cost_item_id,
        supplier=supplier,
        invoice_number=invoice_number,
        invoice_date=invoice_date,
        amount_cents=amount_cents,
        obligation_kind=obligation_kind,
        document=await _document(file),
        actor=actor,
    )
    return await _one(db, decider, subject, invoice)


@router.get(_ONE, response_model=None)
async def get_purchase_invoice(
    cost_item_id: UUID,
    invoice_id: UUID,
    subject: CurrentSubject,
    decider: AccessDecider,
    db: AsyncSession = Depends(get_db),
) -> dict[str, Any]:
    view = await _load(db, decider, subject, cost_item_id, invoice_id)
    return await _one(db, decider, subject, view.invoice)


@router.get(_ONE + "/document", response_model=None)
async def download_purchase_invoice(
    cost_item_id: UUID,
    invoice_id: UUID,
    subject: CurrentSubject,
    decider: AccessDecider,
    db: AsyncSession = Depends(get_db),
) -> Response:
    """The invoice itself. Access follows the invoice."""
    await _load(db, decider, subject, cost_item_id, invoice_id)
    document = await invoice_document(db, invoice_id, with_content=True)
    return Response(
        content=document.content,
        media_type=document.content_type,
        headers=stored_documents.download_headers(document),
    )


@router.post(_ONE + "/replacement", response_model=None, status_code=201)
async def replace_purchase_invoice(
    cost_item_id: UUID,
    invoice_id: UUID,
    actor: CurrentPerson,
    subject: CurrentSubject,
    decider: AccessDecider,
    supplier: Annotated[str, Form(min_length=1, max_length=200)],
    invoice_number: Annotated[str, Form(min_length=1, max_length=100)],
    invoice_date: Annotated[date, Form()],
    amount_cents: Annotated[int, Form()],
    obligation_kind: Annotated[str, Form(max_length=10)],
    file: UploadFile = File(...),
    db: AsyncSession = Depends(get_db),
) -> dict[str, Any]:
    """Record the corrected invoice that replaces a rejected one."""
    await _act(
        db, decider, subject, cost_item_id, invoice_id, Action.RECORD_PURCHASE_INVOICE
    )
    invoice = await purchase_invoices.record(
        db,
        cost_item_id=cost_item_id,
        supplier=supplier,
        invoice_number=invoice_number,
        invoice_date=invoice_date,
        amount_cents=amount_cents,
        obligation_kind=obligation_kind,
        document=await _document(file),
        actor=actor,
        replaces_id=invoice_id,
    )
    return await _one(db, decider, subject, invoice)


@router.post(_ONE + "/performance", response_model=None)
async def declare_performance(
    cost_item_id: UUID,
    invoice_id: UUID,
    actor: CurrentPerson,
    subject: CurrentSubject,
    decider: AccessDecider,
    db: AsyncSession = Depends(get_db),
) -> dict[str, Any]:
    invoice = await _act(
        db, decider, subject, cost_item_id, invoice_id, Action.DECLARE_PERFORMANCE
    )
    await purchase_invoices.declare_performance(db, invoice, actor=actor)
    return await _one(db, decider, subject, invoice)


@router.post(_ONE + "/approval", response_model=None)
async def approve_purchase_invoice(
    cost_item_id: UUID,
    invoice_id: UUID,
    actor: CurrentPerson,
    subject: CurrentSubject,
    decider: AccessDecider,
    db: AsyncSession = Depends(get_db),
) -> dict[str, Any]:
    invoice = await _act(
        db, decider, subject, cost_item_id, invoice_id, Action.APPROVE_PURCHASE_INVOICE
    )
    await purchase_invoices.approve(db, invoice, actor=actor)
    return await _one(db, decider, subject, invoice)


@router.post(_ONE + "/rejection", response_model=None)
async def reject_purchase_invoice(
    cost_item_id: UUID,
    invoice_id: UUID,
    body: RejectionCreate,
    actor: CurrentPerson,
    subject: CurrentSubject,
    decider: AccessDecider,
    db: AsyncSession = Depends(get_db),
) -> dict[str, Any]:
    invoice = await _act(
        db, decider, subject, cost_item_id, invoice_id, Action.DECLARE_PERFORMANCE
    )
    await purchase_invoices.reject(
        db,
        invoice,
        reason=body.reason,
        follow_up=body.follow_up,
        follow_up_person_id=body.follow_up_person_id,
        actor=actor,
    )
    return await _one(db, decider, subject, invoice)


@router.get(_ONE + "/follow-up-candidates", response_model=None)
async def list_follow_up_candidates(
    cost_item_id: UUID,
    invoice_id: UUID,
    subject: CurrentSubject,
    decider: AccessDecider,
    db: AsyncSession = Depends(get_db),
) -> dict[str, Any]:
    """Who can pick up the invoice after a rejection, for whoever may reject
    it: names only."""
    view = await _load(db, decider, subject, cost_item_id, invoice_id)
    await require(decider, subject, Action.DECLARE_PERFORMANCE, _resource(view))
    permitted = frozenset({DataClass.STAFFING_ROSTER})
    return {
        "items": [
            build_response(ColleagueChoiceOut(id=option_id, name=name), permitted)
            for option_id, name in await purchase_invoices.follow_up_options(db)
        ]
    }


@router.post(_ONE + "/overrule", response_model=None)
async def overrule_rejection(
    cost_item_id: UUID,
    invoice_id: UUID,
    body: OverruleCreate,
    actor: CurrentPerson,
    subject: CurrentSubject,
    decider: AccessDecider,
    db: AsyncSession = Depends(get_db),
) -> dict[str, Any]:
    invoice = await _act(
        db, decider, subject, cost_item_id, invoice_id, Action.APPROVE_PURCHASE_INVOICE
    )
    await purchase_invoices.overrule(db, invoice, argument=body.argument, actor=actor)
    return await _one(db, decider, subject, invoice)


@router.post(_ONE + "/retraction", response_model=None)
async def retract_rejection(
    cost_item_id: UUID,
    invoice_id: UUID,
    actor: CurrentPerson,
    subject: CurrentSubject,
    decider: AccessDecider,
    db: AsyncSession = Depends(get_db),
) -> dict[str, Any]:
    invoice = await _act(
        db, decider, subject, cost_item_id, invoice_id, Action.DECLARE_PERFORMANCE
    )
    await purchase_invoices.retract_rejection(db, invoice, actor=actor)
    return await _one(db, decider, subject, invoice)


@router.post(_ONE + "/approval-request", response_model=None)
async def request_approval(
    cost_item_id: UUID,
    invoice_id: UUID,
    actor: CurrentPerson,
    subject: CurrentSubject,
    decider: AccessDecider,
    db: AsyncSession = Depends(get_db),
) -> dict[str, Any]:
    invoice = await _act(
        db, decider, subject, cost_item_id, invoice_id, Action.RECORD_PURCHASE_INVOICE
    )
    await purchase_invoices.request_approval(db, invoice, actor=actor)
    return await _one(db, decider, subject, invoice)


@router.post(_ONE + "/withdrawal", response_model=None)
async def withdraw_purchase_invoice(
    cost_item_id: UUID,
    invoice_id: UUID,
    body: WithdrawalCreate,
    actor: CurrentPerson,
    subject: CurrentSubject,
    decider: AccessDecider,
    db: AsyncSession = Depends(get_db),
) -> dict[str, Any]:
    invoice = await _act(
        db, decider, subject, cost_item_id, invoice_id, Action.RECORD_PURCHASE_INVOICE
    )
    await purchase_invoices.withdraw(db, invoice, reason=body.reason, actor=actor)
    return await _one(db, decider, subject, invoice)


@router.post(_ONE + "/payment", response_model=None)
async def mark_purchase_invoice_paid(
    cost_item_id: UUID,
    invoice_id: UUID,
    body: PaymentCreate,
    actor: CurrentPerson,
    subject: CurrentSubject,
    decider: AccessDecider,
    db: AsyncSession = Depends(get_db),
) -> dict[str, Any]:
    invoice = await _act(
        db, decider, subject, cost_item_id, invoice_id, Action.RECORD_PURCHASE_INVOICE
    )
    await purchase_invoices.mark_paid(db, invoice, paid_on=body.paid_on, actor=actor)
    return await _one(db, decider, subject, invoice)
