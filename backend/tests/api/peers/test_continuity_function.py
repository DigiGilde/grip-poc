"""Who records the continuity function of an agency peer, and what it binds."""

from __future__ import annotations

from dataclasses import replace
from uuid import uuid4

import pytest
from sqlalchemy import select

from grip.access import (
    Action,
    InMemoryRelationSource,
    LocalDecider,
    Resource,
    Subject,
    decide,
)
from grip.access.decider import PROPERTY_FUNCTION_TITLE
from grip.access.types import PeerRole
from grip.core.auth import DEV_PERSON_COOKIE
from grip.federation.models import Peer
from grip.mandates import owner, service
from grip.models.audit_log import AuditLog
from grip.services import function_titles

from .test_registry import AUTH, configure  # noqa: F401

FUNCTION = "plaatsvervangend directeur-generaal vastgoed en bedrijfsvoering rijk"
TYPED = "Plaatsvervangend  directeur-generaal Vastgoed en Bedrijfsvoering Rijk"
REGISTERED = {
    "peer_id": "00000000000000000058",
    "name": "Voorbeeldagentschap",
    "base_uri": "https://grip-agentschap.voorbeeld.example",
    "role": "agency",
}


@pytest.fixture
def act_as(client):
    def _as(person):
        client.cookies.set(DEV_PERSON_COOKIE, str(person.id))

    return _as


@pytest.fixture
async def boss(db_session, create_person):
    """The owner of the organisation (ADR 0063)."""
    await service.configure(
        db_session,
        organisation_part="BZK Kerndepartement en ABD",
        head_function="secretaris-generaal",
        regulation_ids=["mandaatbesluit_bzk_2025"],
    )
    person = await create_person("owner@example.org", name="Olga Owner")
    await owner.set_first_owner(db_session, "owner@example.org", "secretaris-generaal")
    return person


async def _peer(db, role="agency", continuity_function="", number=1) -> Peer:
    peer = Peer(
        peer_id=f"0000000000000000005{number}",
        name="Voorbeeldagentschap",
        base_uri=f"https://grip-agentschap-{number}.voorbeeld.example",
        role=role,
        continuity_function=continuity_function,
    )
    db.add(peer)
    await db.flush()
    await db.refresh(peer)
    return peer


def _url(peer: Peer) -> str:
    return f"/api/peers/{peer.id}/continuity-function"


async def test_the_organisation_owner_sets_the_continuity_function(
    client, db_session, boss, act_as
):
    peer = await _peer(db_session, continuity_function="directeur")
    act_as(boss)
    response = await client.put(_url(peer), json={"continuity_function": f" {TYPED} "})
    assert response.status_code == 200, response.text
    assert response.json() == {"continuity_function": FUNCTION}
    await db_session.refresh(peer)
    assert peer.continuity_function == FUNCTION

    [audit] = (
        (
            await db_session.execute(
                select(AuditLog).where(
                    AuditLog.entity == "peer", AuditLog.entity_id == str(peer.id)
                )
            )
        )
        .scalars()
        .all()
    )
    assert audit.old_value == {"continuity_function": "directeur"}
    assert audit.new_value == {"continuity_function": FUNCTION}
    assert audit.actor_person_id == boss.id

    # Blank clears it.
    cleared = await client.put(_url(peer), json={"continuity_function": "   "})
    assert cleared.status_code == 200, cleared.text
    assert cleared.json() == {"continuity_function": ""}
    await db_session.refresh(peer)
    assert peer.continuity_function == ""


async def test_a_save_from_an_older_version_is_refused(
    client, db_session, boss, act_as
):
    peer = await _peer(db_session)
    act_as(boss)
    started = {"If-Match": f'"{peer.id}:{peer.version}"'}
    first = await client.put(
        _url(peer), json={"continuity_function": TYPED}, headers=started
    )
    assert first.status_code == 200, first.text
    second = await client.put(
        _url(peer), json={"continuity_function": "directeur"}, headers=started
    )
    assert second.status_code == 409, second.text
    await db_session.refresh(peer)
    assert peer.continuity_function == FUNCTION


async def test_a_beheerder_may_not_set_it(client, db_session, create_person, act_as):
    peer = await _peer(db_session)
    beheerder = await create_person("b@example.org", functions=["beheerder"])
    act_as(beheerder)
    response = await client.put(_url(peer), json={"continuity_function": TYPED})
    assert response.status_code == 403, response.text
    await db_session.refresh(peer)
    assert peer.continuity_function == ""


