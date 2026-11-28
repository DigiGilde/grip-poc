"""The public key that verified a received acceptance.

Kept with the message in the inbox and with the acceptance, so the JWS still
verifies after the sender rotates its keys.

Revision ID: 0051_verified_with_jwk
Revises: 0050_instance_tasks
Create Date: 2026-11-28

"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "0051_verified_with_jwk"
down_revision: str | None = "0050_instance_tasks"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.add_column(
        "federation_inbox",
        sa.Column("verified_with_jwk", postgresql.JSONB(), nullable=True),
    )
    op.add_column(
        "quote_acceptance",
        sa.Column("verified_with_jwk", postgresql.JSONB(), nullable=True),
    )


def downgrade() -> None:
    op.drop_column("quote_acceptance", "verified_with_jwk")
    op.drop_column("federation_inbox", "verified_with_jwk")
