"""A parent and its child exchange a request, a quote, an acceptance and a
cost item, as any client and contractor do.

Two instances in this process, as in ``test_two_instances``; each knows the
other as parent or as child instead of as counterpart. Either one can be the
client.
"""

from __future__ import annotations

import uuid
from datetime import date
from decimal import Decimal
from typing import Any

import pytest
from sqlalchemy import select

from grip.access import AANVRAGER, TEKENBEVOEGDE
from grip.federation.bridge.acceptance import accept_received_quote
from grip.federation.bridge.organisations import from_reference, own_organisation
from grip.federation.contract_loader import SERVICE_OPDRACHTVERKEER
from grip.federation.models import Peer
from grip.models.assignment import Assignment
from grip.models.quote import Quote, QuoteAcceptance
from grip.repositories.domain import AssignmentRepository, CostRepository
from grip.services import assignments, quotes, rates
from grip.services.client_side import contractor_peers
from grip.services.cost_references import ReferenceState
from tests.federation import test_two_instances
from tests.federation.test_cost_item_two_instances import (
    OTHER_BASE,
    OTHER_PEER_ID,
    _call,
    _connected,
    _outway_of_the_acting_instance,  # noqa: F401
    _overview,
    _programme,
    _request,
)
from tests.federation.test_two_instances import (
    RATE_D,
    Instance,
    _deliver,
    _person,
    _pull,
)

instances = test_two_instances.instances

# Which side is the parent: the role the contractor knows the client by, and
# the role the client knows the contractor by.
SIDES = [
    pytest.param(("parent", "child"), id="parent-is-client"),
    pytest.param(("child", "parent"), id="child-is-client"),
]


async def _know(db: Any, other: Instance, role: str) -> Peer:
    peer = Peer(
        peer_id=other.peer_id,
        name=other.name,
        organisation_tooi_uri=other.tooi_uri,
        base_uri=other.base_uri,
        role=role,
        grant_hashes={SERVICE_OPDRACHTVERKEER: other.grant},
    )
    db.add(peer)
    await db.flush()
    return peer


@pytest.mark.parametrize("roles", SIDES)
async def test_request_quote_and_acceptance_between_parent_and_child(instances, roles):
    client, contractor = instances
    client_role, contractor_role = roles

    async with client.session() as db:
        requester = await _person(
            db, "aanvrager@opdrachtgever.example", "Aanvrager Voorbeeld", AANVRAGER
        )
        signer = await _person(
            db,
            "tekenbevoegde@opdrachtgever.example",
            "Tekenbevoegde Voorbeeld",
            TEKENBEVOEGDE,
        )
        known = await _know(db, contractor, contractor_role)
        assert known in await contractor_peers(db)
    async with contractor.session() as db:
        manager = await _person(db, "manager@opdrachtnemer.example", "Opdrachtmanager")
        await _know(db, client, client_role)
        for year, cents in RATE_D.items():
            await rates.create_rate_card(db, year, actor=None)
            await rates.set_rate_band(db, year, "D", cents, actor=None)
            await rates.set_rate_card_status(db, year, "active", actor=None)

    # --- the client asks for a quote --------------------------------------
    async with client.session() as db:
        own = await own_organisation(db)
        other = await from_reference(db, contractor.reference())
        assignment, request_id = await assignments.create_assignment_request(
            db,
            name="Opdracht Alfa",
            contractor_organisation_id=other.id,
            client_organisation_id=own.id,
            actor=requester,
            start_date=date(2026, 7, 1),
            end_date=date(2027, 6, 30),
        )
        assignment_uri = assignment.uri
        assignment_uuid = str(assignment.id)
    await _deliver(client)

    # --- the contractor received it and offers a quote back ---------------
    async with contractor.session() as db:
        received = await AssignmentRepository(db).get_by_uri(assignment_uri)
        assert received is not None
        assert received.status == "requested"
        await assignments.add_budget_line(
            db,
            received.id,
            description="Productmanager",
            kind="personnel",
            role="Productmanager",
            fte=Decimal("0.8"),
            rate_category="D",
            start_date=date(2026, 7, 1),
            end_date=date(2027, 6, 30),
            actor=manager,
        )
        quote = await quotes.issue_quote(
            db, received.id, actor=manager, request_id=request_id
        )
        quote_id, contractor_assignment_id = quote.id, received.id
        options = {o.channel: o for o in await quotes.channel_options(db, quote_id)}
        assert options["client_instance"].available
        await quotes.offer_quote(db, quote_id, "client_instance", actor=manager)
    await _deliver(contractor)

    # --- the client accepts ------------------------------------------------
    async with client.session() as db:
        seen = await db.get(Quote, quote_id)
        assert seen is not None
        assert seen.total_cents == quote.total_cents
        acceptance = await accept_received_quote(
            db, seen.id, actor=signer, signer_function="Directeur"
        )
        acceptance_id = acceptance.id
    await _deliver(client)

    async with contractor.session() as db:
        stored = await db.get(QuoteAcceptance, acceptance_id)
        assert stored is not None
        assert stored.verified_with_jwk is not None
        agreed = await db.get(Assignment, contractor_assignment_id)
        assert agreed is not None
        assert agreed.status == "accepted"

    # --- the client reads progress, and budget usage ------------------------
    progress = await _pull(
        client, contractor, "getProgress", opdrachtId=assignment_uuid
    )
    assert progress.status_code == 200, progress.text
    assert progress.json()["status"] == "akkoord"

    usage = await _pull(
        client, contractor, "getBudgetUsage", opdrachtId=assignment_uuid
    )
    if client_role == "parent":
        # A parent reads class B of its child by right (ADR 0016).
        assert usage.status_code == 200, usage.text
    else:
        # A child is a client like any other: only with financial inspection.
        assert usage.status_code == 403, usage.text
        async with contractor.session() as db:
            peer = await db.scalar(select(Peer).where(Peer.peer_id == client.peer_id))
            peer.financial_inspection = True
        usage = await _pull(
            client, contractor, "getBudgetUsage", opdrachtId=assignment_uuid
        )
        assert usage.status_code == 200, usage.text
    assert usage.json()["begroot"]["bedrag_centen"] == quote.total_cents


