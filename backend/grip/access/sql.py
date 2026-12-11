"""Relations read from the instance's own database.

A peer is matched to an organisation through the base URI it mints URIs
under: ``peer.base_uri`` equals ``organisation.instance_uri``. The TOOI URI
cannot do that job, because two units of one registered organisation share it.
"""

from __future__ import annotations

from collections.abc import Awaitable, Callable
from datetime import UTC, date, datetime
from typing import TYPE_CHECKING, Any
from uuid import UUID

from sqlalchemy import ColumnElement, Select, exists, func, or_, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import InstrumentedAttribute, aliased

from grip.access.relations import (
    Period,
    _overlaps,
    continuity_key,
    in_line_up_to_director,
)
from grip.access.types import AssignmentRole, PeerRole
from grip.core import changes, clock
from grip.federation.models import PEER_ROLE_AGENCY, Peer
from grip.models.absence import Absence
from grip.models.assignment import Allocation, Assignment, BudgetLine
from grip.models.assignment import AssignmentRole as AssignmentRoleRow
from grip.models.cost import CostCoverage, CostItem
from grip.models.organisation import Organisation
from grip.models.person import Person
from grip.models.quote import Quote, QuoteInvitation
from grip.models.sub_mandate import SubMandate
from grip.repositories.function_title import FunctionTitleRepository

if TYPE_CHECKING:
    from grip.mandates.service import MandateOutcome


# The statuses of an assignment both sides agreed on.
_AGREED = ("accepted", "in_progress", "completed", "accounted")


def _same_base(a: str | None, b: str | None) -> bool:
    return bool(a) and bool(b) and a.rstrip("/") == b.rstrip("/")  # type: ignore[union-attr]


