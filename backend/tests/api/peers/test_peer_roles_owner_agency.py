"""The peer roles owner and agency, and the continuity function of a peer."""

from __future__ import annotations

import pytest
from sqlalchemy import select

from grip.access import Action, DataClass, Resource
from grip.core.auth import DEV_PERSON_COOKIE
from grip.core.config import get_settings
from grip.federation.bridge.access import peer_access, pull_context
from grip.federation.bridge.channels import possible_executors
from grip.federation.bridge.organisations import from_reference, own_organisation
from grip.federation.models import Peer
from grip.federation.peers import find_peer_for_organisation, require_caller
from grip.federation.problems import FederationProblem
from grip.models.audit_log import AuditLog
from grip.services import assignments
from grip.services.client_side import contractor_peers

from .test_registry import AUTH, configure  # noqa: F401

COUNTERPARTY = {
    "tooi_uri": "https://identifier.overheid.nl/tooi/id/ministerie/mnre9001",
    "name": "Voorbeeldministerie",
    "instance_uri": "https://grip-ministerie.voorbeeld.example",
}
PEER = {
    "peer_id": "00000000000000000031",
    "name": "Voorbeeldministerie",
    "organisation_tooi_uri": COUNTERPARTY["tooi_uri"],
    "base_uri": COUNTERPARTY["instance_uri"],
    "role": "agency",
    "grant_hashes": {"grip-opdrachtverkeer": "$1$4$grant"},
}
FUNCTION = "plaatsvervangend directeur-generaal Vastgoed en Bedrijfsvoering Rijk"
# How it is kept: as the key of a function title.
KEY = FUNCTION.lower()


@pytest.fixture
def act_as(client):
    def _as(person):
        client.cookies.set(DEV_PERSON_COOKIE, str(person.id))

    return _as


@pytest.fixture
async def beheerder(create_person):
    return await create_person("beheerder@example.org", functions=["beheerder"])


async def test_a_peer_can_be_owner_or_agency(client, beheerder, act_as):
    act_as(beheerder)
    for number, role in enumerate(("owner", "agency")):
        body = {**PEER, "peer_id": f"0000000000000000004{number}", "role": role}
        created = await client.post("/api/peers", json=body)
        assert created.status_code == 201, created.text
        assert created.json()["role"] == role
        assert created.json()["continuity_function"] == ""
    unknown = await client.post(
        "/api/peers", json={**PEER, "peer_id": "00000000000000000049", "role": "baas"}
    )
    assert unknown.status_code == 422, unknown.text


async def test_continuity_function_is_not_set_by_patch(
    client, db_session, beheerder, act_as
):
    """The beheerder does not choose who reads the agency: a sent value is
    ignored, on a new peer and on a change."""
    act_as(beheerder)
    created = await client.post(
        "/api/peers", json={**PEER, "continuity_function": FUNCTION}
    )
    assert created.status_code == 201, created.text
    peer = created.json()
    assert peer["continuity_function"] == ""

    changed = await client.patch(
        f"/api/peers/{peer['id']}",
        json={"continuity_function": FUNCTION, "name": "Ander voorbeeld"},
    )
    assert changed.status_code == 200, changed.text
    assert changed.json()["continuity_function"] == ""
    assert changed.json()["name"] == "Ander voorbeeld"
    row = await db_session.scalar(select(Peer).where(Peer.peer_id == PEER["peer_id"]))
    await db_session.refresh(row)
    assert row.continuity_function == ""


async def test_the_continuity_function_does_not_leak(
    client, db_session, create_person, act_as
):
    db_session.add(
        Peer(
            peer_id=PEER["peer_id"],
            name=PEER["name"],
            base_uri=PEER["base_uri"],
            role="agency",
            continuity_function=FUNCTION,
        )
    )
    await db_session.flush()
    row = await db_session.scalar(select(Peer).where(Peer.peer_id == PEER["peer_id"]))

    beheerder = await create_person("b3@example.org", functions=["beheerder"])
    act_as(beheerder)
    shown = await client.get(f"/api/peers/{row.id}")
    assert shown.json()["continuity_function"] == FUNCTION

    for functions in (["planner"], ["lezer"], ["hr"], []):
        person = await create_person(
            f"{'-'.join(functions) or 'niemand'}@example.org", functions=functions
        )
        act_as(person)
        for path in ("/api/peers", f"/api/peers/{row.id}"):
            response = await client.get(path)
            assert response.status_code == 403, (functions, path)
            assert "continuity_function" not in response.text
            assert "Vastgoed" not in response.text


async def test_the_bootstrap_registers_an_owner_or_agency(
    client,
    configure,  # noqa: F811
):
    configure(INSTANCE_MODE="voorbeeld")
    created = await client.put(
        "/api/peers/registry",
        json={**PEER, "continuity_function": FUNCTION},
        headers=AUTH,
    )
    assert created.status_code == 201, created.text
    assert created.json()["role"] == "agency"
    assert created.json()["continuity_function"] == KEY

    # Without the field the bootstrap leaves the function as it is.
    again = await client.put("/api/peers/registry", json=PEER, headers=AUTH)
    assert again.status_code == 200, again.text
    assert again.json()["continuity_function"] == KEY

    # Only an agency has one: on an owner the field is ignored.
    owner = await client.put(
        "/api/peers/registry",
        json={
            **PEER,
            "peer_id": "00000000000000000032",
            "base_uri": "https://grip-eigenaar.voorbeeld.example",
            "role": "owner",
            "continuity_function": FUNCTION,
        },
        headers=AUTH,
    )
    assert owner.status_code == 201, owner.text
    assert owner.json()["role"] == "owner"
    assert owner.json()["continuity_function"] == ""


