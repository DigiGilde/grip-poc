import uuid
from datetime import date, datetime

from sqlalchemy import (
    BigInteger,
    Boolean,
    Date,
    DateTime,
    ForeignKey,
    String,
    func,
    text,
)
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column

from grip.core.database import Base


class SubMandate(Base):
    """A sub-mandate one person gave another, until it is withdrawn."""

    __tablename__ = "sub_mandate"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4,
        server_default=text("gen_random_uuid()"),
    )
    giver_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("person.id", ondelete="CASCADE"), index=True
    )
    giver_function: Mapped[str] = mapped_column(String(200))
    receiver_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("person.id", ondelete="CASCADE"), index=True
    )
    receiver_function: Mapped[str] = mapped_column(String(200))
    organisation_part: Mapped[str] = mapped_column(String(200))
    maximum_cents: Mapped[int | None] = mapped_column(BigInteger, nullable=True)
    may_pass_on: Mapped[bool] = mapped_column(Boolean, default=False)
    effective_from: Mapped[date] = mapped_column(Date)
    # The last day the sub-mandate counts.
    effective_until: Mapped[date | None] = mapped_column(Date, nullable=True)
    # Typed text: kept in the row only, never in a fact.
    decision_reference: Mapped[str] = mapped_column(String(500))
    consent_function: Mapped[str | None] = mapped_column(String(200), nullable=True)
    consent_on: Mapped[date | None] = mapped_column(Date, nullable=True)
    consent_reference: Mapped[str | None] = mapped_column(String(500), nullable=True)
    # NULL means recorded by the system.
    recorded_by_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("person.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )
    recorded_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )
    # The first day the sub-mandate no longer counts.
    withdrawn_on: Mapped[date | None] = mapped_column(Date, nullable=True)
    withdrawn_by_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("person.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )
    withdrawn_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    # A temporary sub-mandate whose giver had a manager when it was given
    # counts only once that manager approved it (owner, 30 November 2026).
    # Kept as given: a later change of manager does not change it.
    needs_approval: Mapped[bool] = mapped_column(
        Boolean, default=False, server_default=text("false")
    )
    approved_by_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("person.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )
    approved_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    refused_by_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("person.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )
    refused_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    # Typed text: kept in the row only, never in a fact.
    refusal_reason: Mapped[str | None] = mapped_column(String(1000), nullable=True)
