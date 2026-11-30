"""Who acts for an absent person: a temporary sub-mandate or the decree.

The decree says per function who replaces it, in order; grip finds the
persons. A substitute under the decree acts on the chains and the amount of
the absent. A temporary sub-mandate is part of the receiver's own chains.
"""

from __future__ import annotations

import logging
from collections.abc import Collection
from datetime import date
from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from grip.mandates import service
from grip.mandates.approval import SPEND, Approver, Authority, line_of
from grip.mandates.service import MandateOutcome
from grip.mandates.sub_mandates import is_temporary
from grip.models.person import Person
from grip.models.sub_mandate import SubMandate
from grip.repositories.function_title import FunctionTitleRepository
from grip.repositories.sub_mandate import SubMandateRepository
from grip.services import absences, function_titles

logger = logging.getLogger(__name__)

# In the decree's order not a function but a relation: the absent's manager.
MANAGER = "leidinggevende"


async def _present(session: AsyncSession, person_id: UUID, day: date) -> bool:
    person = await session.get(Person, person_id)
    return (
        person is not None
        and person.is_active
        and await absences.absent_on(session, person_id, day) is None
    )


async def decree_substitute(
    session: AsyncSession,
    absent_id: UUID,
    day: date,
    *,
    excluded: Collection[UUID] = (),
) -> tuple[UUID, str] | None:
    """Who replaces the absent person under the decree on the day, and the article.

    Per function in the decree's order the one holder tied to the absent: a
    direct report, someone with the same manager, or his manager. The next
    function only when that holder is away or in ``excluded``. A function
    without exactly one
    such holder stops the search: grip cannot tell which deputy is his, nor a
    vacancy from a holder it does not know. Raises when the engine cannot say.
    """
    held = await function_titles.held_on(session, absent_id, day)
    absent = await session.get(Person, absent_id)
    if held is None or absent is None:
        return None
    laws = await service.laws_in_force(session, day)
    if laws is None:
        return None
    part = await service.organisation_part(session)
    functions, article = await service.substitutes_in_decree(
        laws, held.title, part, day
    )
    if not functions or article is None:
        return None
    titles = FunctionTitleRepository(session)
    for function in functions:
        if function == MANAGER:
            candidate = absent.manager_id
        else:
            tied = [
                person_id
                for person_id in await titles.holders_of(function, day)
                if person_id != absent_id and await _tied(session, person_id, absent)
            ]
            candidate = tied[0] if len(tied) == 1 else None
        if candidate is None:
            return None
        if candidate not in excluded and await _present(session, candidate, day):
            return candidate, article
    return None


async def _tied(session: AsyncSession, person_id: UUID, absent: Person) -> bool:
    person = await session.get(Person, person_id)
    if person is None:
        return False
    return (
        person.manager_id == absent.id
        or person.id == absent.manager_id
        or (absent.manager_id is not None and person.manager_id == absent.manager_id)
    )


async def temporary_receivers(
    session: AsyncSession, absent_id: UUID, day: date
) -> list[SubMandate]:
    """The temporary sub-mandates the absent person gave that apply on the day."""
    return [
        row
        for row in await SubMandateRepository(session).given_by(absent_id, day)
        if is_temporary(row)
    ]


async def stands_in_by_decree(
    session: AsyncSession, person_id: UUID, day: date
) -> bool:
    """Whether the person replaces someone away under the decree on the day.

    False when the engine cannot say.
    """
    for absent_id in await absences.away_on(session, day):
        try:
            found = await decree_substitute(session, absent_id, day)
        except service.UNAVAILABLE_ERRORS:
            logger.warning("decree substitution failed closed", exc_info=True)
            continue
        if found is not None and found[0] == person_id:
            return True
    return False


# On what ground someone decides a vacancy in place of an absent person.
DECREE_SUBSTITUTE = "decree_substitute"
LINE_ABOVE_ABSENT = "line_above_absent"


async def acts_for_absent(
    session: AsyncSession, person_id: UUID, absent_id: UUID, day: date
) -> str | None:
    """On what ground the person decides on the day in place of the absent
    person, on work under no mandate regulation: as his substitute under the
    decree, or from above him in the line. None when the absent is not away
    then. Without the engine only the line counts.
    """
    if (
        person_id == absent_id
        or await absences.absent_on(session, absent_id, day) is None
    ):
        return None
    try:
        found = await decree_substitute(session, absent_id, day)
    except service.UNAVAILABLE_ERRORS:
        logger.warning("decree substitution failed closed", exc_info=True)
        found = None
    if found is not None and found[0] == person_id:
        return DECREE_SUBSTITUTE
    if person_id in (await line_of(session, absent_id))[1:]:
        return LINE_ABOVE_ABSENT
    return None


