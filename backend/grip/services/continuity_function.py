"""The function responsible for an agency's continuity, on its peer.

Whoever holds it reads the agency. The owner of the organisation names it,
never the beheerder: otherwise a beheerder could name their own function.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date
from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from grip.access.relations import continuity_key
from grip.core.audit import UPDATE, record_audit
from grip.federation.models import PEER_ROLE_AGENCY, Peer
from grip.federation.peers import usable_peers
from grip.models.person import Person
from grip.repositories.function_title import FunctionTitleRepository
from grip.services import function_titles, stale
from grip.services.errors import DomainValidationError, NotFoundError

LEAVING_AGENCY = (
    "Deze koppeling noemt een functie voor de continuïteit. De eigenaar van "
    "de organisatie maakt die eerst leeg; daarna kan de rol veranderen."
)


def function_key(value: str) -> str:
    """The function as it is kept: the key of a function title, or empty."""
    return function_titles.normalise(value) if value.strip() else ""


def refuse_leaving_agency(peer: Peer, role: str | None) -> None:
    """An agency peer that names a function keeps its role: otherwise the
    function binds nothing for a while, and HR could record it."""
    if (
        peer.role == PEER_ROLE_AGENCY
        and peer.continuity_function
        and role is not None
        and role != PEER_ROLE_AGENCY
    ):
        raise DomainValidationError(LEAVING_AGENCY)


async def set_continuity_function(
    db: AsyncSession, peer_row_id: UUID, value: str, *, actor: Person
) -> Peer:
    """Name the function, compared as a function title is; empty clears it."""
    peer = await db.get(Peer, peer_row_id)
    if peer is None:
        raise NotFoundError("Peer", peer_row_id)
    if peer.role != PEER_ROLE_AGENCY:
        raise DomainValidationError(
            "Alleen een agentschap heeft een functie voor de continuïteit."
        )
    new = function_key(value)
    await stale.check(db, peer, "deze koppeling")
    old = peer.continuity_function or ""
    if new == old:
        return peer
    stale.touch(peer)
    peer.continuity_function = new
    await db.flush()
    await db.refresh(peer)
    record_audit(
        db,
        actor=actor,
        action=UPDATE,
        entity="peer",
        entity_id=peer.id,
        old_value={"continuity_function": old},
        new_value={"continuity_function": new},
    )
    return peer


@dataclass(frozen=True)
class AgencyContinuity:
    peer: Peer
    # The active persons who hold the function on the day, by name.
    holders: list[Person]


async def agencies(db: AsyncSession, day: date) -> list[AgencyContinuity]:
    """The usable agency peers by name, each with who holds its function.

    A holder is found as the access rules find one: the title the person
    holds on the day, compared by its key with the peer's function.
    """
    peers = list(
        await db.scalars(
            usable_peers().where(Peer.role == PEER_ROLE_AGENCY).order_by(Peer.name)
        )
    )
    titles = FunctionTitleRepository(db)
    held: dict[UUID, str] = {}
    if any(continuity_key(peer.continuity_function or "") for peer in peers):
        for person_id in await titles.holders_on(day):
            row = await titles.held_on(person_id, day)
            key = continuity_key(row.title) if row is not None else None
            if key is not None:
                held[person_id] = key
    found: list[AgencyContinuity] = []
    for peer in peers:
        key = continuity_key(peer.continuity_function or "")
        people = [
            person
            for person_id, title in held.items()
            if key is not None
            and title == key
            and (person := await db.get(Person, person_id)) is not None
        ]
        people.sort(key=lambda person: (person.name.casefold(), str(person.id)))
        found.append(AgencyContinuity(peer=peer, holders=people))
    return found
