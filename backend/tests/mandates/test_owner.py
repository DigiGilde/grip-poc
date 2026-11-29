from __future__ import annotations

from datetime import timedelta

import pytest
from sqlalchemy import select

from grip.core import clock
from grip.core.auth import DEV_PERSON_COOKIE
from grip.integrations import regelrecht
from grip.mandates import owner, regulations, service
from grip.models.audit_log import AuditLog
from grip.services import function_titles, instance_settings
from grip.services.errors import DomainValidationError
from tests.mandates.stub_engine import contract_engine

pytestmark = pytest.mark.usefixtures("example_regulation")
REGULATION = "mandaatregeling_voorbeeld"
SETTINGS = "/api/instance-settings"


@pytest.fixture(autouse=True)
def stub_engine(monkeypatch):
    monkeypatch.setattr(
        regelrecht,
        "evaluate",
        contract_engine({"directeur-generaal": None, "directeur agentschap": None}),
    )


@pytest.fixture
def as_person(client):
    def _as(person):
        client.cookies.set(DEV_PERSON_COOKIE, str(person.id))
        return client

    return _as


async def _choose(db) -> None:
    await instance_settings.set_values(
        db,
        {
            service.MANDATE_REGULATIONS.key: [REGULATION],
            service.ORGANISATION_PART.key: "odi",
            service.HEAD_FUNCTION.key: "directeur-generaal",
        },
        actor=None,
    )


async def _owner(db, create_person, email="owner@example.org"):
    person = await create_person(email, name="Olga Owner")
    await owner.set_first_owner(db, email, "Directeur-Generaal")
    return person


async def test_first_owner_is_set_once_and_audited_as_bootstrap(
    db_session, create_person
):
    await _choose(db_session)
    first = await create_person("a@example.org", name="A")
    await create_person("b@example.org", name="B")
    row = await owner.set_first_owner(
        db_session, " A@Example.org ", "Directeur-Generaal"
    )
    assert row.person_id == first.id
    assert row.title == "directeur-generaal"
    assert row.recorded_by_id is None
    assert await service.is_owner(db_session, first.id)
    audit = (
        (
            await db_session.execute(
                select(AuditLog).where(AuditLog.entity == "person_function_title")
            )
        )
        .scalars()
        .all()
    )
    assert any("bootstrap" in str(a.note) for a in audit)
    with pytest.raises(DomainValidationError) as error:
        await owner.set_first_owner(db_session, "b@example.org", "directeur-generaal")
    assert str(error.value) == "Er is al een eigenaar van de organisatie."


async def test_first_owner_needs_a_head_a_person_and_the_head_function(
    db_session, create_person
):
    await create_person("a@example.org", name="A")
    with pytest.raises(DomainValidationError) as error:
        await owner.set_first_owner(db_session, "a@example.org", "directeur-generaal")
    assert str(error.value) == "Stel eerst de functie van het hoofd in."
    await _choose(db_session)
    with pytest.raises(DomainValidationError):
        await owner.set_first_owner(
            db_session, "niemand@example.org", "directeur-generaal"
        )
    for other in ("teamleider", "directeur agentschap"):
        with pytest.raises(DomainValidationError) as error:
            await owner.set_first_owner(db_session, "a@example.org", other)
        assert str(error.value) == "Dit is niet de functie van het hoofd."


async def test_an_ended_owner_function_lets_a_new_first_owner_be_set(
    db_session, create_person
):
    await _choose(db_session)
    await create_person("a@example.org", name="A")
    await create_person("b@example.org", name="B")
    row = await owner.set_first_owner(db_session, "a@example.org", "directeur-generaal")
    row.start_date = clock.today() - timedelta(days=6)
    row.end_date = clock.today() - timedelta(days=1)
    await db_session.flush()
    await owner.set_first_owner(db_session, "b@example.org", "directeur-generaal")


async def test_the_first_owner_needs_no_engine(db_session, create_person, monkeypatch):
    def down(*_args, **_kwargs):
        raise regelrecht.RuleEngineUnavailable("down")

    monkeypatch.setattr(regelrecht, "evaluate", down)
    await _choose(db_session)
    await create_person("a@example.org", name="A")
    await owner.set_first_owner(db_session, "a@example.org", "directeur-generaal")


async def test_an_owner_function_that_starts_later_counts(db_session, create_person):
    await _choose(db_session)
    await create_person("a@example.org", name="A")
    await create_person("b@example.org", name="B")
    row = await owner.set_first_owner(db_session, "a@example.org", "directeur-generaal")
    row.start_date = clock.today() + timedelta(days=7)
    await db_session.flush()
    with pytest.raises(DomainValidationError) as error:
        await owner.set_first_owner(db_session, "b@example.org", "directeur-generaal")
    assert str(error.value) == "Er is al een eigenaar van de organisatie."


async def test_an_inactive_owner_does_not_count(db_session, create_person):
    await _choose(db_session)
    first = await create_person("a@example.org", name="A")
    await create_person("b@example.org", name="B")
    await owner.set_first_owner(db_session, "a@example.org", "directeur-generaal")
    first.is_active = False
    await db_session.flush()
    assert not await service.is_owner(db_session, first.id)
    await owner.set_first_owner(db_session, "b@example.org", "directeur-generaal")


