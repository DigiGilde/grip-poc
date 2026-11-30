"""Who took a vacancy decision as substitute, and for whom.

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

_COLUMNS = ("decided_by_id", "substitutes_for_id")


def upgrade() -> None:
    for column in _COLUMNS:
        op.add_column(
            "vacancy_decision",
            sa.Column(column, postgresql.UUID(as_uuid=True), nullable=True),
        )
        op.create_foreign_key(
            op.f(f"fk_vacancy_decision_{column}_person"),
            "vacancy_decision",
            "person",
            [column],
            ["id"],
            ondelete="SET NULL",
        )


def downgrade() -> None:
    for column in reversed(_COLUMNS):
        op.drop_constraint(
            op.f(f"fk_vacancy_decision_{column}_person"),
            "vacancy_decision",
            type_="foreignkey",
        )
        op.drop_column("vacancy_decision", column)
