"""Relations between a subject and an object, derived from data.

A relation is never assigned. It follows from who owns an assignment, who is
staffed on it, who reports to whom, who was invited to sign, and which
organisation a peer stands for. ``RelationSource`` is the only place the
decision function gets them from.
"""

from __future__ import annotations

from collections.abc import Awaitable, Callable, Iterable
from dataclasses import dataclass, field
from datetime import date
from typing import TYPE_CHECKING, Protocol
from uuid import UUID

from grip.access.types import AssignmentRole, PeerRole

if TYPE_CHECKING:
    from grip.mandates.service import MandateOutcome

Period = tuple[date, date]


class RelationSource(Protocol):
    async def assignment_role(
        self, person_id: UUID, assignment_id: UUID
    ) -> AssignmentRole | None:
        """Owner or manager of the assignment, or neither."""
        ...

    async def is_member(
        self, person_id: UUID, assignment_id: UUID, today: date
    ) -> bool:
        """The person has an allocation on the assignment that has not ended."""
        ...

    async def is_allocated(
        self, person_id: UUID, assignment_id: UUID, period: Period | None
    ) -> bool:
        """The person has an allocation on the assignment overlapping the period.

        ``None`` means at any time.
        """
        ...

    async def is_line_manager(self, manager_id: UUID, person_id: UUID) -> bool:
        """The person reports directly to the manager."""
        ...

    async def manages_any_assignment(self, person_id: UUID) -> bool:
        """The person is owner or manager of at least one assignment."""
        ...

    async def manages_cost_item(self, person_id: UUID, cost_item_id: UUID) -> bool:
        """The person manages an assignment whose budget covers the cost item."""
        ...

    async def cost_item_is_uncovered(self, cost_item_id: UUID) -> bool:
        """No budget line carries any part of the cost item yet."""
        ...

    async def is_own_cost_item(self, cost_item_id: UUID) -> bool:
        """The cost item exists and this instance's organisation carries it out
        itself (no other organisation is asked to)."""
        ...

    async def is_cost_item_responsible(
        self, person_id: UUID, cost_item_id: UUID
    ) -> bool:
        """The person is the responsible colleague of the cost item."""
        ...

    async def reads_invoice_of_cost_item(
        self, person_id: UUID, cost_item_id: UUID
    ) -> bool:
        """The person may read one of the purchase invoices on the cost item:
        the owner of the organisation, in the line up to and including its
        approver, chosen to follow up its rejection, or holding the authority
        to approve it."""
        ...

    async def is_invited_signer(
        self,
        quote_id: UUID,
        *,
        invitation_id: UUID | None = None,
        email: str | None = None,
        person_id: UUID | None = None,
    ) -> bool:
        """There is an invitation to sign this quote for this identity."""
        ...

    async def substitutes(self, person_id: UUID, day: date) -> frozenset[UUID]:
        """The persons who are absent on the day and whom this person replaces."""
        ...

    async def acts_for_absent(self, person_id: UUID, absent_id: UUID) -> str | None:
        """On what ground the person decides today in place of the absent
        person, on work under no mandate regulation: ``decree_substitute`` or
        ``line_above_absent``. None when the absent is not away today or
        neither holds; the decree only when the regulation can say."""
        ...

    async def instance_is_client(self, assignment_id: UUID) -> bool:
        """This instance is the client (opdrachtgever) of the assignment."""
        ...

    async def is_organisation_owner(self, person_id: UUID) -> bool:
        """The person is the owner of the organisation: they hold the function of
        the head of the organisation part today."""
        ...

    async def title_needs_owner(self, title: str) -> bool:
        """Only the owner records the title: the head's function, or one with
        mandate from the decree in the instance's part (or that cannot say)."""
        ...

    async def is_continuity_title(self, title: str) -> bool:
        """The title is the continuity function of an agency peer, case and
        spacing ignored."""
        ...

    async def mandate_configured(self) -> bool:
        """The platform set the regulations, the part and the head's function."""
        ...

    async def quote_mandate(
        self, person_id: UUID, quote_id: UUID
    ) -> MandateOutcome | None:
        """Whether the person's mandate today covers accepting the quote's total.

        None when no mandate regulation is in force.
        """
        ...

    async def invoice_authority(self, person_id: UUID, invoice_id: UUID) -> str | None:
        """Why the person may approve the purchase invoice today (the ground of
        the mandate), or None when they may not or the engine cannot say."""
        ...

    async def mandate_reach(self, person_id: UUID) -> MandateOutcome | None:
        """The person's mandate today for accepting a quote, with its maximum.

        None when no mandate regulation is in force.
        """
        ...

    async def mandate_chains(self, person_id: UUID) -> tuple[tuple[UUID, ...], ...]:
        """The person's chains of mandate today, as the persons in each from
        position 0 down to the person. Empty when they cannot be read."""
        ...

    async def passes_mandate_on(self, person_id: UUID) -> bool | None:
        """One of the person's chains today, allowed by the regulation, lets
        him pass his mandate on. None when the regulation cannot say."""
        ...

    async def stands_in_by_decree(self, person_id: UUID) -> bool:
        """The person replaces someone away today under the decree. False when
        the regulation cannot say."""
        ...

    async def approves_sub_mandate_of(self, person_id: UUID, receiver_id: UUID) -> bool:
        """A temporary sub-mandate to the receiver that needs approval runs
        today or later, was not withdrawn, and its giver reports to the
        person: he decides on it, or did."""
        ...

    async def peer_roles(self, peer_id: str) -> frozenset[PeerRole]:
        """What the peer is to this instance. Empty for an unknown peer."""
        ...

    async def peer_is_client_of(self, peer_id: str, assignment_id: UUID) -> bool:
        """The peer stands for the client organisation of the assignment."""
        ...

    async def peer_is_contractor_of(self, peer_id: str, assignment_id: UUID) -> bool:
        """The peer stands for the contractor organisation of the assignment."""
        ...

    async def peer_requested_cost_item(self, peer_id: str, cost_item_id: UUID) -> bool:
        """The peer stands for the organisation that asked for the cost item."""
        ...

    async def assignment_references_corpus(
        self, peer_id: str, assignment_id: UUID
    ) -> bool:
        """The assignment refers to a node in the corpus the peer manages."""
        ...

    async def is_client_line_of_child(
        self, person_id: UUID, peer_id: str, day: date
    ) -> bool:
        """The person owns an assignment this instance gave the child's
        organisation and agreed, or stands above such an owner in the line up
        to the director (``in_line_up_to_director``)."""
        ...

    async def holds_continuity_function(
        self, person_id: UUID, peer_id: str, day: date
    ) -> bool:
        """The function title the person holds on the day is the continuity
        function of the agency peer, case and spacing ignored. A peer that is
        no usable agency, or names no function, has no holder."""
        ...


