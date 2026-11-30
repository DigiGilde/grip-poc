"""Absences. Who is away when, and who replaces them, is staffing data (class
C), the class of the rest of a person's engagement: the same as the event
classification of the kind ``absence``. The reason for an absence is never
asked or kept.
"""

from __future__ import annotations

from datetime import date
from typing import Annotated
from uuid import UUID

from pydantic import BaseModel

from grip.access import DataClass, in_class

_STAFFING = in_class(DataClass.STAFFING)


class AbsenceOut(BaseModel):
    id: Annotated[UUID, _STAFFING]
    # Counts the changes of the record; a save sends it back as If-Match.
    version: Annotated[int, _STAFFING] = 1
    starts_on: Annotated[date, _STAFFING]
    # Inclusive: the last day of the absence.
    ends_on: Annotated[date, _STAFFING]
    substitute_id: Annotated[UUID, _STAFFING]
    substitute_name: Annotated[str, _STAFFING]
    cancelled: Annotated[bool, _STAFFING]
    may_change: Annotated[bool, _STAFFING]


class AbsenceCreate(BaseModel):
    starts_on: date
    ends_on: date
    substitute_id: UUID


class AbsenceChange(BaseModel):
    starts_on: date | None = None
    ends_on: date | None = None
    substitute_id: UUID | None = None
    cancelled: bool | None = None
