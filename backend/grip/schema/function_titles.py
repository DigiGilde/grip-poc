"""A person's function titles: request and response shapes.

The function in the organisation is as much roster data as the name of the
person, so it follows the class of the name: the roster view of class C.
"""

from __future__ import annotations

from datetime import date
from typing import Annotated
from uuid import UUID

from pydantic import BaseModel

from grip.access import DataClass, in_class, nested

_ROSTER = in_class(DataClass.STAFFING_ROSTER)


class FunctionTitleIn(BaseModel):
    title: str
    start_date: date
    end_date: date | None = None


class FunctionTitleEndIn(BaseModel):
    end_date: date


class FunctionTitleOut(BaseModel):
    id: Annotated[UUID, _ROSTER]
    title: Annotated[str, _ROSTER]
    start_date: Annotated[date, _ROSTER]
    end_date: Annotated[date | None, _ROSTER]
    # Whether the asker may end this title.
    may_end: Annotated[bool, _ROSTER]


class FunctionTitlesOut(BaseModel):
    items: Annotated[list[FunctionTitleOut], nested()]
    # Whether the asker may record or end a title for this person.
    may_record: Annotated[bool, _ROSTER]