DIRECTOR_TITLE = "directeur"
MAX_LINE_STEPS = 20


async def in_line_up_to_director(
    person_id: UUID,
    owners: Iterable[UUID],
    manager_of: Callable[[UUID], Awaitable[UUID | None]],
    title_on: Callable[[UUID], Awaitable[str | None]],
) -> bool:
    """The person is one of the owners, or above one of them in the line.

    From each owner the walk goes up one manager at a time and stops at the
    first person above the owner whose function on the day is "directeur",
    who still counts. An owner who is a director herself has the line above
    her to the top: the DG, the SG. Without a director the walk goes to the
    top as well. A cycle or ``MAX_LINE_STEPS`` steps end it.
    """
    for owner in owners:
        current: UUID | None = owner
        seen: set[UUID] = set()
        for _ in range(MAX_LINE_STEPS + 1):
            if current is None or current in seen:
                break
            if current == person_id:
                return True
            seen.add(current)
            if current != owner:
                title = await title_on(current)
                if (
                    title is not None
                    and " ".join(title.split()).lower() == DIRECTOR_TITLE
                ):
                    break
            current = await manager_of(current)
    return False


def continuity_key(value: str) -> str | None:
    """What a title and a continuity function compare by; None for none."""
    # Imported here: the services pull in the database settings.
    from grip.services.errors import DomainValidationError
    from grip.services.function_titles import normalise

    try:
        return normalise(value)
    except DomainValidationError:
        return None


def _overlaps(start: date, end: date | None, period: Period | None) -> bool:
    if period is None:
        return True
    return start <= period[1] and (end is None or end >= period[0])


