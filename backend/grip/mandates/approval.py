from __future__ import annotations

from dataclasses import dataclass
from datetime import date
from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from grip.mandates.service import JOINT_REQUIRED, MandateOutcome, covers
from grip.models.person import Person
from grip.services import absences

SPEND = "uitgave_doen"
MAX_STEPS = 20


@dataclass(frozen=True)
class Approver:
    person_id: UUID | None
    outcome: MandateOutcome | None
    # "covered", "beyond_organisation", "joint_required" or "unavailable".
    reason: str


@dataclass(frozen=True)
class Authority:
    outcome: MandateOutcome
    substitutes_for: UUID | None = None
    # "line", "temporary_sub_mandate", "decree" or "absence".
    basis: str = "line"
    article: str | None = None


async def line_of(session: AsyncSession, person_id: UUID) -> list[UUID]:
    """The person, their manager, and so on; stops at a loop or after 20 steps."""
    line: list[UUID] = []
    current: UUID | None = person_id
    while current is not None and current not in line and len(line) < MAX_STEPS:
        line.append(current)
        person = await session.get(Person, current)
        current = person.manager_id if person else None
    return line


async def approver_for(
    session: AsyncSession,
    colleague_id: UUID,
    amount_cents: int,
    kind: str,
    day: date,
) -> Approver:
    """The lowest in the line whose mandate covers the amount.

    For one who is away: a receiver of his covering temporary sub-mandate,
    then his substitute under the decree, then the line goes on.
    """
    from grip.mandates import substitution

    for person_id in await line_of(session, colleague_id):
        outcome = await covers(session, person_id, SPEND, amount_cents, day, kind)
        if outcome is None or outcome.reason == "unavailable":
            return Approver(None, outcome, "unavailable")
        if outcome.covered:
            if await absences.absent_on(session, person_id, day) is None:
                return Approver(person_id, outcome, "covered")
            found = await substitution.stand_in(
                session, person_id, outcome, amount_cents, kind, day
            )
            if found is not None:
                return found
            continue
        if outcome.reason == JOINT_REQUIRED:
            return Approver(person_id, outcome, "joint_required")
    return Approver(None, None, "beyond_organisation")


async def may_approve_in_line(
    session: AsyncSession,
    person_id: UUID,
    colleague_id: UUID,
    amount_cents: int,
    kind: str,
    day: date,
) -> MandateOutcome | None:
    if person_id not in await line_of(session, colleague_id):
        return None
    outcome = await covers(session, person_id, SPEND, amount_cents, day, kind)
    return outcome if outcome is not None and outcome.covered else None
