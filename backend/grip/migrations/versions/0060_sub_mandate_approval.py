"""Approval of a temporary sub-mandate by the giver's manager, and the
sub-mandate as a case of the task engine.

A downgrade drops the approval with its tasks: every temporary sub-mandate
then counts again as it did before this revision.

Revision ID: 0060_sub_mandate_approval
Revises: 0059_rejected_for
Create Date: 2026-11-30

"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "0060_sub_mandate_approval"
down_revision: str | None = "0059_rejected_for"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

_MATCHES = (
    "(case_kind = 'assignment' AND assignment_id IS NOT NULL"
    " AND vacancy_id IS NULL)"
    " OR (case_kind = 'vacancy' AND vacancy_id IS NOT NULL)"
)
_PERSON_COLUMNS = ("approved_by_id", "refused_by_id")


def _constraints(kinds: str, without_case: str) -> None:
    op.drop_constraint(op.f("ck_task_case_kind_valid"), "task", type_="check")
    op.drop_constraint(op.f("ck_task_case_matches_kind"), "task", type_="check")
    op.drop_constraint(op.f("ck_task_case_case_kind_valid"), "task_case", type_="check")
    op.create_check_constraint(
        op.f("ck_task_case_kind_valid"), "task", f"case_kind IN ({kinds})"
    )
    op.create_check_constraint(
        op.f("ck_task_case_matches_kind"),
        "task",
        f"{_MATCHES} OR (case_kind IN ({without_case})"
        " AND assignment_id IS NULL AND vacancy_id IS NULL)",
    )
    op.create_check_constraint(
        op.f("ck_task_case_case_kind_valid"), "task_case", f"case_kind IN ({kinds})"
    )


def upgrade() -> None:
    op.add_column(
        "sub_mandate",
        sa.Column(
            "needs_approval",
            sa.Boolean(),
            server_default=sa.text("false"),
            nullable=False,
        ),
    )
    for column in _PERSON_COLUMNS:
        op.add_column(
            "sub_mandate",
            sa.Column(column, postgresql.UUID(as_uuid=True), nullable=True),
        )
        op.create_foreign_key(
            op.f(f"fk_sub_mandate_{column}_person"),
            "sub_mandate",
            "person",
            [column],
            ["id"],
            ondelete="SET NULL",
        )
        op.create_index(op.f(f"ix_sub_mandate_{column}"), "sub_mandate", [column])
    op.add_column(
        "sub_mandate",
        sa.Column("approved_at", sa.DateTime(timezone=True), nullable=True),
    )
    op.add_column(
        "sub_mandate",
        sa.Column("refused_at", sa.DateTime(timezone=True), nullable=True),
    )
    op.add_column(
        "sub_mandate",
        sa.Column("refusal_reason", sa.String(length=1000), nullable=True),
    )
    _constraints(
        "'assignment', 'vacancy', 'instance', 'purchase_invoice', 'sub_mandate'",
        "'instance', 'purchase_invoice', 'sub_mandate'",
    )


def downgrade() -> None:
    op.execute("DELETE FROM task WHERE case_kind = 'sub_mandate'")
    op.execute("DELETE FROM task_case WHERE case_kind = 'sub_mandate'")
    _constraints(
        "'assignment', 'vacancy', 'instance', 'purchase_invoice'",
        "'instance', 'purchase_invoice'",
    )
    op.drop_column("sub_mandate", "refusal_reason")
    op.drop_column("sub_mandate", "refused_at")
    op.drop_column("sub_mandate", "approved_at")
    for column in reversed(_PERSON_COLUMNS):
        op.drop_index(op.f(f"ix_sub_mandate_{column}"), table_name="sub_mandate")
        op.drop_constraint(
            op.f(f"fk_sub_mandate_{column}_person"), "sub_mandate", type_="foreignkey"
        )
        op.drop_column("sub_mandate", column)
    op.drop_column("sub_mandate", "needs_approval")
