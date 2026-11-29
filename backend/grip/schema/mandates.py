"""The mandate regulation of the instance and its adoptions."""

from __future__ import annotations

from datetime import date, datetime
from typing import Annotated
from uuid import UUID

from pydantic import BaseModel

from grip.access import DataClass, in_class, nested

M = in_class(DataClass.MASTER_DATA)


class MandateVersionOut(BaseModel):
    valid_from: Annotated[date, M]
    sha256: Annotated[str, M]


class MandateAdoptionOut(BaseModel):
    id: Annotated[UUID, M]
    version: Annotated[date, M]
    regulation_sha256: Annotated[str, M]
    effective_from: Annotated[date, M]
    function_title: Annotated[str, M]
    adopted_by_id: Annotated[UUID | None, M]
    adopted_at: Annotated[datetime, M]


class MandateRegulationOut(BaseModel):
    # Empty when the instance has not chosen a regulation.
    regulation_id: Annotated[str, M]
    versions: Annotated[list[MandateVersionOut], nested()]
    adoptions: Annotated[list[MandateAdoptionOut], nested()]
    # Whether the asker may adopt a version.
    may_adopt: Annotated[bool, M]


class MandateAdoptionIn(BaseModel):
    version: date
    effective_from: date
