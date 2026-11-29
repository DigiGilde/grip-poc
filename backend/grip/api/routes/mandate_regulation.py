"""The mandate regulation of the instance: what was chosen and adopted."""

from __future__ import annotations

import logging
from typing import Any

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from grip.access import (
    Action,
    Decider,
    Resource,
    Subject,
    build_response,
    permitted_classes,
    schema_classes,
)
from grip.access.deps import AccessDecider, CurrentSubject, require
from grip.api.reference_support import may
from grip.core.auth import CurrentPerson
from grip.core.database import get_db
from grip.mandates import regulations, service
from grip.schema.mandates import (
    MandateAdoptionIn,
    MandateAdoptionOut,
    MandateRegulationOut,
    MandateVersionOut,
)

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/instance-settings/mandate-regulation", tags=["mandates"])


async def _out(db: AsyncSession, decider: Decider, subject: Subject) -> dict[str, Any]:
    """The regulation as the asker may see it; 403 when they may see nothing."""
    permitted = await permitted_classes(
        decider,
        subject,
        Resource.instance(),
        schema_classes(MandateRegulationOut),
        action=Action.READ_MANDATE_REGULATION,
    )
    if not permitted:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Je hebt hier geen toegang toe",
        )
    regulation_id = await service.chosen(db)
    try:
        found = regulations.versions(regulation_id) if regulation_id else []
    except (ValueError, OSError):
        logger.warning("mandate regulation versions unreadable", exc_info=True)
        found = []
    value = MandateRegulationOut(
        regulation_id=regulation_id,
        versions=[
            MandateVersionOut(valid_from=v.valid_from, sha256=v.sha256) for v in found
        ],
        adoptions=[
            MandateAdoptionOut.model_validate(row, from_attributes=True)
            for row in await service.adoptions(db)
        ],
        may_adopt=await may(
            decider, subject, Action.ADOPT_MANDATE_REGULATION, Resource.instance()
        ),
    )
    return build_response(value, permitted)


@router.get("", response_model=None)
async def get_mandate_regulation(
    subject: CurrentSubject,
    decider: AccessDecider,
    db: AsyncSession = Depends(get_db),
) -> dict[str, Any]:
    """The chosen regulation, its versions and the adoptions, for the owner of
    the organisation and the beheerder."""
    return await _out(db, decider, subject)


@router.post(
    "/adoptions",
    response_model=None,
    status_code=status.HTTP_201_CREATED,
)
async def adopt_mandate_regulation(
    body: MandateAdoptionIn,
    actor: CurrentPerson,
    subject: CurrentSubject,
    decider: AccessDecider,
    db: AsyncSession = Depends(get_db),
) -> dict[str, Any]:
    """Adopt a version of the chosen regulation from a date."""
    await require(
        decider, subject, Action.ADOPT_MANDATE_REGULATION, Resource.instance()
    )
    await service.adopt(db, body.version, body.effective_from, actor=actor)
    return await _out(db, decider, subject)
