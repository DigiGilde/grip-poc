"""Purchase invoices (class B, like the cost item they are on)."""

from __future__ import annotations

from datetime import date, datetime
from typing import Annotated, Literal
from uuid import UUID

from pydantic import BaseModel, Field

from grip.access import DataClass, in_class, nested

_FIN = in_class(DataClass.ASSIGNMENT_FINANCIAL)


class CourseEntryOut(BaseModel):
    fact: Annotated[str, _FIN]
    on: Annotated[datetime, _FIN]
    by_name: Annotated[str | None, _FIN]
    reason: Annotated[str | None, _FIN] = None
    argument: Annotated[str | None, _FIN] = None
    substitutes_for_name: Annotated[str | None, _FIN] = None
    # The same act also declared the performance.
    with_performance: Annotated[bool, _FIN] = False


class InvoiceDocumentOut(BaseModel):
    filename: Annotated[str, _FIN]
    size_bytes: Annotated[int, _FIN]


class PurchaseInvoiceOut(BaseModel):
    id: Annotated[UUID, _FIN]
    # Counts the changes of the record; a save sends it back as If-Match.
    version: Annotated[int, _FIN] = 1
    cost_item_id: Annotated[UUID, _FIN]
    supplier: Annotated[str, _FIN]
    invoice_number: Annotated[str, _FIN]
    invoice_date: Annotated[date, _FIN]
    amount_cents: Annotated[int, _FIN]
    obligation_kind: Annotated[str, _FIN]
    status: Annotated[str, _FIN]
    paid_on: Annotated[date | None, _FIN] = None
    # R15: the invoice fits the budget of the cost item.
    fits_budget: Annotated[bool, _FIN]
    approver_name: Annotated[str | None, _FIN]
    # Why nobody can approve, when that is so.
    approver_reason: Annotated[str | None, _FIN]
    course: Annotated[list[CourseEntryOut], nested()]
    document: Annotated[InvoiceDocumentOut | None, nested()]
    may_declare_performance: Annotated[bool, _FIN]
    may_approve: Annotated[bool, _FIN]
    may_reject: Annotated[bool, _FIN]
    may_overrule: Annotated[bool, _FIN]
    may_retract_rejection: Annotated[bool, _FIN]
    may_request_approval: Annotated[bool, _FIN]
    may_withdraw: Annotated[bool, _FIN]
    may_pay: Annotated[bool, _FIN]
    may_replace: Annotated[bool, _FIN]


class RejectionCreate(BaseModel):
    reason: str = Field(max_length=1000)
    follow_up: Literal["administratie", "colleague", "self"]
    follow_up_person_id: UUID | None = None


class OverruleCreate(BaseModel):
    argument: str = Field(max_length=2000)


class WithdrawalCreate(BaseModel):
    reason: str = Field(max_length=1000)


class PaymentCreate(BaseModel):
    paid_on: date
