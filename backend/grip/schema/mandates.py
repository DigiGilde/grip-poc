"""The mandate regulation of the instance and its adoptions."""

from __future__ import annotations

from datetime import date, datetime
from typing import Annotated, Any
from uuid import UUID

from pydantic import BaseModel, Field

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
    # The name in the newest version of the chosen regulation; empty without one.
    name: Annotated[str, M]
    available: Annotated[list[str], M]
    # Whether the asker may choose another regulation.
    may_choose: Annotated[bool, M]
    # The version whose adoption applies today, while its file is unchanged.
    in_force: Annotated[date | None, M]


class MandateAdoptionIn(BaseModel):
    version: date
    effective_from: date


class MandateArticleOut(BaseModel):
    number: Annotated[str, M]
    text: Annotated[str, M]


class MandateFunctionOut(BaseModel):
    function_title: Annotated[str, M]
    # None is no maximum.
    maximum_cents: Annotated[int | None, M]
    may_adopt: Annotated[bool, M]
    # False for a function people hold today that the regulation does not name.
    in_regulation: Annotated[bool, M]


class MandateVersionDetailOut(BaseModel):
    valid_from: Annotated[date, M]
    sha256: Annotated[str, M]
    source: Annotated[str, M]
    articles: Annotated[list[MandateArticleOut], nested()]
    functions: Annotated[list[MandateFunctionOut], nested()]


class MandateTrialIn(BaseModel):
    version: date
    function_title: str = Field(min_length=1)
    amount_cents: int = Field(gt=0, le=10**13)


class MandateTrialOut(BaseModel):
    covers: Annotated[bool, M]
    # None is no maximum.
    maximum_cents: Annotated[int | None, M]
    may_adopt: Annotated[bool, M]
    article: Annotated[str | None, M]
    regulation_id: Annotated[str, M]
    valid_from: Annotated[date, M]
    sha256: Annotated[str, M]
    engine_version: Annotated[str, M]
    receipt: Annotated[dict[str, Any], M]
