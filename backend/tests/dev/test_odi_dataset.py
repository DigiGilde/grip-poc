"""The example data of ODI shows what its owner reads (ADR 0066).

BZK reads ODI as owner: its own assignment one by one, the rest in totals.
The seed has a small brand and a large one, so that both the suppression of
a small brand and the second suppression of the smallest other one show.
"""

from __future__ import annotations

import pytest
from sqlalchemy.ext.asyncio import AsyncSession

from grip.core.config import get_settings
from grip.dev.datasets import chain
from grip.dev.seed import seed
from grip.federation.contract_loader import SERVICE_OPDRACHTVERKEER
from grip.federation.models import PEER_ROLE_OWNER, Peer
from grip.services import events
from grip.services.agency_overview import GOVERNMENT, THIRD_PARTY, owner_overview


@pytest.fixture(autouse=True)
def _no_event_handlers():
    events.clear_handlers()
    yield
    events.clear_handlers()


async def _overview(db: AsyncSession):
    await seed(db, dataset="odi")
    ministry = chain.INSTANCES["ministerie"]
    peer = Peer(
        peer_id="00000000000000000002",
        name=ministry.name,
        organisation_tooi_uri=ministry.tooi_uri,
        base_uri=chain.base_uri(get_settings(), "ministerie", own="odi"),
        role=PEER_ROLE_OWNER,
        grant_hashes={SERVICE_OPDRACHTVERKEER: "$1$4$voorbeeld"},
    )
    db.add(peer)
    await db.flush()
    return await owner_overview(db, peer)


async def test_the_owner_reads_its_own_assignment_one_by_one(
    db_session: AsyncSession,
):
    overview = await _overview(db_session)

    assert [assignment.name for assignment, _ in overview.own] == [
        chain.SHARED["execution"].name
    ]


async def test_the_other_clients_are_government_and_third_parties(
    db_session: AsyncSession,
):
    overview = await _overview(db_session)

    groups = {group.key: group for group in overview.per_client}
    assert set(groups) == {GOVERNMENT, THIRD_PARTY}
    assert all(group.budgeted_cents is None for group in groups.values())


async def test_one_brand_is_small_and_one_large_and_the_second_suppression_shows(
    db_session: AsyncSession,
):
    overview = await _overview(db_session)

    brands = {organisation.name: group for organisation, group in overview.per_brand}
    assert set(brands) == {
        "ODI voorbeeld",
        "Rijksconsultants voorbeeld",
        "Intercoach voorbeeld",
    }
    small = brands["Intercoach voorbeeld"]
    assert 0 < small.priced < 3
    assert small.budgeted_cents is None
    large = brands["Rijksconsultants voorbeeld"]
    assert large.priced >= 3
    assert large.budgeted_cents is not None
    # The smallest other brand goes along, though it is not small itself.
    second = brands["ODI voorbeeld"]
    assert second.priced >= 3
    assert second.budgeted_cents is None
    assert any(group.potential for group in brands.values())
