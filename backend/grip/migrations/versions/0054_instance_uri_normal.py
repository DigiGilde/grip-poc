"""The instance URI of an organisation is stored trimmed, without a final slash.

So the unique constraint on it also holds for ``https://x/`` next to
``https://x``. Two rows that only differ in that way make the upgrade fail:
which of the two is the organisation is for a person to decide.

Revision ID: 0054_instance_uri_normal
Revises: 0053_mandate_adoption
Create Date: 2026-11-29

"""

from collections.abc import Sequence

from alembic import op

revision: str = "0054_instance_uri_normal"
down_revision: str | None = "0053_mandate_adoption"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.execute(
        "UPDATE organisation "
        "SET instance_uri = NULLIF("
        "regexp_replace(instance_uri, '^[[:space:]]+|[[:space:]/]+$', '', 'g'), '') "
        "WHERE instance_uri IS NOT NULL"
    )
    op.create_check_constraint(
        op.f("ck_organisation_instance_uri_normal"),
        "organisation",
        "instance_uri = rtrim(btrim(instance_uri), '/')",
    )


def downgrade() -> None:
    op.drop_constraint(
        op.f("ck_organisation_instance_uri_normal"), "organisation", type_="check"
    )
