from __future__ import annotations

from datetime import date, timedelta

import pytest

from grip.access import (
    Action,
    InMemoryRelationSource,
    LocalDecider,
    Resource,
    Subject,
    decide,
)
from grip.core import clock
from grip.core.auth import DEV_PERSON_COOKIE
from grip.integrations import regelrecht
from grip.mandates import regulations, service
from grip.models.function_title import PersonFunctionTitle
from grip.models.mandate_adoption import MandateAdoption
from grip.services import function_titles, instance_settings
from grip.services.errors import DomainValidationError

REGULATION = "mandaatregeling_voorbeeld"
VALID_FROM = date(2026, 1, 1)
URL = "/api/instance-settings/mandate-regulation"


@pytest.fixture
def stub_engine(monkeypatch):
    """The engine answers as the example regulation does, without a process."""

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


async def _choose(db, regulation: str = REGULATION) -> None:
    await instance_settings.set_values(
        db, {service.MANDATE_REGULATION.key: regulation}, actor=None
    )


async def _holding(db, create_person, email: str, title: str):
    person = await create_person(email, name=email, functions=[])
    db.add(
        PersonFunctionTitle(
            person_id=person.id,
            title=function_titles.normalise(title),
            start_date=clock.today() - timedelta(days=30),
        )
    )
    await db.flush()
    return person


@pytest.fixture
def as_person(client):
    def _as(person):
        client.cookies.set(DEV_PERSON_COOKIE, str(person.id))
        return client

    return _as


async def test_director_adopts_and_adoption_names_version_hash_and_function(
    client, db_session, create_person, as_person, stub_engine
):
    await _choose(db_session)
    director = await _holding(
        db_session, create_person, "d@example.org", "Directeur  Agentschap"
    )
    as_person(director)
    resp = await client.post(
        f"{URL}/adoptions",
        json={"version": VALID_FROM.isoformat(), "effective_from": "2026-03-01"},
    )
    assert resp.status_code == 201, resp.text
    [adoption] = resp.json()["adoptions"]
    assert adoption["version"] == "2026-01-01"
    assert (
        adoption["regulation_sha256"]
        == regulations.version(REGULATION, VALID_FROM).sha256
    )
    assert adoption["function_title"] == "directeur agentschap"
    assert adoption["adopted_by_id"] == str(director.id)
    assert resp.json()["regulation_id"] == REGULATION
    assert resp.json()["may_adopt"] is True


async def test_other_function_gets_403(
    client, db_session, create_person, as_person, stub_engine
):
    await _choose(db_session)
    as_person(await _holding(db_session, create_person, "x@example.org", "directeur"))
    resp = await client.post(
        f"{URL}/adoptions",
        json={"version": VALID_FROM.isoformat(), "effective_from": "2026-03-01"},
    )
    assert resp.status_code == 403
    assert (await client.get(URL)).status_code == 403


async def test_no_function_and_no_regulation_chosen_cannot_adopt(
    db_session, create_person, stub_engine
):
    director = await _holding(
        db_session, create_person, "d@example.org", "directeur-generaal"
    )
    assert not await service.may_adopt(db_session, director.id)
    await _choose(db_session)
    assert await service.may_adopt(db_session, director.id)
    bare = await create_person("b@example.org", name="B")
    assert not await service.may_adopt(db_session, bare.id)


async def test_engine_unavailable_fails_closed(db_session, create_person, monkeypatch):
    def unavailable(*_a, **_k):
        raise regelrecht.RuleEngineUnavailable("gone")

    monkeypatch.setattr(regelrecht, "evaluate", unavailable)
    await _choose(db_session)
    director = await _holding(
        db_session, create_person, "d@example.org", "directeur-generaal"
    )
    assert not await service.may_adopt(db_session, director.id)


async def test_adopt_refuses_in_dutch(db_session, create_person, stub_engine):
    director = await _holding(
        db_session, create_person, "d@example.org", "directeur-generaal"
    )
    with pytest.raises(DomainValidationError, match="geen mandaatregeling gekozen"):
        await service.adopt(db_session, VALID_FROM, VALID_FROM, actor=director)
    await _choose(db_session)
    with pytest.raises(DomainValidationError, match="bestaat niet"):
        await service.adopt(db_session, date(1999, 1, 1), VALID_FROM, actor=director)
    with pytest.raises(DomainValidationError, match="vóór de datum"):
        await service.adopt(
            db_session, VALID_FROM, VALID_FROM - timedelta(days=1), actor=director
        )


