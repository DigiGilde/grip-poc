"""The first owner of the organisation, set by the platform.

The owner is whoever holds a function the chosen regulation lets adopt it
(ADR 0063). Nobody can give that function before there is an owner, so the
first one is set from the command line:
``python -m grip.mandates.owner <email> <function>``.
"""

from __future__ import annotations

import asyncio
import sys
from datetime import date

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from grip.core import clock
from grip.core.audit import CREATE, record_audit
from grip.mandates import service
from grip.models.function_title import PersonFunctionTitle
from grip.models.person import Person
from grip.repositories.function_title import FunctionTitleRepository
from grip.services import function_titles
from grip.services.errors import DomainValidationError


async def _owner_exists(session: AsyncSession) -> bool:
    """An active person holds, or will hold, a function that may adopt."""
    titles = await FunctionTitleRepository(session).titles_held_from(clock.today())
    for title in titles:
        if await service.title_may_adopt(session, title):
            return True
    return False


async def _establish(
    session: AsyncSession, person: Person, key: str, start: date
) -> PersonFunctionTitle:
    """Write the function of the first owner, recorded by the system."""
    repo = FunctionTitleRepository(session)
    if await repo.overlapping(person.id, start, None):
        raise DomainValidationError("Deze persoon heeft in die periode al een functie.")
    row = await repo.add(
        PersonFunctionTitle(
            person_id=person.id,
            title=key,
            start_date=start,
            end_date=None,
            recorded_by_id=None,
        )
    )
    record_audit(
        session,
        actor=None,
        action=CREATE,
        entity="person_function_title",
        entity_id=row.id,
        new_value={
            "person_id": str(person.id),
            "title": row.title,
            "start_date": start.isoformat(),
            "end_date": None,
            "source": "bootstrap",
        },
        person_id=person.id,
        note="bootstrap",
    )
    return row


async def set_first_owner(
    session: AsyncSession, email: str, title: str
) -> PersonFunctionTitle:
    """Give the person the function that makes them the owner, once."""
    if not await service.chosen(session):
        raise DomainValidationError("Kies eerst een mandaatregeling.")
    key = function_titles.normalise(title)
    person = await session.scalar(
        select(Person).where(func.lower(Person.email) == email.strip().lower())
    )
    if person is None:
        raise DomainValidationError("Er is geen persoon met dit e-mailadres.")
    if not await service.title_may_adopt(session, key):
        raise DomainValidationError(
            "Deze functie mag de mandaatregeling niet vaststellen."
        )
    if await _owner_exists(session):
        raise DomainValidationError("Er is al een eigenaar van de organisatie.")
    return await _establish(session, person, key, clock.today())


async def _main(email: str, title: str) -> int:
    from grip.core.database import async_session

    try:
        async with async_session() as session, session.begin():
            row = await set_first_owner(session, email, title)
    except DomainValidationError as error:
        print(f"Geweigerd: {error}")
        return 1
    print(f"{email} is nu eigenaar van de organisatie als {row.title}.")
    return 0


def main(argv: list[str]) -> int:
    if len(argv) != 2:
        print("Gebruik: python -m grip.mandates.owner <e-mailadres> <functie>")
        return 2
    return asyncio.run(_main(argv[0], argv[1]))


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
