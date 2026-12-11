"""Absences: a person is away for a period and a substitute covers.

Each step writes the row, one fact in the chronicle, an audit row and a domain
event. Who may take a step is decided elsewhere. A fact holds ids and dates,
no names.
"""

from __future__ import annotations

from datetime import date
from typing import Any
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from grip.chronicle.effects import plain
from grip.chronicle.writer import record_without_rows
from grip.core import clock
from grip.core.audit import CREATE, UPDATE, record_audit
from grip.models.absence import Absence
from grip.models.assignment import AssignmentRole
from grip.models.person import Person
from grip.repositories.absence import AbsenceRepository
from grip.services import events, internal_judges, stale
from grip.services.errors import DomainValidationError, NotFoundError

END_BEFORE_START = "De afwezigheid eindigt voor ze begint."
OWN_SUBSTITUTE = "Je kunt niet je eigen vervanger zijn."
SUBSTITUTE_INACTIVE = "De vervanger is niet (meer) actief."
OVERLAPS = "Er is in deze periode al een afwezigheid vastgelegd."
STARTS_IN_PAST = "Een afwezigheid begint vandaag of later."
RUNNING_ONLY_END = "Een lopende afwezigheid kan alleen een andere einddatum krijgen."
ENDS_IN_PAST = "Een afwezigheid eindigt vandaag of later."
OVER = "Deze afwezigheid is voorbij of vervallen en blijft staan."
SUBSTITUTE_NO_ACCOUNT = (
    "{name} kan zonder account in grip niemand vervangen. "
    "Kies een collega met een account."
)
SUBSTITUTE_CLIENT_SIDE = (
    "{name} heeft in grip alleen een recht namens een opdrachtgever en kan "
    "hier niemand vervangen. Kies een collega."
)


def _values(row: Absence) -> dict[str, Any]:
    """What a fact and an audit row say of the absence: ids and dates."""
    return {
        "person_id": row.person_id,
        "starts_on": row.starts_on,
        "ends_on": row.ends_on,
        "substitute_id": row.substitute_id,
        "cancelled": row.cancelled,
    }


def _payload(row: Absence, actor: Person | None) -> dict[str, Any]:
    return {
        "absence_id": str(row.id),
        "person_id": str(row.person_id),
        "substitute_id": str(row.substitute_id),
        "starts_on": row.starts_on.isoformat(),
        "ends_on": row.ends_on.isoformat(),
        "cancelled": row.cancelled,
        "actor_id": str(actor.id) if actor else None,
    }


async def _check_substitute(
    session: AsyncSession, person_id: UUID, substitute_id: UUID
) -> None:
    if substitute_id == person_id:
        raise DomainValidationError(OWN_SUBSTITUTE)
    substitute = await session.get(Person, substitute_id)
    if substitute is None or not substitute.is_active:
        raise DomainValidationError(SUBSTITUTE_INACTIVE)
    if not substitute.email:
        raise DomainValidationError(SUBSTITUTE_NO_ACCOUNT.format(name=substitute.name))
    if substitute_id in await internal_judges.client_side_only(
        session, [substitute_id]
    ):
        raise DomainValidationError(SUBSTITUTE_CLIENT_SIDE.format(name=substitute.name))


async def _check_period(
    session: AsyncSession,
    person_id: UUID,
    starts_on: date,
    ends_on: date,
    *,
    except_id: UUID | None,
) -> None:
    if ends_on < starts_on:
        raise DomainValidationError(END_BEFORE_START)
    found = await AbsenceRepository(session).overlapping(
        person_id, starts_on, ends_on, except_id=except_id
    )
    if found is not None:
        raise DomainValidationError(OVERLAPS)


async def record(
    session: AsyncSession,
    *,
    person_id: UUID,
    starts_on: date,
    ends_on: date,
    substitute_id: UUID,
    actor: Person | None,
) -> Absence:
    if await session.get(Person, person_id) is None:
        raise NotFoundError("Persoon", person_id)
    if ends_on < starts_on:
        raise DomainValidationError(END_BEFORE_START)
    if starts_on < clock.today():
        raise DomainValidationError(STARTS_IN_PAST)
    await _check_substitute(session, person_id, substitute_id)
    await _check_period(session, person_id, starts_on, ends_on, except_id=None)
    row = await AbsenceRepository(session).add(
        Absence(
            person_id=person_id,
            starts_on=starts_on,
            ends_on=ends_on,
            substitute_id=substitute_id,
            recorded_by_id=actor.id if actor else None,
        )
    )
    record_without_rows(
        session,
        "afwezigheid_vastgelegd",
        subject_id=row.id,
        assignment_id=None,
        fields={"id": row.id, **_values(row), "recorded_by_id": row.recorded_by_id},
        actor=actor,
    )
    record_audit(
        session,
        actor=actor,
        action=CREATE,
        entity="absence",
        entity_id=row.id,
        new_value=plain(_values(row)),
        person_id=person_id,
    )
    await events.emit(session, events.ABSENCE_RECORDED, _payload(row, actor))
    return row


