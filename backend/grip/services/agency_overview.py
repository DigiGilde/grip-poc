"""What an agency gives its owner: its own assignments and totals (ADR 0066).

Only assignments that the agency carries out count: the agency itself is the
contractor, or a brand of it, a unit below it without a grip instance of its
own. An assignment the agency gives to another, or one within the house, is
no work for a client. The owner's own assignments go one by one under
``custom`` and never into a group, so the owner cannot subtract a known
assignment from a total.

The other assignments are counted per kind of client and per brand. Amounts
are those of the running assignments, and a small group shows none: the
owner must never be able to recognise another client's assignment. Grouping
and suppression are pure; ``owner_overview`` reads the database.
"""

from __future__ import annotations

from collections.abc import Awaitable, Callable, Sequence
from dataclasses import dataclass, replace
from typing import Any

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import aliased

from grip.access import DataClass, Resource
from grip.calc import CalcError
from grip.core import clock
from grip.core.config import get_settings
from grip.federation.bridge.access import peer_access, pull_context
from grip.federation.bridge.organisations import reference
from grip.federation.models import Peer
from grip.models.assignment import Assignment
from grip.models.organisation import Organisation, normal_instance_uri
from grip.services import pricing
from grip.services.errors import DomainError
from grip.services.phase import counterparty_status

# Statuses as the owner would see them (``phase.counterparty_status``): a
# verbal agreement reads as quoted and so counts as potential.
RUNNING = frozenset({"accepted", "in_progress"})
POTENTIAL = frozenset({"requested", "quoted"})
DONE = frozenset({"completed", "accounted"})
COUNTED = RUNNING | POTENTIAL | DONE

# A group with fewer running assignments than this shows no amounts.
SMALL_GROUP = 3

# The kinds of client: in the register of government organisations (it has
# a TOOI URI), or not.
GOVERNMENT = "government"
THIRD_PARTY = "third_party"

CURRENCY = "EUR"


@dataclass(frozen=True)
class OverviewRow:
    """One assignment of another client, as far as the totals need it.

    ``brand`` is the key of the contracting brand. The amounts are those of
    a running assignment, ``None`` when it cannot be priced; for any other
    status they are not used.
    """

    status: str
    client_kind: str
    brand: str
    budgeted_cents: int | None
    used_cents: int | None


@dataclass(frozen=True)
class GroupTotals:
    """The counts of one group, and its amounts unless they are suppressed."""

    key: str
    running: int
    potential: int
    done: int
    # Running assignments that are counted but not in the amounts.
    without_amount: int
    budgeted_cents: int | None
    used_cents: int | None


def group_totals(
    rows: Sequence[OverviewRow], key: Callable[[OverviewRow], str]
) -> list[GroupTotals]:
    """Count the rows per group, in the order of the key. Pure.

    A row in a status outside the three groups is left out, and so is a
    group of only such rows.
    """
    members: dict[str, list[OverviewRow]] = {}
    for row in rows:
        if row.status in COUNTED:
            members.setdefault(key(row), []).append(row)
    groups = []
    for name in sorted(members):
        running = [row for row in members[name] if row.status in RUNNING]
        priced = [row for row in running if row.budgeted_cents is not None]
        groups.append(
            GroupTotals(
                key=name,
                running=len(running),
                potential=sum(row.status in POTENTIAL for row in members[name]),
                done=sum(row.status in DONE for row in members[name]),
                without_amount=len(running) - len(priced),
                budgeted_cents=sum(row.budgeted_cents or 0 for row in priced),
                used_cents=sum(row.used_cents or 0 for row in priced),
            )
        )
    return groups


def suppress(
    groups: list[GroupTotals], minimum: int = SMALL_GROUP
) -> list[GroupTotals]:
    """The groups of one grouping, without the amounts of a small group. Pure.

    A group with fewer than ``minimum`` running assignments loses its
    amounts. When exactly one group is small, the smallest other group loses
    them too, or the small one follows from the total of the other grouping.
    Among equally small others the first key goes.
    """
    hidden = {group.key for group in groups if group.running < minimum}
    if len(hidden) == 1:
        others = sorted(
            (group for group in groups if group.key not in hidden),
            key=lambda group: (group.running, group.key),
        )
        if others:
            hidden.add(others[0].key)
    return [
        replace(group, budgeted_cents=None, used_cents=None)
        if group.key in hidden
        else group
        for group in groups
    ]


# --- reading the database ---------------------------------------------------