async def _marked(
    session: AsyncSession, outcome: MandateOutcome, day: date
) -> Authority:
    """Own mandate, marked when it ends in a temporary sub-mandate of someone away."""
    links = outcome.chain
    if len(links) >= 2 and links[-1].until is not None:
        giver = links[-2].person_id
        if await absences.absent_on(session, giver, day) is not None:
            return Authority(outcome, giver, "temporary_sub_mandate")
    return Authority(outcome)


async def authority_for(
    session: AsyncSession,
    person_id: UUID,
    act: str,
    amount_cents: int,
    kind: str,
    day: date,
    *,
    within: Collection[UUID] | None = None,
    excluded: Collection[UUID] = (),
) -> Authority | None:
    """On what ground the person may act for the amount on the day.

    His own chains; else as receiver of a covering temporary sub-mandate of
    someone away; else as the substitute under the decree of someone away,
    on that person's chains and amount; else as the substitute in an absence
    of someone whose own mandate covers the amount, on his own chains.
    ``within`` limits whose mandate counts (the line of an invoice): the
    person's own, or that of the absent he acts for. ``excluded`` are passed
    over when the decree names its substitute. None when nothing covers, the
    engine cannot say, or no regulation was ever adopted.
    """
    own = await service.covers(session, person_id, act, amount_cents, day, kind)
    if own is None or own.reason == "unavailable":
        return None
    if own.covered and (within is None or person_id in within):
        return await _marked(session, own, day)
    for row in await SubMandateRepository(session).active_for_receiver(person_id, day):
        if not is_temporary(row) or (within is not None and row.giver_id not in within):
            continue
        if await absences.absent_on(session, row.giver_id, day) is None:
            continue
        outcome = await service.covers(
            session, person_id, act, amount_cents, day, kind, through=row.id
        )
        if outcome is not None and outcome.covered:
            return Authority(outcome, row.giver_id, "temporary_sub_mandate")
    for absent_id in await absences.away_on(session, day):
        if absent_id == person_id or (within is not None and absent_id not in within):
            continue
        try:
            found = await decree_substitute(session, absent_id, day, excluded=excluded)
        except service.UNAVAILABLE_ERRORS:
            logger.warning("decree substitution failed closed", exc_info=True)
            continue
        if found is None or found[0] != person_id:
            continue
        outcome = await service.covers(session, absent_id, act, amount_cents, day, kind)
        if outcome is not None and outcome.covered:
            return Authority(outcome, absent_id, "decree", found[1])
    if own.covered and within is not None:
        for absent_id in await absences.substituted_by(session, person_id, day):
            if absent_id not in within:
                continue
            absent = await service.covers(
                session, absent_id, act, amount_cents, day, kind
            )
            if absent is not None and absent.covered:
                return Authority(own, absent_id, "absence")
    return None


def _ceiling(maximum: int | None) -> float:
    return float("inf") if maximum is None else maximum


async def stand_in(
    session: AsyncSession,
    absent_id: UUID,
    outcome: MandateOutcome,
    amount_cents: int,
    kind: str,
    day: date,
    *,
    excluded: Collection[UUID] = (),
) -> Approver | None:
    """Who approves for an absent approver whose mandate covers the amount.

    A receiver of his temporary sub-mandate that covers it, the lowest
    covering maximum first; else his substitute under the decree, on his
    mandate (``outcome``). Nobody in ``excluded``. None when neither: the
    line goes on.
    """
    covering: list[tuple[float, UUID, MandateOutcome]] = []
    for row in await temporary_receivers(session, absent_id, day):
        if row.receiver_id in excluded or not await _present(
            session, row.receiver_id, day
        ):
            continue
        found = await service.covers(
            session, row.receiver_id, SPEND, amount_cents, day, kind, through=row.id
        )
        if found is None or found.reason == "unavailable":
            return Approver(None, found, "unavailable")
        if found.covered:
            covering.append((_ceiling(found.maximum_cents), row.receiver_id, found))
    if covering:
        _, receiver, found = min(covering, key=lambda item: item[0])
        return Approver(receiver, found, "covered")
    try:
        substitute = await decree_substitute(session, absent_id, day, excluded=excluded)
    except service.UNAVAILABLE_ERRORS:
        logger.warning("decree substitution failed closed", exc_info=True)
        return Approver(None, None, "unavailable")
    if substitute is not None:
        return Approver(substitute[0], outcome, "covered")
    return None
