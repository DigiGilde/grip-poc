"""The mandate regulation of the instance: what the platform set and adopted."""

from __future__ import annotations

import logging
from datetime import date
from typing import Any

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
from grip.core.database import get_db
from grip.mandates import insight, regulations, service
from grip.schema.mandates import (
    MandateAdoptionOut,
    MandateArticleOut,
    MandateFunctionOut,
    MandateLinkOut,
    MandateRegulationOut,
    MandateSourceOut,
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
    ids = await service.regulation_ids(db)
    value = MandateRegulationOut(
        regulation_id=regulation_id,
        versions=[
            MandateVersionOut(valid_from=v.valid_from, sha256=v.sha256) for v in found
        ],
        adoptions=[
            MandateAdoptionOut.model_validate(row, from_attributes=True)
            for row in await service.adoptions(db)
        ],
        name=insight.name_of(found),
        available=regulations.available(),
        in_force=await insight.in_force_version(db),
        organisation_part=await service.organisation_part(db),
        head_function=await service.head_function(db),
        regulations=ids,
        sources=[
            MandateSourceOut(
                regulation=source.regulation,
                label=source.label,
                title=source.title,
                url=source.url,
            )
            for source in insight.sources(ids)
        ],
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
    """What the engine answers for a function or a person's chains and an
    amount. Decides nothing and leaves nothing behind."""
    await require(decider, subject, Action.READ_MANDATE_REGULATION, Resource.instance())
    if body.person_id is not None:
        await require(
            decider,
            subject,
            Action.READ_PERSON_MANDATE,
            Resource.person(body.person_id),
            DataClass.STAFFING_ROSTER,
        )
    try:
        result = await insight.trial(
            db,
            body.version,
            amount_cents=body.amount_cents,
            title=body.function_title if body.person_id is None else None,
            person_id=body.person_id,
            kind=body.kind,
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
        article=result.article,
        regulation_id=result.regulation_id,
        valid_from=result.valid_from,
        sha256=result.sha256,
        engine_version=result.engine_version,
        receipt=result.receipt,
        chain=[
            MandateLinkOut(
                position=shown.link.position,
                person_id=shown.link.person_id,
                person_name=shown.person_name,
                function_title=shown.link.function_title,
                organisation_part=shown.link.organisation_part,
                maximum_cents=shown.maximum_cents,
                may_pass_on=shown.link.may_pass_on,
                since=shown.link.since,
                sub_mandate_id=shown.link.sub_mandate_id,
            )
            for shown in result.chain
        ],
        joint_required=result.joint_required,
        co_signers=result.co_signers,
        co_signer_functions=list(result.co_signer_functions),
    )
    return await _readable(decider, subject, value)
