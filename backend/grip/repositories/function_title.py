from __future__ import annotations

from datetime import date
from uuid import UUID

from sqlalchemy import or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from grip.models.function_title import PersonFunctionTitle
from grip.models.person import Person


class FunctionTitleRepository:
    def __init__(self, db: AsyncSession) -> None:
        self.db = db

    async def get(self, title_id: UUID) -> PersonFunctionTitle | None:
        return await self.db.get(PersonFunctionTitle, title_id)

    async def add(self, row: PersonFunctionTitle) -> PersonFunctionTitle:
        self.db.add(row)
        await self.db.flush()
        return row

    async def held_on(self, person_id: UUID, day: date) -> PersonFunctionTitle | None:
        result = await self.db.execute(
            select(PersonFunctionTitle)
            .where(
                PersonFunctionTitle.person_id == person_id,
                PersonFunctionTitle.start_date <= day,
                or_(
                    PersonFunctionTitle.end_date.is_(None),
                    PersonFunctionTitle.end_date >= day,
                ),
            )
            .order_by(PersonFunctionTitle.start_date.desc())
            .limit(1)
        )
        return result.scalar_one_or_none()

    async def history(self, person_id: UUID) -> list[PersonFunctionTitle]:
        result = await self.db.execute(
            select(PersonFunctionTitle)
            .where(PersonFunctionTitle.person_id == person_id)
            .order_by(PersonFunctionTitle.start_date.desc(), PersonFunctionTitle.id)
        )
        return list(result.scalars())

    async def overlapping(
        self,
        person_id: UUID,
        start_date: date,
        end_date: date | None,
        *,
        except_id: UUID | None = None,
    ) -> bool:
        """Whether a period of the person overlaps [start_date, end_date]."""
        query = select(PersonFunctionTitle.id).where(
            PersonFunctionTitle.person_id == person_id,
            or_(
                PersonFunctionTitle.end_date.is_(None),
                PersonFunctionTitle.end_date >= start_date,
            ),
        )
        if end_date is not None:
            query = query.where(PersonFunctionTitle.start_date <= end_date)
        if except_id is not None:
            query = query.where(PersonFunctionTitle.id != except_id)
        return (await self.db.execute(query.limit(1))).first() is not None

    async def titles_held_from(self, day: date) -> list[str]:
        """The titles of active persons held on the day or starting later."""
        result = await self.db.execute(
            select(PersonFunctionTitle.title)
            .join(Person, Person.id == PersonFunctionTitle.person_id)
            .where(
                Person.is_active.is_(True),
                or_(
                    PersonFunctionTitle.end_date.is_(None),
                    PersonFunctionTitle.end_date >= day,
                ),
            )
            .distinct()
        )
        return list(result.scalars())

    async def titles_held_on(self, day: date) -> list[str]:
        """The titles active persons hold on the day, each once."""
        result = await self.db.execute(
            select(PersonFunctionTitle.title)
            .join(Person, Person.id == PersonFunctionTitle.person_id)
            .where(
                Person.is_active.is_(True),
                PersonFunctionTitle.start_date <= day,
                or_(
                    PersonFunctionTitle.end_date.is_(None),
                    PersonFunctionTitle.end_date >= day,
                ),
            )
            .distinct()
            .order_by(PersonFunctionTitle.title)
        )
        return list(result.scalars())

    async def holders_of(self, title: str, day: date) -> list[UUID]:
        """The active persons who hold the title on the day, case and spacing
        ignored, the longest holder first."""
        result = await self.db.execute(
            select(PersonFunctionTitle.person_id, PersonFunctionTitle.title)
            .join(Person, Person.id == PersonFunctionTitle.person_id)
            .where(
                Person.is_active.is_(True),
                PersonFunctionTitle.start_date <= day,
                or_(
                    PersonFunctionTitle.end_date.is_(None),
                    PersonFunctionTitle.end_date >= day,
                ),
            )
            .order_by(PersonFunctionTitle.start_date, PersonFunctionTitle.person_id)
        )
        key = " ".join(title.split()).lower()
        return [
            person_id
            for person_id, held in result.all()
            if " ".join(held.split()).lower() == key
        ]

    async def holders_on(self, day: date) -> list[UUID]:
        """The active persons who hold a title on the day."""
        result = await self.db.execute(
            select(PersonFunctionTitle.person_id)
            .join(Person, Person.id == PersonFunctionTitle.person_id)
            .where(
                Person.is_active.is_(True),
                PersonFunctionTitle.start_date <= day,
                or_(
                    PersonFunctionTitle.end_date.is_(None),
                    PersonFunctionTitle.end_date >= day,
                ),
            )
            .distinct()
        )
        return list(result.scalars())
