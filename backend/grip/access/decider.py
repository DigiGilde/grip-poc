"""The decision function.

Every access decision in grip goes through a ``Decider``. ``LocalDecider``
implements the matrix from the access model on relations derived from the
instance's own data. An external decision point can replace it by
implementing the same protocol; callers only know the protocol.

Functions and relations add up: a subject is allowed when any one of them
grants the request.
"""

from __future__ import annotations

from collections.abc import Iterable
from dataclasses import replace
from typing import Protocol

from grip.access import absences, purchase_invoices, quote_approval, vacancies
from grip.access.relations import RelationSource
from grip.access.types import (
    IMPLIED_BY,
    AccessRequest,
    Action,
    Context,
    DataClass,
    Decision,
    PeerRole,
    Resource,
    ResourceKind,
    Subject,
    SubjectKind,
    allow,
    deny,
)

# The functions a person can hold. Same ids as the seeded ``role`` rows.
BEHEERDER = "beheerder"
PLANNER = "planner"
LEZER = "lezer"
ADMINISTRATIE = "administratie"
AANVRAGER = "aanvrager"
TEKENBEVOEGDE = "tekenbevoegde"
HR = "hr"

_ASSIGNMENT_CLASSES = {DataClass.ASSIGNMENT_BASIC, DataClass.ASSIGNMENT_FINANCIAL}
_STAFFING_CLASSES = {
    DataClass.STAFFING,
    DataClass.STAFFING_ROSTER,
    DataClass.STAFFING_COUNTS,
}
_PERSON_CLASSES = {
    DataClass.PERSON_RATE,
    DataClass.PERSON_COST,
    DataClass.PERSON_KPI,
    DataClass.RATE_MISMATCH_SIGNAL,
}

_NO_GRANT = "no_grant"
# The peer roles that carry assignment traffic as a counterparty: an owner
# and its agency, and a parent and its child, deal with each other as any
# client and contractor do.
_COUNTERPARTY_ROLES = frozenset(
    {
        PeerRole.COUNTERPART,
        PeerRole.PARENT,
        PeerRole.CHILD,
        PeerRole.OWNER,
        PeerRole.AGENCY,
    }
)


def _counterparty(roles: frozenset[PeerRole]) -> bool:
    return not roles.isdisjoint(_COUNTERPARTY_ROLES)


# The FSC bootstrap of an example instance, and the property of the instance
# that says example data may live there.
MACHINE_FSC_BOOTSTRAP = "fsc-bootstrap"
PROPERTY_EXAMPLE_DATA = "example_data"
PROPERTY_FUNCTION_TITLE = "function_title"
MANDATE_NOT_CONFIGURED = "mandate_not_configured"
_MANDATE_REFUSALS = {
    "unavailable": "mandate_unavailable",
    "joint_required": "mandate_joint_required",
}
PROPERTY_PEER_ID = "peer_id"
# A sub-mandate that goes in before today: only the owner records one.
PROPERTY_BACKDATED = "backdated"
BACKDATED = "backdated"
# The receiver of a sub-mandate that waits on approval: he never approves it.
PROPERTY_RECEIVER = "receiver_id"
SUBSTITUTE_GIVES_NO_SUB_MANDATE = "substitute_gives_no_sub_mandate"
# The reason when the subject acts for an absent owner or manager.
SUBSTITUTE = "relation:substitute"


class Decider(Protocol):
    async def evaluate(self, request: AccessRequest) -> Decision: ...


async def decide(
    decider: Decider,
    subject: Subject,
    action: Action,
    resource: Resource,
    data_class: DataClass | None = None,
    context: Context | None = None,
) -> Decision:
    """Ask the decider whether the subject may do this."""
    return await decider.evaluate(
        AccessRequest(subject, action, resource, data_class, context or Context())
    )


async def permitted_classes(
    decider: Decider,
    subject: Subject,
    resource: Resource,
    data_classes: Iterable[DataClass],
    context: Context | None = None,
    action: Action = Action.READ,
) -> frozenset[DataClass]:
    """The subset of ``data_classes`` the subject may read (or edit) on the resource."""
    permitted: set[DataClass] = set()
    for data_class in dict.fromkeys(data_classes):
        if await decide(decider, subject, action, resource, data_class, context):
            permitted.add(data_class)
    return frozenset(permitted)


