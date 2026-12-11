"""Purchase invoices, absence and the function administratie.

A downgrade with data keeps the actual lines that came from invoices, as
manual lines, and leaves the stored documents of owner kind purchase_invoice
without their invoice.

Revision ID: 0057_purchase_invoice
Revises: 0055_peer_owner_agency
Create Date: 2026-11-29

"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "0057_purchase_invoice"
down_revision: str | None = "0055_peer_owner_agency"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

# Kept literal: a migration must not change when the application code does.
_ROLE_ID = "administratie"
_ROLE_LABEL = "Administratie"
_ROLE_DESCRIPTION = "Voert inkoopfacturen op en zet ze betaald."

_MATCHES = (
    "(case_kind = 'assignment' AND assignment_id IS NOT NULL"
    " AND vacancy_id IS NULL)"
    " OR (case_kind = 'vacancy' AND vacancy_id IS NOT NULL)"
)
_PERSON_COLUMNS = (
    "recorded_by_id",
    "performance_by_id",
    "approved_by_id",
    "first_approver_id",
    "rejected_by_id",
    "follow_up_person_id",
    "overruled_by_id",
    "withdrawn_by_id",
    "paid_by_id",
)


def _constraints(kinds: str, matches: str) -> None:
    op.drop_constraint(op.f("ck_task_case_kind_valid"), "task", type_="check")
    op.drop_constraint(op.f("ck_task_case_matches_kind"), "task", type_="check")
    op.drop_constraint(op.f("ck_task_case_case_kind_valid"), "task_case", type_="check")
    op.create_check_constraint(
        op.f("ck_task_case_kind_valid"), "task", f"case_kind IN ({kinds})"
    )
    op.create_check_constraint(op.f("ck_task_case_matches_kind"), "task", matches)
    op.create_check_constraint(
        op.f("ck_task_case_case_kind_valid"), "task_case", f"case_kind IN ({kinds})"
    )


def _moment(name: str) -> sa.Column:
    return sa.Column(name, sa.DateTime(timezone=True), nullable=True)


def upgrade() -> None:
    op.create_table(
        "purchase_invoice",
        sa.Column(
            "id",
            postgresql.UUID(as_uuid=True),
            server_default=sa.text("gen_random_uuid()"),
            nullable=False,
        ),
        sa.Column("cost_item_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("supplier", sa.String(length=200), nullable=False),
        sa.Column("invoice_number", sa.String(length=100), nullable=False),
        sa.Column("invoice_date", sa.Date(), nullable=False),
        sa.Column("amount_cents", sa.BigInteger(), nullable=False),
        sa.Column("obligation_kind", sa.String(length=10), nullable=False),
        sa.Column("status", sa.String(length=20), nullable=False),
        sa.Column("recorded_by_id", postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column(
            "recorded_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.Column("performance_by_id", postgresql.UUID(as_uuid=True), nullable=True),
        _moment("performance_at"),
        sa.Column("approved_by_id", postgresql.UUID(as_uuid=True), nullable=True),
        _moment("approved_at"),
        sa.Column(
            "approval_proof", postgresql.JSONB(astext_type=sa.Text()), nullable=True
        ),
        _moment("approval_requested_at"),
        sa.Column("first_approver_id", postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column("rejected_by_id", postgresql.UUID(as_uuid=True), nullable=True),
        _moment("rejected_at"),
        sa.Column("rejection_reason", sa.String(length=1000), nullable=True),
        sa.Column("follow_up", sa.String(length=20), nullable=True),
        sa.Column("follow_up_person_id", postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column("overruled_by_id", postgresql.UUID(as_uuid=True), nullable=True),
        _moment("overruled_at"),
        sa.Column("overrule_reason", sa.String(length=2000), nullable=True),
        sa.Column("replaces_id", postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column("withdrawn_by_id", postgresql.UUID(as_uuid=True), nullable=True),
        _moment("withdrawn_at"),
        sa.Column("withdrawal_reason", sa.String(length=1000), nullable=True),
        sa.Column("paid_on", sa.Date(), nullable=True),
        sa.Column("paid_by_id", postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column("version", sa.Integer(), server_default=sa.text("1"), nullable=False),
        sa.CheckConstraint(
            "amount_cents > 0", name=op.f("ck_purchase_invoice_amount_positive")
        ),
        sa.CheckConstraint(
            "obligation_kind IN ('ict', 'overig')",
            name=op.f("ck_purchase_invoice_kind_valid"),
        ),
        sa.CheckConstraint(
            "status IN ('awaiting', 'approved', 'rejected', 'paid', 'withdrawn',"
            " 'replaced')",
            name=op.f("ck_purchase_invoice_status_valid"),
        ),
        sa.CheckConstraint(
            "follow_up IS NULL OR follow_up IN ('administratie', 'colleague', 'self')",
            name=op.f("ck_purchase_invoice_follow_up_valid"),
        ),
        sa.ForeignKeyConstraint(
            ["cost_item_id"],
            ["cost_item.id"],
            name=op.f("fk_purchase_invoice_cost_item_id_cost_item"),
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["replaces_id"],
            ["purchase_invoice.id"],
            name=op.f("fk_purchase_invoice_replaces_id_purchase_invoice"),
        ),
        *[
            sa.ForeignKeyConstraint(
                [column],
                ["person.id"],
                name=op.f(f"fk_purchase_invoice_{column}_person"),
                ondelete="SET NULL",
            )
            for column in _PERSON_COLUMNS
        ],
        sa.PrimaryKeyConstraint("id", name=op.f("pk_purchase_invoice")),
        sa.UniqueConstraint(
            "replaces_id", name=op.f("uq_purchase_invoice_replaces_id")
        ),
    )
    op.create_index(
        op.f("ix_purchase_invoice_cost_item_id"), "purchase_invoice", ["cost_item_id"]
    )
    for column in _PERSON_COLUMNS:
        op.create_index(
            op.f(f"ix_purchase_invoice_{column}"), "purchase_invoice", [column]
        )

    op.create_table(
        "absence",
        sa.Column(
            "id",
            postgresql.UUID(as_uuid=True),
            server_default=sa.text("gen_random_uuid()"),
            nullable=False,
        ),
        sa.Column("person_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("starts_on", sa.Date(), nullable=False),
        sa.Column("ends_on", sa.Date(), nullable=False),
        sa.Column("substitute_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column(
            "cancelled", sa.Boolean(), server_default=sa.text("false"), nullable=False
        ),
        sa.Column("recorded_by_id", postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column(
            "recorded_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.Column("version", sa.Integer(), server_default=sa.text("1"), nullable=False),
        sa.CheckConstraint(
            "ends_on >= starts_on", name=op.f("ck_absence_period_valid")
        ),
        sa.ForeignKeyConstraint(
            ["person_id"],
            ["person.id"],
            name=op.f("fk_absence_person_id_person"),
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["substitute_id"],
            ["person.id"],
            name=op.f("fk_absence_substitute_id_person"),
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["recorded_by_id"],
            ["person.id"],
            name=op.f("fk_absence_recorded_by_id_person"),
            ondelete="SET NULL",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_absence")),
    )
    for column in ("person_id", "substitute_id", "recorded_by_id"):
        op.create_index(op.f(f"ix_absence_{column}"), "absence", [column])

    op.add_column(
        "cost_item",
        sa.Column("responsible_id", postgresql.UUID(as_uuid=True), nullable=True),
    )
    op.create_foreign_key(
        op.f("fk_cost_item_responsible_id_person"),
        "cost_item",
        "person",
        ["responsible_id"],
        ["id"],
        ondelete="SET NULL",
    )
    op.create_index(
        op.f("ix_cost_item_responsible_id"), "cost_item", ["responsible_id"]
    )

    op.add_column(
        "invoice_line",
        sa.Column("purchase_invoice_id", postgresql.UUID(as_uuid=True), nullable=True),
    )
    op.create_foreign_key(
        op.f("fk_invoice_line_purchase_invoice_id_purchase_invoice"),
        "invoice_line",
        "purchase_invoice",
        ["purchase_invoice_id"],
        ["id"],
        ondelete="CASCADE",
    )
    op.create_unique_constraint(
        op.f("uq_invoice_line_purchase_invoice_id"),
        "invoice_line",
        ["purchase_invoice_id"],
    )

    op.add_column("sub_mandate", sa.Column("effective_until", sa.Date(), nullable=True))

    _constraints(
        "'assignment', 'vacancy', 'instance', 'purchase_invoice'",
        f"{_MATCHES} OR (case_kind IN ('instance', 'purchase_invoice')"
        " AND assignment_id IS NULL AND vacancy_id IS NULL)",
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

    op.execute("DELETE FROM task WHERE case_kind = 'purchase_invoice'")
    op.execute("DELETE FROM task_case WHERE case_kind = 'purchase_invoice'")
    _constraints(
        "'assignment', 'vacancy', 'instance'",
        f"{_MATCHES} OR (case_kind = 'instance' AND assignment_id IS NULL"
        " AND vacancy_id IS NULL)",
    )

    op.drop_column("sub_mandate", "effective_until")

    op.drop_constraint(
        op.f("uq_invoice_line_purchase_invoice_id"), "invoice_line", type_="unique"
    )
    op.drop_constraint(
        op.f("fk_invoice_line_purchase_invoice_id_purchase_invoice"),
        "invoice_line",
        type_="foreignkey",
    )
    op.drop_column("invoice_line", "purchase_invoice_id")

    op.drop_index(op.f("ix_cost_item_responsible_id"), table_name="cost_item")
    op.drop_constraint(
        op.f("fk_cost_item_responsible_id_person"), "cost_item", type_="foreignkey"
    )
    op.drop_column("cost_item", "responsible_id")

    op.drop_table("absence")
    op.drop_table("purchase_invoice")