@dataclass
class InMemoryRelationSource:
    """Relations held in plain sets. For tests and for reasoning about the rules."""

    # (person_id, assignment_id) -> role
    assignment_roles: dict[tuple[UUID, UUID], AssignmentRole] = field(
        default_factory=dict
    )
    # Tuples of person_id, assignment_id, start, end
    allocations: list[tuple[UUID, UUID, date, date | None]] = field(
        default_factory=list
    )
    # Pairs of manager_id, person_id
    line_managers: set[tuple[UUID, UUID]] = field(default_factory=set)
    # Pairs of person_id, cost_item_id
    cost_item_managers: set[tuple[UUID, UUID]] = field(default_factory=set)
    uncovered_cost_items: set[UUID] = field(default_factory=set)
    # quote_id -> invitations as (invitation_id, lowercased email, person_id)
    invitations: dict[UUID, list[tuple[UUID | None, str | None, UUID | None]]] = field(
        default_factory=dict
    )
    client_assignments: set[UUID] = field(default_factory=set)
    peers: dict[str, frozenset[PeerRole]] = field(default_factory=dict)
    # peer_id -> the continuity function recorded on the peer.
    continuity_functions: dict[str, str] = field(default_factory=dict)
    # Pairs of peer_id, assignment_id
    peer_clients: set[tuple[str, UUID]] = field(default_factory=set)
    peer_contractors: set[tuple[str, UUID]] = field(default_factory=set)
    # Pairs of peer_id, cost_item_id
    peer_cost_item_requesters: set[tuple[str, UUID]] = field(default_factory=set)
    corpus_references: set[tuple[str, UUID]] = field(default_factory=set)
    organisation_owners: set[UUID] = field(default_factory=set)
    mandate_is_configured: bool = False
    owner_titles: set[str] = field(default_factory=set)
    # (person_id, quote_id) -> outcome; absent means no regulation in force.
    quote_mandates: dict[tuple[UUID, UUID], MandateOutcome] = field(
        default_factory=dict
    )
    # (person_id, invoice_id) -> the ground; absent means no authority.
    invoice_authorities: dict[tuple[UUID, UUID], str] = field(default_factory=dict)
    # substitute_id -> the persons absent today whom he replaces.
    substituting: dict[UUID, frozenset[UUID]] = field(default_factory=dict)
    # (person_id, absent_id) -> the ground he decides on in the absent's place.
    acting_for_absent: dict[tuple[UUID, UUID], str] = field(default_factory=dict)
    own_cost_items: set[UUID] = field(default_factory=set)
    # Pairs of person_id, cost_item_id.
    cost_item_responsibles: set[tuple[UUID, UUID]] = field(default_factory=set)
    cost_item_invoice_readers: set[tuple[UUID, UUID]] = field(default_factory=set)
    # person_id -> outcome; absent means no regulation in force.
    mandate_reaches: dict[UUID, MandateOutcome] = field(default_factory=dict)
    # person_id -> the persons in each of his chains, from position 0 down.
    chains: dict[UUID, tuple[tuple[UUID, ...], ...]] = field(default_factory=dict)
    passing_on: set[UUID] = field(default_factory=set)
    # Persons for whom the regulation cannot say now.
    passing_on_unknown: set[UUID] = field(default_factory=set)
    # Persons who replace someone away today under the decree.
    decree_substitutes: set[UUID] = field(default_factory=set)
    # Pairs of approver_id, receiver_id: a sub-mandate to the receiver waits
    # on the approver.
    sub_mandate_approvers: set[tuple[UUID, UUID]] = field(default_factory=set)
    # (owner_id, peer_id): the person owns an assignment this instance gave
    # the organisation of the child peer and agreed.
    child_client_owners: set[tuple[UUID, str]] = field(default_factory=set)
    # person_id -> [(title, start, end)]; an open end is None.
    function_titles: dict[UUID, list[tuple[str, date, date | None]]] = field(
        default_factory=dict
    )

    async def assignment_role(
        self, person_id: UUID, assignment_id: UUID
    ) -> AssignmentRole | None:
        return self.assignment_roles.get((person_id, assignment_id))

    async def is_member(
        self, person_id: UUID, assignment_id: UUID, today: date
    ) -> bool:
        return any(
            p == person_id and a == assignment_id and (end is None or end >= today)
            for p, a, _start, end in self.allocations
        )

    async def is_allocated(
        self, person_id: UUID, assignment_id: UUID, period: Period | None
    ) -> bool:
        return any(
            p == person_id and a == assignment_id and _overlaps(start, end, period)
            for p, a, start, end in self.allocations
        )

    async def is_line_manager(self, manager_id: UUID, person_id: UUID) -> bool:
        return (manager_id, person_id) in self.line_managers

    async def manages_any_assignment(self, person_id: UUID) -> bool:
        return any(p == person_id for p, _a in self.assignment_roles)

    async def manages_cost_item(self, person_id: UUID, cost_item_id: UUID) -> bool:
        return (person_id, cost_item_id) in self.cost_item_managers

    async def cost_item_is_uncovered(self, cost_item_id: UUID) -> bool:
        return cost_item_id in self.uncovered_cost_items

    async def is_own_cost_item(self, cost_item_id: UUID) -> bool:
        return cost_item_id in self.own_cost_items

    async def is_cost_item_responsible(
        self, person_id: UUID, cost_item_id: UUID
    ) -> bool:
        return (person_id, cost_item_id) in self.cost_item_responsibles

    async def reads_invoice_of_cost_item(
        self, person_id: UUID, cost_item_id: UUID
    ) -> bool:
        return (person_id, cost_item_id) in self.cost_item_invoice_readers

    async def is_invited_signer(
        self,
        quote_id: UUID,
        *,
        invitation_id: UUID | None = None,
        email: str | None = None,
        person_id: UUID | None = None,
    ) -> bool:
        wanted_email = email.strip().lower() if email else None
        for inv_id, inv_email, inv_person in self.invitations.get(quote_id, []):
            if invitation_id is not None and inv_id == invitation_id:
                return True
            if wanted_email is not None and inv_email == wanted_email:
                return True
            if person_id is not None and inv_person == person_id:
                return True
        return False

    async def substitutes(self, person_id: UUID, day: date) -> frozenset[UUID]:  # noqa: ARG002
        # Held without periods: the same answer on every day.
        return self.substituting.get(person_id, frozenset())

    async def acts_for_absent(self, person_id: UUID, absent_id: UUID) -> str | None:
        return self.acting_for_absent.get((person_id, absent_id))

    async def instance_is_client(self, assignment_id: UUID) -> bool:
        return assignment_id in self.client_assignments

    async def is_organisation_owner(self, person_id: UUID) -> bool:
        return person_id in self.organisation_owners

    async def title_needs_owner(self, title: str) -> bool:
        return title in self.owner_titles

    async def is_continuity_title(self, title: str) -> bool:
        key = continuity_key(title)
        return key is not None and any(
            continuity_key(function) == key
            and PeerRole.AGENCY in self.peers.get(peer_id, frozenset())
            for peer_id, function in self.continuity_functions.items()
        )

    async def mandate_configured(self) -> bool:
        return self.mandate_is_configured

    async def quote_mandate(
        self, person_id: UUID, quote_id: UUID
    ) -> MandateOutcome | None:
        return self.quote_mandates.get((person_id, quote_id))

    async def invoice_authority(self, person_id: UUID, invoice_id: UUID) -> str | None:
        return self.invoice_authorities.get((person_id, invoice_id))

    async def mandate_reach(self, person_id: UUID) -> MandateOutcome | None:
        return self.mandate_reaches.get(person_id)

    async def mandate_chains(self, person_id: UUID) -> tuple[tuple[UUID, ...], ...]:
        return self.chains.get(person_id, ())

    async def passes_mandate_on(self, person_id: UUID) -> bool | None:
        if person_id in self.passing_on_unknown:
            return None
        return person_id in self.passing_on

    async def stands_in_by_decree(self, person_id: UUID) -> bool:
        return person_id in self.decree_substitutes

    async def approves_sub_mandate_of(self, person_id: UUID, receiver_id: UUID) -> bool:
        return (person_id, receiver_id) in self.sub_mandate_approvers

    async def peer_roles(self, peer_id: str) -> frozenset[PeerRole]:
        return self.peers.get(peer_id, frozenset())

    async def peer_is_client_of(self, peer_id: str, assignment_id: UUID) -> bool:
        return (peer_id, assignment_id) in self.peer_clients

    async def peer_is_contractor_of(self, peer_id: str, assignment_id: UUID) -> bool:
        return (peer_id, assignment_id) in self.peer_contractors

    async def peer_requested_cost_item(self, peer_id: str, cost_item_id: UUID) -> bool:
        return (peer_id, cost_item_id) in self.peer_cost_item_requesters

    async def assignment_references_corpus(
        self, peer_id: str, assignment_id: UUID
    ) -> bool:
        return (peer_id, assignment_id) in self.corpus_references

    async def is_client_line_of_child(
        self, person_id: UUID, peer_id: str, day: date
    ) -> bool:
        async def manager_of(someone: UUID) -> UUID | None:
            return next((m for m, p in self.line_managers if p == someone), None)

        async def title_on(someone: UUID) -> str | None:
            return next(
                (
                    title
                    for title, start, end in self.function_titles.get(someone, [])
                    if start <= day and (end is None or end >= day)
                ),
                None,
            )

        owners = [owner for owner, peer in self.child_client_owners if peer == peer_id]
        return await in_line_up_to_director(person_id, owners, manager_of, title_on)

    async def holds_continuity_function(
        self, person_id: UUID, peer_id: str, day: date
    ) -> bool:
        if PeerRole.AGENCY not in self.peers.get(peer_id, frozenset()):
            return False
        key = continuity_key(self.continuity_functions.get(peer_id, ""))
        title = next(
            (
                title
                for title, start, end in self.function_titles.get(person_id, [])
                if start <= day and (end is None or end >= day)
            ),
            None,
        )
        return key is not None and title is not None and continuity_key(title) == key
