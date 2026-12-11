"""The chains of mandate of a person, and giving and withdrawing a sub-mandate."""

from __future__ import annotations

from dataclasses import replace
from typing import Any
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Response, status
from sqlalchemy.ext.asyncio import AsyncSession

from grip.access import (
    Action,
    Decider,
    Resource,
    Subject,
    build_response,
    decide,
    permitted_classes,
    schema_classes,
)
from grip.access.decider import BACKDATED, PROPERTY_BACKDATED, PROPERTY_RECEIVER
from grip.access.deps import AccessDecider, CurrentSubject, require
from grip.api.reference_support import may
from grip.core import clock
from grip.core.auth import CurrentPerson
from grip.core.database import get_db
from grip.mandates import grants, insight, sub_mandates
from grip.mandates.sub_mandates import Consent
from grip.models.sub_mandate import SubMandate
from grip.schema.mandates import (
    MandateChainOut,
    PersonMandateLinkOut,
    PersonMandateOut,
    SubMandateIn,
    SubMandateOutsideChainOut,
    SubMandateRefusalIn,
    SubMandateWithdrawalIn,
)
from grip.services import function_titles
from grip.services.errors import NotFoundError

router = APIRouter(tags=["mandates"])

CANNOT_CALCULATE = "De regeling kan nu niet worden uitgerekend."
BACKDATED_TEXT = (
    "Een ondermandaat gaat vandaag of later in. Een eerder besluit op papier "
    "legt de eigenaar van de organisatie vast."
)
MANDATE_UNAVAILABLE = "mandate_unavailable"
FORBIDDEN = "Je hebt hier geen toegang toe"


def _unavailable() -> HTTPException:
    return HTTPException(status.HTTP_503_SERVICE_UNAVAILABLE, CANNOT_CALCULATE)


async def _mandate_out(
    db: AsyncSession, decider: Decider, subject: Subject, person_id: UUID
) -> dict[str, Any]:
    """The person's chains as the asker may see them; 403 when nothing."""
    permitted = await permitted_classes(
        decider,
        subject,
        Resource.person(person_id),
        schema_classes(PersonMandateOut),
        action=Action.READ_PERSON_MANDATE,
    )
    if not permitted:
        raise HTTPException(status.HTTP_403_FORBIDDEN, FORBIDDEN)
    if not await function_titles.person_exists(db, person_id):
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Niet gevonden")
    today = clock.today()
    try:
        views = await grants.person_mandate(db, person_id, today)
    except insight.Unavailable:
        raise _unavailable() from None
    rows = {
        row.id: row
        for row in await grants.rows_of(
            db,
            {
                shown.link.sub_mandate_id
                for view in views
                for shown in view.links
                if shown.link.sub_mandate_id is not None
            },
        )
    }
    chains = []
    for view in views:
        links = []
        for index, shown in enumerate(view.links):
            link = shown.link
            row = rows.get(link.sub_mandate_id) if link.sub_mandate_id else None
            withdrawable = link.sub_mandate_id is not None and await may(
                decider,
                subject,
                Action.WITHDRAW_SUB_MANDATE,
                Resource.sub_mandate(
                    link.sub_mandate_id, view.links[index - 1].link.person_id
                ),
            )
            links.append(
                PersonMandateLinkOut(
                    position=link.position,
                    person_id=link.person_id,
                    person_name=shown.person_name,
                    function_title=link.function_title,
                    organisation_part=link.organisation_part,
                    maximum_cents=shown.maximum_cents,
                    may_pass_on=link.may_pass_on,
                    since=link.since,
                    until=link.until,
                    sub_mandate_id=link.sub_mandate_id,
                    may_withdraw=withdrawable,
                    approval=sub_mandates.approval_state(row) if row else None,
                )
            )
        chains.append(MandateChainOut(links=links, maximum_cents=view.maximum_cents))
    outside = [
        SubMandateOutsideChainOut(
            sub_mandate_id=found.row.id,
            giver_name=found.giver_name,
            giver_function=found.row.giver_function,
            receiver_function=found.row.receiver_function,
            organisation_part=found.row.organisation_part,
            maximum_cents=found.row.maximum_cents,
            effective_from=found.row.effective_from,
            effective_until=found.row.effective_until,
            reason="upcoming" if found.upcoming else "broken",
            may_withdraw=await may(
                decider,
                subject,
                Action.WITHDRAW_SUB_MANDATE,
                Resource.sub_mandate(found.row.id, found.row.giver_id),
            ),
            approval=sub_mandates.approval_state(found.row),
            refusal_reason=found.row.refusal_reason,
            may_approve=sub_mandates.is_pending(found.row)
            and await may(
                decider, subject, Action.APPROVE_SUB_MANDATE, _approving(found.row)
            ),
        )
        for found in await grants.outside_chains(db, person_id, today, views)
    ]
    asker = subject.person_id
    may_grant = (
        asker is not None
        and asker != person_id
        and await may(
            decider,
            subject,
            Action.GRANT_SUB_MANDATE,
            Resource.sub_mandate(None, asker),
        )
    )
    value = PersonMandateOut(
        chains=chains,
        outside_chains=outside,
        may_grant=may_grant,
        # Only the owner records a sub-mandate for a giver other than himself.
        may_choose_giver=may_grant
        and await may(
            decider,
            subject,
            Action.GRANT_SUB_MANDATE,
            Resource.sub_mandate(None, person_id),
        ),
    )
    return build_response(value, permitted)