async def test_only_an_agency_peer_has_one(client, db_session, boss, act_as):
    peer = await _peer(db_session, role="counterpart")
    act_as(boss)
    response = await client.put(_url(peer), json={"continuity_function": TYPED})
    assert response.status_code == 422, response.text
    await db_session.refresh(peer)
    assert peer.continuity_function == ""
    unknown = await client.put(
        f"/api/peers/{uuid4()}/continuity-function",
        json={"continuity_function": TYPED},
    )
    assert unknown.status_code == 404, unknown.text


async def test_a_function_longer_than_a_title_is_refused(
    client, db_session, boss, act_as
):
    peer = await _peer(db_session)
    act_as(boss)
    response = await client.put(_url(peer), json={"continuity_function": "x" * 101})
    assert response.status_code == 422, response.text


async def test_the_same_function_as_the_bootstrap_gave_writes_nothing(
    client,
    db_session,
    boss,
    act_as,
    configure,  # noqa: F811
):
    configure(INSTANCE_MODE="voorbeeld")
    created = await client.put(
        "/api/peers/registry",
        json={**REGISTERED, "continuity_function": TYPED},
        headers=AUTH,
    )
    assert created.status_code == 201, created.text
    assert created.json()["continuity_function"] == FUNCTION

    async def audits() -> int:
        rows = await db_session.execute(
            select(AuditLog).where(AuditLog.entity_id == created.json()["id"])
        )
        return len(rows.scalars().all())

    before = await audits()
    act_as(boss)
    peer = await db_session.scalar(
        select(Peer).where(Peer.peer_id == REGISTERED["peer_id"])
    )
    same = await client.put(_url(peer), json={"continuity_function": TYPED})
    assert same.status_code == 200, same.text
    assert await audits() == before


async def test_a_peer_naming_a_function_stays_an_agency(
    client, db_session, create_person, boss, act_as
):
    """Otherwise a beheerder switches the binding off, lets HR record the
    title, and switches it back on."""
    peer = await _peer(db_session, continuity_function=FUNCTION)
    beheerder = await create_person("b@example.org", functions=["beheerder"])
    act_as(beheerder)
    url = f"/api/peers/{peer.id}"
    refused = await client.patch(url, json={"role": "counterpart"})
    assert refused.status_code == 422, refused.text
    assert "eigenaar van de organisatie" in refused.json()["detail"]
    await db_session.refresh(peer)
    assert (peer.role, peer.continuity_function) == ("agency", FUNCTION)
    # Other changes still go through.
    renamed = await client.patch(url, json={"role": "agency", "name": "Ander"})
    assert renamed.status_code == 200, renamed.text

    act_as(boss)
    cleared = await client.put(_url(peer), json={"continuity_function": ""})
    assert cleared.status_code == 200, cleared.text
    act_as(beheerder)
    allowed = await client.patch(url, json={"role": "counterpart"})
    assert allowed.status_code == 200, allowed.text
    assert allowed.json()["role"] == "counterpart"


async def test_the_bootstrap_does_not_move_a_peer_naming_a_function(
    client,
    db_session,
    configure,  # noqa: F811
):
    configure(INSTANCE_MODE="voorbeeld")
    created = await client.put(
        "/api/peers/registry",
        json={**REGISTERED, "continuity_function": TYPED},
        headers=AUTH,
    )
    assert created.status_code == 201, created.text
    moved = await client.put(
        "/api/peers/registry",
        json={**REGISTERED, "role": "counterpart"},
        headers=AUTH,
    )
    assert moved.status_code == 422, moved.text
    peer = await db_session.scalar(
        select(Peer).where(Peer.peer_id == REGISTERED["peer_id"])
    )
    await db_session.refresh(peer)
    assert (peer.role, peer.continuity_function) == ("agency", FUNCTION)


async def test_hr_may_not_record_the_continuity_title(
    client, db_session, create_person, boss, act_as
):
    await _peer(db_session, continuity_function=FUNCTION)
    hr = await create_person("hr@example.org", name="H", functions=["hr"])
    target = await create_person("t@example.org", name="T")
    url = f"/api/people/{target.id}/function-titles"
    title = {"title": TYPED, "start_date": "2026-01-01"}
    act_as(hr)
    assert (await client.post(url, json=title)).status_code == 403
    act_as(boss)
    assert (await client.post(url, json=title)).status_code == 201
    own = f"/api/people/{boss.id}/function-titles"
    assert (await client.post(own, json=title)).status_code == 403

    # Nor end it.
    [row] = await function_titles.history(db_session, target.id)
    end = f"{url}/{row.id}/end"
    act_as(hr)
    assert (await client.post(end, json={"end_date": "2026-06-30"})).status_code == 403
    act_as(boss)
    assert (await client.post(end, json={"end_date": "2026-06-30"})).status_code == 200


