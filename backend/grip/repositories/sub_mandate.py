from __future__ import annotations

from datetime import date
from uuid import UUID

from sqlalchemy import ColumnElement, and_, or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from grip.models.sub_mandate import SubMandate


def _active_on(day: date) -> tuple[ColumnElement[bool], ...]:
    return (
        SubMandate.effective_from <= day,
        or_(SubMandate.withdrawn_on.is_(None), SubMandate.withdrawn_on > day),
        or_(SubMandate.effective_until.is_(None), SubMandate.effective_until >= day),
        or_(
            SubMandate.needs_approval.is_(False),
            and_(SubMandate.approved_at.is_not(None), SubMandate.refused_at.is_(None)),
        ),
    )


class SubMandateRepository:
    def __init__(self, db: AsyncSession) -> None:
        self.db = db

    async def get(self, sub_mandate_id: UUID) -> SubMandate | None:
        return await self.db.get(SubMandate, sub_mandate_id)

    async def add(self, row: SubMandate) -> SubMandate:
        self.db.add(row)
        await self.db.flush()
        return row

    async def active_for_receiver(
        self, receiver_id: UUID, day: date
    ) -> list[SubMandate]:
        result = await self.db.execute(
            select(SubMandate)
            .where(SubMandate.receiver_id == receiver_id, *_active_on(day))
            .order_by(SubMandate.effective_from, SubMandate.id)
        )
        return list(result.scalars())

    async def given_by(self, giver_id: UUID, day: date) -> list[SubMandate]:
        result = await self.db.execute(
            select(SubMandate)
            .where(SubMandate.giver_id == giver_id, *_active_on(day))
            .order_by(SubMandate.effective_from, SubMandate.id)
        )
        return list(result.scalars())

    async def between(self, giver_id: UUID, receiver_id: UUID) -> list[SubMandate]:
        result = await self.db.execute(
            select(SubMandate)
            .where(
                SubMandate.giver_id == giver_id,
                SubMandate.receiver_id == receiver_id,
            )
            .order_by(SubMandate.effective_from, SubMandate.id)
        )
        return list(result.scalars())

    async def awaiting_approval(self, day: date) -> list[SubMandate]:
        """Every sub-mandate that waits on the approval of the giver's manager
        and has not ended by the day."""
        result = await self.db.execute(
            select(SubMandate)
            .where(
                SubMandate.needs_approval.is_(True),
                SubMandate.withdrawn_on.is_(None),
                SubMandate.effective_until >= day,
                SubMandate.approved_at.is_(None),
                SubMandate.refused_at.is_(None),
            )
            .order_by(SubMandate.effective_from, SubMandate.id)
        )
        return list(result.scalars())

    async def not_withdrawn_for_receiver(self, receiver_id: UUID) -> list[SubMandate]:
        result = await self.db.execute(
            select(SubMandate)
            .where(
                SubMandate.receiver_id == receiver_id,
                SubMandate.withdrawn_on.is_(None),
            )
            .order_by(SubMandate.effective_from, SubMandate.id)
        )
        return list(result.scalars())
