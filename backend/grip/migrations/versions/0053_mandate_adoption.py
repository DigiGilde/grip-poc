"""The adoption of a mandate regulation by the instance.

Revision ID: 0053_mandate_adoption
Revises: 0052_function_titles
Create Date: 2026-11-28

"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "0053_mandate_adoption"
down_revision: str | None = "0052_function_titles"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "mandate_adoption",
        sa.Column(
            "id",
            postgresql.UUID(as_uuid=True),
            server_default=sa.text("gen_random_uuid()"),
            nullable=False,
        ),
        sa.Column("regulation_id", sa.String(length=200), nullable=False),
        sa.Column("version", sa.Date(), nullable=False),
        sa.Column("regulation_sha256", sa.String(length=64), nullable=False),
        sa.Column("effective_from", sa.Date(), nullable=False),
        sa.Column("function_title", sa.String(length=200), nullable=False),
        sa.Column("adopted_by_id", postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column(
            "adopted_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.ForeignKeyConstraint(
            ["adopted_by_id"],
            ["person.id"],
            name=op.f("fk_mandate_adoption_adopted_by_id_person"),
            ondelete="SET NULL",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_mandate_adoption")),
    )
    op.create_index(
        op.f("ix_mandate_adoption_regulation_id"),
        "mandate_adoption",
        ["regulation_id"],
        unique=False,
    )
    op.create_index(
        op.f("ix_mandate_adoption_adopted_by_id"),
        "mandate_adoption",
        ["adopted_by_id"],
        unique=False,
    )


def downgrade() -> None:
    op.drop_index(
        op.f("ix_mandate_adoption_adopted_by_id"), table_name="mandate_adoption"
    )
    op.drop_index(
        op.f("ix_mandate_adoption_regulation_id"), table_name="mandate_adoption"
    )
    op.drop_table("mandate_adoption")
