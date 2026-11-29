"""The mandate regulation of the instance: what was chosen and adopted."""

from __future__ import annotations

import logging
from datetime import date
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
from grip.mandates import insight, regulations, service
from grip.schema.mandates import (
    MandateAdoptionIn,
    MandateAdoptionOut,
    MandateArticleOut,
    MandateFunctionOut,
    MandateRegulationOut,
    MandateTrialIn,
    MandateTrialOut,
    MandateVersionDetailOut,
    MandateVersionOut,
)

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/instance-settings/mandate-regulation", tags=["mandates"])

UNKNOWN_VERSION = "Deze versie van de regeling bestaat niet."
CANNOT_CALCULATE = "De regeling kan nu niet worden uitgerekend."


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
        name=insight.name_of(found),
        available=regulations.available(),
        may_choose=await may(
            decider, subject, Action.CHOOSE_MANDATE_REGULATION, Resource.instance()
        ),
        in_force=await insight.in_force_version(db),
    )
    return build_response(value, permitted)


async def _readable(
    decider: Decider, subject: Subject, value: MandateVersionDetailOut | MandateTrialOut
) -> dict[str, Any]:
    permitted = await permitted_classes(
        decider,
        subject,
        Resource.instance(),
        schema_classes(type(value)),
        action=Action.READ_MANDATE_REGULATION,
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


@router.get("/versions/{valid_from}", response_model=None)
async def get_mandate_version(
    valid_from: date,
    subject: CurrentSubject,
    decider: AccessDecider,
    db: AsyncSession = Depends(get_db),
) -> dict[str, Any]:
    """What a version of the chosen regulation says and the mandate per
    function, as the engine answers it today."""
    await require(decider, subject, Action.READ_MANDATE_REGULATION, Resource.instance())
    try:
        detail = await insight.version_detail(db, valid_from)
    except KeyError:
        raise HTTPException(status.HTTP_404_NOT_FOUND, UNKNOWN_VERSION) from None
    except insight.Unavailable:
        raise HTTPException(
            status.HTTP_503_SERVICE_UNAVAILABLE, CANNOT_CALCULATE
        ) from None
    value = MandateVersionDetailOut(
        valid_from=detail.valid_from,
        sha256=detail.sha256,
        source=detail.source,
        articles=[
            MandateArticleOut(number=a.number, text=a.text) for a in detail.articles
        ],
        functions=[
            MandateFunctionOut(
                function_title=f.function_title,
                maximum_cents=f.maximum_cents,
                may_adopt=f.may_adopt,
                in_regulation=f.in_regulation,
            )
            for f in detail.functions
        ],
    )
    return await _readable(decider, subject, value)


@router.post("/trials", response_model=None)
async def try_mandate_regulation(
    body: MandateTrialIn,
    subject: CurrentSubject,
    decider: AccessDecider,
    db: AsyncSession = Depends(get_db),
) -> dict[str, Any]:
    """What the engine answers for a function and an amount. Decides nothing
    and leaves nothing behind."""
    await require(decider, subject, Action.READ_MANDATE_REGULATION, Resource.instance())
    try:
        result = await insight.trial(
            db, body.version, body.function_title, body.amount_cents
        )
    except KeyError:
        raise HTTPException(status.HTTP_404_NOT_FOUND, UNKNOWN_VERSION) from None
    except insight.Unavailable:
        raise HTTPException(
            status.HTTP_503_SERVICE_UNAVAILABLE, CANNOT_CALCULATE
        ) from None
    value = MandateTrialOut(
        covers=result.covers,
        maximum_cents=result.maximum_cents,
        may_adopt=result.may_adopt,
        article=result.article,
        regulation_id=result.regulation_id,
        valid_from=result.valid_from,
        sha256=result.sha256,
        engine_version=result.engine_version,
        receipt=result.receipt,
    )
    return await _readable(decider, subject, value)
