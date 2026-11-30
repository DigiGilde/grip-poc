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
from grip.mandates.approval import SPEND, Approver, Authority
from grip.mandates.chain import normalised
from grip.mandates.service import LawsInForce, MandateOutcome
from grip.mandates.sub_mandates import is_temporary
from grip.models.person import Person
from grip.models.sub_mandate import SubMandate
from grip.repositories.function_title import FunctionTitleRepository
from grip.repositories.sub_mandate import SubMandateRepository
from grip.services import absences, function_titles

logger = logging.getLogger(__name__)

# In the decree's order not a function but a relation: the absent's manager.
MANAGER = "leidinggevende"
SUBSTITUTION_OUTPUTS = ["vervangende_functies", "vervangingsartikel"]


async def _in_the_decree(
    laws: LawsInForce, title: str, part: str, day: date
) -> tuple[tuple[str, ...], str | None]:
    """Who replaces the function in the part, in order, and the article.

    Raises when the engine cannot say.
    """
    params: dict[str, object] = {
        "functie": normalised(title),
        "organisatieonderdeel": normalised(part),
    }
    key = (
        "substitutes",
        laws.key,
        params["functie"],
        params["organisatieonderdeel"],
        day,
    )
    remembered = service._REMEMBERED.get(key)
    if remembered is not None:
        return remembered  # type: ignore[no-any-return]
    evaluation = await service._ask(laws, SUBSTITUTION_OUTPUTS, params, day)
    functions = evaluation.outputs["vervangende_functies"]
    article = evaluation.outputs["vervangingsartikel"]
    if not isinstance(functions, list) or not all(
        isinstance(f, str) for f in functions
    ):
        raise ValueError("vervangende_functies is not a list of functions")
    if article is not None and not isinstance(article, str):
        raise ValueError("vervangingsartikel is not an article")
    if functions and not article:
        raise ValueError("a substitute without an article")
    answer = (tuple(normalised(f) for f in functions), article)
    service._REMEMBERED.put(key, answer)
    return answer


async def _present(session: AsyncSession, person_id: UUID, day: date) -> bool:
    person = await session.get(Person, person_id)
    return (
        person is not None
        and person.is_active
        and await absences.absent_on(session, person_id, day) is None
    )


async def decree_substitute(
    session: AsyncSession, absent_id: UUID, day: date
) -> tuple[UUID, str] | None:
    """Who replaces the absent person under the decree on the day, and the article.

    The first in the decree's order who is active and not away; the next only
    when every holder before is away. A function nobody holds stops the
    search: grip cannot tell a vacancy from a holder it does not know. Raises
    when the engine cannot say.
    """
    held = await function_titles.held_on(session, absent_id, day)
    if held is None:
        return None
    laws = await service.laws_in_force(session, day)
    if laws is None:
        return None
    part = await service.organisation_part(session)
    functions, article = await _in_the_decree(laws, held.title, part, day)
    if not functions or article is None:
        return None
    absent = await session.get(Person, absent_id)
    titles = FunctionTitleRepository(session)
    for function in functions:
        if function == MANAGER:
            found = [absent.manager_id] if absent and absent.manager_id else []
        else:
            found = await titles.holders_of(function, day)
        candidates = [person_id for person_id in found if person_id != absent_id]
        if not candidates:
            return None
        for candidate in candidates:
            if await _present(session, candidate, day):
                return candidate, article
    return None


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
        except service._UNAVAILABLE:
            logger.warning("decree substitution failed closed", exc_info=True)
            continue
        if found is not None and found[0] == person_id:
            return True
    return False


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
) -> Authority | None:
    """On what ground the person may act for the amount on the day.

    His own chains; else as receiver of a covering temporary sub-mandate of
    someone away; else as the substitute under the decree of someone away,
    on that person's chains and amount; else as the substitute in an absence,
    on his own chains. ``within`` limits whose mandate counts (the line of an
    invoice): the person's own, or that of the absent he acts for. None when
    nothing covers, the engine cannot say, or no regulation was ever adopted.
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
            found = await decree_substitute(session, absent_id, day)
        except service._UNAVAILABLE:
            logger.warning("decree substitution failed closed", exc_info=True)
            continue
        if found is None or found[0] != person_id:
            continue
        outcome = await service.covers(session, absent_id, act, amount_cents, day, kind)
        if outcome is not None and outcome.covered:
            return Authority(outcome, absent_id, "decree", found[1])
    if own.covered and within is not None:
        for absent_id in await absences.substituted_by(session, person_id, day):
            if absent_id in within:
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
) -> Approver | None:
    """Who approves for an absent approver whose mandate covers the amount.

    A receiver of his temporary sub-mandate that covers it, the lowest
    covering maximum first; else his substitute under the decree, on his
    mandate (``outcome``). None when neither: the line goes on.
    """
    covering: list[tuple[float, UUID, MandateOutcome]] = []
    for row in await temporary_receivers(session, absent_id, day):
        if not await _present(session, row.receiver_id, day):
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
        substitute = await decree_substitute(session, absent_id, day)
    except service._UNAVAILABLE:
        logger.warning("decree substitution failed closed", exc_info=True)
        return Approver(None, None, "unavailable")
    if substitute is not None:
        return Approver(substitute[0], outcome, "covered")
    return None
