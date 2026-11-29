"""Sub-mandates one person gives another.

Revision ID: 0056_sub_mandate
Revises: 0054_instance_uri_normal
Create Date: 2026-11-29

"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "0056_sub_mandate"
down_revision: str | None = "0054_instance_uri_normal"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

_INDEXED = ("giver_id", "receiver_id", "recorded_by_id", "withdrawn_by_id")


def _person_fk(column: str, ondelete: str) -> sa.ForeignKeyConstraint:
    return sa.ForeignKeyConstraint(
        [column],
        ["person.id"],
        name=op.f(f"fk_sub_mandate_{column}_person"),
        ondelete=ondelete,
    )


def upgrade() -> None:
    op.create_table(
        "sub_mandate",
        sa.Column(
            "id",
            postgresql.UUID(as_uuid=True),
            server_default=sa.text("gen_random_uuid()"),
            nullable=False,
        ),
        sa.Column("giver_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("giver_function", sa.String(length=200), nullable=False),
        sa.Column("receiver_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("receiver_function", sa.String(length=200), nullable=False),
        sa.Column("organisation_part", sa.String(length=200), nullable=False),
        sa.Column("maximum_cents", sa.BigInteger(), nullable=True),
        sa.Column("may_pass_on", sa.Boolean(), nullable=False),
        sa.Column("effective_from", sa.Date(), nullable=False),
        sa.Column("decision_reference", sa.String(length=500), nullable=False),
        sa.Column("consent_function", sa.String(length=200), nullable=True),
        sa.Column("consent_on", sa.Date(), nullable=True),
        sa.Column("consent_reference", sa.String(length=500), nullable=True),
        sa.Column("recorded_by_id", postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column(
            "recorded_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.Column("withdrawn_on", sa.Date(), nullable=True),
        sa.Column("withdrawn_by_id", postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column("withdrawn_at", sa.DateTime(timezone=True), nullable=True),
        _person_fk("giver_id", "CASCADE"),
        _person_fk("receiver_id", "CASCADE"),
        _person_fk("recorded_by_id", "SET NULL"),
        _person_fk("withdrawn_by_id", "SET NULL"),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_sub_mandate")),
    )
    for column in _INDEXED:
        op.create_index(
            op.f(f"ix_sub_mandate_{column}"), "sub_mandate", [column], unique=False
        )


def downgrade() -> None:
    for column in reversed(_INDEXED):
        op.drop_index(op.f(f"ix_sub_mandate_{column}"), table_name="sub_mandate")
    op.drop_table("sub_mandate")