async def _after_change(
    db: AsyncSession,
    decider: Decider,
    subject: Subject,
    person_id: UUID,
    code: int,
) -> Any:
    """The receiver's chains as the asker may see them; nothing if they may not,
    or while the engine cannot answer: the change itself is made."""
    try:
        return await _mandate_out(db, decider, subject, person_id)
    except HTTPException as error:
        if error.status_code not in (
            status.HTTP_403_FORBIDDEN,
            status.HTTP_503_SERVICE_UNAVAILABLE,
        ):
            raise
        return Response(status_code=code)


@router.get("/people/{person_id}/mandate", response_model=None)
async def get_person_mandate(
    person_id: UUID,
    subject: CurrentSubject,
    decider: AccessDecider,
    db: AsyncSession = Depends(get_db),
) -> dict[str, Any]:
    """The person's chains of mandate today, from the decree down to him."""
    return await _mandate_out(db, decider, subject, person_id)


@router.post(
    "/people/{person_id}/sub-mandates",
    response_model=None,
    status_code=status.HTTP_201_CREATED,
)
async def grant_sub_mandate(
    person_id: UUID,
    body: SubMandateIn,
    actor: CurrentPerson,
    subject: CurrentSubject,
    decider: AccessDecider,
    db: AsyncSession = Depends(get_db),
) -> Any:
    """Give the person a sub-mandate, as the giver from today or, for a giver,
    the owner, also for a decision on paper that went in earlier."""
    resource = Resource.sub_mandate(None, body.giver_id)
    if body.effective_from < clock.today():
        resource = replace(resource, properties=((PROPERTY_BACKDATED, "true"),))
    decision = await decide(decider, subject, Action.GRANT_SUB_MANDATE, resource)
    if not decision.allowed:
        if decision.reason == BACKDATED:
            raise HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT, BACKDATED_TEXT)
        if decision.reason == MANDATE_UNAVAILABLE:
            raise _unavailable()
        raise HTTPException(status.HTTP_403_FORBIDDEN, FORBIDDEN)
    consent = (
        Consent(
            function=body.consent.function,
            on=body.consent.on,
            reference=body.consent.reference,
        )
        if body.consent is not None
        else None
    )
    try:
        await grants.grant(
            db,
            giver_id=body.giver_id,
            giver_function=body.giver_function,
            receiver_id=person_id,
            receiver_function=body.receiver_function,
            organisation_part=body.organisation_part,
            maximum_cents=body.maximum_cents,
            may_pass_on=body.may_pass_on,
            effective_from=body.effective_from,
            effective_until=body.effective_until,
            decision_reference=body.decision_reference,
            consent=consent,
            recorded_by=actor,
        )
    except insight.Unavailable:
        raise _unavailable() from None
    return await _after_change(db, decider, subject, person_id, status.HTTP_201_CREATED)


