"""Absences with a substitute, per person (class C).

Who may record and read is decided by ``grip.access.absences``; the rules of
a period and a substitute by ``grip.services.absences``.
"""

from __future__ import annotations

from typing import Any
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from grip.access import (
    Action,
    DataClass,
    Decider,
    Resource,
    Subject,
    build_response,
    permitted_classes,
    schema_classes,
)
from grip.access.deps import AccessDecider, CurrentSubject, require
from grip.api.reference_support import may
from grip.core import clock
from grip.core.auth import CurrentPerson
from grip.core.database import get_db
from grip.models.absence import Absence
from grip.models.person import Person
from grip.schema.absences import AbsenceChange, AbsenceCreate, AbsenceOut
from grip.schema.people import ColleagueChoiceOut
from grip.services import absences, function_titles

router = APIRouter(tags=["people"])

_STAFFING = DataClass.STAFFING


def _resource(row: Absence) -> Resource:
    return Resource.absence(
        row.id, row.person_id, None if row.cancelled else row.substitute_id
    )


async def _out(
    db: AsyncSession, decider: Decider, subject: Subject, row: Absence
) -> dict[str, Any] | None:
    """The absence as the subject may see it; ``None`` when not at all."""
    resource = _resource(row)
    permitted = await permitted_classes(
        decider,
        subject,
        resource,
        schema_classes(AbsenceOut),
        action=Action.READ_ABSENCE,
    )
    if _STAFFING not in permitted:
        return None
    substitute = await db.get(Person, row.substitute_id)
    over = row.cancelled or row.ends_on < clock.today()
    value = AbsenceOut(
        id=row.id,
        version=row.version,
        starts_on=row.starts_on,
        ends_on=row.ends_on,
        substitute_id=row.substitute_id,
        substitute_name=substitute.name if substitute else "",
        cancelled=row.cancelled,
        may_change=not over
        and await may(decider, subject, Action.RECORD_ABSENCE, resource),
    )
    return build_response(value, permitted)


async def _one(
    db: AsyncSession, decider: Decider, subject: Subject, row: Absence
) -> dict[str, Any]:
    item = await _out(db, decider, subject, row)
    if item is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, detail="Niet gevonden")
    return item


@router.get("/people/{person_id}/absences", response_model=None)
async def list_absences(
    person_id: UUID,
    subject: CurrentSubject,
    decider: AccessDecider,
    db: AsyncSession = Depends(get_db),
) -> dict[str, Any]:
    """The person's absences the asker may read: the person, the line manager
    and the beheerder all of them, a substitute those he covers."""
    sees_all = await may(
        decider,
        subject,
        Action.READ_ABSENCE,
        Resource.absence(None, person_id),
        _STAFFING,
    )
    items = []
    for row in await absences.of_person(db, person_id):
        item = await _out(db, decider, subject, row)
        if item is not None:
            items.append(item)
    if not items and not sees_all:
        raise HTTPException(status.HTTP_403_FORBIDDEN, "Je hebt hier geen toegang toe")
    if not await function_titles.person_exists(db, person_id):
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Niet gevonden")
    return {
        "items": items,
        "may_record": await may(
            decider, subject, Action.RECORD_ABSENCE, Resource.absence(None, person_id)
        ),
    }


@router.get("/people/{person_id}/absence-substitutes", response_model=None)
async def list_absence_substitutes(
    person_id: UUID,
    subject: CurrentSubject,
    decider: AccessDecider,
    db: AsyncSession = Depends(get_db),
) -> dict[str, Any]:
    """Whom the asker can name as substitute, for whoever may record an
    absence of the person: names only."""
    await require(
        decider, subject, Action.RECORD_ABSENCE, Resource.absence(None, person_id)
    )
    if not await function_titles.person_exists(db, person_id):
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Niet gevonden")
    permitted = frozenset({DataClass.STAFFING_ROSTER})
    return {
        "items": [
            build_response(ColleagueChoiceOut(id=option_id, name=name), permitted)
            for option_id, name in await absences.substitute_options(db, person_id)
        ]
    }


@router.post(
    "/people/{person_id}/absences",
    response_model=None,
    status_code=status.HTTP_201_CREATED,
)
async def record_absence(
    person_id: UUID,
    body: AbsenceCreate,
    actor: CurrentPerson,
    subject: CurrentSubject,
    decider: AccessDecider,
    db: AsyncSession = Depends(get_db),
) -> dict[str, Any]:
    await require(
        decider, subject, Action.RECORD_ABSENCE, Resource.absence(None, person_id)
    )
    row = await absences.record(
        db,
        person_id=person_id,
        starts_on=body.starts_on,
        ends_on=body.ends_on,
        substitute_id=body.substitute_id,
        actor=actor,
    )
    return await _one(db, decider, subject, row)


@router.patch("/absences/{absence_id}", response_model=None)
async def change_absence(
    absence_id: UUID,
    body: AbsenceChange,
    actor: CurrentPerson,
    subject: CurrentSubject,
    decider: AccessDecider,
    db: AsyncSession = Depends(get_db),
) -> dict[str, Any]:
    row = await absences.get(db, absence_id)
    await require(
        decider,
        subject,
        Action.READ_ABSENCE,
        _resource(row),
        _STAFFING,
        hide_existence=True,
    )
    await require(decider, subject, Action.RECORD_ABSENCE, _resource(row))
    await absences.change(
        db,
        row,
        starts_on=body.starts_on,
        ends_on=body.ends_on,
        substitute_id=body.substitute_id,
        cancelled=body.cancelled,
        actor=actor,
    )
    return await _one(db, decider, subject, row)
