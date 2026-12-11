import uuid
from datetime import date, datetime
from typing import Any

from sqlalchemy import (
    BigInteger,
    CheckConstraint,
    Date,
    DateTime,
    ForeignKey,
    String,
    func,
)
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column

from grip.core.database import Base
from grip.models._columns import Versioned, uuid_pk

OBLIGATION_KINDS = ("ict", "overig")
INVOICE_STATUSES = ("awaiting", "approved", "rejected", "paid", "withdrawn", "replaced")
FOLLOW_UPS = ("administratie", "colleague", "self")


def _in(column: str, values: tuple[str, ...]) -> str:
    quoted = ", ".join(f"'{value}'" for value in values)
    return f"{column} IN ({quoted})"


def _person() -> Mapped[uuid.UUID | None]:
    return mapped_column(
        UUID(as_uuid=True),
        ForeignKey("person.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )


def _moment() -> Mapped[datetime | None]:
    return mapped_column(DateTime(timezone=True), nullable=True)


class PurchaseInvoice(Versioned, Base):
    """An invoice received on a cost item, on its way to approval and payment."""

    __tablename__ = "purchase_invoice"
    __table_args__ = (
        CheckConstraint("amount_cents > 0", name="amount_positive"),
        CheckConstraint(_in("obligation_kind", OBLIGATION_KINDS), name="kind_valid"),
        CheckConstraint(_in("status", INVOICE_STATUSES), name="status_valid"),
        CheckConstraint(
            "follow_up IS NULL OR " + _in("follow_up", FOLLOW_UPS),
            name="follow_up_valid",
        ),
    )

    id: Mapped[uuid.UUID] = uuid_pk()
    cost_item_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("cost_item.id", ondelete="CASCADE"),
        index=True,
    )
    supplier: Mapped[str] = mapped_column(String(200))
    invoice_number: Mapped[str] = mapped_column(String(100))
    invoice_date: Mapped[date] = mapped_column(Date)
    amount_cents: Mapped[int] = mapped_column(BigInteger)
    obligation_kind: Mapped[str] = mapped_column(String(10))
    status: Mapped[str] = mapped_column(String(20))
    recorded_by_id: Mapped[uuid.UUID | None] = _person()
    recorded_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )
    performance_by_id: Mapped[uuid.UUID | None] = _person()
    performance_at: Mapped[datetime | None] = _moment()
    approved_by_id: Mapped[uuid.UUID | None] = _person()
    approved_at: Mapped[datetime | None] = _moment()
    approval_proof: Mapped[dict[str, Any] | None] = mapped_column(JSONB, nullable=True)
    approval_requested_at: Mapped[datetime | None] = _moment()
    first_approver_id: Mapped[uuid.UUID | None] = _person()
    rejected_by_id: Mapped[uuid.UUID | None] = _person()
    # Whose place in the line the rejection took: a stand-in's absent person.
    rejected_for_id: Mapped[uuid.UUID | None] = _person()
    rejected_at: Mapped[datetime | None] = _moment()
    rejection_reason: Mapped[str | None] = mapped_column(String(1000), nullable=True)
    follow_up: Mapped[str | None] = mapped_column(String(20), nullable=True)
    follow_up_person_id: Mapped[uuid.UUID | None] = _person()
    overruled_by_id: Mapped[uuid.UUID | None] = _person()
    overruled_at: Mapped[datetime | None] = _moment()
    overrule_reason: Mapped[str | None] = mapped_column(String(2000), nullable=True)
    replaces_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("purchase_invoice.id"),
        nullable=True,
        unique=True,
    )
    withdrawn_by_id: Mapped[uuid.UUID | None] = _person()
    withdrawn_at: Mapped[datetime | None] = _moment()
    withdrawal_reason: Mapped[str | None] = mapped_column(String(1000), nullable=True)
    paid_on: Mapped[date | None] = mapped_column(Date, nullable=True)
    paid_by_id: Mapped[uuid.UUID | None] = _person()
