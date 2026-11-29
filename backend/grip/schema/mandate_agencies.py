"""The agencies on the Mandaatregeling screen: whose function reads each."""

from __future__ import annotations

from typing import Annotated
from uuid import UUID

from pydantic import BaseModel

from grip.access import DataClass, in_class, nested

M = in_class(DataClass.MASTER_DATA)
# Who holds a function: the class of a person's function.
R = in_class(DataClass.STAFFING_ROSTER)


class ContinuityHolderOut(BaseModel):
    person_id: Annotated[UUID, R]
    name: Annotated[str, R]


class MandateAgencyOut(BaseModel):
    peer_row_id: Annotated[UUID, M]
    # Sent back as If-Match with a change of the function.
    version: Annotated[int, M]
    name: Annotated[str, M]
    # As stored: the key of a function title, or empty.
    continuity_function: Annotated[str, M]
    # Empty when nobody holds the function today.
    holders: Annotated[list[ContinuityHolderOut], nested()]
    may_change: Annotated[bool, M]


class MandateAgenciesOut(BaseModel):
    items: Annotated[list[MandateAgencyOut], nested()]