async def test_in_force_takes_latest_adoption_on_or_before_the_day(
    db_session, create_person, stub_engine
):
    director = await _holding(
        db_session, create_person, "d@example.org", "directeur-generaal"
    )
    assert await service.in_force(db_session, date(2026, 6, 1)) is None
    await _choose(db_session)
    assert await service.in_force(db_session, date(2026, 6, 1)) is None
    first = await service.adopt(
        db_session, VALID_FROM, date(2026, 2, 1), actor=director
    )
    second = await service.adopt(
        db_session, VALID_FROM, date(2026, 5, 1), actor=director
    )
    assert await service.in_force(db_session, date(2026, 1, 31)) is None
    found = await service.in_force(db_session, date(2026, 2, 1))
    assert found is not None and found.adoption.id == first.id
    found = await service.in_force(db_session, date(2026, 5, 1))
    assert found is not None and found.adoption.id == second.id
    assert found.regulation.sha256 == second.regulation_sha256
    assert isinstance(found.adoption, MandateAdoption)


async def test_adoption_is_audited(db_session, create_person, stub_engine):
    from sqlalchemy import select

    from grip.models.audit_log import AuditLog

    director = await _holding(
        db_session, create_person, "d@example.org", "directeur-generaal"
    )
    await _choose(db_session)
    await service.adopt(db_session, VALID_FROM, VALID_FROM, actor=director)
    entities = (await db_session.execute(select(AuditLog.entity))).scalars().all()
    assert "mandate_adoption" in entities


async def test_beheerder_sees_regulation_but_may_not_adopt(
    client, db_session, create_person, as_person, stub_engine
):
    await _choose(db_session)
    as_person(await create_person("b@example.org", name="B", functions=["beheerder"]))
    resp = await client.get(URL)
    assert resp.status_code == 200
    body = resp.json()
    assert body["may_adopt"] is False
    assert [v["valid_from"] for v in body["versions"]] == ["2026-01-01"]
    resp = await client.post(
        f"{URL}/adoptions",
        json={"version": VALID_FROM.isoformat(), "effective_from": "2026-03-01"},
    )
    assert resp.status_code == 403


async def test_mandate_regulation_setting_is_listed_for_the_beheerder(
    client, db_session, create_person, as_person
):
    as_person(await create_person("b@example.org", name="B", functions=["beheerder"]))
    resp = await client.get("/api/instance-settings")
    item = next(i for i in resp.json()["items"] if i["key"] == "mandate.regulation")
    assert item["label"] == "Mandaatregeling"
    resp = await client.patch(
        "/api/instance-settings", json={"values": {"mandate.regulation": REGULATION}}
    )
    assert resp.status_code == 200, resp.text
    resp = await client.patch(
        "/api/instance-settings", json={"values": {"mandate.regulation": "onbekend"}}
    )
    assert resp.status_code == 422


@pytest.mark.needs_regelrecht
async def test_real_engine_lets_a_director_general_adopt(db_session, create_person):
    await _choose(db_session)
    director = await _holding(
        db_session, create_person, "d@example.org", "directeur-generaal"
    )
    plain = await _holding(db_session, create_person, "p@example.org", "teamleider")
    assert await service.may_adopt(db_session, director.id)
    assert not await service.may_adopt(db_session, plain.id)


async def test_rule_is_allow_for_adopter_and_no_grant_for_others():
    adopter, other = (
        Subject.for_person(_uuid(), frozenset()),
        Subject.for_person(_uuid(), frozenset()),
    )
    relations = InMemoryRelationSource(mandate_adopters={adopter.person_id})
    decider = LocalDecider(relations)
    allowed = await decide(
        decider, adopter, Action.ADOPT_MANDATE_REGULATION, Resource.instance()
    )
    assert allowed.allowed and allowed.reason == "mandate:adopter"
    denied = await decide(
        decider, other, Action.ADOPT_MANDATE_REGULATION, Resource.instance()
    )
    assert not denied.allowed and denied.reason == "no_grant"


def _uuid():
    from uuid import uuid4

    return uuid4()


