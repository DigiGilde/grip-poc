from __future__ import annotations

from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from grip.models.purchase_invoice import PurchaseInvoice


class PurchaseInvoiceRepository:
    def __init__(self, db: AsyncSession) -> None:
        self.db = db

    async def get(self, invoice_id: UUID) -> PurchaseInvoice | None:
        return await self.db.get(PurchaseInvoice, invoice_id)

    async def add(self, row: PurchaseInvoice) -> PurchaseInvoice:
        self.db.add(row)
        await self.db.flush()
        return row
