"""The parent's side of the hand-over: reading the assignments of its children.

Every child is asked at the same time, each within its own time limit, so a
child that does not answer holds up nothing but its own reading. Nothing a
child answers is kept (ADR 0053): it is read again the next time.
"""

from __future__ import annotations

import asyncio
from dataclasses import dataclass
from datetime import date
from typing import Any

from sqlalchemy.ext.asyncio import AsyncSession

from grip.federation import terms
from grip.federation.contract_loader import (
    SERVICE_OPDRACHTVERKEER,
    operation,
    validation_errors,
)
from grip.federation.models import PEER_ROLE_CHILD, Peer
from grip.federation.outway import OutwayClient
from grip.federation.peers import usable_peers
from grip.services.client_side import has_grant

UNREACHABLE = "unreachable"
REFUSED = "refused"
BAD_ANSWER = "bad_answer"


@dataclass(frozen=True)
class ChildReading:
    """What one child answered, in code names, or why there is nothing."""

    peer_id: str
    name: str
    as_of: date | None
    assignments: tuple[dict[str, Any], ...]
    problem: str | None


async def child_peers(db: AsyncSession) -> list[Peer]:
    rows = (
        (
            await db.execute(
                usable_peers().where(Peer.role == PEER_ROLE_CHILD).order_by(Peer.name)
            )
        )
        .scalars()
        .all()
    )
    return [peer for peer in rows if has_grant(peer, SERVICE_OPDRACHTVERKEER)]


def _without(peer: Peer, problem: str) -> ChildReading:
    return ChildReading(peer.peer_id, peer.name, None, (), problem)


async def _read(peer: Peer, client: OutwayClient, timeout: float) -> ChildReading:
    try:
        response = await asyncio.wait_for(
            client.request(
                peer,
                SERVICE_OPDRACHTVERKEER,
                "GET",
                operation("getHandoverAssignments").url_path(),
            ),
            timeout,
        )
    except Exception:
        return _without(peer, UNREACHABLE)
    if response.status_code == 403:
        return _without(peer, REFUSED)
    if response.status_code != 200:
        return _without(peer, UNREACHABLE)
    try:
        body = response.json()
    except ValueError:
        return _without(peer, BAD_ANSWER)
    if validation_errors(terms.schema("handover-assignments"), body):
        return _without(peer, BAD_ANSWER)
    translated = terms.from_contract(body)
    try:
        as_of = date.fromisoformat(translated["as_of"])
    except ValueError:
        return _without(peer, BAD_ANSWER)
    return ChildReading(
        peer.peer_id, peer.name, as_of, tuple(translated["results"]), None
    )


async def read_children(
    db: AsyncSession, client: OutwayClient, *, timeout: float = 8.0
) -> list[ChildReading]:
    """The hand-over of every child of this instance, sorted by name."""
    children = await child_peers(db)
    return list(
        await asyncio.gather(*(_read(peer, client, timeout) for peer in children))
    )