async def test_missing_or_broken_regulation_file_fails_closed(
    client, db_session, create_person, as_person, stub_engine, monkeypatch, tmp_path
):
    import shutil

    await _choose(db_session)
    director = await _holding(
        db_session, create_person, "d@example.org", "directeur-generaal"
    )
    await service.adopt(db_session, VALID_FROM, VALID_FROM, actor=director)
    copy = tmp_path / "regels"
    shutil.copytree(regulations.REGULATIONS_DIR, copy)
    monkeypatch.setattr(regulations, "REGULATIONS_DIR", copy)
    folder = copy / "nl" / "beleidsregel" / REGULATION
    (folder / "2026-01-01.yaml").rename(folder / "niet-een-datum.yaml")
    assert not await service.may_adopt(db_session, director.id)
    as_person(director)
    assert (await client.get(URL)).status_code == 403
    beheerder = await create_person("b@example.org", name="B", functions=["beheerder"])
    as_person(beheerder)
    assert (await client.get(URL)).status_code == 200
    (folder / "niet-een-datum.yaml").unlink()
    assert not await service.may_adopt(db_session, director.id)
    as_person(director)
    assert (await client.get(URL)).status_code == 403


async def test_the_owner_and_the_beheerder_read_the_regulation_hr_does_not(
    client, db_session, create_person, as_person, stub_engine
):
    await _choose(db_session)
    owner = await _holding(
        db_session, create_person, "o@example.org", "directeur-generaal"
    )
    as_person(owner)
    resp = await client.get(URL)
    assert resp.status_code == 200
    assert set(resp.json()) == {
        "regulation_id",
        "versions",
        "adoptions",
        "may_adopt",
        "name",
        "available",
        "may_choose",
        "in_force",
    }
    assert resp.json()["may_adopt"] is True
    hr = await create_person("hr@example.org", name="H", functions=["hr"])
    as_person(hr)
    assert (await client.get(URL)).status_code == 403


async def test_read_rule_is_for_the_owner_and_the_beheerder():
    owner = Subject.for_person(_uuid(), frozenset())
    beheerder = Subject.for_person(_uuid(), frozenset({"beheerder"}))
    other = Subject.for_person(_uuid(), frozenset({"hr", "lezer"}))
    decider = LocalDecider(InMemoryRelationSource(mandate_adopters={owner.person_id}))
    read = Action.READ_MANDATE_REGULATION
    owner_reads = await decide(decider, owner, read, Resource.instance())
    assert owner_reads.reason == "organisation:owner"
    beheerder_reads = await decide(decider, beheerder, read, Resource.instance())
    assert beheerder_reads.reason == "function:beheerder"
    assert not (await decide(decider, other, read, Resource.instance())).allowed


async def test_no_caller_clears_the_regulation_after_an_adoption(
    db_session, create_person, stub_engine
):
    from grip.services.errors import DomainValidationError

    await _choose(db_session)
    director = await _holding(
        db_session, create_person, "d@example.org", "directeur-generaal"
    )
    await service.adopt(db_session, VALID_FROM, VALID_FROM, actor=director)
    with pytest.raises(DomainValidationError) as error:
        await instance_settings.set_values(
            db_session, {service.MANDATE_REGULATION.key: ""}, actor=None
        )
    assert str(error.value) == (
        "Na een vaststelling blijft er een mandaatregeling gekozen."
    )
    assert await service.chosen(db_session) == REGULATION


async def test_mag_vaststellen_is_asked_once_per_file_title_and_day(
    db_session, create_person, monkeypatch
):
    asked = []

    def evaluate(law_yaml, outputs, params, on, **_):
        asked.append(params["functie"])
        return regelrecht.Evaluation(
            outputs={"mag_vaststellen": params["functie"] == "directeur-generaal"},
            law_id=REGULATION,
            article=None,
            engine_version="test",
            regulation_hash=None,
            receipt={},
        )

    monkeypatch.setattr(regelrecht, "evaluate", evaluate)
    monkeypatch.setattr(regulations, "available", lambda: [REGULATION])
    await _choose(db_session)
    director = await _holding(
        db_session, create_person, "d@example.org", "directeur-generaal"
    )
    assert await service.may_adopt(db_session, director.id)
    assert await service.may_adopt(db_session, director.id)
    assert await service.is_adopting_title(db_session, "directeur-generaal")
    assert asked == ["directeur-generaal"]


async def test_a_failure_of_mag_vaststellen_is_not_remembered(
    db_session, create_person, monkeypatch
):
    def down(*_args, **_kwargs):
        raise regelrecht.RuleEngineUnavailable("down")

    await _choose(db_session)
    director = await _holding(
        db_session, create_person, "d@example.org", "directeur-generaal"
    )
    monkeypatch.setattr(regelrecht, "evaluate", down)
    assert not await service.may_adopt(db_session, director.id)
    assert len(service._ADOPT_CACHE) == 0
