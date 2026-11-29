import uuid
from datetime import date, datetime

from sqlalchemy import Date, DateTime, ForeignKey, String, func, text
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column

from grip.core.database import Base


class MandateAdoption(Base):
    """A version of a mandate regulation that the instance adopted."""

    __tablename__ = "mandate_adoption"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4,
        server_default=text("gen_random_uuid()"),
    )
    regulation_id: Mapped[str] = mapped_column(String(200), index=True)
    version: Mapped[date] = mapped_column(Date)
    regulation_sha256: Mapped[str] = mapped_column(String(64))
    effective_from: Mapped[date] = mapped_column(Date)
    function_title: Mapped[str] = mapped_column(String(200))
    adopted_by_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("person.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )
    adopted_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )
