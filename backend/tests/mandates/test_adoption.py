from __future__ import annotations

import shutil
from datetime import date, timedelta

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
from grip.core import clock
from grip.core.auth import DEV_PERSON_COOKIE
from grip.integrations import regelrecht
from grip.mandates import regulations, service
from grip.models.audit_log import AuditLog
from grip.models.function_title import PersonFunctionTitle
from grip.models.mandate_adoption import MandateAdoption
from grip.services import function_titles, instance_settings
from grip.services.errors import DomainValidationError
from tests.mandates.stub_engine import contract_engine

pytestmark = pytest.mark.usefixtures("example_regulation")
REGULATION = "mandaatregeling_voorbeeld"
VALID_FROM = date(2026, 1, 1)
BZK = "mandaatbesluit_bzk_2025"
EZK = "besluit_mandaat_volmacht_machtiging_ezk"
DIGITAL = "tijdelijk_besluit_digitale_zaken_ezk_2026"
URL = "/api/instance-settings/mandate-regulation"
DSO = "dg digitale samenleving en overheid"


@pytest.fixture
def stub_engine(monkeypatch):
    """The engine gives a directeur-generaal mandate from the decree."""
    asked: list = []
    monkeypatch.setattr(
        regelrecht,
        "evaluate",
        contract_engine({"directeur-generaal": 1_000_000_000}, seen=asked),
    )
    return asked


async def _choose(db, ids=(REGULATION,), part="odi", head="directeur") -> None:
    await instance_settings.set_values(
        db,
        {
            service.MANDATE_REGULATIONS.key: list(ids),
            service.ORGANISATION_PART.key: part,
            service.HEAD_FUNCTION.key: head,
        },
        actor=None,
    )


async def _holding(db, create_person, email: str, title: str, functions=()):
    person = await create_person(email, name=email, functions=list(functions))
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


async def test_the_platform_adopts_and_the_adoption_names_version_and_hash(
    db_session,
):
    await _choose(db_session)
    row = await service.adopt(db_session, REGULATION, VALID_FROM, date(2026, 3, 1))
    assert row.version == VALID_FROM
    assert row.effective_from == date(2026, 3, 1)
    assert row.regulation_sha256 == regulations.version(REGULATION, VALID_FROM).sha256
    assert row.adopted_by_id is None
    assert row.function_title == ""
    [audit] = (
        (
            await db_session.execute(
                select(AuditLog).where(AuditLog.entity == "mandate_adoption")
            )
        )
        .scalars()
        .all()
    )
    assert audit.actor_id is None
    assert audit.new_value["source"] == "platform"


async def test_nobody_adopts_through_the_api(
    client, db_session, create_person, as_person, stub_engine
):
    await _choose(db_session)
    owner = await _holding(db_session, create_person, "d@example.org", "directeur")
    beheerder = await create_person("b@example.org", name="B", functions=["beheerder"])
    for person in (owner, beheerder):
        as_person(person)
        resp = await client.post(
            f"{URL}/adoptions",
            json={"version": VALID_FROM.isoformat(), "effective_from": "2026-03-01"},
        )
        # The route is gone: the platform adopts with `just vaststellen`.
        assert resp.status_code == 404
        body = (await client.get(URL)).json()
        assert "may_adopt" not in body
        assert [v["valid_from"] for v in body["versions"]] == ["2026-01-01"]
    assert await service.adoptions(db_session) == []


async def test_adopt_refuses_in_dutch(db_session):
    with pytest.raises(DomainValidationError, match="staat niet in"):
        await service.adopt(db_session, REGULATION, VALID_FROM, VALID_FROM)
    await _choose(db_session)
    with pytest.raises(DomainValidationError, match="bestaat niet"):
        await service.adopt(db_session, REGULATION, date(1999, 1, 1), VALID_FROM)
    with pytest.raises(DomainValidationError, match="vóór de datum"):
        await service.adopt(
            db_session, REGULATION, VALID_FROM, VALID_FROM - timedelta(days=1)
        )


async def test_in_force_takes_latest_adoption_on_or_before_the_day(db_session):
    assert await service.in_force(db_session, date(2026, 6, 1)) is None
    await _choose(db_session)
    assert await service.in_force(db_session, date(2026, 6, 1)) is None
    first = await service.adopt(db_session, REGULATION, VALID_FROM, date(2026, 2, 1))
    second = await service.adopt(db_session, REGULATION, VALID_FROM, date(2026, 5, 1))
    assert await service.in_force(db_session, date(2026, 1, 31)) is None
    found = await service.in_force(db_session, date(2026, 2, 1))
    assert found is not None
    assert found.adoption.id == first.id
    found = await service.in_force(db_session, date(2026, 5, 1))
    assert found is not None
    assert found.adoption.id == second.id
    assert found.regulation.sha256 == second.regulation_sha256
    assert isinstance(found.adoption, MandateAdoption)


async def test_laws_in_force_have_an_adoption_for_each_regulation(
    db_session, monkeypatch, tmp_path
):
    await _choose(db_session, (EZK, DIGITAL, BZK), DSO)
    await service.adopt(db_session, EZK, date(2025, 8, 1), date(2025, 8, 1))
    await service.adopt(db_session, EZK, date(2026, 2, 23), date(2026, 2, 23))
    await service.adopt(db_session, DIGITAL, date(2026, 2, 23), date(2026, 2, 23))
    # The BZK decree was never adopted: nothing is in force.
    assert await service.laws_in_force(db_session, date(2026, 3, 1)) is None
    await service.adopt(db_session, BZK, date(2025, 7, 1), date(2025, 7, 1))

    before = await service.laws_in_force(db_session, date(2026, 2, 1))
    assert before.main.adoption.version == date(2025, 8, 1)
    # The tijdelijk besluit does not apply yet, so it is not passed along.
    assert [o.adoption.regulation_id for o in before.others] == [BZK]
    after = await service.laws_in_force(db_session, date(2026, 3, 1))
    assert after.main.adoption.version == date(2026, 2, 23)
    assert [o.adoption.regulation_id for o in after.others] == [DIGITAL, BZK]
    assert after.extra_laws == (
        regulations.version(DIGITAL, date(2026, 2, 23)).yaml,
        regulations.version(BZK, date(2025, 7, 1)).yaml,
    )

    copy = tmp_path / "regels"
    shutil.copytree(regulations.REGULATIONS_DIR, copy)
    path = copy / "nl" / "ministeriele_regeling" / BZK / "2025-07-01.yaml"
    path.write_text(path.read_text() + "\n# edited\n")
    monkeypatch.setattr(regulations, "REGULATIONS_DIR", copy)
    with pytest.raises(service.RegulationChanged):
        await service.laws_in_force(db_session, date(2026, 3, 1))


async def test_the_mandate_settings_are_listed_and_only_the_platform_sets_them(
    client, db_session, create_person, as_person
):
    beheerder = await create_person("b@example.org", name="B", functions=["beheerder"])
    as_person(beheerder)
    resp = await client.get("/api/instance-settings")
    items = {i["key"]: i for i in resp.json()["items"]}
    assert items["mandate.regulations"]["default"] == []
    assert "mandate.regulation" not in items
    assert items["mandate.organisation_part"]["default"] == ""
    assert items["mandate.head_function"]["default"] == ""
    for key, value in (
        ("mandate.regulations", [BZK]),
        ("mandate.organisation_part", "odi"),
        ("mandate.head_function", "directeur"),
    ):
        resp = await client.patch(
            "/api/instance-settings", json={"values": {key: value}}
        )
        assert resp.status_code == 403, key
    assert not await service.is_configured(db_session)

    await service.configure(
        db_session,
        organisation_part=" ODI ",
        head_function="Directeur",
        regulation_ids=[BZK],
    )
    assert await service.is_configured(db_session)
    assert await service.regulation_ids(db_session) == [BZK]
    # The part as the platform spells it, trimmed; the head's function lowered.
    assert await service.organisation_part(db_session) == "ODI"
    assert await service.head_function(db_session) == "directeur"
    [audit] = (
        (
            await db_session.execute(
                select(AuditLog).where(AuditLog.entity == "instance_setting")
            )
        )
        .scalars()
        .all()
    )
    assert audit.actor_id is None
    assert audit.note == "platform"
    for wrong in (["onbekend"], BZK, [BZK, BZK], []):
        with pytest.raises(DomainValidationError):
            await service.configure(
                db_session,
                organisation_part="odi",
                head_function="directeur",
                regulation_ids=wrong,
            )
    with pytest.raises(DomainValidationError):
        await service.configure(
            db_session, organisation_part=" ", head_function="x", regulation_ids=[BZK]
        )


async def test_nobody_changes_the_mandate_settings_through_the_api(
    client, db_session, create_person, as_person
):
    await _choose(db_session)
    await service.adopt(db_session, REGULATION, VALID_FROM, VALID_FROM)
    owner = await _holding(db_session, create_person, "d@example.org", "directeur")
    beheerder = await create_person("b@example.org", name="B", functions=["beheerder"])
    for person in (beheerder, owner):
        as_person(person)
        for key, value in (
            ("mandate.head_function", "teamleider"),
            ("mandate.organisation_part", "bzk kerndepartement en abd"),
            ("mandate.regulations", [BZK]),
        ):
            resp = await client.patch(
                "/api/instance-settings", json={"values": {key: value}}
            )
            assert resp.status_code == 403, key
    assert await service.head_function(db_session) == "directeur"


async def test_the_owner_and_the_beheerder_read_the_regulation_hr_does_not(
    client, db_session, create_person, as_person, stub_engine
):
    await _choose(db_session)
    owner = await _holding(db_session, create_person, "o@example.org", "Directeur")
    as_person(owner)
    resp = await client.get(URL)
    assert resp.status_code == 200
    assert set(resp.json()) == {
        "regulation_id",
        "versions",
        "adoptions",
        "name",
        "available",
        "in_force",
        "organisation_part",
        "head_function",
        "regulations",
        "sources",
    }
    hr = await create_person("hr@example.org", name="H", functions=["hr"])
    as_person(hr)
    assert (await client.get(URL)).status_code == 403