def _approving(row: SubMandate) -> Resource:
    return replace(
        Resource.sub_mandate(row.id, row.giver_id),
        properties=((PROPERTY_RECEIVER, str(row.receiver_id)),),
    )


async def _awaiting(
    db: AsyncSession, decider: Decider, subject: Subject, sub_mandate_id: UUID
) -> SubMandate:
    """The sub-mandate, once the asker may decide on its approval."""
    try:
        row = await grants.get(db, sub_mandate_id)
    except NotFoundError:
        # Whether the id exists shows only to whoever may decide on it.
        await require(
            decider,
            subject,
            Action.APPROVE_SUB_MANDATE,
            Resource.sub_mandate(sub_mandate_id, sub_mandate_id),
        )
        raise
    await require(decider, subject, Action.APPROVE_SUB_MANDATE, _approving(row))
    return row


@router.post("/sub-mandates/{sub_mandate_id}/approval", response_model=None)
async def approve_sub_mandate(
    sub_mandate_id: UUID,
    actor: CurrentPerson,
    subject: CurrentSubject,
    decider: AccessDecider,
    db: AsyncSession = Depends(get_db),
) -> Any:
    """Approve a temporary sub-mandate that waits on the giver's manager."""
    row = await _awaiting(db, decider, subject, sub_mandate_id)
    try:
        await grants.approve_temporary(db, row, by=actor)
    except insight.Unavailable:
        raise _unavailable() from None
    return await _after_change(
        db, decider, subject, row.receiver_id, status.HTTP_200_OK
    )


@router.post("/sub-mandates/{sub_mandate_id}/refusal", response_model=None)
async def refuse_sub_mandate(
    sub_mandate_id: UUID,
    body: SubMandateRefusalIn,
    actor: CurrentPerson,
    subject: CurrentSubject,
    decider: AccessDecider,
    db: AsyncSession = Depends(get_db),
) -> Any:
    """Refuse a temporary sub-mandate that waits on the giver's manager."""
    row = await _awaiting(db, decider, subject, sub_mandate_id)
    await grants.refuse_temporary(db, row, reason=body.reason, by=actor)
    return await _after_change(
        db, decider, subject, row.receiver_id, status.HTTP_200_OK
    )


@router.post("/sub-mandates/{sub_mandate_id}/withdrawal", response_model=None)
async def withdraw_sub_mandate(
    sub_mandate_id: UUID,
    body: SubMandateWithdrawalIn,
    actor: CurrentPerson,
    subject: CurrentSubject,
    decider: AccessDecider,
    db: AsyncSession = Depends(get_db),
) -> Any:
    """Withdraw a sub-mandate from a date: the first day it no longer counts."""
    try:
        row = await grants.get(db, sub_mandate_id)
    except NotFoundError:
        # Unknown to the asker: the strictest rule first, so whether the id
        # exists only shows to whoever may withdraw any sub-mandate.
        await require(
            decider,
            subject,
            Action.WITHDRAW_SUB_MANDATE,
            Resource.sub_mandate(sub_mandate_id, sub_mandate_id),
        )
        raise
    await require(
        decider,
        subject,
        Action.WITHDRAW_SUB_MANDATE,
        Resource.sub_mandate(row.id, row.giver_id),
    )
    await grants.withdraw(db, row, on=body.on, by=actor)
    return await _after_change(
        db, decider, subject, row.receiver_id, status.HTTP_200_OK
    )
