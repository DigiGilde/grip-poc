"""The agencies on the Mandaatregeling screen, with their continuity function.

The function is changed through ``PUT /api/peers/{id}/continuity-function``.
"""

from __future__ import annotations

from typing import Any

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from grip.access import (
    Action,
    Resource,
    build_response,
    permitted_classes,
    schema_classes,
)
from grip.access.deps import AccessDecider, CurrentSubject
from grip.api.reference_support import may
from grip.core import clock
from grip.core.database import get_db
from grip.schema.mandate_agencies import (
    ContinuityHolderOut,
    MandateAgenciesOut,
    MandateAgencyOut,
)
from grip.services import continuity_function

router = APIRouter(prefix="/instance-settings/mandate-regulation", tags=["mandates"])


@router.get("/agencies", response_model=None)
async def list_mandate_agencies(
    subject: CurrentSubject,
    decider: AccessDecider,
    db: AsyncSession = Depends(get_db),
) -> dict[str, Any]:
    """Every agency coupling, its continuity function and who holds it today,
    for the owner of the organisation and the beheerder."""
    permitted = await permitted_classes(
        decider,
        subject,
        Resource.instance(),
        schema_classes(MandateAgenciesOut),
        action=Action.READ_MANDATE_REGULATION,
    )
    if not permitted:
        raise HTTPException(status.HTTP_403_FORBIDDEN, "Je hebt hier geen toegang toe")
    may_change = await may(
        decider, subject, Action.SET_CONTINUITY_FUNCTION, Resource.instance()
    )
    found = await continuity_function.agencies(db, clock.today())
    value = MandateAgenciesOut(
        items=[
            MandateAgencyOut(
                peer_row_id=agency.peer.id,
                version=agency.peer.version,
                name=agency.peer.name,
                continuity_function=agency.peer.continuity_function or "",
                holders=[
                    ContinuityHolderOut(person_id=person.id, name=person.name)
                    for person in agency.holders
                ],
                may_change=may_change,
            )
            for agency in found
        ]
    )
    return build_response(value, permitted)
