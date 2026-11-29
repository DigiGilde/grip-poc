"""The parent's side of the hand-over: reading the assignments of its children,
and the owner's side: reading the overview an agency gives it.

Every child or agency is asked at the same time, each within its own time
limit, so one that does not answer holds up nothing but its own reading.
Nothing they answer is kept (ADR 0053): it is read again the next time.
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
from grip.federation.models import PEER_ROLE_AGENCY, PEER_ROLE_CHILD, Peer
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


@dataclass(frozen=True)
class AgencyReading:
    """What one agency answered its owner, in code names, or why there is
    nothing. The groups carry counts; only a brand group may carry amounts."""

    peer_id: str
    name: str
    as_of: date | None
    own: tuple[dict[str, Any], ...]
    per_client: tuple[dict[str, Any], ...]
    per_brand: tuple[dict[str, Any], ...]
    problem: str | None


async def _peers_with_role(db: AsyncSession, role: str) -> list[Peer]:
    rows = await db.scalars(usable_peers().where(Peer.role == role).order_by(Peer.name))
    return [peer for peer in rows if has_grant(peer, SERVICE_OPDRACHTVERKEER)]


async def child_peers(db: AsyncSession) -> list[Peer]:
    return await _peers_with_role(db, PEER_ROLE_CHILD)


async def agency_peers(db: AsyncSession) -> list[Peer]:
    return await _peers_with_role(db, PEER_ROLE_AGENCY)


@dataclass(frozen=True)
class _Answer:
    """An answer in code names with its date, or the problem that left none."""

    body: dict[str, Any]
    as_of: date | None
    problem: str | None


async def _ask(
    peer: Peer,
    client: OutwayClient,
    timeout: float,  # noqa: ASYNC109 - a deadline per peer
    operation_id: str,
    schema: str,
    what: str,
) -> _Answer:
    def without(problem: str, cause: object) -> _Answer:
        logger.warning("%s %s not read (%s): %s", what, peer.peer_id, problem, cause)
        return _Answer({}, None, problem)

    try:
        response = await asyncio.wait_for(
            client.request(
                peer,
                SERVICE_OPDRACHTVERKEER,
                "GET",
                operation(operation_id).url_path(),
            ),
            timeout,
        )
    except TimeoutError:
        return without(UNREACHABLE, f"no answer within {timeout}s")
    except Exception as exc:  # noqa: BLE001 - one peer failing must not stop the others
        return without(UNREACHABLE, repr(exc))
    if response.status_code == 403:
        return without(REFUSED, "HTTP 403")
    if response.status_code != 200:
        return without(UNREACHABLE, f"HTTP {response.status_code}")
    try:
        body = response.json()
    except ValueError as exc:
        return without(BAD_ANSWER, f"not JSON: {exc}")
    errors = validation_errors(terms.schema(schema), body)
    if errors:
        return without(BAD_ANSWER, f"{len(errors)} contract violations")
    translated = terms.from_contract(body)
    try:
        as_of = date.fromisoformat(translated["as_of"])
    except ValueError as exc:
        return without(BAD_ANSWER, f"as_of: {exc}")
    return _Answer(translated, as_of, None)


async def _read(
    peer: Peer,
    client: OutwayClient,
    timeout: float,  # noqa: ASYNC109 - a deadline per child
) -> ChildReading:
    answer = await _ask(
        peer,
        client,
        timeout,
        "getHandoverAssignments",
        "handover-assignments",
        "Hand-over of child",
    )
    return ChildReading(
        peer.peer_id,
        peer.name,
        answer.as_of,
        tuple(answer.body.get("results", ())),
        answer.problem,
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


async def _read_agency(
    peer: Peer,
    client: OutwayClient,
    timeout: float,  # noqa: ASYNC109 - a deadline per agency
) -> AgencyReading:
    answer = await _ask(
        peer,
        client,
        timeout,
        "getOwnerOverview",
        "owner-overview",
        "Overview of agency",
    )
    return AgencyReading(
        peer.peer_id,
        peer.name,
        answer.as_of,
        tuple(answer.body.get("custom", ())),
        tuple(answer.body.get("per_client", ())),
        tuple(answer.body.get("per_brand", ())),
        answer.problem,
    )


async def read_agencies(
    agencies: list[Peer],
    client: OutwayClient,
    *,
    timeout: float = 8.0,  # noqa: ASYNC109 - a deadline per agency
) -> list[AgencyReading]:
    """The overview each of these agencies gives its owner, in their order."""
    return list(
        await asyncio.gather(
            *(_read_agency(peer, client, timeout) for peer in agencies)
        )
    )