@pytest.mark.parametrize("roles", SIDES)
async def test_a_cost_item_between_parent_and_child(instances, roles):
    client, contractor = instances
    client_role, contractor_role = roles
    async with client.session() as db:
        await _know(db, contractor, contractor_role)
        executor_id = (await from_reference(db, contractor.reference())).id
    async with contractor.session() as db:
        await _know(db, client, client_role)

    # The other side is one a cost item can be asked of.
    _, item_id = await _programme(client, executor_id)
    uri = f"{client.base_uri}/id/kostenpost/{item_id}"
    await _deliver(client)

    async with contractor.session() as db:
        owned = await CostRepository(db).by_reference_uri(uri)
        assert owned is not None
        assert owned.budgeted_cents == 450000

    overview = await _overview(client, item_id)
    assert overview.reference.state is ReferenceState.FOUND
    assert overview.description == "Zaal en catering"


@pytest.mark.parametrize("role", ["parent", "child"])
async def test_a_parent_or_child_reads_only_the_cost_items_it_asked_for(
    instances, role
):
    """A parent reads class B of every cost item of its child, but
    getCostItems answers per asker: what another asked is not there."""
    client, contractor = instances
    executor_id = await _connected(client, contractor)
    _, item_id = await _programme(client, executor_id)
    await _deliver(client)
    async with contractor.session() as db:
        db.add(
            Peer(
                peer_id=OTHER_PEER_ID,
                name="Ander voorbeeld",
                base_uri=OTHER_BASE,
                role=role,
                grant_hashes={SERVICE_OPDRACHTVERKEER: "$1$4$naar-ander"},
            )
        )
    theirs = f"{client.base_uri}/id/kostenpost/{item_id}"
    own = f"{OTHER_BASE}/id/kostenpost/{uuid.uuid4()}"

    asked = await _call(
        contractor,
        OTHER_PEER_ID,
        "POST",
        "/kostenpostverzoeken",
        _request(own, OTHER_BASE),
    )
    assert asked.status_code == 201, asked.text
    response = await _call(
        contractor,
        OTHER_PEER_ID,
        "GET",
        "/kostenposten",
        params={"verwijzingUri": [own, theirs]},
    )
    assert response.status_code == 200, response.text
    mine, other = response.json()["kostenposten"]
    assert (mine["verwijzing_uri"], mine["aangemaakt"]) == (own, True)
    assert other == {"verwijzing_uri": theirs, "aangemaakt": False}
