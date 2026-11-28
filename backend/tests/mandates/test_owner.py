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

REGULATION = "mandaatregeling_voorbeeld"
SETTINGS = "/api/instance-settings"
NOT_OWNER = "Alleen de eigenaar van de organisatie legt deze functie vast."


@pytest.fixture(autouse=True)
def stub_engine(monkeypatch):
    def evaluate(law_yaml, outputs, params, on, **_):
        allowed = params["functie"] in ("directeur-generaal", "directeur agentschap")
        return regelrecht.Evaluation(
            outputs={"mag_vaststellen": allowed},
            law_id=REGULATION,
            article=None,
            engine_version="test",
            regulation_hash=None,
            receipt={},
        )

    monkeypatch.setattr(regelrecht, "evaluate", evaluate)


@pytest.fixture
def as_person(client):
    def _as(person):
        client.cookies.set(DEV_PERSON_COOKIE, str(person.id))
        return client

    return _as


async def _choose(db) -> None:
    await instance_settings.set_values(
        db, {service.MANDATE_REGULATION.key: REGULATION}, actor=None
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
    assert await service.may_adopt(db_session, first.id)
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
        await owner.set_first_owner(db_session, "b@example.org", "directeur agentschap")
    assert str(error.value) == "Er is al een eigenaar van de organisatie."


async def test_first_owner_needs_a_regulation_a_person_and_an_adopting_title(
    db_session, create_person
):
    await create_person("a@example.org", name="A")
    with pytest.raises(DomainValidationError) as error:
        await owner.set_first_owner(db_session, "a@example.org", "directeur-generaal")
    assert "mandaatregeling" in str(error.value)
    await _choose(db_session)
    with pytest.raises(DomainValidationError):
        await owner.set_first_owner(
            db_session, "niemand@example.org", "directeur-generaal"
        )
    with pytest.raises(DomainValidationError):
        await owner.set_first_owner(db_session, "a@example.org", "teamleider")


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


async def test_hr_cannot_record_an_adopting_title_but_the_owner_can(
    db_session, create_person
):
    await _choose(db_session)
    boss = await _owner(db_session, create_person)
    hr = await create_person("hr@example.org", name="H", functions=["hr"])
    target = await create_person("t@example.org", name="T")
    start = clock.today()
    with pytest.raises(DomainValidationError) as error:
        await function_titles.record(
            db_session, target.id, "Directeur Agentschap", start, None, actor=hr
        )
    assert str(error.value) == NOT_OWNER
    row = await function_titles.record(
        db_session, target.id, "Directeur Agentschap", start, None, actor=boss
    )
    with pytest.raises(DomainValidationError) as error:
        await function_titles.end(db_session, target.id, row.id, start, actor=hr)
    assert str(error.value) == NOT_OWNER
    await function_titles.end(db_session, target.id, row.id, start, actor=boss)
    await function_titles.record(
        db_session, target.id, "Jurist", start + timedelta(days=1), None, actor=hr
    )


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
    assert (await client.put(url)).status_code == 204
    assert (await client.delete(url)).status_code == 204
    assert (await client.put(f"/api/people/{boss.id}/functions/hr")).status_code == 200


async def test_only_the_owner_switches_the_regulation_after_an_adoption(
    client, db_session, create_person, as_person
):
    beheerder = await create_person("b@example.org", name="B", functions=["beheerder"])
    as_person(beheerder)
    key = service.MANDATE_REGULATION.key
    assert (
        await client.patch(SETTINGS, json={"values": {key: REGULATION}})
    ).status_code == 200
    boss = await _owner(db_session, create_person)
    await service.adopt(
        db_session,
        regulations.versions(REGULATION)[0].valid_from,
        clock.today(),
        actor=boss,
    )
    clear = {"values": {key: ""}}
    resp = await client.patch(SETTINGS, json=clear)
    assert resp.status_code == 403
    as_person(boss)
    resp = await client.patch(SETTINGS, json=clear)
    assert resp.status_code == 200, resp.text
