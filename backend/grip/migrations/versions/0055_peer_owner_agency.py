"""Peer roles owner and agency, and the continuity function of a peer.

Revision ID: 0055_peer_owner_agency
Revises: 0054_instance_uri_normal
Create Date: 2026-11-29

"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0055_peer_owner_agency"
down_revision: str | None = "0054_instance_uri_normal"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

ROLES = ("counterpart", "parent", "child", "corpus")
NEW_ROLES = ("owner", "agency")


def _role_check(roles: tuple[str, ...]) -> None:
    listed = ", ".join(f"'{role}'" for role in roles)
    op.drop_constraint(op.f("ck_peer_role_valid"), "peer", type_="check")
    op.create_check_constraint(
        op.f("ck_peer_role_valid"), "peer", f"role IN ({listed})"
    )


def upgrade() -> None:
    _role_check(ROLES + NEW_ROLES)
    op.add_column(
        "peer",
        sa.Column(
            "continuity_function",
            sa.String(length=300),
            server_default="",
            nullable=False,
        ),
    )


def downgrade() -> None:
    op.drop_column("peer", "continuity_function")
    # A peer with a new role has no place in the old list.
    op.execute(
        "UPDATE peer SET role = 'counterpart' "
        f"WHERE role IN ({', '.join(repr(role) for role in NEW_ROLES)})"
    )
    _role_check(ROLES)