class LocalDecider:
    """Decides on the instance's own data."""

    def __init__(self, relations: RelationSource) -> None:
        self._relations = relations

    async def evaluate(self, request: AccessRequest) -> Decision:
        # Vacancies, form templates and the language model have their own
        # rules in a separate module.
        if request.resource.kind in vacancies.KINDS:
            return await vacancies.evaluate(self._relations, request)
        if request.resource.kind is ResourceKind.ABSENCE:
            return await absences.evaluate(self._relations, request)
        if request.resource.kind is ResourceKind.PURCHASE_INVOICE:
            return await purchase_invoices.evaluate(self._relations, request)
        # Internal approval of a quote: its own module answers the questions
        # it has a rule for and leaves every other one to the matrix.
        approval = await quote_approval.evaluate(self._relations, request)
        if approval is not None:
            return approval
        kind = request.subject.kind
        if kind is SubjectKind.PERSON:
            if request.subject.person_id is None:
                return deny("no_identity")
            return await self._person(request)
        if kind is SubjectKind.GUEST:
            return await self._guest(request)
        if kind is SubjectKind.PEER:
            if not request.subject.peer_id:
                return deny("no_identity")
            return await self._peer(request)
        if kind is SubjectKind.MACHINE:
            return self._machine(request)
        return deny(_NO_GRANT)

    def _machine(self, req: AccessRequest) -> Decision:
        """A system of the own deployment that presented its key.

        The FSC bootstrap of the example group enters the other examples in
        the peer registry, and only where example data may live: the caller
        looked that up and passes it as a property of the instance (ADR 0062).
        """
        if (
            req.subject.machine == MACHINE_FSC_BOOTSTRAP
            and req.action is Action.REGISTER_PEER
            and req.resource.kind is ResourceKind.INSTANCE
        ):
            if req.resource.property(PROPERTY_EXAMPLE_DATA) == "true":
                return allow(f"machine:{MACHINE_FSC_BOOTSTRAP}")
            return deny("not_an_example_instance")
        return deny(_NO_GRANT)

    # ------------------------------------------------------------------
    # Persons
    # ------------------------------------------------------------------

    async def _person(self, req: AccessRequest) -> Decision:
        action = req.action
        functions = req.subject.functions
        person_id = req.subject.person_id
        assert person_id is not None

        if action is Action.MANAGE_RATES or action is Action.MANAGE_USERS:
            return (
                allow("function:beheerder")
                if BEHEERDER in functions
                else deny(_NO_GRANT)
            )
        if action is Action.REOPEN_MONTH:
            return (
                allow("function:beheerder")
                if BEHEERDER in functions
                else deny(_NO_GRANT)
            )
        if action is Action.MANAGE_ROLES or action is Action.CLOSE_DOSSIER:
            # Who owns or manages an assignment, and whether its dossier closes
            # or stays open, is decided by whoever already owns or manages it,
            # and by the beheerder on any assignment: an owner may have left.
            # The relation is checked first, so the reason says when the
            # beheerder acted on the function alone.
            if (
                req.resource.kind is not ResourceKind.ASSIGNMENT
                or req.resource.assignment_id is None
            ):
                return deny("not_applicable")
            reason = await self._manager_reason(req)
            if reason:
                return allow(reason)
            if BEHEERDER in functions:
                return allow("function:beheerder")
            return deny(_NO_GRANT)
        if action is Action.REOPEN_DOSSIER:
            # Like reopening a month, for whoever keeps the instance: the owner
            # and the managers close a dossier, but do not open it again.
            if (
                req.resource.kind is not ResourceKind.ASSIGNMENT
                or req.resource.assignment_id is None
            ):
                return deny("not_applicable")
            return (
                allow("function:beheerder")
                if BEHEERDER in functions
                else deny(_NO_GRANT)
            )
        if action is Action.RESTATE_FACT:
            # Taking a text out of the record of a case is for whoever keeps the
            # instance, not for whoever runs the case.
            if (
                req.resource.kind is not ResourceKind.ASSIGNMENT
                or req.resource.assignment_id is None
            ):
                return deny("not_applicable")
            return (
                allow("function:beheerder")
                if BEHEERDER in functions
                else deny(_NO_GRANT)
            )
        if action is Action.RECORD_INVOICE:
            # Whoever manages the assignment, and the beheerder.
            if BEHEERDER in functions:
                return allow("function:beheerder")
            return await self._as_manager_or_substitute(req)
        if action is Action.REQUEST_ASSIGNMENT:
            return (
                allow("function:aanvrager")
                if AANVRAGER in functions
                else deny(_NO_GRANT)
            )
        if action is Action.CREATE_ASSIGNMENT:
            if BEHEERDER in functions:
                return allow("function:beheerder")
            if PLANNER in functions:
                return allow("function:planner")
            if await self._relations.manages_any_assignment(person_id):
                return allow("relation:manager")
            return deny(_NO_GRANT)
        if action is Action.CLOSE_MONTH:
            return await self._as_manager_or_substitute(req)
        if action in (Action.ISSUE_QUOTE, Action.DELIVER_REPORT):
            return await self._as_manager(req)
        if action is Action.READ_MANDATE_REGULATION:
            if req.resource.kind is not ResourceKind.INSTANCE:
                return deny("not_applicable")
            if BEHEERDER in functions:
                return allow("function:beheerder")
            if await self._relations.is_organisation_owner(person_id):
                return allow("organisation:owner")
            return deny(_NO_GRANT)
        if action is Action.SET_CONTINUITY_FUNCTION:
            if req.resource.kind is not ResourceKind.INSTANCE:
                return deny("not_applicable")
            if await self._relations.is_organisation_owner(person_id):
                return allow("organisation:owner")
            return deny(_NO_GRANT)
        if action is Action.DECIDE_RECEIVED_QUOTES:
            return await self._person_decides_received_quotes(req)
        if action is Action.GRANT_SUB_MANDATE:
            return await self._person_grants_sub_mandate(req)
        if action is Action.WITHDRAW_SUB_MANDATE:
            return await self._person_withdraws_sub_mandate(req)
        if action is Action.APPROVE_SUB_MANDATE:
            return await self._person_approves_sub_mandate(req)
        if action is Action.READ_PERSON_MANDATE:
            return await self._person_reads_mandate(req)
        if action is Action.ADOPT_MANDATE_REGULATION:
            # The platform adopts, outside the application.
            return deny(_NO_GRANT)
        if action is Action.GRANT_HR:
            if (
                req.resource.kind is not ResourceKind.PERSON
                or req.resource.person_id is None
            ):
                return deny("not_applicable")
            if await self._relations.is_organisation_owner(person_id):
                return allow("organisation:owner")
            return deny(_NO_GRANT)
        if action is Action.CHOOSE_MANDATE_REGULATION:
            # The platform sets the regulations, the part and the head's
            # function, outside the application: the head's function decides
            # who the owner is.
            return deny(_NO_GRANT)
        if action is Action.RECORD_FUNCTION_TITLE:
            # The head's title, one with mandate from the decree, and the
            # one that reads an agency are the owner's alone: HR records
            # every other title. Nobody records their own.
            if (
                req.resource.kind is not ResourceKind.PERSON
                or req.resource.person_id is None
            ):
                return deny(_NO_GRANT)
            # Until the platform set the mandate no title is safe to record.
            if not await self._relations.mandate_configured():
                return deny(MANDATE_NOT_CONFIGURED)
            title = req.resource.property(PROPERTY_FUNCTION_TITLE)
            # Without a title the question is the strictest one: the owner's.
            if (
                title is None
                or await self._relations.title_needs_owner(title)
                or await self._relations.is_continuity_title(title)
            ):
                if not await self._relations.is_organisation_owner(person_id):
                    return deny(_NO_GRANT)
                if req.resource.person_id == person_id:
                    return deny("own_person")
                return allow("organisation:owner")
            if HR in functions:
                if req.resource.person_id == person_id:
                    return deny("own_person")
                return allow("function:hr")
            return deny(_NO_GRANT)
        if action is Action.ACCEPT_QUOTE:
            return await self._person_accepts_quote(req)
        if action is Action.GIVE_BILLING_DETAILS:
            return await self._person_gives_billing_details(req)
        if action is Action.READ:
            return await self._person_reads(req)
        if action is Action.EDIT:
            return await self._person_edits(req)
        return deny(_NO_GRANT)

    async def _manager_reason(self, req: AccessRequest) -> str | None:
        """``relation:owner`` or ``relation:manager`` on the resource's assignment."""
        assignment_id = req.resource.assignment_id
        if assignment_id is None or req.subject.person_id is None:
            return None
        role = await self._relations.assignment_role(
            req.subject.person_id, assignment_id
        )
        return f"relation:{role.value}" if role is not None else None

    async def _as_manager(self, req: AccessRequest) -> Decision:
        reason = await self._manager_reason(req)
        return allow(reason) if reason else deny(_NO_GRANT)

    async def _substitute_reason(self, req: AccessRequest) -> str | None:
        """``relation:substitute``: the subject replaces today an absent owner
        or manager of the resource's assignment."""
        assignment_id = req.resource.assignment_id
        person_id = req.subject.person_id
        if assignment_id is None or person_id is None:
            return None
        for absent_id in await self._relations.substitutes(
            person_id, req.context.effective_today()
        ):
            if (
                await self._relations.assignment_role(absent_id, assignment_id)
                is not None
            ):
                return SUBSTITUTE
        return None

    async def _as_manager_or_substitute(self, req: AccessRequest) -> Decision:
        reason = await self._manager_reason(req) or await self._substitute_reason(req)
        return allow(reason) if reason else deny(_NO_GRANT)

    async def _person_accepts_quote(self, req: AccessRequest) -> Decision:
        """A received quote: on the mandate when a regulation is in force (ADR 0063).

        Without one, the right tekenbevoegde. An invited signer signs on the
        invitation either way.
        """
        res = req.resource
        if res.kind is not ResourceKind.QUOTE or res.id is None:
            return deny("not_applicable")
        refused: Decision | None = None
        if res.assignment_id is not None and await self._relations.instance_is_client(
            res.assignment_id
        ):
            person_id = req.subject.person_id
            assert person_id is not None
            outcome = await self._relations.quote_mandate(person_id, res.id)
            if outcome is None:
                if TEKENBEVOEGDE in req.subject.functions:
                    return allow("function:tekenbevoegde")
            elif outcome.covered:
                return allow(outcome.grant)
            else:
                refused = deny(
                    _MANDATE_REFUSALS.get(outcome.reason, "mandate_insufficient")
                )
        if await self._relations.is_invited_signer(
            res.id, person_id=req.subject.person_id
        ):
            return allow("relation:guest_signer")
        return refused if refused is not None else deny(_NO_GRANT)

    async def _person_decides_received_quotes(self, req: AccessRequest) -> Decision:
        """Whether the person decides on received quotes at all (ADR 0063).

        With a regulation in force: a mandate for accepting that reaches some
        amount. Without one: the right tekenbevoegde. Each quote is still
        decided on its own with ``accept_quote``.
        """
        if req.resource.kind is not ResourceKind.INSTANCE:
            return deny("not_applicable")
        person_id = req.subject.person_id
        assert person_id is not None
        outcome = await self._relations.mandate_reach(person_id)
        if outcome is None:
            if TEKENBEVOEGDE in req.subject.functions:
                return allow("function:tekenbevoegde")
            return deny(_NO_GRANT)
        if outcome.reaches_an_amount:
            return allow(outcome.grant)
        if outcome.reason == "unavailable":
            return deny("mandate_unavailable")
        return deny("mandate_insufficient")

    async def _person_grants_sub_mandate(self, req: AccessRequest) -> Decision:
        """A new sub-mandate from the giver in ``person_id`` (spec, Ondermandaat).

        The giver himself, from today, while one of his chains lets him pass
        his mandate on; the owner of the organisation records one for any
        giver, also a decision on paper that went in earlier
        (``PROPERTY_BACKDATED``). Whether the new chain fits the decree is the
        engine's, when it is written.
        """
        res = req.resource
        person_id = req.subject.person_id
        assert person_id is not None
        if res.kind is not ResourceKind.SUB_MANDATE or res.person_id is None:
            return deny("not_applicable")
        if await self._relations.is_organisation_owner(person_id):
            return allow("organisation:owner")
        if res.person_id != person_id:
            return deny(_NO_GRANT)
        passes = await self._relations.passes_mandate_on(person_id)
        if passes is None:
            return deny("mandate_unavailable")
        if not passes:
            # A substitute under the decree acts on the absent's mandate, which
            # he never passes on (EZK art. 16 lid 3).
            if await self._relations.stands_in_by_decree(person_id):
                return deny(SUBSTITUTE_GIVES_NO_SUB_MANDATE)
            return deny(_NO_GRANT)
        if res.property(PROPERTY_BACKDATED) == "true":
            return deny(BACKDATED)
        return allow("mandate:giver")

    async def _person_withdraws_sub_mandate(self, req: AccessRequest) -> Decision:
        """The giver, who stands above him in one of his chains, the owner."""
        res = req.resource
        person_id = req.subject.person_id
        assert person_id is not None
        if (
            res.kind is not ResourceKind.SUB_MANDATE
            or res.id is None
            or res.person_id is None
        ):
            return deny("not_applicable")
        if res.person_id == person_id:
            return allow("mandate:giver")
        for chain in await self._relations.mandate_chains(res.person_id):
            if person_id in chain[:-1]:
                return allow("mandate:above_giver")
        if await self._relations.is_organisation_owner(person_id):
            return allow("organisation:owner")
        return deny(_NO_GRANT)

    async def _person_approves_sub_mandate(self, req: AccessRequest) -> Decision:
        """The line manager of the giver in ``person_id``; not the receiver
        (``PROPERTY_RECEIVER``). Whether it waits on approval is the service's."""
        res = req.resource
        person_id = req.subject.person_id
        assert person_id is not None
        if (
            res.kind is not ResourceKind.SUB_MANDATE
            or res.id is None
            or res.person_id is None
        ):
            return deny("not_applicable")
        if res.property(PROPERTY_RECEIVER) == str(person_id):
            return deny(_NO_GRANT)
        if await self._relations.is_line_manager(person_id, res.person_id):
            return allow("relation:line_manager")
        return deny(_NO_GRANT)

    async def _person_reads_mandate(self, req: AccessRequest) -> Decision:
        """A person's chains: of the class of his function, the roster view."""
        res, functions = req.resource, req.subject.functions
        person_id = req.subject.person_id
        assert person_id is not None
        if res.kind is not ResourceKind.PERSON or res.person_id is None:
            return deny("not_applicable")
        if req.data_class not in (None, DataClass.STAFFING_ROSTER):
            return deny("not_applicable")
        if res.person_id == person_id:
            return allow("relation:self")
        if any(
            person_id in chain
            for chain in await self._relations.mandate_chains(res.person_id)
        ):
            return allow("mandate:in_chain")
        # Before any chain reaches the person, so he can give the first.
        if await self._relations.is_line_manager(person_id, res.person_id):
            return allow("relation:line_manager")
        # To decide on a temporary sub-mandate to him, and to see it after.
        if await self._relations.approves_sub_mandate_of(person_id, res.person_id):
            return allow("relation:sub_mandate_approver")
        if await self._relations.is_organisation_owner(person_id):
            return allow("organisation:owner")
        if BEHEERDER in functions:
            return allow("function:beheerder")
        return deny(_NO_GRANT)

    async def _person_gives_billing_details(self, req: AccessRequest) -> Decision:
        """Where the invoice goes is the client's to say.

        With the acceptance: whoever may accept the quote. Later, for an
        assignment this instance is the client of: a tekenbevoegde, and the
        owner or a manager of the assignment here (the requester became its
        owner).
        """
        res = req.resource
        if res.kind is ResourceKind.QUOTE:
            return await self._person_accepts_quote(req)
        if (
            res.kind is not ResourceKind.ASSIGNMENT
            or res.assignment_id is None
            or not await self._relations.instance_is_client(res.assignment_id)
        ):
            return deny("not_applicable")
        if TEKENBEVOEGDE in req.subject.functions:
            return allow("function:tekenbevoegde")
        return await self._as_manager(req)

    async def _reads_rate_table(self, req: AccessRequest) -> Decision:
        """The amounts on a rate card: for who works with money anyway.

        A member of a team, a planner and a person without rights see no
        money anywhere; the price list would tell them what a colleague in a
        known scale is billed at.
        """
        if req.resource.kind is not ResourceKind.RATE_CARD:
            return deny("not_applicable")
        functions = req.subject.functions
        if BEHEERDER in functions:
            return allow("function:beheerder")
        if LEZER in functions:
            return allow("function:lezer")
        person_id = req.subject.person_id
        if person_id is not None and await self._relations.manages_any_assignment(
            person_id
        ):
            return allow("relation:assignment_manager")
        return deny(_NO_GRANT)

    async def _person_reads(self, req: AccessRequest) -> Decision:
        res, data_class = req.resource, req.data_class
        if data_class is None:
            return deny("data_class_required")

        if data_class is DataClass.MASTER_DATA:
            # Which cards there are, when they hold and which scales a
            # category covers is not personal and not money; every active
            # person may read it.
            return (
                allow("active_person")
                if res.kind is ResourceKind.RATE_CARD
                else deny("not_applicable")
            )
        if data_class is DataClass.RATE_TABLE:
            return await self._reads_rate_table(req)

        decision = await self._person_reads_exact(req, data_class)
        if decision.allowed:
            return decision
        broader = IMPLIED_BY.get(data_class)
        if broader is not None:
            implied = await self._person_reads_exact(req, broader)
            if implied.allowed:
                return implied
        return decision

    async def _person_reads_exact(
        self, req: AccessRequest, data_class: DataClass
    ) -> Decision:
        if data_class in _ASSIGNMENT_CLASSES:
            return await self._person_reads_assignment(req, data_class)
        if data_class in _STAFFING_CLASSES:
            return await self._person_reads_staffing(req, data_class)
        if data_class in _PERSON_CLASSES:
            return await self._person_reads_person_data(req, data_class)
        return deny("not_applicable")

    async def _person_reads_assignment(
        self, req: AccessRequest, data_class: DataClass
    ) -> Decision:
        res, functions = req.resource, req.subject.functions
        person_id = req.subject.person_id
        assert person_id is not None
        financial = data_class is DataClass.ASSIGNMENT_FINANCIAL

        if res.kind is ResourceKind.COST_ITEM:
            # A cost item is not tied to one assignment; all of it is class B.
            if not financial:
                return deny("not_applicable")
            if BEHEERDER in functions:
                return allow("function:beheerder")
            if LEZER in functions:
                return allow("function:lezer")
            if res.id is not None and await self._relations.manages_cost_item(
                person_id, res.id
            ):
                return allow("relation:manager")
            # The purchase invoices on an own cost item: the administratie
            # chooses the item when recording one, the responsible colleague
            # and whoever reads one of its invoices reach the invoice there.
            relations = self._relations
            if res.id is not None:
                if ADMINISTRATIE in functions and await relations.is_own_cost_item(
                    res.id
                ):
                    return allow("function:administratie")
                if await relations.is_cost_item_responsible(person_id, res.id):
                    return allow("relation:responsible")
                if await relations.reads_invoice_of_cost_item(person_id, res.id):
                    return allow("relation:invoice_reader")
            # A cost item nothing covers yet is looking for a budget to carry
            # it: whoever owns or manages an assignment may read it, to let a
            # line of their own cover it. Without this an item the beheerder
            # made could be covered by nobody: the beheerder edits no budget,
            # and no manager would know the item exists.
            if (
                res.id is not None
                and await self._relations.manages_any_assignment(person_id)
                and await self._relations.cost_item_is_uncovered(res.id)
            ):
                return allow("relation:manager_of_a_budget")
            if res.id is None and await self._relations.manages_any_assignment(
                person_id
            ):
                return allow("relation:manager")
            return deny(_NO_GRANT)

        if res.kind is ResourceKind.CHILD_INSTANCE:
            return await self._person_reads_child(req)

        if res.kind not in (ResourceKind.ASSIGNMENT, ResourceKind.QUOTE):
            return deny("not_applicable")

        if BEHEERDER in functions:
            return allow("function:beheerder")
        if LEZER in functions:
            return allow("function:lezer")
        if not financial and PLANNER in functions:
            return allow("function:planner")

        reason = await self._manager_reason(req)
        if reason:
            return allow(reason)
        if res.kind is ResourceKind.ASSIGNMENT:
            reason = await self._substitute_reason(req)
            if reason:
                return allow(reason)

        assignment_id = res.assignment_id
        if (
            not financial
            and res.kind is ResourceKind.ASSIGNMENT
            and assignment_id is not None
            and await self._relations.is_member(
                person_id, assignment_id, req.context.effective_today()
            )
        ):
            return allow("relation:member")

        if res.kind is ResourceKind.QUOTE:
            # A quote is read in full by whoever must sign it.
            if assignment_id is not None and await self._relations.instance_is_client(
                assignment_id
            ):
                if TEKENBEVOEGDE in functions:
                    return allow("function:tekenbevoegde")
                # A mandate that reaches some amount, to accept the quote or
                # to see why not. One that cannot be checked gives nothing.
                outcome = (
                    await self._relations.quote_mandate(person_id, res.id)
                    if res.id is not None
                    else None
                )
                if outcome is not None and outcome.reaches_an_amount:
                    return allow(outcome.grant)
            if res.id is not None and await self._relations.is_invited_signer(
                res.id, person_id=person_id
            ):
                return allow("relation:guest_signer")
        return deny(_NO_GRANT)

    async def _person_reads_child(self, req: AccessRequest) -> Decision:
        """What a child hands over, classes A and B (ADR 0064).

        Whoever reads the amounts of every assignment here reads every child.
        Otherwise the client side of the child: the owner of an assignment
        this instance gave it and agreed, and the line above that owner up to
        the director.

        An agency is read only by whoever holds its continuity function on
        the day (ADR 0066); neither of the above reads it. An inactive or
        unknown peer is read by nobody.
        """
        person_id = req.subject.person_id
        peer_id = req.resource.property(PROPERTY_PEER_ID)
        assert person_id is not None
        roles = await self._relations.peer_roles(peer_id) if peer_id else frozenset()
        if peer_id and not roles:
            return deny(_NO_GRANT)
        if peer_id and PeerRole.AGENCY in roles:
            if await self._relations.holds_continuity_function(
                person_id, peer_id, req.context.effective_today()
            ):
                return allow("relation:continuity")
            return deny(_NO_GRANT)
        everything = await self._person_reads_assignment(
            replace(
                req,
                resource=Resource.assignment(),
                data_class=DataClass.ASSIGNMENT_FINANCIAL,
            ),
            DataClass.ASSIGNMENT_FINANCIAL,
        )
        if everything.allowed:
            return everything
        if peer_id and await self._relations.is_client_line_of_child(
            person_id, peer_id, req.context.effective_today()
        ):
            return allow("relation:client_line")
        return deny(_NO_GRANT)

    async def _person_reads_staffing(
        self, req: AccessRequest, data_class: DataClass
    ) -> Decision:
        res, functions = req.resource, req.subject.functions
        person_id = req.subject.person_id
        assert person_id is not None
        if res.kind not in (
            ResourceKind.ASSIGNMENT,
            ResourceKind.ALLOCATION,
            ResourceKind.PERSON,
        ):
            return deny("not_applicable")

        if BEHEERDER in functions:
            return allow("function:beheerder")
        if PLANNER in functions:
            return allow("function:planner")

        if res.kind is not ResourceKind.PERSON:
            reason = await self._manager_reason(req)
            if reason:
                return allow(reason)
        if res.kind is ResourceKind.ASSIGNMENT:
            # The monthly close: who is on it, at which percentage.
            reason = await self._substitute_reason(req)
            if reason:
                return allow(reason)

        about = res.person_id
        if about is not None:
            if about == person_id:
                return allow("relation:self")
            if await self._relations.is_line_manager(person_id, about):
                return allow("relation:line_manager")

        if data_class is DataClass.STAFFING_ROSTER:
            if (
                HR in functions
                and res.kind is ResourceKind.PERSON
                and res.person_id is not None
            ):
                return allow("function:hr")
            # Names and roles only: for the team itself, and for whoever has to
            # pick a person to staff.
            if (
                res.kind is not ResourceKind.PERSON
                and res.assignment_id is not None
                and await self._relations.is_member(
                    person_id, res.assignment_id, req.context.effective_today()
                )
            ):
                return allow("relation:member")
            if (
                res.kind is ResourceKind.PERSON
                and await self._relations.manages_any_assignment(person_id)
            ):
                return allow("relation:manager")
            # The owner of the organisation gives HR and records the
            # functions that adopt: on the page of the person.
            if (
                res.kind is ResourceKind.PERSON
                and res.person_id is not None
                and await self._relations.is_organisation_owner(person_id)
            ):
                return allow("organisation:owner")
        return deny(_NO_GRANT)

    async def _person_reads_person_data(
        self, req: AccessRequest, data_class: DataClass
    ) -> Decision:
        res, functions = req.resource, req.subject.functions
        person_id = req.subject.person_id
        assert person_id is not None
        if res.kind not in (
            ResourceKind.ASSIGNMENT,
            ResourceKind.ALLOCATION,
            ResourceKind.PERSON,
        ):
            return deny("not_applicable")

        if BEHEERDER in functions:
            return allow("function:beheerder")
        if data_class is DataClass.RATE_MISMATCH_SIGNAL and PLANNER in functions:
            return allow("function:planner")

        about = res.person_id
        personal = data_class in (
            DataClass.PERSON_RATE,
            DataClass.PERSON_KPI,
            DataClass.RATE_MISMATCH_SIGNAL,
        )
        if personal and about is not None:
            if about == person_id:
                return allow("relation:self")
            if await self._relations.is_line_manager(person_id, about):
                return allow("relation:line_manager")

        if data_class is DataClass.PERSON_KPI or res.kind is ResourceKind.PERSON:
            # The KPI never follows from an assignment, and neither does
            # anything asked about a person outside the context of one.
            return deny(_NO_GRANT)

        reason = await self._manager_reason(req)
        if reason is None:
            return deny(_NO_GRANT)
        assignment_id = res.assignment_id
        assert assignment_id is not None

        if data_class is DataClass.PERSON_COST:
            # Cost and margin hang on a person, so the manager only gets them
            # for people staffed on the own assignment in the period shown.
            if about is None:
                return deny("person_required")
            if not await self._relations.is_allocated(
                about, assignment_id, req.context.effective_period()
            ):
                return deny("not_allocated_in_period")
            return allow(reason)

        if about is not None and not await self._relations.is_allocated(
            about, assignment_id, None
        ):
            return deny("not_allocated")
        return allow(reason)

    async def _person_edits(self, req: AccessRequest) -> Decision:
        res, data_class, functions = req.resource, req.data_class, req.subject.functions
        person_id = req.subject.person_id
        assert person_id is not None
        if data_class is None:
            return deny("data_class_required")

        if data_class in _ASSIGNMENT_CLASSES:
            if res.kind is ResourceKind.COST_ITEM:
                if data_class is not DataClass.ASSIGNMENT_FINANCIAL:
                    return deny("not_applicable")
                # Cost items are shared between assignments, so the beheerder
                # may add and change them. Otherwise: whoever manages an
                # assignment may add one, and an existing one is changed by
                # the managers of an assignment whose budget covers it, or by
                # its creator while nothing covers it yet.
                if BEHEERDER in functions:
                    return allow("function:beheerder")
                if res.id is None:
                    managed = await self._relations.manages_any_assignment(person_id)
                else:
                    managed = await self._relations.manages_cost_item(person_id, res.id)
                return allow("relation:manager") if managed else deny(_NO_GRANT)
            if res.kind not in (ResourceKind.ASSIGNMENT, ResourceKind.QUOTE):
                return deny("not_applicable")
            return await self._as_manager(req)

        if data_class is DataClass.STAFFING:
            if res.kind not in (ResourceKind.ASSIGNMENT, ResourceKind.ALLOCATION):
                return deny("not_applicable")
            if PLANNER in functions:
                return allow("function:planner")
            return await self._as_manager(req)

        if data_class in (
            DataClass.PERSON_RATE,
            DataClass.PERSON_COST,
            DataClass.PERSON_KPI,
        ):
            # Scale history, cost rates and targets are master data of a
            # person: changed with ``manage_users``, never with ``edit``.
            return deny("use_manage_users")
        if data_class in (DataClass.MASTER_DATA, DataClass.RATE_TABLE):
            return deny("use_manage_rates")
        # The narrower views are derived; there is nothing to edit.
        return deny("not_applicable")

    # ------------------------------------------------------------------
    # Guests
    # ------------------------------------------------------------------

    async def _guest(self, req: AccessRequest) -> Decision:
        """A guest signer sees and signs exactly one quote."""
        res, subject = req.resource, req.subject
        if res.kind is not ResourceKind.QUOTE or res.id is None:
            return deny(_NO_GRANT)
        if subject.invitation_id is None and not subject.email:
            return deny("no_identity")
        if req.action is Action.READ:
            if req.data_class not in _ASSIGNMENT_CLASSES:
                return deny(_NO_GRANT)
        elif req.action not in (Action.ACCEPT_QUOTE, Action.GIVE_BILLING_DETAILS):
            # Accepting the quote may give where its invoice goes; the guest
            # edits nothing of the assignment.
            return deny(_NO_GRANT)
        invited = await self._relations.is_invited_signer(
            res.id, invitation_id=subject.invitation_id, email=subject.email
        )
        return allow("relation:guest_signer") if invited else deny(_NO_GRANT)

    # ------------------------------------------------------------------
    # Peers
    # ------------------------------------------------------------------

    async def _peer(self, req: AccessRequest) -> Decision:
        peer_id = req.subject.peer_id
        assert peer_id is not None
        roles = await self._relations.peer_roles(peer_id)
        if not roles:
            return deny("unknown_peer")

        res, action, data_class = req.resource, req.action, req.data_class
        assignment_id = res.assignment_id

        if action is Action.REQUEST_ASSIGNMENT:
            return (
                allow("relation:counterparty")
                if _counterparty(roles)
                else deny(_NO_GRANT)
            )

        if action in (Action.ISSUE_QUOTE, Action.DELIVER_REPORT):
            if not _counterparty(roles):
                return deny(_NO_GRANT)
            if assignment_id is None:
                # A quote on the contractor's own initiative has no assignment
                # on this side yet. A report always belongs to one.
                return (
                    allow("relation:counterparty")
                    if action is Action.ISSUE_QUOTE
                    else deny(_NO_GRANT)
                )
            if await self._relations.peer_is_contractor_of(peer_id, assignment_id):
                return allow("relation:contractor")
            return deny(_NO_GRANT)

        if action is Action.REQUEST_COST_ITEM:
            return await self._peer_cost_item(req, roles)

        if action is Action.ACCEPT_QUOTE:
            if (
                res.kind is ResourceKind.QUOTE
                and assignment_id is not None
                and _counterparty(roles)
                and await self._relations.peer_is_client_of(peer_id, assignment_id)
            ):
                return allow("relation:counterparty")
            return deny(_NO_GRANT)

        if action is Action.GIVE_BILLING_DETAILS:
            # The client gives them with its acceptance, or later for the
            # assignment.
            if (
                res.kind in (ResourceKind.QUOTE, ResourceKind.ASSIGNMENT)
                and assignment_id is not None
                and _counterparty(roles)
                and await self._relations.peer_is_client_of(peer_id, assignment_id)
            ):
                return allow("relation:counterparty")
            return deny(_NO_GRANT)

        if action is not Action.READ:
            return deny(_NO_GRANT)
        if data_class is None:
            return deny("data_class_required")

        decision = deny(_NO_GRANT)
        if PeerRole.PARENT in roles:
            decision = self._parent_reads(req, data_class)
            if decision.allowed:
                return decision

        if res.kind is ResourceKind.COST_ITEM:
            requester = await self._peer_cost_item(req, roles)
            return requester if requester.allowed else decision

        if res.kind is ResourceKind.AGENCY_TOTALS:
            if PeerRole.OWNER not in roles:
                return decision
            if data_class is not DataClass.ASSIGNMENT_FINANCIAL:
                return deny("class_never_shared")
            if not req.context.on_request:
                return deny("not_on_request")
            return allow("relation:owner")

        if (
            res.kind not in (ResourceKind.ASSIGNMENT, ResourceKind.QUOTE)
            or assignment_id is None
        ):
            return decision

        if PeerRole.OWNER in roles and await self._relations.peer_is_client_of(
            peer_id, assignment_id
        ):
            # The owner of an agency reads its own assignments by right, so
            # the contract switch for financial inspection does not apply.
            if data_class is DataClass.ASSIGNMENT_BASIC:
                return allow("relation:owner")
            if data_class is DataClass.ASSIGNMENT_FINANCIAL:
                if not req.context.on_request:
                    return deny("not_on_request")
                return allow("relation:owner")
            return deny("class_never_shared")

        if _counterparty(roles) and await self._relations.peer_is_client_of(
            peer_id, assignment_id
        ):
            if data_class is DataClass.ASSIGNMENT_BASIC:
                return allow("relation:counterparty")
            if data_class is DataClass.ASSIGNMENT_FINANCIAL:
                # Financial data is never pushed and never a default.
                if not req.context.on_request:
                    return deny("not_on_request")
                if not req.context.contract_allows_financial:
                    return deny("contract_excludes_financial")
                return allow("relation:counterparty")
            # A parent's own refusal says why, such as names it may not see.
            if PeerRole.PARENT in roles:
                return decision
            return deny("class_never_shared")

        if (
            PeerRole.CORPUS in roles
            and res.kind is ResourceKind.ASSIGNMENT
            and data_class is DataClass.ASSIGNMENT_BASIC
            and await self._relations.assignment_references_corpus(
                peer_id, assignment_id
            )
        ):
            return allow("relation:corpus")
        return decision

    async def _peer_cost_item(
        self, req: AccessRequest, roles: frozenset[PeerRole]
    ) -> Decision:
        """A counterparty asks for a cost item here, or reads one (ADR 0052).

        A new request may come from any counterparty. Changing an item and
        reading it, only class B, is for the organisation that asked for it.
        """
        peer_id, res = req.subject.peer_id, req.resource
        assert peer_id is not None
        if not _counterparty(roles):
            return deny(_NO_GRANT)
        if res.kind is not ResourceKind.COST_ITEM:
            return deny(_NO_GRANT)
        if req.action is Action.REQUEST_COST_ITEM:
            if res.id is None:
                return allow("relation:counterparty")
        elif req.data_class is not DataClass.ASSIGNMENT_FINANCIAL:
            return deny("class_never_shared")
        if res.id is not None and await self._relations.peer_requested_cost_item(
            peer_id, res.id
        ):
            return allow("relation:requester")
        return deny(_NO_GRANT)

    @staticmethod
    def _parent_reads(req: AccessRequest, data_class: DataClass) -> Decision:
        """The parent instance reads A, B and staffing of the whole child instance."""
        kind = req.resource.kind
        if data_class is DataClass.ASSIGNMENT_BASIC:
            ok = kind in (ResourceKind.ASSIGNMENT, ResourceKind.QUOTE)
        elif data_class is DataClass.ASSIGNMENT_FINANCIAL:
            ok = kind in (
                ResourceKind.ASSIGNMENT,
                ResourceKind.QUOTE,
                ResourceKind.COST_ITEM,
            )
        elif data_class is DataClass.STAFFING_COUNTS:
            ok = kind in (ResourceKind.ASSIGNMENT, ResourceKind.INSTANCE)
        elif data_class in (DataClass.STAFFING, DataClass.STAFFING_ROSTER):
            if kind not in (ResourceKind.ASSIGNMENT, ResourceKind.ALLOCATION):
                return deny("not_applicable")
            if not req.context.parent_may_see_names:
                return deny("names_not_shared")
            ok = True
        else:
            return deny("class_never_shared")
        return allow("relation:parent") if ok else deny("not_applicable")
