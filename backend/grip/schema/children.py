"""The assignments of the children and the agencies under Geld.

Names, status, period, organisations and counts are class A; the amounts
class B.
"""

from __future__ import annotations

from datetime import date
from typing import Annotated, Literal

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


class AgencyGroupOut(BaseModel):
    """One kind of client of an agency: counts only, by contract."""

    kind: Annotated[Literal["government", "third_party"], A]
    running_count: Annotated[int, A]
    potential_count: Annotated[int, A]
    done_count: Annotated[int, A]
    # Running but not priced: counted in running_count only.
    without_amount_count: Annotated[int, A]


class AgencyUnitOut(BaseModel):
    """The agency itself or a unit under it without its own instance."""

    name: Annotated[str, A]
    # Tells two units of the same name apart; null for the agency itself.
    unit_key: Annotated[str | None, A]
    running_count: Annotated[int, A]
    potential_count: Annotated[int, A]
    done_count: Annotated[int, A]
    without_amount_count: Annotated[int, A]
    # Over the running assignments; null where the agency left them out.
    budgeted_cents: Annotated[int | None, B]
    used_cents: Annotated[int | None, B]


class AgencyOut(ChildOut):
    """An agency: its own assignments as a child's, and its other ones in
    groups. Empty groups with a problem."""

    by_client: Annotated[list[AgencyGroupOut], nested()]
    by_unit: Annotated[list[AgencyUnitOut], nested()]


class ChildrenOut(BaseModel):
    children: Annotated[list[ChildOut], nested()]
    agencies: Annotated[list[AgencyOut], nested()]


class ChildCountOut(BaseModel):
    count: Annotated[int, A]
