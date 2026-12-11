"""The chains of mandate of a person: from the decree down through sub-mandates.

The engine gets a chain as functions, parts, amounts and booleans; the
persons stay in grip.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date
from typing import Any
from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from grip.models.function_title import PersonFunctionTitle
from grip.models.person import Person
from grip.repositories.sub_mandate import SubMandateRepository
from grip.services import function_titles

# The longest chain looked for; the decree decides how long one may be.
MAX_LINKS = 4


def normalised(value: str) -> str:
    """A function or part as the decree's tables write it."""
    return " ".join(value.split()).lower()


@dataclass(frozen=True)
class Link:
    position: int
    person_id: UUID
    function_title: str
    organisation_part: str
    maximum_cents: int | None
    may_pass_on: bool
    direct_report: bool
    consent_recorded: bool
    sub_mandate_id: UUID | None
    since: date
    until: date | None = None


def named_link(link: Link) -> dict[str, Any]:
    """A link of the chain as a statement or fact names it: no person, no typed text."""
    named: dict[str, Any] = {
        "positie": link.position,
        "functie": link.function_title,
        "organisatieonderdeel": normalised(link.organisation_part),
        "sinds": link.since.isoformat(),
    }
    if link.sub_mandate_id is not None:
        named["ondermandaat"] = str(link.sub_mandate_id)
    return named


def engine_rows(chain: tuple[Link, ...]) -> list[dict[str, Any]]:
    """The parameter `keten`: every column for every link."""
    return [
        {
            "positie": link.position,
            "functie": normalised(link.function_title),
            "organisatieonderdeel": normalised(link.organisation_part),
            "maximum_in_besluit": link.maximum_cents,
            "mag_verder_ondermandateren": link.may_pass_on,
            "rechtstreeks_ondergeschikt": link.direct_report,
            "instemming_vastgelegd": link.consent_recorded,
        }
        for link in chain
    ]


@dataclass(frozen=True)
class _Step:
    """A link before its position is known."""

    person_id: UUID
    function_title: str
    organisation_part: str
    maximum_cents: int | None
    may_pass_on: bool
    direct_report: bool
    consent_recorded: bool
    sub_mandate_id: UUID | None
    since: date
    until: date | None = None


async def chains_of(
    session: AsyncSession, person_id: UUID, day: date
) -> list[tuple[Link, ...]]:
    """The person's chains on the day, each from position 0 down to the person.

    Upwards through the sub-mandates that apply on the day, where giver and
    receiver are active and hold the named function on the day, to a person
    whose function has mandate from the decree in the instance's part. A
    person with that mandate also has a chain of one link. Raises when the
    engine cannot say which function has mandate from the decree.
    """
    from grip.mandates import service

    laws = await service.laws_in_force(session, day)
    if laws is None:
        return []
    part = await service.organisation_part(session)
    repo = SubMandateRepository(session)

    async def upward(
        holder: UUID, held: PersonFunctionTitle, below: frozenset[UUID], room: int
    ) -> list[list[_Step]]:
        person = await session.get(Person, holder)
        if person is None or not person.is_active:
            return []
        title = normalised(held.title)
        found: list[list[_Step]] = []
        if part and await service.decree_mandate(laws, title, part, day):
            root = _Step(
                person_id=holder,
                function_title=title,
                organisation_part=part,
                maximum_cents=None,
                may_pass_on=True,
                direct_report=False,
                consent_recorded=False,
                sub_mandate_id=None,
                since=held.start_date,
            )
            found.append([root])
        if room <= 1:
            return found
        for row in await repo.active_for_receiver(holder, day):
            giver = row.giver_id
            if normalised(row.receiver_function) != title or giver in below | {holder}:
                continue
            given = await function_titles.held_on(session, giver, day)
            if given is None or normalised(given.title) != normalised(
                row.giver_function
            ):
                continue
            step = _Step(
                person_id=holder,
                function_title=title,
                organisation_part=" ".join(row.organisation_part.split()),
                maximum_cents=row.maximum_cents,
                may_pass_on=row.may_pass_on,
                direct_report=person.manager_id == giver,
                consent_recorded=row.consent_function is not None
                and row.consent_on is not None,
                sub_mandate_id=row.id,
                since=row.effective_from,
                until=row.effective_until,
            )
            for above in await upward(giver, given, below | {holder}, room - 1):
                found.append([*above, step])
        return found

    held = await function_titles.held_on(session, person_id, day)
    if held is None:
        return []
    return [
        tuple(
            Link(
                position=position,
                person_id=step.person_id,
                function_title=step.function_title,
                organisation_part=step.organisation_part,
                maximum_cents=step.maximum_cents,
                may_pass_on=step.may_pass_on,
                direct_report=step.direct_report,
                consent_recorded=step.consent_recorded,
                sub_mandate_id=step.sub_mandate_id,
                since=step.since,
                until=step.until,
            )
            for position, step in enumerate(steps)
        )
        for steps in await upward(person_id, held, frozenset(), MAX_LINKS)
    ]
