"""The assignments of the children under Geld.

Names, status, period and organisations are class A; the amounts class B.
"""

from __future__ import annotations

from datetime import date
from typing import Annotated

from pydantic import BaseModel

from grip.access import DataClass, in_class, nested

A = in_class(DataClass.ASSIGNMENT_BASIC)
B = in_class(DataClass.ASSIGNMENT_FINANCIAL)


class ChildAssignmentOut(BaseModel):
    name: Annotated[str, A]
    status: Annotated[str, A]
    start_date: Annotated[date | None, A]
    # Null when the period is open.
    end_date: Annotated[date | None, A]
    client_name: Annotated[str | None, A]
    budgeted_cents: Annotated[int, B]
    used_cents: Annotated[int, B]
    quoted_cents: Annotated[int | None, B]
    # Running with a budget of zero; budgeted_cents is then the quote amount.
    budget_missing: Annotated[bool, B]


class ChildOut(BaseModel):
    name: Annotated[str, A]
    as_of: Annotated[date | None, A]
    # unreachable, refused or bad_answer; then there are no assignments.
    problem: Annotated[str | None, A]
    running: Annotated[list[ChildAssignmentOut], nested()]
    potential: Annotated[list[ChildAssignmentOut], nested()]
    done: Annotated[list[ChildAssignmentOut], nested()]
    # Over the running assignments; null with a problem.
    budgeted_cents: Annotated[int | None, B]
    used_cents: Annotated[int | None, B]


class ChildrenOut(BaseModel):
    children: Annotated[list[ChildOut], nested()]


class ChildCountOut(BaseModel):
    count: Annotated[int, A]
