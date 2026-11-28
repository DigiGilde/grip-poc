"""The right HR and the function title a person holds in the organisation.

Revision ID: 0052_function_titles
Revises: 0051_verified_with_jwk
Create Date: 2026-11-28

"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "0052_function_titles"
down_revision: str | None = "0051_verified_with_jwk"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

# Kept literal: a migration must not change when the application code does.
_ROLE_ID = "hr"
_ROLE_LABEL = "HR"
_ROLE_DESCRIPTION = "Legt vast welke functie iemand in de organisatie heeft."


def upgrade() -> None:
    op.create_table(
        "person_function_title",
        sa.Column(
            "id",
            postgresql.UUID(as_uuid=True),
            server_default=sa.text("gen_random_uuid()"),
            nullable=False,
        ),
        sa.Column("person_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("title", sa.String(length=200), nullable=False),
        sa.Column("start_date", sa.Date(), nullable=False),
        sa.Column("end_date", sa.Date(), nullable=True),
        sa.Column("recorded_by_id", postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.CheckConstraint(
            "end_date IS NULL OR end_date >= start_date",
            name=op.f("ck_person_function_title_period_valid"),
        ),
        sa.ForeignKeyConstraint(
            ["person_id"],
            ["person.id"],
            name=op.f("fk_person_function_title_person_id_person"),
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["recorded_by_id"],
            ["person.id"],
            name=op.f("fk_person_function_title_recorded_by_id_person"),
            ondelete="SET NULL",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_person_function_title")),
    )
    op.create_index(
        op.f("ix_person_function_title_person_id"),
        "person_function_title",
        ["person_id"],
        unique=False,
    )
    op.create_index(
        op.f("ix_person_function_title_recorded_by_id"),
        "person_function_title",
        ["recorded_by_id"],
        unique=False,
    )

    op.execute(
        sa.text(
            "INSERT INTO role (id, label, description) VALUES (:id, :label, :text) "
            "ON CONFLICT (id) DO NOTHING"
        ).bindparams(id=_ROLE_ID, label=_ROLE_LABEL, text=_ROLE_DESCRIPTION)
    )


def downgrade() -> None:
    op.execute(
        sa.text("DELETE FROM person_role WHERE role_id = :id").bindparams(id=_ROLE_ID)
    )
    op.execute(sa.text("DELETE FROM role WHERE id = :id").bindparams(id=_ROLE_ID))
    op.drop_index(
        op.f("ix_person_function_title_recorded_by_id"),
        table_name="person_function_title",
    )
    op.drop_index(
        op.f("ix_person_function_title_person_id"), table_name="person_function_title"
    )
    op.drop_table("person_function_title")