async def test_a_function_left_on_another_role_does_not_bind(
    client, db_session, create_person, act_as, boss, monkeypatch
):
    # Only the continuity rule is under test: the decree's rule says no.
    async def no_decree_title(_db, _title):
        return False

    monkeypatch.setattr(service, "title_needs_owner", no_decree_title)
    await _peer(
        db_session, role="counterpart", continuity_function="adviseur bedrijfsvoering"
    )
    hr = await create_person("hr@example.org", name="H", functions=["hr"])
    target = await create_person("t@example.org", name="T")
    act_as(hr)
    response = await client.post(
        f"/api/people/{target.id}/function-titles",
        json={"title": "Adviseur  Bedrijfsvoering", "start_date": "2026-01-01"},
    )
    assert response.status_code == 201, response.text


async def test_the_continuity_function_does_not_leak_from_the_route(
    client, db_session, create_person, act_as
):
    peer = await _peer(db_session, continuity_function=FUNCTION)
    for functions in (["beheerder"], ["hr"], ["planner"], ["lezer"], []):
        person = await create_person(
            f"{'-'.join(functions) or 'niemand'}@example.org", functions=functions
        )
        act_as(person)
        response = await client.put(_url(peer), json={"continuity_function": "x"})
        assert response.status_code == 403, (functions, response.text)
        assert "continuity_function" not in response.text
        assert "vastgoed" not in response.text.lower()
    await db_session.refresh(peer)
    assert peer.continuity_function == FUNCTION


async def test_a_blank_function_from_the_bootstrap_counts_as_empty(
    client,
    configure,  # noqa: F811
):
    configure(INSTANCE_MODE="voorbeeld")
    body = {
        "peer_id": "00000000000000000059",
        "name": "Voorbeeldagentschap",
        "base_uri": "https://grip-agentschap.voorbeeld.example",
        "role": "agency",
        "continuity_function": "   ",
    }
    created = await client.put("/api/peers/registry", json=body, headers=AUTH)
    assert created.status_code == 201, created.text
    assert created.json()["continuity_function"] == ""
    filled = await client.put(
        "/api/peers/registry",
        json={**body, "continuity_function": f"  {TYPED}  "},
        headers=AUTH,
    )
    assert filled.json()["continuity_function"] == FUNCTION


# --- the rule, without a database -------------------------------------------


async def test_decide_sets_and_binds_the_continuity_function():
    boss = Subject.for_person(uuid4(), frozenset())
    beheerder = Subject.for_person(uuid4(), frozenset({"beheerder"}))
    hr = Subject.for_person(uuid4(), frozenset({"hr"}))
    relations = InMemoryRelationSource(
        organisation_owners={boss.person_id},
        mandate_is_configured=True,
        peers={"agency": frozenset({PeerRole.AGENCY}), "other": frozenset()},
        continuity_functions={"agency": TYPED, "other": "jurist"},
    )
    decider = LocalDecider(relations)

    set_it = Action.SET_CONTINUITY_FUNCTION
    got = await decide(decider, boss, set_it, Resource.instance())
    assert got.allowed
    assert got.reason == "organisation:owner"
    assert not (await decide(decider, beheerder, set_it, Resource.instance())).allowed
    assert not (await decide(decider, boss, set_it, Resource.person(uuid4()))).allowed

    def titled(title):
        return replace(
            Resource.person(uuid4()), properties=((PROPERTY_FUNCTION_TITLE, title),)
        )

    record = Action.RECORD_FUNCTION_TITLE
    assert not (await decide(decider, hr, record, titled(FUNCTION))).allowed
    got = await decide(decider, boss, record, titled(FUNCTION))
    assert got.allowed
    assert got.reason == "organisation:owner"
    # Only an agency peer's function binds; an empty title binds nothing.
    assert (await decide(decider, hr, record, titled("jurist"))).allowed
    assert (await decide(decider, hr, record, titled(""))).allowed
