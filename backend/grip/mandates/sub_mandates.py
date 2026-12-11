"""Sub-mandates: written as a row and as a fact in the chronicle.

This only records. Who may give a sub-mandate is decided elsewhere.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date
from typing import Any

from sqlalchemy.ext.asyncio import AsyncSession

from grip.chronicle.effects import plain
from grip.chronicle.writer import record_without_rows
from grip.core import clock
from grip.core.audit import CREATE, UPDATE, record_audit
from grip.models.person import Person
from grip.models.sub_mandate import SubMandate
from grip.repositories.sub_mandate import SubMandateRepository

GRANTED = "ondermandaat_verleend"
WITHDRAWN = "ondermandaat_ingetrokken"
APPROVED = "tijdelijk_ondermandaat_goedgekeurd"
REFUSED = "tijdelijk_ondermandaat_geweigerd"

AWAITING = "awaiting"
APPROVED_STATE = "approved"
REFUSED_STATE = "refused"


@dataclass(frozen=True)
class Consent:
    """The approval a sub-mandate needed from a higher function.

    Without ``on`` and ``reference`` the giver only named the function: the
    approval of a temporary sub-mandate by his manager then gives it.
    """

    function: str
    on: date | None
    reference: str | None


def is_temporary(row: SubMandate) -> bool:
    return row.effective_until is not None


def needs_approval(giver: Person, effective_until: date | None) -> bool:
    """A temporary sub-mandate of a giver with a manager waits on that
    manager's approval; the head of the organisation needs none."""
    return effective_until is not None and giver.manager_id is not None


def approval_state(row: SubMandate) -> str | None:
    """Where the approval of the sub-mandate stands; None when it needs none."""
    if not row.needs_approval:
        return None
    if row.refused_at is not None:
        return REFUSED_STATE
    if row.approved_at is not None:
        return APPROVED_STATE
    return AWAITING


def consent_awaited(row: SubMandate) -> bool:
    """The giver named who must consent, and the consent is not there yet."""
    return row.consent_function is not None and row.consent_on is None


def is_pending(row: SubMandate) -> bool:
    """It waits on the approval, was not withdrawn and has not ended."""
    return (
        approval_state(row) == AWAITING
        and row.withdrawn_on is None
        and row.effective_until is not None
        and row.effective_until >= clock.today()
    )


def _values(row: SubMandate) -> dict[str, Any]:
    """What a fact and an audit row say of the row: no typed text."""
    return {
        "giver_id": row.giver_id,
        "giver_function": row.giver_function,
        "receiver_id": row.receiver_id,
        "receiver_function": row.receiver_function,
        "organisation_part": row.organisation_part,
        "maximum_cents": row.maximum_cents,
        "may_pass_on": row.may_pass_on,
        "effective_from": row.effective_from,
        "effective_until": row.effective_until,
        "consent_function": row.consent_function,
        "consent_on": row.consent_on,
        "recorded_by_id": row.recorded_by_id,
        "withdrawn_on": row.withdrawn_on,
        "withdrawn_by_id": row.withdrawn_by_id,
        "needs_approval": row.needs_approval,
        "approved_by_id": row.approved_by_id,
        "refused_by_id": row.refused_by_id,
    }


def _audit_values(row: SubMandate) -> dict[str, Any]:
    return plain(_values(row))


async def record_grant(
    session: AsyncSession,
    *,
    giver: Person,
    giver_function: str,
    receiver: Person,
    receiver_function: str,
    organisation_part: str,
    maximum_cents: int | None,
    may_pass_on: bool,
    effective_from: date,
    decision_reference: str,
    consent: Consent | None,
    recorded_by: Person | None,
    effective_until: date | None = None,
) -> SubMandate:
    row = await SubMandateRepository(session).add(
        SubMandate(
            giver_id=giver.id,
            giver_function=giver_function,
            receiver_id=receiver.id,
            receiver_function=receiver_function,
            organisation_part=organisation_part,
            maximum_cents=maximum_cents,
            may_pass_on=may_pass_on,
            effective_from=effective_from,
            effective_until=effective_until,
            decision_reference=decision_reference,
            consent_function=consent.function if consent else None,
            consent_on=consent.on if consent else None,
            consent_reference=consent.reference if consent else None,
            recorded_by_id=recorded_by.id if recorded_by else None,
            needs_approval=needs_approval(giver, effective_until),
        )
    )
    fields = {
        key: value
        for key, value in _values(row).items()
        if not key.startswith(("withdrawn", "approved", "refused"))
    }
    record_without_rows(
        session,
        GRANTED,
        subject_id=row.id,
        assignment_id=None,
        fields={"id": row.id, **fields},
        actor=recorded_by,
        effective_on=effective_from,
    )
    record_audit(
        session,
        actor=recorded_by,
        action=CREATE,
        entity="sub_mandate",
        entity_id=row.id,
        new_value=_audit_values(row),
        person_id=receiver.id,
    )
    return row