async def change(
    session: AsyncSession,
    absence: Absence,
    *,
    starts_on: date | None = None,
    ends_on: date | None = None,
    substitute_id: UUID | None = None,
    cancelled: bool | None = None,
    actor: Person | None,
) -> None:
    """Change an absence that has not begun; a running one only gets another end.

    ``None`` leaves a value as it is. The end of a running absence may not move
    before today. An absence that is over or cancelled stays as it is.
    """
    await stale.check(session, absence, "deze afwezigheid")
    today = clock.today()
    if absence.cancelled or absence.ends_on < today:
        raise DomainValidationError(OVER)
    new_start = starts_on if starts_on is not None else absence.starts_on
    new_end = ends_on if ends_on is not None else absence.ends_on
    new_substitute = (
        substitute_id if substitute_id is not None else absence.substitute_id
    )
    new_cancelled = cancelled if cancelled is not None else absence.cancelled
    if (new_start, new_end, new_substitute, new_cancelled) == (
        absence.starts_on,
        absence.ends_on,
        absence.substitute_id,
        absence.cancelled,
    ):
        return
    if absence.starts_on <= today:
        if (
            new_start != absence.starts_on
            or new_substitute != absence.substitute_id
            or new_cancelled
        ):
            raise DomainValidationError(RUNNING_ONLY_END)
        if new_end < today:
            raise DomainValidationError(ENDS_IN_PAST)
    elif new_start != absence.starts_on and new_start < today:
        raise DomainValidationError(STARTS_IN_PAST)
    if new_end < new_start:
        raise DomainValidationError(END_BEFORE_START)
    if not new_cancelled:
        await _check_period(
            session, absence.person_id, new_start, new_end, except_id=absence.id
        )
        if new_substitute != absence.substitute_id:
            await _check_substitute(session, absence.person_id, new_substitute)
    before = plain(_values(absence))
    absence.starts_on = new_start
    absence.ends_on = new_end
    absence.substitute_id = new_substitute
    absence.cancelled = new_cancelled
    await session.flush()
    record_without_rows(
        session,
        "afwezigheid_gewijzigd",
        subject_id=absence.id,
        assignment_id=None,
        fields={"id": absence.id, **_values(absence)},
        actor=actor,
    )
    record_audit(
        session,
        actor=actor,
        action=UPDATE,
        entity="absence",
        entity_id=absence.id,
        old_value=before,
        new_value=plain(_values(absence)),
        person_id=absence.person_id,
    )
    await events.emit(session, events.ABSENCE_CHANGED, _payload(absence, actor))


async def get(session: AsyncSession, absence_id: UUID) -> Absence:
    row = await AbsenceRepository(session).get(absence_id)
    if row is None:
        raise NotFoundError("Afwezigheid", absence_id)
    return row


async def of_person(session: AsyncSession, person_id: UUID) -> list[Absence]:
    return await AbsenceRepository(session).of_person(person_id)


async def substitute_options(
    session: AsyncSession, person_id: UUID
) -> list[tuple[UUID, str]]:
    """Who can substitute for the person: an active colleague with an account
    who is not in grip for a client-side right only, not the person himself."""
    return [
        (option_id, name)
        for option_id, name in await internal_judges.judge_options(session)
        if option_id != person_id
    ]


async def absent_on(
    session: AsyncSession, person_id: UUID, day: date
) -> Absence | None:
    """The absence that covers the day, if the person is away then."""
    return await AbsenceRepository(session).on_day(person_id, day)


async def away_on(session: AsyncSession, day: date) -> list[UUID]:
    """Who is away on the day."""
    return await AbsenceRepository(session).away_on(day)


async def substituted_by(
    session: AsyncSession, substitute_id: UUID, day: date
) -> list[UUID]:
    """The persons the substitute replaces on the day."""
    rows = await AbsenceRepository(session).covered_by(substitute_id, day)
    return [row.person_id for row in rows]


async def stands_in_on_assignment(
    session: AsyncSession, person_id: UUID, assignment_id: UUID, day: date
) -> UUID | None:
    """The absent owner or manager of the assignment whom the person replaces
    on the day. None when the person holds a role on it himself."""
    holders = set(
        await session.scalars(
            select(AssignmentRole.person_id).where(
                AssignmentRole.assignment_id == assignment_id
            )
        )
    )
    if person_id in holders:
        return None
    return next(
        (
            absent_id
            for absent_id in await substituted_by(session, person_id, day)
            if absent_id in holders
        ),
        None,
    )
