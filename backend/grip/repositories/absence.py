from __future__ import annotations

from datetime import date
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from grip.models.absence import Absence


class AbsenceRepository:
    def __init__(self, db: AsyncSession) -> None:
        self.db = db

    async def get(self, absence_id: UUID) -> Absence | None:
        return await self.db.get(Absence, absence_id)

    async def add(self, row: Absence) -> Absence:
        self.db.add(row)
        await self.db.flush()
        return row

    async def of_person(self, person_id: UUID) -> list[Absence]:
        result = await self.db.execute(
            select(Absence)
            .where(Absence.person_id == person_id)
            .order_by(Absence.starts_on.desc(), Absence.id)
        )
        return list(result.scalars())

    async def overlapping(
        self,
        person_id: UUID,
        starts_on: date,
        ends_on: date,
        *,
        except_id: UUID | None,
    ) -> Absence | None:
        """A not cancelled absence of the person that shares a day with the period."""
        query = select(Absence).where(
            Absence.person_id == person_id,
            Absence.cancelled.is_(False),
            Absence.starts_on <= ends_on,
            Absence.ends_on >= starts_on,
        )
        if except_id is not None:
            query = query.where(Absence.id != except_id)
        return (await self.db.execute(query.limit(1))).scalars().first()

    async def on_day(self, person_id: UUID, day: date) -> Absence | None:
        return await self.overlapping(person_id, day, day, except_id=None)

    async def away_on(self, day: date) -> list[UUID]:
        """The persons with a not cancelled absence on the day."""
        result = await self.db.execute(
            select(Absence.person_id)
            .where(
                Absence.cancelled.is_(False),
                Absence.starts_on <= day,
                Absence.ends_on >= day,
            )
            .order_by(Absence.starts_on, Absence.id)
        )
        return list(result.scalars())

    async def covered_by(self, substitute_id: UUID, day: date) -> list[Absence]:
        result = await self.db.execute(
            select(Absence)
            .where(
                Absence.substitute_id == substitute_id,
                Absence.cancelled.is_(False),
                Absence.starts_on <= day,
                Absence.ends_on >= day,
            )
            .order_by(Absence.starts_on, Absence.id)
        )
        return list(result.scalars())
