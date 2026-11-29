"""A quoted assignment whose client changed afterwards.

``update_assignment`` refuses that since the parties are fixed from the quote
on. Data from before can still hold it, so a test that needs it writes the
same fact the service wrote then.
"""

from __future__ import annotations

from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from grip.chronicle.writer import changes_of, establish
from grip.models.assignment import Assignment


async def change_client_after_the_quote(
    session: AsyncSession, assignment_id: UUID, client_organisation_id: UUID | None
) -> None:
    await establish(
        session,
        "assignment_changed",
        assignment_id=assignment_id,
        actor=None,
        fields={
            "assignment_id": assignment_id,
            "changes": changes_of(
                Assignment, client_organisation_id=client_organisation_id
            ),
            "moved_lines": [],
        },
    )
