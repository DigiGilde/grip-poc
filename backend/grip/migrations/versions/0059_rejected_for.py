"""For whom a purchase invoice was rejected: the absent person a stand-in
acted for, or the rejector himself. Empty on a rejection from before this
revision, which reads as the rejector.

Revision ID: 0059_rejected_for
Revises: 0058_decision_substitute
Create Date: 2026-11-30

"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "0059_rejected_for"
down_revision: str | None = "0058_decision_substitute"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.add_column(
        "purchase_invoice",
        sa.Column("rejected_for_id", postgresql.UUID(as_uuid=True), nullable=True),
    )
    op.create_foreign_key(
        op.f("fk_purchase_invoice_rejected_for_id_person"),
        "purchase_invoice",
        "person",
        ["rejected_for_id"],
        ["id"],
        ondelete="SET NULL",
    )
    op.create_index(
        op.f("ix_purchase_invoice_rejected_for_id"),
        "purchase_invoice",
        ["rejected_for_id"],
    )


def downgrade() -> None:
    op.drop_index(
        op.f("ix_purchase_invoice_rejected_for_id"), table_name="purchase_invoice"
    )
    op.drop_constraint(
        op.f("fk_purchase_invoice_rejected_for_id_person"),
        "purchase_invoice",
        type_="foreignkey",
    )
    op.drop_column("purchase_invoice", "rejected_for_id")