class SqlRelationSource:
    """``RelationSource`` on async SQLAlchemy.

    ``instance_base_uri`` is this instance's own base URI; it decides for
    which assignments the instance itself is the client.
    """

    def __init__(self, db: AsyncSession, *, instance_base_uri: str) -> None:
        self._db = db
        self._instance_base_uri = instance_base_uri
        # What this request already read about a person, so a list of 400
        # rows does not ask 400 times. Dropped as soon as the session writes.
        self._read: dict[Any, Any] = {}
        self._read_at: int | None = None

    async def _exists(self, condition: ColumnElement[bool]) -> bool:
        return bool(await self._db.scalar(select(condition)))

    def _kept(self) -> dict[Any, Any] | None:
        """What was read so far, or None when it cannot be trusted now."""
        now = changes.generation(self._db)
        if now is None:
            self._read.clear()
            return None
        if now != self._read_at:
            self._read.clear()
            self._read_at = now
        return self._read

    async def _roles_of(self, person_id: UUID) -> dict[UUID, str] | None:
        """Every assignment role of a person, read once per request."""
        kept = self._kept()
        if kept is None:
            return None
        key = ("roles", person_id)
        if key not in kept:
            rows = await self._db.execute(
                select(AssignmentRoleRow.assignment_id, AssignmentRoleRow.role).where(
                    AssignmentRoleRow.person_id == person_id
                )
            )
            kept[key] = {row[0]: row[1] for row in rows}
        return kept[key]  # type: ignore[no-any-return]

    async def _allocations_of(
        self, person_id: UUID
    ) -> list[tuple[UUID, date, date]] | None:
        """(assignment, start, end) of every allocation of a person."""
        kept = self._kept()
        if kept is None:
            return None
        key = ("allocations", person_id)
        if key not in kept:
            rows = await self._db.execute(
                select(
                    BudgetLine.assignment_id, Allocation.start_date, Allocation.end_date
                )
                .join(BudgetLine, BudgetLine.id == Allocation.budget_line_id)
                .where(Allocation.person_id == person_id)
            )
            kept[key] = [(row[0], row[1], row[2]) for row in rows]
        return kept[key]  # type: ignore[no-any-return]

    async def assignment_role(
        self, person_id: UUID, assignment_id: UUID
    ) -> AssignmentRole | None:
        roles = await self._roles_of(person_id)
        if roles is not None:
            role = roles.get(assignment_id)
        else:
            role = await self._db.scalar(
                select(AssignmentRoleRow.role).where(
                    AssignmentRoleRow.person_id == person_id,
                    AssignmentRoleRow.assignment_id == assignment_id,
                )
            )
        return (
            AssignmentRole(role)
            if role in (AssignmentRole.OWNER, AssignmentRole.MANAGER)
            else None
        )

    def _allocation_on(self, person_id: UUID, assignment_id: UUID) -> Select[Any]:
        return (
            select(Allocation.id)
            .join(BudgetLine, BudgetLine.id == Allocation.budget_line_id)
            .where(
                Allocation.person_id == person_id,
                BudgetLine.assignment_id == assignment_id,
            )
        )

    async def is_member(
        self, person_id: UUID, assignment_id: UUID, today: date
    ) -> bool:
        own = await self._allocations_of(person_id)
        if own is not None:
            return any(a == assignment_id and end >= today for a, _start, end in own)
        query = self._allocation_on(person_id, assignment_id).where(
            Allocation.end_date >= today
        )
        return await self._exists(exists(query))

    async def is_allocated(
        self, person_id: UUID, assignment_id: UUID, period: Period | None
    ) -> bool:
        own = await self._allocations_of(person_id)
        if own is not None:
            return any(
                a == assignment_id and _overlaps(start, end, period)
                for a, start, end in own
            )
        query = self._allocation_on(person_id, assignment_id)
        if period is not None:
            query = query.where(
                Allocation.start_date <= period[1], Allocation.end_date >= period[0]
            )
        return await self._exists(exists(query))

    async def is_line_manager(self, manager_id: UUID, person_id: UUID) -> bool:
        kept = self._kept()
        if kept is not None:
            key = ("reports", manager_id)
            if key not in kept:
                rows = await self._db.execute(
                    select(Person.id).where(Person.manager_id == manager_id)
                )
                kept[key] = {row[0] for row in rows}
            return person_id in kept[key]
        return await self._exists(
            exists(
                select(Person.id).where(
                    Person.id == person_id, Person.manager_id == manager_id
                )
            )
        )

    async def manages_any_assignment(self, person_id: UUID) -> bool:
        roles = await self._roles_of(person_id)
        if roles is not None:
            return bool(roles)
        return await self._exists(
            exists(
                select(AssignmentRoleRow.id).where(
                    AssignmentRoleRow.person_id == person_id
                )
            )
        )

    async def manages_cost_item(self, person_id: UUID, cost_item_id: UUID) -> bool:
        """Through an assignment whose budget covers it, or as its creator.

        The creator manages the item only while nothing covers it: once a
        budget line carries part of it, the managers of that assignment do.
        """
        kept = self._kept()
        if kept is not None:
            key = ("cost_items", person_id)
            if key not in kept:
                # Every item the person manages, read once: through an own
                # assignment that covers it, or made by the person and
                # covered by nothing.
                through = await self._db.execute(
                    select(CostCoverage.cost_item_id)
                    .join(BudgetLine, BudgetLine.id == CostCoverage.budget_line_id)
                    .join(
                        AssignmentRoleRow,
                        AssignmentRoleRow.assignment_id == BudgetLine.assignment_id,
                    )
                    .where(AssignmentRoleRow.person_id == person_id)
                )
                made = await self._db.execute(
                    select(CostItem.id).where(
                        CostItem.created_by_id == person_id,
                        ~exists().where(CostCoverage.cost_item_id == CostItem.id),
                    )
                )
                kept[key] = {row[0] for row in through} | {row[0] for row in made}
            return cost_item_id in kept[key]
        covered_by_own_assignment = (
            select(CostCoverage.id)
            .join(BudgetLine, BudgetLine.id == CostCoverage.budget_line_id)
            .join(
                AssignmentRoleRow,
                AssignmentRoleRow.assignment_id == BudgetLine.assignment_id,
            )
            .where(
                CostCoverage.cost_item_id == cost_item_id,
                AssignmentRoleRow.person_id == person_id,
            )
        )
        if await self._exists(exists(covered_by_own_assignment)):
            return True
        any_coverage = select(CostCoverage.id).where(
            CostCoverage.cost_item_id == cost_item_id
        )
        created_uncovered = select(CostItem.id).where(
            CostItem.id == cost_item_id,
            CostItem.created_by_id == person_id,
            ~exists(any_coverage),
        )
        return await self._exists(exists(created_uncovered))

    async def cost_item_is_uncovered(self, cost_item_id: UUID) -> bool:
        # The item has to exist: an id that names nothing is not an item
        # looking for a budget, and a caller may probe with one to learn
        # whether the reader sees every item.
        kept = self._kept()
        if kept is not None:
            if "uncovered_items" not in kept:
                rows = await self._db.execute(
                    select(CostItem.id).where(
                        ~exists().where(CostCoverage.cost_item_id == CostItem.id)
                    )
                )
                kept["uncovered_items"] = {row[0] for row in rows}
            return cost_item_id in kept["uncovered_items"]
        uncovered = select(CostItem.id).where(
            CostItem.id == cost_item_id,
            ~exists().where(CostCoverage.cost_item_id == CostItem.id),
        )
        return await self._exists(exists(uncovered))

    async def is_own_cost_item(self, cost_item_id: UUID) -> bool:
        return await self._exists(
            exists(
                select(CostItem.id).where(
                    CostItem.id == cost_item_id,
                    CostItem.executor_organisation_id.is_(None),
                )
            )
        )

    async def is_cost_item_responsible(
        self, person_id: UUID, cost_item_id: UUID
    ) -> bool:
        return await self._exists(
            exists(
                select(CostItem.id).where(
                    CostItem.id == cost_item_id, CostItem.responsible_id == person_id
                )
            )
        )

    async def reads_invoice_of_cost_item(
        self, person_id: UUID, cost_item_id: UUID
    ) -> bool:
        from grip.access.purchase_invoices import FOLLOW_UP_OPEN, SUBSTITUTE_READS
        from grip.models.purchase_invoice import PurchaseInvoice
        from grip.services.purchase_invoice_overview import colleague_and_line

        async def ask() -> bool:
            invoices = (
                await self._db.scalars(
                    select(PurchaseInvoice).where(
                        PurchaseInvoice.cost_item_id == cost_item_id
                    )
                )
            ).all()
            if invoices and await self.is_organisation_owner(person_id):
                return True
            # The question about the cost item carries no request context.
            absent = await self.substitutes(person_id, clock.today())
            for invoice in invoices:
                if (
                    invoice.follow_up_person_id == person_id
                    and invoice.status == FOLLOW_UP_OPEN
                ):
                    return True
                colleague, line = await colleague_and_line(self._db, invoice)
                if person_id in line:
                    return True
                if invoice.status in SUBSTITUTE_READS and colleague in absent:
                    return True
            for invoice in invoices:
                if await self.invoice_authority(person_id, invoice.id):
                    return True
            return False

        found: bool = await self._once(
            ("invoice_of_cost_item", person_id, cost_item_id), ask
        )
        return found

    async def is_invited_signer(
        self,
        quote_id: UUID,
        *,
        invitation_id: UUID | None = None,
        email: str | None = None,
        person_id: UUID | None = None,
    ) -> bool:
        identity = []
        if invitation_id is not None:
            identity.append(QuoteInvitation.id == invitation_id)
        if email and email.strip():
            identity.append(func.lower(QuoteInvitation.email) == email.strip().lower())
        if person_id is not None:
            identity.append(QuoteInvitation.person_id == person_id)
        if not identity:
            return False
        now = datetime.now(UTC)
        query = select(QuoteInvitation.id).where(
            QuoteInvitation.quote_id == quote_id,
            QuoteInvitation.withdrawn_at.is_(None),
            or_(*identity),
            or_(QuoteInvitation.expires_at.is_(None), QuoteInvitation.expires_at > now),
        )
        return await self._exists(exists(query))

    async def _organisation_instance_uri(
        self, assignment_id: UUID, column: InstrumentedAttribute[UUID | None]
    ) -> str | None:
        return await self._db.scalar(
            select(Organisation.instance_uri)
            .join(Assignment, column == Organisation.id)
            .where(Assignment.id == assignment_id)
        )

    async def substitutes(self, person_id: UUID, day: date) -> frozenset[UUID]:
        covered: frozenset[UUID] = await self._once(
            ("substitutes", person_id, day),
            lambda: self._substitutes(person_id, day),
        )
        return covered

    async def _substitutes(self, person_id: UUID, day: date) -> frozenset[UUID]:
        rows = await self._db.execute(
            select(Absence.person_id).where(
                Absence.substitute_id == person_id,
                Absence.cancelled.is_(False),
                Absence.starts_on <= day,
                Absence.ends_on >= day,
            )
        )
        return frozenset(row[0] for row in rows)

    async def acts_for_absent(self, person_id: UUID, absent_id: UUID) -> str | None:
        from grip.mandates import substitution

        found: str | None = await self._once(
            ("acts_for_absent", person_id, absent_id),
            lambda: substitution.acts_for_absent(
                self._db, person_id, absent_id, clock.today()
            ),
        )
        return found

    async def instance_is_client(self, assignment_id: UUID) -> bool:
        client_uri = await self._organisation_instance_uri(
            assignment_id, Assignment.client_organisation_id
        )
        return _same_base(client_uri, self._instance_base_uri)

    async def _once(self, key: Any, compute: Callable[[], Awaitable[Any]]) -> Any:
        """What this request already asked of the mandate, or ask it now.

        The engine behind these answers is a separate program: one request
        asks it at most once per question.
        """
        kept = self._kept()
        if kept is not None and key in kept:
            return kept[key]
        value = await compute()
        kept = self._kept()
        if kept is not None:
            kept[key] = value
        return value

    async def is_organisation_owner(self, person_id: UUID) -> bool:
        from grip.mandates import service

        return bool(
            await self._once(
                ("owner", person_id),
                lambda: service.is_owner(self._db, person_id),
            )
        )

    async def is_continuity_title(self, title: str) -> bool:
        key = continuity_key(title)
        if key is None:
            return False
        functions: frozenset[str] = await self._once(
            ("continuity_functions",), self._continuity_functions
        )
        return key in functions

    async def _continuity_functions(self) -> frozenset[str]:
        # Every agency peer, also an inactive one: who records the title stays
        # the strictest answer.
        rows = await self._db.scalars(
            select(Peer.continuity_function).where(
                Peer.role == PEER_ROLE_AGENCY, Peer.continuity_function != ""
            )
        )
        return frozenset(
            key for function in rows if (key := continuity_key(function)) is not None
        )

    async def title_needs_owner(self, title: str) -> bool:
        from grip.mandates import service

        return bool(
            await self._once(
                ("owner_title", title),
                lambda: service.title_needs_owner(self._db, title),
            )
        )

    async def mandate_configured(self) -> bool:
        from grip.mandates import service

        return bool(
            await self._once(
                ("mandate_configured",), lambda: service.is_configured(self._db)
            )
        )

    async def quote_mandate(
        self, person_id: UUID, quote_id: UUID
    ) -> MandateOutcome | None:
        from grip.mandates import service, substitution

        async def ask() -> MandateOutcome | None:
            total = await self._db.scalar(
                select(Quote.total_cents).where(Quote.id == quote_id)
            )
            if total is None:
                return None
            today = clock.today()
            found = await substitution.authority_for(
                self._db,
                person_id,
                service.ACCEPT_QUOTE,
                total,
                service.OTHER_KIND,
                today,
            )
            if found is not None:
                return found.outcome
            return await service.covers(
                self._db, person_id, service.ACCEPT_QUOTE, total, today
            )

        outcome: MandateOutcome | None = await self._once(
            ("quote_mandate", person_id, quote_id), ask
        )
        return outcome

    async def invoice_authority(self, person_id: UUID, invoice_id: UUID) -> str | None:
        from grip.models.purchase_invoice import PurchaseInvoice
        from grip.services import purchase_invoices

        async def ask() -> str | None:
            invoice = await self._db.get(PurchaseInvoice, invoice_id)
            if invoice is None:
                return None
            found = await purchase_invoices.authority(
                self._db, invoice, person_id, clock.today()
            )
            return f"mandate:{found.basis}" if found is not None else None

        reason: str | None = await self._once(
            ("invoice_authority", person_id, invoice_id), ask
        )
        return reason

    async def mandate_reach(self, person_id: UUID) -> MandateOutcome | None:
        from grip.mandates import service

        outcome: MandateOutcome | None = await self._once(
            ("mandate_reach", person_id),
            lambda: service.reach(self._db, person_id, clock.today()),
        )
        return outcome

    async def mandate_chains(self, person_id: UUID) -> tuple[tuple[UUID, ...], ...]:
        from grip.mandates import grants

        found: tuple[tuple[UUID, ...], ...] = await self._once(
            ("mandate_chains", person_id),
            lambda: grants.chain_members(self._db, person_id, clock.today()),
        )
        return found

    async def passes_mandate_on(self, person_id: UUID) -> bool | None:
        from grip.mandates import grants

        found: bool | None = await self._once(
            ("passes_mandate_on", person_id),
            lambda: grants.passes_on(self._db, person_id, clock.today()),
        )
        return found

    async def stands_in_by_decree(self, person_id: UUID) -> bool:
        from grip.mandates import substitution

        found: bool = await self._once(
            ("stands_in_by_decree", person_id),
            lambda: substitution.stands_in_by_decree(
                self._db, person_id, clock.today()
            ),
        )
        return found

    async def approves_sub_mandate_of(self, person_id: UUID, receiver_id: UUID) -> bool:
        giver = aliased(Person)
        return await self._exists(
            exists(
                select(SubMandate.id)
                .join(giver, giver.id == SubMandate.giver_id)
                .where(
                    SubMandate.receiver_id == receiver_id,
                    SubMandate.needs_approval.is_(True),
                    SubMandate.withdrawn_on.is_(None),
                    SubMandate.effective_until >= clock.today(),
                    giver.manager_id == person_id,
                )
            )
        )

    async def _peer(self, peer_id: str) -> Peer | None:
        return await self._db.scalar(
            select(Peer).where(Peer.peer_id == peer_id, Peer.is_active.is_(True))
        )

    async def peer_roles(self, peer_id: str) -> frozenset[PeerRole]:
        peer = await self._peer(peer_id)
        if peer is None:
            return frozenset()
        try:
            return frozenset({PeerRole(peer.role)})
        except ValueError:
            return frozenset()

    async def _peer_is_party(
        self,
        peer_id: str,
        assignment_id: UUID,
        column: InstrumentedAttribute[UUID | None],
    ) -> bool:
        peer = await self._peer(peer_id)
        if peer is None:
            return False
        party_uri = await self._organisation_instance_uri(assignment_id, column)
        return _same_base(party_uri, peer.base_uri)

    async def peer_is_client_of(self, peer_id: str, assignment_id: UUID) -> bool:
        return await self._peer_is_party(
            peer_id, assignment_id, Assignment.client_organisation_id
        )

    async def peer_is_contractor_of(self, peer_id: str, assignment_id: UUID) -> bool:
        return await self._peer_is_party(
            peer_id, assignment_id, Assignment.contractor_organisation_id
        )

    async def peer_requested_cost_item(self, peer_id: str, cost_item_id: UUID) -> bool:
        peer = await self._peer(peer_id)
        if peer is None:
            return False
        requester_uri = await self._db.scalar(
            select(Organisation.instance_uri)
            .join(CostItem, CostItem.requester_organisation_id == Organisation.id)
            .where(CostItem.id == cost_item_id)
        )
        return _same_base(requester_uri, peer.base_uri)

    async def assignment_references_corpus(
        self, peer_id: str, assignment_id: UUID
    ) -> bool:
        peer = await self._peer(peer_id)
        if peer is None or not peer.base_uri:
            return False
        refs = await self._db.scalar(
            select(Assignment.context_refs).where(Assignment.id == assignment_id)
        )
        base = peer.base_uri.rstrip("/") + "/"
        return any(isinstance(ref, str) and ref.startswith(base) for ref in refs or [])

    async def _client_owners_of_child(self, peer_id: str) -> set[UUID]:
        """Owners of an assignment this instance gave the peer's organisation and
        agreed. When the peer names its TOOI URI, the contractor has to carry it."""
        peer = await self._peer(peer_id)
        if peer is None or not peer.base_uri:
            return set()
        client = aliased(Organisation)
        contractor = aliased(Organisation)
        query = (
            select(AssignmentRoleRow.person_id)
            .join(Assignment, Assignment.id == AssignmentRoleRow.assignment_id)
            .join(client, client.id == Assignment.client_organisation_id)
            .join(contractor, contractor.id == Assignment.contractor_organisation_id)
            .where(
                AssignmentRoleRow.role == AssignmentRole.OWNER.value,
                Assignment.status.in_(_AGREED),
                func.rtrim(client.instance_uri, "/")
                == self._instance_base_uri.rstrip("/"),
                func.rtrim(contractor.instance_uri, "/") == peer.base_uri.rstrip("/"),
            )
            .distinct()
        )
        if peer.organisation_tooi_uri:
            query = query.where(contractor.tooi_uri == peer.organisation_tooi_uri)
        return {row[0] for row in await self._db.execute(query)}

    async def is_client_line_of_child(
        self, person_id: UUID, peer_id: str, day: date
    ) -> bool:
        owners: set[UUID] = await self._once(
            ("child_client_owners", peer_id),
            lambda: self._client_owners_of_child(peer_id),
        )
        titles = FunctionTitleRepository(self._db)

        async def manager_of(someone: UUID) -> UUID | None:
            manager: UUID | None = await self._once(
                ("manager_of", someone),
                lambda: self._db.scalar(
                    select(Person.manager_id).where(Person.id == someone)
                ),
            )
            return manager

        async def title_on(someone: UUID) -> str | None:
            async def held() -> str | None:
                row = await titles.held_on(someone, day)
                return row.title if row is not None else None

            title: str | None = await self._once(("title_on", someone, day), held)
            return title

        return await in_line_up_to_director(person_id, owners, manager_of, title_on)

    async def holds_continuity_function(
        self, person_id: UUID, peer_id: str, day: date
    ) -> bool:
        # Imported here: the peer lookups pull in the web layer.
        from grip.federation.peers import usable_peers

        function = await self._db.scalar(
            usable_peers()
            .with_only_columns(Peer.continuity_function)
            .where(Peer.peer_id == peer_id, Peer.role == PEER_ROLE_AGENCY)
        )
        key = continuity_key(function or "")
        if key is None:
            return False

        async def held() -> str | None:
            row = await FunctionTitleRepository(self._db).held_on(person_id, day)
            return row.title if row is not None else None

        title: str | None = await self._once(("title_on", person_id, day), held)
        return title is not None and continuity_key(title) == key

    async def assignment_ids_for_person(
        self, person_id: UUID, today: date
    ) -> set[UUID]:
        """Assignments the person owns, manages or is a member of.

        Not part of ``RelationSource``: a helper to scope a list query for a
        subject without a function that reads all assignments.
        """
        managed = select(AssignmentRoleRow.assignment_id).where(
            AssignmentRoleRow.person_id == person_id
        )
        member = (
            select(BudgetLine.assignment_id)
            .join(Allocation, Allocation.budget_line_id == BudgetLine.id)
            .where(Allocation.person_id == person_id, Allocation.end_date >= today)
        )
        rows = await self._db.execute(managed.union(member))
        return {row[0] for row in rows}
