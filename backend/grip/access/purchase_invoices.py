"""Access rules for purchase invoices.

- Record, replace, withdraw, mark paid and ask for approval
  (``RECORD_PURCHASE_INVOICE``): the function administratie.
- Declare the performance (``DECLARE_PERFORMANCE``, which also covers
  rejecting and taking a rejection back): the responsible colleague, his
  substitute while he is absent, or whoever holds the authority to approve
  this invoice.
- Approve or overrule (``APPROVE_PURCHASE_INVOICE``): whoever holds that
  authority. The mandate question is the relation ``invoice_authority``.
- Whoever recorded or paid the invoice declares and approves nothing on it.
- Read (class B): the administratie, the responsible colleague, everyone in
  the line up to and including the approver, whoever holds the authority to
  approve the invoice, the owner of the organisation, the beheerder, the
  colleague chosen to follow up a rejection while the rejection stands, and
  the substitute of the absent responsible colleague while the invoice is
  open for the colleague's statement.
- Guests and peers get nothing.

The rules need six facts about an invoice that are not relations: who the
responsible colleague is, the line up to the approver, who recorded the
invoice, who paid it, who follows up its rejection and its status. The
caller looks them up and passes them as resource properties
(``invoice_resource``).
"""

from __future__ import annotations

from collections.abc import Iterable
from uuid import UUID

from grip.access.relations import RelationSource
from grip.access.types import (
    AccessRequest,
    Action,
    DataClass,
    Decision,
    Resource,
    SubjectKind,
    allow,
    deny,
)

_ADMINISTRATIE = "administratie"
_BEHEERDER = "beheerder"

COLLEAGUE = "colleague_id"
LINE = "line"
RECORDED_BY = "recorded_by_id"
PAID_BY = "paid_by_id"
FOLLOW_UP = "follow_up_person_id"
STATUS = "status"

# A rejection stands: replacing, withdrawing, overruling or taking it back
# moves the invoice out of this status.
FOLLOW_UP_OPEN = "rejected"
# Where the responsible colleague still has a step: the statement, or his
# rejection.
SUBSTITUTE_READS = frozenset({"awaiting", "rejected"})

_NO_GRANT = "no_grant"


def invoice_resource(
    invoice_id: UUID | None,
    cost_item_id: UUID,
    *,
    colleague_id: UUID | None = None,
    line: Iterable[UUID] = (),
    recorded_by_id: UUID | None = None,
    paid_by_id: UUID | None = None,
    follow_up_person_id: UUID | None = None,
    status: str | None = None,
) -> Resource:
    """A purchase invoice as the resource of a decision."""
    properties: list[tuple[str, str]] = []
    if colleague_id is not None:
        properties.append((COLLEAGUE, str(colleague_id)))
    members = ",".join(str(member) for member in line)
    if members:
        properties.append((LINE, members))
    if recorded_by_id is not None:
        properties.append((RECORDED_BY, str(recorded_by_id)))
    if paid_by_id is not None:
        properties.append((PAID_BY, str(paid_by_id)))
    if follow_up_person_id is not None:
        properties.append((FOLLOW_UP, str(follow_up_person_id)))
    if status is not None:
        properties.append((STATUS, status))
    return Resource.purchase_invoice(invoice_id, cost_item_id, tuple(properties))


async def evaluate(relations: RelationSource, req: AccessRequest) -> Decision:
    """Decide a request about a purchase invoice."""
    if req.subject.kind is not SubjectKind.PERSON:
        return deny("not_applicable")
    person_id = req.subject.person_id
    if person_id is None:
        return deny("no_identity")
    functions = req.subject.functions
    resource = req.resource
    me = str(person_id)

    if req.action is Action.RECORD_PURCHASE_INVOICE:
        if _ADMINISTRATIE in functions:
            return allow(f"function:{_ADMINISTRATIE}")
        return deny(_NO_GRANT)

    if req.action in (Action.DECLARE_PERFORMANCE, Action.APPROVE_PURCHASE_INVOICE):
        if resource.id is None:
            return deny("not_applicable")
        if me in (resource.property(RECORDED_BY), resource.property(PAID_BY)):
            return deny("separation_of_duties")
        if req.action is Action.DECLARE_PERFORMANCE:
            if resource.property(COLLEAGUE) == me:
                return allow("relation:colleague")
            if await _substitutes_colleague(relations, req):
                return allow("relation:substitute")
        reason = await relations.invoice_authority(person_id, resource.id)
        return allow(reason) if reason else deny(_NO_GRANT)

    if req.action is Action.READ:
        if req.data_class is not DataClass.ASSIGNMENT_FINANCIAL:
            return deny("not_applicable")
        for function in (_ADMINISTRATIE, _BEHEERDER):
            if function in functions:
                return allow(f"function:{function}")
        if resource.property(COLLEAGUE) == me:
            return allow("relation:colleague")
        if me in (resource.property(LINE) or "").split(","):
            return allow("relation:line")
        status = resource.property(STATUS)
        if resource.property(FOLLOW_UP) == me and status == FOLLOW_UP_OPEN:
            return allow("relation:follow_up")
        if status in SUBSTITUTE_READS and await _substitutes_colleague(relations, req):
            return allow("relation:substitute")
        if await relations.is_organisation_owner(person_id):
            return allow("relation:organisation_owner")
        if resource.id is not None:
            # Someone above the approver who holds the authority too.
            reason = await relations.invoice_authority(person_id, resource.id)
            if reason:
                return allow(reason)
        return deny(_NO_GRANT)

    return deny("not_applicable")


async def _substitutes_colleague(relations: RelationSource, req: AccessRequest) -> bool:
    colleague = req.resource.property(COLLEAGUE)
    assert req.subject.person_id is not None
    absent = await relations.substitutes(
        req.subject.person_id, req.context.effective_today()
    )
    return colleague is not None and colleague in {str(a) for a in absent}