async def test_a_missing_regulation_file_leaves_the_owner_but_no_mandate(
    client, db_session, create_person, as_person, stub_engine, monkeypatch, tmp_path
):
    await _choose(db_session)
    await service.adopt(db_session, REGULATION, VALID_FROM, VALID_FROM)
    owner = await _holding(db_session, create_person, "d@example.org", "directeur")
    general = await _holding(
        db_session, create_person, "g@example.org", "directeur-generaal"
    )
    copy = tmp_path / "regels"
    shutil.copytree(regulations.REGULATIONS_DIR, copy)
    monkeypatch.setattr(regulations, "REGULATIONS_DIR", copy)
    folder = copy / "nl" / "beleidsregel" / REGULATION
    (folder / "2026-01-01.yaml").rename(folder / "niet-een-datum.yaml")
    outcome = await service.covers(
        db_session, general.id, service.ACCEPT_QUOTE, 1, clock.today()
    )
    assert outcome.reason == "unavailable"
    assert await service.title_needs_owner(db_session, "teamleider")
    as_person(owner)
    assert (await client.get(URL)).status_code == 200


async def test_read_rule_is_for_the_owner_and_the_beheerder():
    owner = Subject.for_person(_uuid(), frozenset())
    beheerder = Subject.for_person(_uuid(), frozenset({"beheerder"}))
    other = Subject.for_person(_uuid(), frozenset({"hr", "lezer"}))
    decider = LocalDecider(
        InMemoryRelationSource(organisation_owners={owner.person_id})
    )
    read = Action.READ_MANDATE_REGULATION
    owner_reads = await decide(decider, owner, read, Resource.instance())
    assert owner_reads.reason == "organisation:owner"
    beheerder_reads = await decide(decider, beheerder, read, Resource.instance())
    assert beheerder_reads.reason == "function:beheerder"
    assert not (await decide(decider, other, read, Resource.instance())).allowed


def _uuid():
    from uuid import uuid4

    return uuid4()


async def test_no_caller_clears_the_regulations_after_an_adoption(db_session):
    await _choose(db_session)
    await service.adopt(db_session, REGULATION, VALID_FROM, VALID_FROM)
    with pytest.raises(DomainValidationError) as error:
        await instance_settings.set_values(
            db_session, {service.MANDATE_REGULATIONS.key: []}, actor=None
        )
    assert str(error.value) == (
        "Na een vaststelling blijft er een mandaatregeling gekozen."
    )
    assert await service.chosen(db_session) == REGULATION


async def test_titles_only_the_owner_records(db_session, stub_engine):
    # Before the platform set up the mandate every title counts.
    for title in ("directeur", "secretaris-generaal", "jurist"):
        assert await service.title_needs_owner(db_session, title)
    assert stub_engine == []
    await _choose(db_session)
    assert await service.title_needs_owner(db_session, " Directeur ")
    # Set up but not adopted: the decree cannot say yet, so the owner records.
    assert await service.title_needs_owner(db_session, "teamleider")
    await service.adopt(db_session, REGULATION, VALID_FROM, VALID_FROM)
    # The empty probe for "some ordinary title" never asks the engine.
    assert not await service.title_needs_owner(db_session, "  ")
    assert await service.title_needs_owner(db_session, "directeur-generaal")
    assert await service.title_needs_owner(db_session, "directeur-generaal")
    assert not await service.title_needs_owner(db_session, "teamleider")
    # The titles the decree names as a substitute: asked once, for no function.
    assert [params["functie"] for _, params in stub_engine] == [
        "directeur-generaal",
        "teamleider",
        "",
    ]


async def test_a_failure_of_the_decree_question_is_not_remembered(
    db_session, monkeypatch
):
    def down(*_args, **_kwargs):
        raise regelrecht.RuleEngineUnavailable("down")

    await _choose(db_session)
    await service.adopt(db_session, REGULATION, VALID_FROM, VALID_FROM)
    monkeypatch.setattr(regelrecht, "evaluate", down)
    assert await service.title_needs_owner(db_session, "teamleider")
    assert len(service._REMEMBERED._items) == 0
    service.reset_engine_breaker()


@pytest.mark.needs_regelrecht
async def test_real_engine_names_the_titles_only_the_owner_records(db_session):
    await _choose(db_session, (BZK,), "odi", "directeur")
    await service.adopt(db_session, BZK, date(2026, 2, 23), date(2026, 2, 23))
    assert await service.title_needs_owner(db_session, "directeur")
    # A substitute under the decree acts on the absent's mandate (7.10).
    assert await service.title_needs_owner(db_session, "Plaatsvervangend directeur")
    for title in ("manager organisatie-eenheid", "teamleider", "jurist"):
        assert not await service.title_needs_owner(db_session, title), title
    await _choose(db_session, (BZK,), "bzk kerndepartement en abd", "x")
    for title in ("secretaris-generaal", "directeur-generaal", "directeur"):
        assert await service.title_needs_owner(db_session, title), title
    assert not await service.title_needs_owner(db_session, "afdelingshoofd")