async def test_the_bootstrap_keeps_a_continuity_function_that_is_set(
    client,
    db_session,
    configure,  # noqa: F811
):
    """The organisation owner may have set it since: a redeploy keeps it."""
    configure(INSTANCE_MODE="voorbeeld")
    created = await client.put(
        "/api/peers/registry",
        json={**PEER, "continuity_function": FUNCTION},
        headers=AUTH,
    )
    assert created.status_code == 201, created.text
    again = await client.put(
        "/api/peers/registry",
        json={**PEER, "continuity_function": "directeur"},
        headers=AUTH,
    )
    assert again.status_code == 200, again.text
    assert again.json()["continuity_function"] == KEY
    row = await db_session.scalar(select(Peer).where(Peer.peer_id == PEER["peer_id"]))
    await db_session.refresh(row)
    assert row.continuity_function == KEY


async def test_the_bootstrap_fills_an_empty_continuity_function(
    client,
    db_session,
    configure,  # noqa: F811
):
    configure(INSTANCE_MODE="voorbeeld")
    created = await client.put("/api/peers/registry", json=PEER, headers=AUTH)
    assert created.status_code == 201, created.text
    assert created.json()["continuity_function"] == ""

    filled = await client.put(
        "/api/peers/registry",
        json={**PEER, "continuity_function": FUNCTION},
        headers=AUTH,
    )
    assert filled.status_code == 200, filled.text
    assert filled.json()["continuity_function"] == KEY
    audits = (
        (
            await db_session.execute(
                select(AuditLog).where(AuditLog.entity == "peer").order_by(AuditLog.seq)
            )
        )
        .scalars()
        .all()
    )
    assert audits[-1].old_value == {"continuity_function": ""}
    assert audits[-1].new_value["continuity_function"] == KEY
    assert audits[-1].new_value["source"] == "fsc-bootstrap"


async def test_the_bootstrap_refuses_a_function_longer_than_a_title(
    client,
    configure,  # noqa: F811
):
    configure(INSTANCE_MODE="voorbeeld")
    refused = await client.put(
        "/api/peers/registry",
        json={**PEER, "continuity_function": "x" * 101},
        headers=AUTH,
    )
    assert refused.status_code == 422, refused.text


# --- a counterpart that becomes an owner or an agency ------------------------


@pytest.fixture
async def running_quote(db_session, monkeypatch):
    """An assignment the peer is client of, one it is contractor of, and a
    peer that is a counterpart while both run."""
    monkeypatch.setattr(
        get_settings(),
        "INSTANCE_TOOI_URI",
        "https://identifier.overheid.nl/tooi/id/oorg/oorg00000",
    )
    own = await own_organisation(db_session)
    other = await from_reference(db_session, COUNTERPARTY)
    given = await assignments.create_assignment(
        db_session,
        name="Opdracht van het ministerie",
        actor=None,
        client_organisation_id=other.id,
        contractor_organisation_id=own.id,
    )
    asked = await assignments.create_assignment(
        db_session,
        name="Opdracht aan het ministerie",
        actor=None,
        client_organisation_id=own.id,
        contractor_organisation_id=other.id,
    )
    peer = Peer(
        peer_id=PEER["peer_id"],
        name=PEER["name"],
        organisation_tooi_uri=PEER["organisation_tooi_uri"],
        base_uri=PEER["base_uri"],
        role="counterpart",
        grant_hashes=PEER["grant_hashes"],
        financial_inspection=True,
    )
    db_session.add(peer)
    await db_session.flush()
    return peer, other, given.id, asked.id


async def _answers(db_session, peer, given, asked):
    access = peer_access(db_session, peer)
    on_request = pull_context(peer)
    questions = [
        (Action.REQUEST_ASSIGNMENT, Resource.assignment(), None),
        (Action.ISSUE_QUOTE, Resource.quote(None, asked), None),
        (Action.ACCEPT_QUOTE, Resource.quote(None, given), None),
        (Action.GIVE_BILLING_DETAILS, Resource.assignment(given), None),
        (Action.REQUEST_COST_ITEM, Resource.cost_item(), None),
        (Action.READ, Resource.assignment(given), DataClass.ASSIGNMENT_BASIC),
        (Action.READ, Resource.assignment(given), DataClass.ASSIGNMENT_FINANCIAL),
    ]
    return [
        (await access.may(action, resource, data_class, on_request)).allowed
        for action, resource, data_class in questions
    ]


@pytest.mark.parametrize("role", ["owner", "agency"])
async def test_a_counterpart_that_becomes_owner_or_agency_keeps_its_traffic(
    db_session, running_quote, role
):
    peer, other, given, asked = running_quote
    as_counterpart = await _answers(db_session, peer, given, asked)
    assert all(as_counterpart), as_counterpart

    peer.role = role
    await db_session.flush()
    assert await _answers(db_session, peer, given, asked) == as_counterpart

    # The federation routes for counterparty traffic let it in.
    for operation_id in (
        "sendAssignmentRequest",
        "sendQuote",
        "sendAcceptance",
        "getBudgetUsage",
        "requestCostItem",
        "getCostItems",
    ):
        assert await require_caller(operation_id)(peer) is peer
    # It stays out of what only a parent or a corpus system may call.
    for operation_id in ("getHandoverAssignments", "listAssignmentsByNode"):
        with pytest.raises(FederationProblem):
            await require_caller(operation_id)(peer)

    # Messages and requests to it find it.
    assert await find_peer_for_organisation(db_session, COUNTERPARTY) is peer
    assert peer in await contractor_peers(db_session)
    assert other.id in await possible_executors(db_session)