async def test_only_the_owner_records_and_ends_an_adopting_title(
    client, db_session, create_person, as_person
):
    hr = await create_person("hr@example.org", name="H", functions=["hr"])
    beheerder = await create_person("b@example.org", name="B", functions=["beheerder"])
    target = await create_person("t@example.org", name="T")
    url = f"/api/people/{target.id}/function-titles"
    # A function with mandate from the decree.
    adopting = {"title": "Directeur Agentschap", "start_date": "2026-01-01"}
    await _choose(db_session)
    await service.adopt(
        db_session,
        REGULATION,
        regulations.versions(REGULATION)[0].valid_from,
        clock.today(),
    )
    boss = await _owner(db_session, create_person)
    for who in (hr, beheerder):
        as_person(who)
        assert (await client.post(url, json=adopting)).status_code == 403
    as_person(boss)
    assert (await client.post(url, json=adopting)).status_code == 201
    own = f"/api/people/{boss.id}/function-titles"
    assert (await client.post(own, json=adopting)).status_code == 403
    [row] = await function_titles.history(db_session, target.id)
    end = f"{url}/{row.id}/end"
    as_person(hr)
    assert (await client.post(end, json={"end_date": "2026-06-30"})).status_code == 403
    as_person(boss)
    resp = await client.post(end, json={"end_date": "2026-06-30"})
    assert resp.status_code == 200


async def _adopted(db) -> None:
    await _choose(db)
    await service.adopt(
        db, REGULATION, regulations.versions(REGULATION)[0].valid_from, clock.today()
    )


async def test_hr_still_records_an_ordinary_title(
    client, db_session, create_person, as_person
):
    await _adopted(db_session)
    hr = await create_person("hr@example.org", name="H", functions=["hr"])
    target = await create_person("t@example.org", name="T")
    as_person(hr)
    resp = await client.post(
        f"/api/people/{target.id}/function-titles",
        json={"title": "Jurist", "start_date": "2026-01-01"},
    )
    assert resp.status_code == 201


async def test_before_the_platform_set_up_the_mandate_nobody_records_a_title(
    client, db_session, create_person, as_person
):
    hr = await create_person("hr@example.org", name="H", functions=["hr"])
    beheerder = await create_person("b@example.org", name="B", functions=["beheerder"])
    target = await create_person("t@example.org", name="T")
    url = f"/api/people/{target.id}/function-titles"
    for who in (hr, beheerder):
        as_person(who)
        for title in ("directeur", "secretaris-generaal", "jurist"):
            resp = await client.post(
                url, json={"title": title, "start_date": "2026-01-01"}
            )
            assert resp.status_code == 403, (who.name, title)
            assert resp.json()["detail"].startswith(
                "Er kan nog geen functie worden vastgelegd"
            )
    as_person(hr)
    body = (await client.get(url)).json()
    assert body["may_record"] is False
    assert await function_titles.history(db_session, target.id) == []


async def test_owner_grants_and_revokes_hr_beheerder_gets_403(
    client, db_session, create_person, as_person
):
    await _choose(db_session)
    boss = await _owner(db_session, create_person)
    beheerder = await create_person("b@example.org", name="B", functions=["beheerder"])
    target = await create_person("t@example.org", name="T")
    url = f"/api/people/{target.id}/functions/hr"
    as_person(beheerder)
    assert (await client.put(url)).status_code == 403
    assert (await client.delete(url)).status_code == 403
    planner = f"/api/people/{target.id}/functions/planner"
    assert (await client.put(planner)).status_code == 200
    as_person(boss)
    # The owner reads the roster view of the person, with what she may grant.
    granted = await client.put(url)
    assert granted.status_code == 200
    assert granted.json()["may_grant"] == ["hr"]
    assert "functions" not in granted.json()
    assert (await client.delete(url)).status_code == 200
    assert (await client.put(f"/api/people/{boss.id}/functions/hr")).status_code == 200


async def test_nobody_switches_the_mandate_through_the_settings(
    client, db_session, create_person, as_person
):
    beheerder = await create_person("b@example.org", name="B", functions=["beheerder"])
    await _adopted(db_session)
    boss = await _owner(db_session, create_person)
    key = service.MANDATE_REGULATIONS.key
    head = service.HEAD_FUNCTION.key
    for who in (beheerder, boss):
        as_person(who)
        for values in (
            {key: []},
            {key: ["mandaatbesluit_bzk_2025"]},
            {head: "teamleider"},
            {service.ORGANISATION_PART.key: "bzk kerndepartement en abd"},
            {head: "teamleider", "quote.reference_prefix": "X"},
        ):
            resp = await client.patch(SETTINGS, json={"values": values})
            assert resp.status_code == 403, (who.name, values)
    # An unchanged value is no change: the beheerder saves other settings.
    as_person(beheerder)
    same = {"values": {key: [REGULATION], "quote.reference_prefix": "X"}}
    assert (await client.patch(SETTINGS, json=same)).status_code == 200
    assert await service.head_function(db_session) == "directeur-generaal"
