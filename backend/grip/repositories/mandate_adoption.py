from __future__ import annotations

from datetime import date

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from grip.models.mandate_adoption import MandateAdoption


class MandateAdoptionRepository:
    def __init__(self, db: AsyncSession) -> None:
        self.db = db

    async def add(self, row: MandateAdoption) -> MandateAdoption:
        self.db.add(row)
        await self.db.flush()
        return row

    async def latest_effective(
        self, regulation_id: str, day: date
    ) -> MandateAdoption | None:
        result = await self.db.execute(
            select(MandateAdoption)
            .where(
                MandateAdoption.regulation_id == regulation_id,
                MandateAdoption.effective_from <= day,
            )
            .order_by(
                MandateAdoption.effective_from.desc(),
                MandateAdoption.adopted_at.desc(),
                MandateAdoption.id,
            )
            .limit(1)
        )
        return result.scalar_one_or_none()

    async def history(self, regulation_id: str) -> list[MandateAdoption]:
        result = await self.db.execute(
            select(MandateAdoption)
            .where(MandateAdoption.regulation_id == regulation_id)
            .order_by(MandateAdoption.effective_from.desc(), MandateAdoption.id)
        )
        return list(result.scalars())

    async def any(self) -> bool:
        result = await self.db.execute(select(MandateAdoption.id).limit(1))
        return result.first() is not None
