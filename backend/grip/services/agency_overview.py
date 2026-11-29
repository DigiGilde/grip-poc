"""What an agency gives its owner: its own assignments and totals (ADR 0066).

Only assignments that the agency carries out count: the agency itself is the
contractor, or a brand of it, a unit below it without a grip instance of its
own. An assignment the agency gives to another, or one within the house, is
no work for a client. The owner's own assignments go one by one under
``own`` and never into a group, so the owner cannot subtract a known
assignment from a total. For the same reason an assignment of another client
on the owner's side, a unit or daughter recorded under it or a unit with its
TOOI URI and no instance, goes nowhere.

The other assignments are counted per kind of client and per brand. Only the
brands carry amounts, those of the running assignments: two groupings with
amounts over the same assignments would let a small group follow from the
difference between them. A small brand shows none: the owner must never be
able to recognise another client's assignment. Grouping and suppression are
pure; ``owner_overview`` reads the database, the provider shapes the answer.
"""

from __future__ import annotations

from collections import defaultdict
from collections.abc import Callable, Sequence
from dataclasses import dataclass, replace
from datetime import date
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import aliased

from grip.access import DataClass, Resource
from grip.calc import CalcError
from grip.core import clock
from grip.core.config import get_settings
from grip.federation.bridge.access import peer_access, pull_context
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

# A brand with fewer running assignments with an amount than this, but at
# least one, shows no amounts.
SMALL_GROUP = 3

# The kinds of client: in the register of government organisations (it has
# a TOOI URI), or not.
GOVERNMENT = "government"
THIRD_PARTY = "third_party"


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
    # None for a group without a priced running assignment, or suppressed.
    budgeted_cents: int | None
    used_cents: int | None

    @property
    def priced(self) -> int:
        """Running assignments that are in the amounts."""
        return self.running - self.without_amount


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
                budgeted_cents=sum(row.budgeted_cents or 0 for row in priced)
                if priced
                else None,
                used_cents=sum(row.used_cents or 0 for row in priced)
                if priced
                else None,
            )
        )
    return groups


def suppress(
    groups: list[GroupTotals], minimum: int = SMALL_GROUP
) -> list[GroupTotals]:
    """The brands, without the amounts of a small one. Pure.

    The threshold counts the running assignments with an amount: one priced
    assignment between two unpriced ones is still one. A brand with 1 up to
    ``minimum - 1`` of them loses its amounts. As long as the hidden brands
    together hold 1 up to ``minimum - 1``, the smallest visible brand with an
    amount is hidden too, or the hidden ones follow from the visible ones and
    a total known from elsewhere.
    Among equally small brands the first key goes.
    """
    hidden = {group.key for group in groups if 0 < group.priced < minimum}
    while 0 < sum(group.priced for group in groups if group.key in hidden) < minimum:
        visible = sorted(
            (group for group in groups if group.key not in hidden and group.priced),
            key=lambda group: (group.priced, group.key),
        )
        if not visible:
            break
        hidden.add(visible[0].key)
    return [
        replace(group, budgeted_cents=None, used_cents=None)
        if group.key in hidden
        else group
        for group in groups
    ]


def per_client(rows: Sequence[OverviewRow]) -> list[GroupTotals]:
    """The groups per kind of client: counts only, never amounts. Pure."""
    return [
        replace(group, budgeted_cents=None, used_cents=None)
        for group in group_totals(rows, lambda row: row.client_kind)
    ]


def per_brand(rows: Sequence[OverviewRow]) -> list[GroupTotals]:
    """The groups per brand, a small one without amounts. Pure."""
    return suppress(group_totals(rows, lambda row: row.brand))


# --- reading the database ---------------------------------------------------


@dataclass(frozen=True)
class OwnerOverview:
    """What the owner gets, before it is shaped into a message.

    ``own`` holds the owner's own assignments with their amounts, in the
    order of their name; ``per_brand`` the brands in their order with their
    group, the agency itself first.
    """

    as_of: date
    own: list[tuple[Assignment, pricing.AssignmentOverview]]
    per_client: list[GroupTotals]
    per_brand: list[tuple[Organisation, GroupTotals]]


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


async def _owner_side(
    db: AsyncSession, owner_peer: Peer, house: set[UUID]
) -> set[UUID]:
    """The organisations here that belong to the owner.

    The one with the owner's instance, one without an instance that has the
    TOOI URI of the owner's peer, and everything recorded below these. The
    walk does not enter the house: the agency may be recorded below its
    owner.
    """
    owner_uri = normal_instance_uri(owner_peer.base_uri)
    owner_tooi = (owner_peer.organisation_tooi_uri or "").strip()
    organisations = (await db.scalars(select(Organisation))).all()
    below: dict[UUID, list[UUID]] = defaultdict(list)
    for organisation in organisations:
        if organisation.parent_id is not None:
            below[organisation.parent_id].append(organisation.id)
    side = {
        organisation.id
        for organisation in organisations
        if organisation.id not in house
        and (
            (
                owner_uri is not None
                and normal_instance_uri(organisation.instance_uri) == owner_uri
            )
            or (
                owner_tooi
                and not organisation.instance_uri
                and organisation.tooi_uri == owner_tooi
            )
        )
    }
    todo = list(side)
    while todo:
        for found in below[todo.pop()]:
            if found not in side and found not in house:
                side.add(found)
                todo.append(found)
    return side


async def _priced(
    db: AsyncSession, assignment: Assignment
) -> pricing.AssignmentOverview | None:
    try:
        return await pricing.assignment_overview(db, assignment.id)
    except (CalcError, DomainError):
        return None


async def owner_overview(db: AsyncSession, owner_peer: Peer) -> OwnerOverview:
    """The overview for the owner's peer.

    The caller has decided that this peer reads the agency totals. Whether
    it reads an own assignment is decided here, per assignment.
    """
    brands = await _brands(db)
    house = {brand.id for brand in brands}
    owner_uri = normal_instance_uri(owner_peer.base_uri)
    owner_side = await _owner_side(db, owner_peer, house)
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

    own: list[tuple[Assignment, pricing.AssignmentOverview]] = []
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
                own.append((assignment, overview))
            continue
        if organisation is not None and organisation.id in owner_side:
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

    groups = {group.key: group for group in per_brand(rows)}
    return OwnerOverview(
        as_of=clock.today(),
        own=own,
        per_client=per_client(rows),
        per_brand=[
            (brand, groups[str(brand.id)])
            for brand in brands
            if str(brand.id) in groups
        ],
    )
