"""The agencies on the Mandaatregeling screen: function, holders, who may change."""

from __future__ import annotations

from datetime import timedelta

import pytest

from grip.core import clock
from grip.core.auth import DEV_PERSON_COOKIE
from grip.federation.models import Peer
from grip.mandates import owner, service
from grip.models.function_title import PersonFunctionTitle

URL = "/api/instance-settings/mandate-regulation/agencies"
FUNCTION = "plaatsvervangend directeur-generaal vastgoed en bedrijfsvoering rijk"
TYPED = "Plaatsvervangend  Directeur-generaal Vastgoed en Bedrijfsvoering Rijk"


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


async def _peer(db, number, name, role="agency", function="", active=True) -> Peer:
    peer = Peer(
        peer_id=f"0000000000000000006{number}",
        name=name,
        base_uri=f"https://grip-{number}.voorbeeld.example",
        role=role,
        continuity_function=function,
        is_active=active,
    )
    db.add(peer)
    await db.flush()
    await db.refresh(peer)
    return peer


async def _holding(db, create_person, email, name, title, *, ended=False, active=True):
    person = await create_person(email, name=name)
    if not active:
        person.is_active = False
    today = clock.today()
    db.add(
        PersonFunctionTitle(
            person_id=person.id,
            title=title,
            start_date=today - timedelta(days=30),
            end_date=today - timedelta(days=1) if ended else None,
        )
    )
    await db.flush()
    return person


async def test_the_owner_sees_each_agency_with_who_holds_its_function(
    client, db_session, create_person, boss, act_as
):
    odi = await _peer(db_session, 1, "Voorbeeldagentschap ODI", function=FUNCTION)
    empty = await _peer(db_session, 2, "Agentschap zonder functie")
    nobody = await _peer(db_session, 3, "Agentschap Niemand", function="jurist")
    await _peer(db_session, 4, "Tegenpartij", role="counterpart", function=FUNCTION)
    await _peer(db_session, 5, "Oud agentschap", function=FUNCTION, active=False)
    # A title kept as typed still counts: titles compare by their key.
    await _holding(db_session, create_person, "b@example.org", "Bea", TYPED)
    await _holding(db_session, create_person, "a@example.org", "Ad", FUNCTION)
    await _holding(
        db_session, create_person, "e@example.org", "Ex", FUNCTION, ended=True
    )
    await _holding(
        db_session, create_person, "i@example.org", "Inactief", FUNCTION, active=False
    )
    await _holding(db_session, create_person, "o@example.org", "Ander", "directeur")

    act_as(boss)
    response = await client.get(URL)
    assert response.status_code == 200, response.text
    items = response.json()["items"]
    assert [item["name"] for item in items] == [
        "Agentschap Niemand",
        "Agentschap zonder functie",
        "Voorbeeldagentschap ODI",
    ]
    by_id = {item["peer_row_id"]: item for item in items}
    assert by_id[str(odi.id)] == {
        "peer_row_id": str(odi.id),
        "version": odi.version,
        "name": "Voorbeeldagentschap ODI",
        "continuity_function": FUNCTION,
        "holders": [{"name": "Ad"}, {"name": "Bea"}],
        "may_change": True,
    }
    assert by_id[str(empty.id)]["continuity_function"] == ""
    assert by_id[str(empty.id)]["holders"] == []
    assert by_id[str(nobody.id)]["holders"] == []


async def test_the_beheerder_reads_them_and_may_not_change_them(
    client, db_session, create_person, act_as
):
    await _peer(db_session, 1, "Voorbeeldagentschap ODI", function=FUNCTION)
    await _holding(db_session, create_person, "h@example.org", "Hans", FUNCTION)
    beheerder = await create_person("b@example.org", functions=["beheerder"])
    act_as(beheerder)
    response = await client.get(URL)
    assert response.status_code == 200, response.text
    [item] = response.json()["items"]
    assert item["may_change"] is False
    assert item["holders"] == [{"name": "Hans"}]


async def test_without_agencies_the_list_is_empty(client, db_session, boss, act_as):
    await _peer(db_session, 1, "Tegenpartij", role="counterpart", function=FUNCTION)
    act_as(boss)
    response = await client.get(URL)
    assert response.status_code == 200, response.text
    assert response.json() == {"items": []}


async def test_the_agencies_do_not_leak_to_who_may_not_read_the_regulation(
    client, db_session, create_person, act_as
):
    await _peer(db_session, 1, "Voorbeeldagentschap ODI", function=FUNCTION)
    # Holding the function reads the agency, not the regulation.
    holder = await _holding(
        db_session, create_person, "h@example.org", "Hans Houder", FUNCTION
    )
    readers = [holder]
    for functions in (["hr"], ["planner"], ["lezer"], ["tekenbevoegde"], []):
        readers.append(
            await create_person(
                f"{'-'.join(functions) or 'niemand'}@example.org", functions=functions
            )
        )
    for person in readers:
        act_as(person)
        response = await client.get(URL)
        assert response.status_code == 403, (person.email, response.text)
        text = response.text.lower()
        for secret in ("items", "odi", "vastgoed", "hans", "holders"):
            assert secret not in text, (person.email, secret)
