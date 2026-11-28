"""Schemas of the final report: the draft and what the contractor sends.

Period and total cost are not part of what is sent: the server takes them from
the draft at the moment of issuing.
"""

from __future__ import annotations

from datetime import date, datetime
from typing import Annotated
from uuid import UUID

from pydantic import BaseModel, Field

from grip.access import DataClass, in_class, nested

A = in_class(DataClass.ASSIGNMENT_BASIC)
B = in_class(DataClass.ASSIGNMENT_FINANCIAL)

_TEXT = 4000
_LINES = 100


class NotDeliveredIn(BaseModel):
    description: str = Field(max_length=_TEXT)
    reason: str | None = Field(default=None, max_length=_TEXT)


class FinalReportIn(BaseModel):
    agreed: list[str] = Field(default_factory=list, max_length=_LINES)
    delivered: list[str] = Field(default_factory=list, max_length=_LINES)
    not_delivered: list[NotDeliveredIn] = Field(default_factory=list, max_length=_LINES)
    summary: str | None = Field(default=None, max_length=_TEXT)


class NotDeliveredOut(BaseModel):
    description: Annotated[str, A]
    reason: Annotated[str | None, A] = None


class PeriodOut(BaseModel):
    start_date: Annotated[date, A]
    end_date: Annotated[date, A]


class TotalCostOut(BaseModel):
    amount_cents: Annotated[int, B]
    currency: Annotated[str, B]


class FinalReportDraftOut(BaseModel):
    agreed: Annotated[list[str], A]
    delivered: Annotated[list[str], A]
    not_delivered: Annotated[list[NotDeliveredOut], nested()]
    summary: Annotated[str | None, A]
    period: Annotated[PeriodOut | None, nested()]
    total_cost: Annotated[TotalCostOut | None, nested()]
    # The first day of each month that is still open; issuing waits for them.
    open_months: Annotated[list[date], A]


class FinalReportIssuedOut(BaseModel):
    report_id: Annotated[UUID, A]
    issued_at: Annotated[datetime, A]
