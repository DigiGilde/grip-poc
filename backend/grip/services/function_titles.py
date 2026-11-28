"""The function title a person holds in the organisation, per period."""

from __future__ import annotations

from datetime import date
from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from grip.core.audit import CREATE, UPDATE, record_audit
from grip.models.function_title import PersonFunctionTitle
from grip.models.person import Person
from grip.repositories.function_title import FunctionTitleRepository
from grip.services.errors import DomainValidationError, NotFoundError

MAX_TITLE_LENGTH = 100


def normalise(title: str) -> str:
    """The key of a title: lower case, one space between words."""
    key = " ".join(title.split()).lower()
    if not key:
        raise DomainValidationError("Vul een functie in.")
    if len(key) > MAX_TITLE_LENGTH:
        raise DomainValidationError(
            f"De functie mag niet langer zijn dan {MAX_TITLE_LENGTH} tekens."
        )
    return key


def _values(row: PersonFunctionTitle) -> dict[str, str | None]:
    return {
        "person_id": str(row.person_id),
        "title": row.title,
        "start_date": row.start_date.isoformat(),
        "end_date": row.end_date.isoformat() if row.end_date else None,
    }


async def _only_the_owner_for(session: AsyncSession, title: str, actor: Person) -> None:
    """A title the regulation lets adopt it is recorded or ended by the owner."""
    # The mandate service reads titles from this module.
    from grip.mandates import service

    if await service.title_may_adopt(session, title) and not await service.may_adopt(
        session, actor.id
    ):
        raise DomainValidationError(
            "Alleen de eigenaar van de organisatie legt deze functie vast."
        )


async def record(
    session: AsyncSession,
    person_id: UUID,
    title: str,
    start_date: date,
    end_date: date | None,
    *,
    actor: Person,
) -> PersonFunctionTitle:
    key = normalise(title)
    if end_date is not None and end_date < start_date:
        raise DomainValidationError("De einddatum ligt voor de begindatum.")
    if await session.get(Person, person_id) is None:
        raise NotFoundError("Persoon", person_id)
    await _only_the_owner_for(session, key, actor)
    repo = FunctionTitleRepository(session)
    if await repo.overlapping(person_id, start_date, end_date):
        raise DomainValidationError("Deze persoon heeft in die periode al een functie.")
    row = await repo.add(
        PersonFunctionTitle(
            person_id=person_id,
            title=key,
            start_date=start_date,
            end_date=end_date,
            recorded_by_id=actor.id,
        )
    )
    record_audit(
        session,
        actor=actor,
        action=CREATE,
        entity="person_function_title",
        entity_id=row.id,
        new_value=_values(row),
        person_id=person_id,
    )
    return row


async def end(
    session: AsyncSession,
    person_id: UUID,
    title_id: UUID,
    end_date: date,
    *,
    actor: Person,
) -> PersonFunctionTitle:
    repo = FunctionTitleRepository(session)
    row = await repo.get(title_id)
    if row is None or row.person_id != person_id:
        raise NotFoundError("Functie", title_id)
    await _only_the_owner_for(session, row.title, actor)
    if end_date < row.start_date:
        raise DomainValidationError("De einddatum ligt voor de begindatum.")
    if await repo.overlapping(person_id, row.start_date, end_date, except_id=row.id):
        raise DomainValidationError("Deze persoon heeft in die periode al een functie.")
    old = _values(row)
    row.end_date = end_date
    await session.flush()
    record_audit(
        session,
        actor=actor,
        action=UPDATE,
        entity="person_function_title",
        entity_id=row.id,
        old_value=old,
        new_value=_values(row),
        person_id=row.person_id,
    )
    return row


async def person_exists(session: AsyncSession, person_id: UUID) -> bool:
    return await session.get(Person, person_id) is not None


async def held_on(
    session: AsyncSession, person_id: UUID, day: date
) -> PersonFunctionTitle | None:
    """The title held on the day; the end date counts as held."""
    return await FunctionTitleRepository(session).held_on(person_id, day)


async def history(session: AsyncSession, person_id: UUID) -> list[PersonFunctionTitle]:
    return await FunctionTitleRepository(session).history(person_id)
