"""Access rules for absences (class C, like the rest of the staffing).

- Record, change or cancel (``RECORD_ABSENCE``): the absent person himself and
  his line manager.
- Read (``READ_ABSENCE``, class C): those two, the beheerder, and the
  substitute of an absence that was not cancelled.
- Guests and peers get nothing.

The substitute is a fact about the absence, not a relation of the subject: the
caller passes it as a resource property (``Resource.absence``).
"""

from __future__ import annotations

from grip.access.relations import RelationSource
from grip.access.types import (
    AccessRequest,
    Action,
    DataClass,
    Decision,
    SubjectKind,
    allow,
    deny,
)

_BEHEERDER = "beheerder"
_NO_GRANT = "no_grant"
SUBSTITUTE = "substitute_id"


async def evaluate(relations: RelationSource, req: AccessRequest) -> Decision:
    """Decide a request about an absence."""
    if req.subject.kind is not SubjectKind.PERSON:
        return deny("not_applicable")
    person_id = req.subject.person_id
    absent_id = req.resource.person_id
    if person_id is None:
        return deny("no_identity")
    if absent_id is None:
        return deny("not_applicable")

    if req.action not in (Action.RECORD_ABSENCE, Action.READ_ABSENCE):
        return deny("not_applicable")
    if req.action is Action.READ_ABSENCE and req.data_class is not DataClass.STAFFING:
        return deny("not_applicable")

    if person_id == absent_id:
        return allow("relation:self")
    if await relations.is_line_manager(person_id, absent_id):
        return allow("relation:line_manager")
    if req.action is Action.READ_ABSENCE:
        if _BEHEERDER in req.subject.functions:
            return allow(f"function:{_BEHEERDER}")
        if req.resource.property(SUBSTITUTE) == str(person_id):
            return allow("relation:substitute")
    return deny(_NO_GRANT)
