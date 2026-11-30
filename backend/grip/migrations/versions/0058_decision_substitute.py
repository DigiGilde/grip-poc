"""Who a vacancy decision was taken for, when a substitute took it.

Revision ID: 0058_decision_substitute
Revises: 0057_purchase_invoice
Create Date: 2026-11-30

"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "0058_decision_substitute"
down_revision: str | None = "0057_purchase_invoice"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.add_column(
        "vacancy_decision",
        sa.Column("substitutes_for_id", postgresql.UUID(as_uuid=True), nullable=True),
    )
    op.create_foreign_key(
        op.f("fk_vacancy_decision_substitutes_for_id_person"),
        "vacancy_decision",
        "person",
        ["substitutes_for_id"],
        ["id"],
        ondelete="SET NULL",
    )


def downgrade() -> None:
    op.drop_constraint(
        op.f("fk_vacancy_decision_substitutes_for_id_person"),
        "vacancy_decision",
        type_="foreignkey",
    )
    op.drop_column("vacancy_decision", "substitutes_for_id")
