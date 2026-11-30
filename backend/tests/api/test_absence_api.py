"""Absences through the API (class C).

All names are fictional.
"""

from __future__ import annotations

from datetime import timedelta

import pytest

from grip.core import clock
from grip.core.auth import DEV_PERSON_COOKIE


@pytest.fixture
def as_person(client):
    def _switch(person) -> None:
        client.cookies.set(DEV_PERSON_COOKIE, str(person.id))

    return _switch


@pytest.fixture
async def team(create_person):
    boss = await create_person("boss@example.org", name="Bas Chef", functions=[])
    mine = await create_person(
        "mine@example.org", name="Mia Medewerker", functions=[], manager_id=boss.id
    )
    cover = await create_person(
        "cover@example.org", name="Olaf Vervanger", functions=[]
    )
    stranger = await create_person("x@example.org", name="Xander Vreemd", functions=[])
    beheerder = await create_person(
        "b@example.org", name="Bea Beheerder", functions=["beheerder"]
    )
    return boss, mine, cover, stranger, beheerder


def _body(substitute, start: int = 3, end: int = 5):
    today = clock.today()
    return {
        "starts_on": str(today + timedelta(days=start)),
        "ends_on": str(today + timedelta(days=end)),
        "substitute_id": str(substitute.id),
    }


async def test_manager_records_for_report(client, team, as_person):
    boss, mine, cover, _stranger, _beheerder = team
    as_person(boss)
    resp = await client.post(f"/api/people/{mine.id}/absences", json=_body(cover))
    assert resp.status_code == 201, resp.text
    body = resp.json()
    assert body["substitute_name"] == "Olaf Vervanger"
    assert body["may_change"] is True
    assert body["cancelled"] is False


async def test_person_records_own_and_changes_with_if_match(client, team, as_person):
    _boss, mine, cover, _stranger, _beheerder = team
    as_person(mine)
    made = (
        await client.post(f"/api/people/{mine.id}/absences", json=_body(cover))
    ).json()
    new_end = str(clock.today() + timedelta(days=9))
    resp = await client.patch(
        f"/api/absences/{made['id']}",
        json={"ends_on": new_end},
        headers={"If-Match": f'"{made["id"]}:{made["version"]}"'},
    )
    assert resp.status_code == 200, resp.text
    assert resp.json()["ends_on"] == new_end
    stale = await client.patch(
        f"/api/absences/{made['id']}",
        json={"cancelled": True},
        headers={"If-Match": f'"{made["id"]}:{made["version"]}"'},
    )
    assert stale.status_code == 409


async def test_stranger_cannot_record(client, team, as_person):
    _boss, mine, cover, stranger, _beheerder = team
    as_person(stranger)
    resp = await client.post(f"/api/people/{mine.id}/absences", json=_body(cover))
    assert resp.status_code == 403
    # The substitute does not record for the absent person either.
    as_person(cover)
    resp = await client.post(f"/api/people/{mine.id}/absences", json=_body(cover))
    assert resp.status_code == 403


async def test_refusals_are_422(client, team, as_person):
    _boss, mine, cover, _stranger, _beheerder = team
    as_person(mine)
    resp = await client.post(
        f"/api/people/{mine.id}/absences", json=_body(cover, start=-2, end=2)
    )
    assert resp.status_code == 422
    resp = await client.post(f"/api/people/{mine.id}/absences", json=_body(mine))
    assert resp.status_code == 422


async def test_absences_do_not_leak(client, team, as_person):
    boss, mine, cover, stranger, beheerder = team
    as_person(mine)
    made = (
        await client.post(f"/api/people/{mine.id}/absences", json=_body(cover))
    ).json()
    other = (
        await client.post(
            f"/api/people/{mine.id}/absences", json=_body(boss, start=20, end=22)
        )
    ).json()

    as_person(stranger)
    resp = await client.get(f"/api/people/{mine.id}/absences")
    assert resp.status_code == 403
    assert "Olaf" not in resp.text
    assert "Bas" not in resp.text
    resp = await client.patch(f"/api/absences/{made['id']}", json={"cancelled": True})
    assert resp.status_code == 404
    assert "Olaf" not in resp.text

    # The substitute sees only the absence he covers, and cannot change it.
    as_person(cover)
    listed = (await client.get(f"/api/people/{mine.id}/absences")).json()
    assert [item["id"] for item in listed["items"]] == [made["id"]]
    assert listed["items"][0]["may_change"] is False
    assert listed["may_record"] is False
    assert other["substitute_name"] not in str(listed)
    resp = await client.patch(f"/api/absences/{made['id']}", json={"cancelled": True})
    assert resp.status_code == 403

    for person in (boss, beheerder, mine):
        as_person(person)
        listed = (await client.get(f"/api/people/{mine.id}/absences")).json()
        assert len(listed["items"]) == 2

    as_person(beheerder)
    resp = await client.post(
        f"/api/people/{mine.id}/absences", json=_body(cover, 40, 41)
    )
    assert resp.status_code == 403


async def test_cancelled_absence_is_hidden_from_the_substitute(client, team, as_person):
    _boss, mine, cover, _stranger, _beheerder = team
    as_person(mine)
    made = (
        await client.post(f"/api/people/{mine.id}/absences", json=_body(cover))
    ).json()
    resp = await client.patch(f"/api/absences/{made['id']}", json={"cancelled": True})
    assert resp.status_code == 200
    assert resp.json()["cancelled"] is True
    assert resp.json()["may_change"] is False
    as_person(cover)
    resp = await client.get(f"/api/people/{mine.id}/absences")
    assert resp.status_code == 403