# Builds an entry of ``custom`` as in the hand-over of assignments.
OwnEntry = Callable[
    [AsyncSession, Assignment, pricing.AssignmentOverview], Awaitable[dict[str, Any]]
]


def _money(cents: int) -> dict[str, Any]:
    return {"amount_cents": cents, "currency": CURRENCY}


def _counts(group: GroupTotals) -> dict[str, Any]:
    body: dict[str, Any] = {
        "running_count": group.running,
        "potential_count": group.potential,
        "completed_count": group.done,
        "without_amount_count": group.without_amount,
    }
    if group.budgeted_cents is not None and group.used_cents is not None:
        body["budgeted"] = _money(group.budgeted_cents)
        body["used"] = _money(group.used_cents)
    return body


def _brand_reference(organisation: Organisation) -> dict[str, Any]:
    """A brand as a reference; a unit without a TOOI URI takes the agency's."""
    found = reference(organisation)
    if found is not None:
        return found
    result: dict[str, Any] = {
        "tooi_uri": get_settings().INSTANCE_TOOI_URI,
        "name": organisation.name,
    }
    if organisation.unit_key:
        result["unit_key"] = organisation.unit_key
    return result


async def _brands(db: AsyncSession) -> list[Organisation]:
    """The agency itself first, then its units without an own instance."""
    own_uri = normal_instance_uri(get_settings().INSTANCE_BASE_URI)
    agency = await db.scalar(
        select(Organisation).where(Organisation.instance_uri == own_uri)
    )
    if agency is None:
        return []
    units = (
        await db.scalars(
            select(Organisation)
            .where(
                Organisation.parent_id == agency.id,
                Organisation.instance_uri.is_(None),
            )
            .order_by(Organisation.name)
        )
    ).all()
    return [agency, *units]


async def _priced(
    db: AsyncSession, assignment: Assignment
) -> pricing.AssignmentOverview | None:
    try:
        return await pricing.assignment_overview(db, assignment.id)
    except (CalcError, DomainError):
        return None


async def owner_overview(
    db: AsyncSession, owner_peer: Peer, own_entry: OwnEntry
) -> dict[str, Any]:
    """The overview for the owner's peer, in code names.

    The caller has decided that this peer reads the agency totals. Whether
    it reads an own assignment is decided here, per assignment.
    """
    brands = await _brands(db)
    house = {brand.id for brand in brands}
    owner_uri = normal_instance_uri(owner_peer.base_uri)
    access = peer_access(db, owner_peer)
    context = pull_context(owner_peer)

    client = aliased(Organisation)
    found = (
        await db.execute(
            select(Assignment, client)
            .outerjoin(client, client.id == Assignment.client_organisation_id)
            .where(
                Assignment.contractor_organisation_id.in_(house),
                Assignment.kind == "external",
            )
            .order_by(Assignment.name, Assignment.id)
        )
    ).all()

    custom: list[dict[str, Any]] = []
    rows: list[OverviewRow] = []
    for assignment, organisation in found:
        if organisation is not None and organisation.id in house:
            continue
        if (
            organisation is not None
            and owner_uri is not None
            and normal_instance_uri(organisation.instance_uri) == owner_uri
        ):
            resource = Resource.assignment(assignment.id)
            if not (
                await access.reads(resource, DataClass.ASSIGNMENT_BASIC, context)
                and await access.reads(
                    resource, DataClass.ASSIGNMENT_FINANCIAL, context
                )
            ):
                continue
            overview = await _priced(db, assignment)
            # An own assignment that cannot be priced is left out, not guessed.
            if overview is not None:
                custom.append(await own_entry(db, assignment, overview))
            continue

        status = counterparty_status(assignment.status)
        overview = await _priced(db, assignment) if status in RUNNING else None
        rows.append(
            OverviewRow(
                status=status,
                client_kind=GOVERNMENT
                if organisation is not None and organisation.tooi_uri
                else THIRD_PARTY,
                brand=str(assignment.contractor_organisation_id),
                budgeted_cents=overview.budgeted_cents if overview else None,
                used_cents=overview.used_cents if overview else None,
            )
        )

    per_client = suppress(group_totals(rows, lambda row: row.client_kind))
    per_brand = {
        group.key: group
        for group in suppress(group_totals(rows, lambda row: row.brand))
    }
    return {
        "as_of": clock.today().isoformat(),
        "custom": custom,
        "per_client": [{"kind": group.key, **_counts(group)} for group in per_client],
        "per_brand": [
            {"brand": _brand_reference(brand), **_counts(per_brand[str(brand.id)])}
            for brand in brands
            if str(brand.id) in per_brand
        ],
    }