async def record_withdrawal(
    session: AsyncSession,
    sub_mandate: SubMandate,
    *,
    on: date,
    by: Person | None,
) -> SubMandate:
    """The sub-mandate no longer counts from ``on``."""
    old = _audit_values(sub_mandate)
    sub_mandate.withdrawn_on = on
    sub_mandate.withdrawn_by_id = by.id if by else None
    sub_mandate.withdrawn_at = clock.now()
    await session.flush()
    record_without_rows(
        session,
        WITHDRAWN,
        subject_id=sub_mandate.id,
        assignment_id=None,
        fields={
            "id": sub_mandate.id,
            "giver_id": sub_mandate.giver_id,
            "receiver_id": sub_mandate.receiver_id,
            "withdrawn_on": on,
            "withdrawn_by_id": sub_mandate.withdrawn_by_id,
        },
        actor=by,
        effective_on=on,
    )
    record_audit(
        session,
        actor=by,
        action=UPDATE,
        entity="sub_mandate",
        entity_id=sub_mandate.id,
        old_value=old,
        new_value=_audit_values(sub_mandate),
        person_id=sub_mandate.receiver_id,
    )
    return sub_mandate


async def _decided(
    session: AsyncSession,
    sub_mandate: SubMandate,
    name: str,
    fields: dict[str, Any],
    by: Person | None,
    old: dict[str, Any],
) -> SubMandate:
    await session.flush()
    record_without_rows(
        session,
        name,
        subject_id=sub_mandate.id,
        assignment_id=None,
        fields={
            "id": sub_mandate.id,
            "giver_id": sub_mandate.giver_id,
            "receiver_id": sub_mandate.receiver_id,
            **fields,
        },
        actor=by,
    )
    record_audit(
        session,
        actor=by,
        action=UPDATE,
        entity="sub_mandate",
        entity_id=sub_mandate.id,
        old_value=old,
        new_value=_audit_values(sub_mandate),
        person_id=sub_mandate.receiver_id,
    )
    return sub_mandate


async def record_approval(
    session: AsyncSession,
    sub_mandate: SubMandate,
    *,
    by: Person | None,
    consent_on: date | None = None,
) -> SubMandate:
    """The giver's manager approved the temporary sub-mandate: it counts now.

    With ``consent_on`` the approval is also the consent the giver named.
    """
    old = _audit_values(sub_mandate)
    sub_mandate.approved_by_id = by.id if by else None
    sub_mandate.approved_at = clock.now()
    fields: dict[str, Any] = {"approved_by_id": sub_mandate.approved_by_id}
    if consent_on is not None:
        sub_mandate.consent_on = consent_on
        sub_mandate.consent_reference = (
            f"Goedkeuring in grip van ondermandaat {sub_mandate.id}, "
            f"{consent_on.isoformat()}"
        )
        fields |= {
            "consent_function": sub_mandate.consent_function,
            "consent_on": consent_on,
        }
    return await _decided(session, sub_mandate, APPROVED, fields, by, old)


async def record_refusal(
    session: AsyncSession, sub_mandate: SubMandate, *, reason: str, by: Person | None
) -> SubMandate:
    """The giver's manager refused the temporary sub-mandate: it never counts.
    The reason stays in the row."""
    old = _audit_values(sub_mandate)
    sub_mandate.refused_by_id = by.id if by else None
    sub_mandate.refused_at = clock.now()
    sub_mandate.refusal_reason = reason
    return await _decided(
        session,
        sub_mandate,
        REFUSED,
        {"refused_by_id": sub_mandate.refused_by_id},
        by,
        old,
    )
