"""The parent's side of the hand-over: reading the assignments of its children.

Every child is asked at the same time, each within its own time limit, so a
child that does not answer holds up nothing but its own reading. Nothing a
child answers is kept (ADR 0053): it is read again the next time.
"""

from __future__ import annotations

import asyncio
import logging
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

logger = logging.getLogger(__name__)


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


def _without(peer: Peer, problem: str, cause: object) -> ChildReading:
    logger.warning(
        "Hand-over of child %s not read (%s): %s", peer.peer_id, problem, cause
    )
    return ChildReading(peer.peer_id, peer.name, None, (), problem)


async def _read(
    peer: Peer,
    client: OutwayClient,
    timeout: float,  # noqa: ASYNC109 - a deadline per child
) -> ChildReading:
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
    except TimeoutError:
        return _without(peer, UNREACHABLE, f"no answer within {timeout}s")
    except Exception as exc:  # noqa: BLE001 - one child failing must not stop the others
        return _without(peer, UNREACHABLE, repr(exc))
    if response.status_code == 403:
        return _without(peer, REFUSED, "HTTP 403")
    if response.status_code != 200:
        return _without(peer, UNREACHABLE, f"HTTP {response.status_code}")
    try:
        body = response.json()
    except ValueError as exc:
        return _without(peer, BAD_ANSWER, f"not JSON: {exc}")
    errors = validation_errors(terms.schema("handover-assignments"), body)
    if errors:
        return _without(peer, BAD_ANSWER, f"{len(errors)} contract violations")
    translated = terms.from_contract(body)
    try:
        as_of = date.fromisoformat(translated["as_of"])
    except ValueError as exc:
        return _without(peer, BAD_ANSWER, f"as_of: {exc}")
    return ChildReading(
        peer.peer_id, peer.name, as_of, tuple(translated["results"]), None
    )


async def read_children(
    children: list[Peer],
    client: OutwayClient,
    *,
    timeout: float = 8.0,  # noqa: ASYNC109 - a deadline per child
) -> list[ChildReading]:
    """The hand-over of each of these children, in their order."""
    return list(
        await asyncio.gather(*(_read(peer, client, timeout) for peer in children))
    )
