"""The assignments of this instance's children, grouped per child, and the
overview of each agency it owns.

What a child hands over is read live and kept nowhere (ADR 0053). Per child
the assignments fall in three groups by status; draft, rejected and
cancelled ones are left out. Only the running ones are added up.

A running assignment with a budget of zero has no budget: its quote amount,
if any, stands in for it, also in the totals, and it is marked.

An agency's own assignments, those this instance is the client of, are
grouped as a child's are. Its other assignments come as counts per kind of
client and per unit; only a unit carries amounts, and the agency leaves them
out where a group is small.
"""

from __future__ import annotations

from collections.abc import Awaitable, Callable
from dataclasses import dataclass, replace
from datetime import date
from typing import Any

from sqlalchemy.ext.asyncio import AsyncSession

from grip.access import Resource
from grip.federation.bridge.handover import (
    AgencyReading,
    ChildReading,
    agency_peers,
    child_peers,
    read_agencies,
    read_children,
)
from grip.federation.models import Peer
from grip.federation.outway import OutwayClient

# Code statuses as ``from_contract`` yields them; a child already said
# ``quoted`` for a verbal agreement (``phase.counterparty_status``).
RUNNING = frozenset({"accepted", "in_progress"})
POTENTIAL = frozenset({"requested", "quoted"})
DONE = frozenset({"completed", "accounted"})


@dataclass(frozen=True)
class ChildAssignment:
    name: str
    status: str
    start_date: date | None
    end_date: date | None
    client_name: str | None
    budgeted_cents: int
    used_cents: int
    quoted_cents: int | None
    # A running assignment whose budget is zero; ``budgeted_cents`` is then
    # its quote amount, or zero without a quote.
    budget_missing: bool = False


@dataclass(frozen=True)
class ChildOverview:
    """One child: its assignments per group, or the problem that left none.

    The totals are over the running assignments; ``None`` with a problem.
    """

    name: str
    as_of: date | None
    problem: str | None
    running: tuple[ChildAssignment, ...]
    potential: tuple[ChildAssignment, ...]
    done: tuple[ChildAssignment, ...]
    budgeted_cents: int | None
    used_cents: int | None


@dataclass(frozen=True)
class ClientGroup:
    """Counts for one kind of client; never amounts."""

    kind: str
    running: int
    potential: int
    done: int
    without_amount: int


@dataclass(frozen=True)
class UnitGroup:
    """Counts for one unit, with amounts over its running assignments unless
    the agency left them out."""

    name: str
    unit_key: str | None
    running: int
    potential: int
    done: int
    without_amount: int
    budgeted_cents: int | None
    used_cents: int | None


@dataclass(frozen=True)
class AgencyOverview:
    own: ChildOverview
    by_client: tuple[ClientGroup, ...]
    by_unit: tuple[UnitGroup, ...]


def _date(value: str | None) -> date | None:
    return date.fromisoformat(value) if value else None


def _cents(amount: dict[str, Any] | None) -> int | None:
    return None if amount is None else amount["amount_cents"]


def _assignment(entry: dict[str, Any]) -> ChildAssignment:
    assignment = entry["assignment"]
    period = assignment.get("period") or {}
    client = assignment.get("client")
    return ChildAssignment(
        name=assignment["name"],
        status=assignment["status"],
        start_date=_date(period.get("start_date")),
        end_date=_date(period.get("end_date")),
        client_name=client["name"] if client else None,
        budgeted_cents=entry["budgeted"]["amount_cents"],
        used_cents=entry["used"]["amount_cents"],
        quoted_cents=_cents(entry.get("quoted_amount")),
    )


def _running(assignment: ChildAssignment) -> ChildAssignment:
    if assignment.budgeted_cents != 0:
        return assignment
    return replace(
        assignment,
        budgeted_cents=assignment.quoted_cents or 0,
        budget_missing=True,
    )


def overview_of(reading: ChildReading) -> ChildOverview:
    """Group what one child handed over. Pure."""
    if reading.problem is not None:
        return ChildOverview(
            reading.name, None, reading.problem, (), (), (), None, None
        )
    items = [_assignment(entry) for entry in reading.assignments]
    running = tuple(_running(a) for a in items if a.status in RUNNING)
    return ChildOverview(
        name=reading.name,
        as_of=reading.as_of,
        problem=None,
        running=running,
        potential=tuple(a for a in items if a.status in POTENTIAL),
        done=tuple(a for a in items if a.status in DONE),
        budgeted_cents=sum(a.budgeted_cents for a in running),
        used_cents=sum(a.used_cents for a in running),
    )


def _client_group(group: dict[str, Any]) -> ClientGroup:
    return ClientGroup(
        kind=group["kind"],
        running=group["running_count"],
        potential=group["potential_count"],
        done=group["completed_count"],
        without_amount=group["without_amount_count"],
    )


def _unit_group(group: dict[str, Any]) -> UnitGroup:
    return UnitGroup(
        name=group["brand"]["name"],
        unit_key=group["brand"].get("unit_key"),
        running=group["running_count"],
        potential=group["potential_count"],
        done=group["completed_count"],
        without_amount=group["without_amount_count"],
        budgeted_cents=_cents(group.get("budgeted")),
        used_cents=_cents(group.get("used")),
    )


def agency_overview_of(reading: AgencyReading) -> AgencyOverview:
    """Group what one agency gave its owner. Pure."""
    own = overview_of(
        ChildReading(
            reading.peer_id, reading.name, reading.as_of, reading.own, reading.problem
        )
    )
    if reading.problem is not None:
        return AgencyOverview(own, (), ())
    return AgencyOverview(
        own=own,
        by_client=tuple(_client_group(group) for group in reading.per_client),
        by_unit=tuple(_unit_group(group) for group in reading.per_brand),
    )


async def readable_children(
    db: AsyncSession, may_read: Callable[[Resource], Awaitable[bool]]
) -> list[Peer]:
    """The children ``may_read`` allows, sorted by name; nothing is read from them.

    ``may_read`` is the caller's access decision on a child.
    """
    return [
        peer
        for peer in await child_peers(db)
        if await may_read(Resource.child_instance(peer.peer_id))
    ]


async def children_overview(
    peers: list[Peer], client: OutwayClient
) -> list[ChildOverview]:
    """These children, in their order, read now."""
    return [overview_of(reading) for reading in await read_children(peers, client)]


async def readable_agencies(
    db: AsyncSession, may_read: Callable[[Resource], Awaitable[bool]]
) -> list[Peer]:
    """The agencies ``may_read`` allows, sorted by name; nothing is read from them.

    An agency is decided on as a child is, by its peer id.
    """
    return [
        peer
        for peer in await agency_peers(db)
        if await may_read(Resource.child_instance(peer.peer_id))
    ]


async def agencies_overview(
    peers: list[Peer], client: OutwayClient
) -> list[AgencyOverview]:
    """These agencies, in their order, read now."""
    return [
        agency_overview_of(reading) for reading in await read_agencies(peers, client)
    ]
