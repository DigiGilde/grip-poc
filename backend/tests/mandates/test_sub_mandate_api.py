"""Giving and withdrawing a sub-mandate through the API, and a person's chains."""

from __future__ import annotations

from datetime import date, timedelta
from uuid import uuid4

import pytest
from sqlalchemy import func, select

from grip.chronicle.words import statement
from grip.chronicle.writer import SUBJECT_KIND, event_type
from grip.core import clock
from grip.core.auth import DEV_PERSON_COOKIE
from grip.integrations import regelrecht
from grip.mandates import grants, service, sub_mandates
from grip.models.function_title import PersonFunctionTitle
from grip.models.stream_event import StreamEvent
from grip.models.sub_mandate import SubMandate
from grip.services import instance_settings

pytestmark = pytest.mark.needs_regelrecht

BZK = "mandaatbesluit_bzk_2025"
VALID_FROM = date(2026, 2, 23)
NOT_IN_DECREE = "Dit ondermandaat past niet in het besluit."
HEAD = "hoofd van het onderdeel (voorbeeld)"
FORBIDDEN = "Je hebt hier geen toegang toe"


async def _holding(db, create_person, email, title, *, start=None, **kw):
    person = await create_person(email, name=kw.pop("name", email), **kw)
    db.add(
        PersonFunctionTitle(
            person_id=person.id,
            title=title,
            start_date=start or clock.today() - timedelta(days=60),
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


class Odi:
    """ODI under the BZK decree: a directeur with mandate from the decree, a
    manager and a teamleider under him, the owner, a lezer and the beheerder."""


@pytest.fixture
async def odi(db_session, create_person):
    await instance_settings.set_values(
        db_session,
        {
            service.MANDATE_REGULATIONS.key: [BZK],
            service.ORGANISATION_PART.key: "ODI",
            service.HEAD_FUNCTION.key: HEAD,
        },
        actor=None,
    )
    await service.adopt(db_session, BZK, VALID_FROM, VALID_FROM)
    found = Odi()
    found.director = await _holding(
        db_session, create_person, "d@example.org", "directeur", name="Dirk Voorbeeld"
    )
    found.manager = await _holding(
        db_session,
        create_person,
        "m@example.org",
        "manager organisatie-eenheid",
        manager_id=found.director.id,
        name="Mila Voorbeeld",
    )
    found.lead = await _holding(
        db_session,
        create_person,
        "t@example.org",
        "teamleider",
        manager_id=found.manager.id,
        name="Teun Voorbeeld",
    )
    found.owner = await _holding(db_session, create_person, "o@example.org", HEAD)
    found.lezer = await create_person("l@example.org", name="L", functions=["lezer"])
    found.beheerder = await create_person(
        "b@example.org", name="B", functions=["beheerder"]
    )
    service.clear_covers_cache()
    yield found
    service.clear_covers_cache()


def _body(giver, giver_function, receiver_function, **kw):
    body = {
        "giver_id": str(giver.id),
        "giver_function": giver_function,
        "receiver_function": receiver_function,
        "maximum_cents": kw.get("maximum"),
        "may_pass_on": kw.get("may_pass_on", True),
        "effective_from": kw.get("on", clock.today()).isoformat(),
        "decision_reference": "Besluit 2026/7 (voorbeeld)",
        "consent": kw.get("consent"),
    }
    if "part" in kw:
        body["organisation_part"] = kw["part"]
    if "until" in kw:
        body["effective_until"] = kw["until"].isoformat()
    return body


def _consent():
    return {
        "function": "directeur-generaal",
        "on": clock.today().isoformat(),
        "reference": "Instemming DG 3",
    }


async def _give_manager(client, as_person, odi, **kw):
    """Up to EUR 50.000 unless named: above it the grant needs consent."""
    kw.setdefault("maximum", 5_000_000)
    as_person(odi.director)
    return await client.post(
        f"/api/people/{odi.manager.id}/sub-mandates",
        json=_body(odi.director, "directeur", "Manager organisatie-eenheid ", **kw),
    )


async def _rows(db) -> int:
    return await db.scalar(select(func.count()).select_from(SubMandate))


async def test_the_giver_grants_and_the_receiver_reads_his_chain(
    client, db_session, as_person, odi
):
    resp = await _give_manager(client, as_person, odi, maximum=2_000_000)
    assert resp.status_code == 201, resp.text
    (chain,) = resp.json()["chains"]
    row = await db_session.scalar(select(SubMandate))
    assert row.recorded_by_id == odi.director.id
    assert row.receiver_function == "manager organisatie-eenheid"
    assert row.organisation_part == "ODI"

    as_person(odi.manager)
    resp = await client.get(f"/api/people/{odi.manager.id}/mandate")
    assert resp.status_code == 200, resp.text
    body = resp.json()
    assert body["may_grant"] is False
    (chain,) = body["chains"]
    assert chain["maximum_cents"] == 2_000_000
    top, link = chain["links"]
    assert top == {
        "position": 0,
        "person_id": str(odi.director.id),
        "person_name": "Dirk Voorbeeld",
        "function_title": "directeur",
        "organisation_part": "ODI",
        "maximum_cents": 500_000_000,
        "may_pass_on": True,
        "since": (clock.today() - timedelta(days=60)).isoformat(),
        "until": None,
        "sub_mandate_id": None,
        "may_withdraw": False,
        "approval": None,
    }
    assert link["sub_mandate_id"] == str(row.id)
    assert link["person_name"] == "Mila Voorbeeld"
    assert link["maximum_cents"] == 2_000_000
    assert link["since"] == clock.today().isoformat()
    assert link["may_withdraw"] is False

    as_person(odi.director)
    body = (await client.get(f"/api/people/{odi.manager.id}/mandate")).json()
    assert body["may_grant"] is True
    # A giver gives as himself; only the owner names another giver.
    assert body["may_choose_giver"] is False
    assert body["chains"][0]["links"][1]["may_withdraw"] is True
    assert body["outside_chains"] == []


async def test_a_line_manager_reads_a_report_without_a_chain_to_give_the_first(
    client, as_person, odi
):
    as_person(odi.director)
    resp = await client.get(f"/api/people/{odi.manager.id}/mandate")
    assert resp.status_code == 200, resp.text
    body = resp.json()
    assert (body["chains"], body["outside_chains"]) == ([], [])
    assert body["may_grant"] is True
    # Not his report: nothing, until a chain runs through him.
    resp = await client.get(f"/api/people/{odi.lead.id}/mandate")
    assert resp.status_code == 403


async def test_owner_and_beheerder_read_and_the_owner_records_for_a_giver(
    client, db_session, as_person, odi
):
    as_person(odi.owner)
    resp = await client.post(
        f"/api/people/{odi.manager.id}/sub-mandates",
        json=_body(
            odi.director, "directeur", "manager organisatie-eenheid", maximum=100
        ),
    )
    assert resp.status_code == 201, resp.text
    assert resp.json()["may_grant"] is True
    assert resp.json()["may_choose_giver"] is True
    row = await db_session.scalar(select(SubMandate))
    assert (row.giver_id, row.recorded_by_id) == (odi.director.id, odi.owner.id)
    as_person(odi.beheerder)
    resp = await client.get(f"/api/people/{odi.manager.id}/mandate")
    assert resp.status_code == 200, resp.text
    assert resp.json()["may_grant"] is False
    assert resp.json()["may_choose_giver"] is False
    assert len(resp.json()["chains"]) == 1


async def test_a_part_keeps_the_platforms_spelling_and_compares_lowered(
    client, db_session, as_person, odi
):
    resp = await _give_manager(client, as_person, odi, part=" odi ", maximum=100)
    assert resp.status_code == 201, resp.text
    row = await db_session.scalar(select(SubMandate))
    assert row.organisation_part == "ODI"
    fact = await db_session.scalar(
        select(StreamEvent).where(
            StreamEvent.subject_kind == SUBJECT_KIND,
            StreamEvent.type == event_type(sub_mandates.GRANTED),
        )
    )
    fields = fact.new_value["fields"]
    assert fields["organisation_part"] == "ODI"
    assert " voor ODI, " in statement(sub_mandates.GRANTED, fields, actor=None)
    (chain,) = resp.json()["chains"]
    assert [link["organisation_part"] for link in chain["links"]] == ["ODI", "ODI"]


async def test_a_sub_mandate_that_goes_in_later_shows_and_can_be_withdrawn(
    client, db_session, as_person, odi
):
    tomorrow = clock.today() + timedelta(days=1)
    resp = await _give_manager(client, as_person, odi, on=tomorrow, maximum=100)
    assert resp.status_code == 201, resp.text
    row = await db_session.scalar(select(SubMandate))
    as_person(odi.owner)
    body = (await client.get(f"/api/people/{odi.manager.id}/mandate")).json()
    assert body["chains"] == []
    assert body["outside_chains"] == [
        {
            "sub_mandate_id": str(row.id),
            "giver_name": "Dirk Voorbeeld",
            "giver_function": "directeur",
            "receiver_function": "manager organisatie-eenheid",
            "organisation_part": "ODI",
            "maximum_cents": 100,
            "effective_from": tomorrow.isoformat(),
            "effective_until": None,
            "reason": "upcoming",
            "may_withdraw": True,
            "approval": None,
            "refusal_reason": None,
            "may_approve": False,
        }
    ]
    as_person(odi.manager)
    body = (await client.get(f"/api/people/{odi.manager.id}/mandate")).json()
    assert [item["may_withdraw"] for item in body["outside_chains"]] == [False]

    as_person(odi.owner)
    resp = await client.post(
        f"/api/sub-mandates/{row.id}/withdrawal", json={"on": tomorrow.isoformat()}
    )
    assert resp.status_code == 200, resp.text
    assert resp.json()["outside_chains"] == []


async def test_a_sub_mandate_whose_giver_lost_the_function_shows_as_broken(
    client, db_session, as_person, odi
):
    assert (await _give_manager(client, as_person, odi)).status_code == 201
    row = await db_session.scalar(select(SubMandate))
    held = await db_session.scalar(
        select(PersonFunctionTitle).where(
            PersonFunctionTitle.person_id == odi.director.id
        )
    )
    held.end_date = clock.today() - timedelta(days=1)
    await db_session.flush()
    service.clear_covers_cache()

    as_person(odi.owner)
    body = (await client.get(f"/api/people/{odi.manager.id}/mandate")).json()
    assert body["chains"] == []
    (broken,) = body["outside_chains"]
    assert (broken["sub_mandate_id"], broken["reason"]) == (str(row.id), "broken")
    assert (broken["giver_name"], broken["giver_function"]) == (
        "Dirk Voorbeeld",
        "directeur",
    )
    assert broken["may_withdraw"] is True
    resp = await client.post(
        f"/api/sub-mandates/{row.id}/withdrawal",
        json={"on": clock.today().isoformat()},
    )
    assert resp.status_code == 200, resp.text
    assert resp.json()["outside_chains"] == []


async def test_the_same_sub_mandate_twice_is_refused_while_it_holds(
    client, db_session, as_person, odi
):
    assert (await _give_manager(client, as_person, odi)).status_code == 201
    # The same functions and part, spelled otherwise, and another amount.
    resp = await _give_manager(client, as_person, odi, part=" odi ", maximum=100)
    assert resp.status_code == 409, resp.text
    assert resp.json()["detail"] == "Dit ondermandaat bestaat al."
    assert "chains" not in resp.json()
    tomorrow = clock.today() + timedelta(days=1)
    as_person(odi.owner)
    resp = await client.post(
        f"/api/people/{odi.manager.id}/sub-mandates",
        json=_body(
            odi.director, "directeur", "manager organisatie-eenheid", on=tomorrow
        ),
    )
    assert resp.status_code == 409
    assert await _rows(db_session) == 1

    # Withdrawn from tomorrow: a new one may go in from that day, not before.
    row = await db_session.scalar(select(SubMandate))
    resp = await client.post(
        f"/api/sub-mandates/{row.id}/withdrawal", json={"on": tomorrow.isoformat()}
    )
    assert resp.status_code == 200, resp.text
    resp = await _give_manager(client, as_person, odi, maximum=100)
    assert resp.status_code == 409
    resp = await _give_manager(client, as_person, odi, on=tomorrow, maximum=100)
    assert resp.status_code == 201, resp.text
    assert await _rows(db_session) == 2


async def test_a_lezer_gets_403_and_nothing_of_the_chain(
    client, db_session, as_person, odi
):
    assert (await _give_manager(client, as_person, odi)).status_code == 201
    row = await db_session.scalar(select(SubMandate))
    as_person(odi.lezer)
    resp = await client.get(f"/api/people/{odi.manager.id}/mandate")
    assert resp.status_code == 403
    assert resp.json()["detail"] == FORBIDDEN
    assert not {
        "chains",
        "outside_chains",
        "maximum_cents",
        "may_grant",
        "may_choose_giver",
    } & set(resp.json())
    resp = await client.post(
        f"/api/people/{odi.lead.id}/sub-mandates",
        json=_body(odi.manager, "manager organisatie-eenheid", "teamleider"),
    )
    assert resp.status_code == 403
    assert not {"chains", "maximum_cents"} & set(resp.json())
    resp = await client.post(
        f"/api/sub-mandates/{row.id}/withdrawal",
        json={"on": clock.today().isoformat()},
    )
    assert resp.status_code == 403
    assert not {"chains", "maximum_cents"} & set(resp.json())
    assert row.withdrawn_on is None


async def test_someone_without_a_chain_gives_nothing(
    client, db_session, as_person, odi
):
    as_person(odi.lead)
    resp = await client.post(
        f"/api/people/{odi.manager.id}/sub-mandates",
        json=_body(odi.lead, "teamleider", "manager organisatie-eenheid"),
    )
    assert resp.status_code == 403
    assert await _rows(db_session) == 0


async def test_grant_above_50000_without_consent_is_refused(
    client, db_session, as_person, odi
):
    resp = await _give_manager(client, as_person, odi, maximum=5_000_001)
    assert resp.status_code == 422, resp.text
    assert resp.json()["detail"].startswith(NOT_IN_DECREE)
    assert "7.7" in resp.json()["detail"]
    assert await _rows(db_session) == 0
    resp = await _give_manager(
        client, as_person, odi, maximum=5_000_001, consent=_consent()
    )
    assert resp.status_code == 201, resp.text


async def test_grant_exactly_50000_without_consent_is_allowed(
    client, db_session, as_person, odi
):
    resp = await _give_manager(client, as_person, odi, maximum=5_000_000)
    assert resp.status_code == 201, resp.text
    assert resp.json()["chains"][0]["maximum_cents"] == 5_000_000


async def test_receiver_must_hold_the_function_today(
    client, db_session, create_person, as_person, odi
):
    as_person(odi.director)
    resp = await client.post(
        f"/api/people/{odi.manager.id}/sub-mandates",
        json=_body(odi.director, "directeur", "afdelingshoofd"),
    )
    assert resp.status_code == 422
    assert "functie" in resp.json()["detail"]
    tomorrow = clock.today() + timedelta(days=1)
    later = await _holding(
        db_session,
        create_person,
        "n@example.org",
        "afdelingshoofd",
        start=tomorrow,
    )
    resp = await client.post(
        f"/api/people/{later.id}/sub-mandates",
        json=_body(odi.director, "directeur", "afdelingshoofd", maximum=100),
    )
    assert resp.status_code == 422
    resp = await client.post(
        f"/api/people/{later.id}/sub-mandates",
        json=_body(
            odi.director, "directeur", "afdelingshoofd", maximum=100, on=tomorrow
        ),
    )
    assert resp.status_code == 201, resp.text
    assert await _rows(db_session) == 1


async def test_the_engine_refuses_a_chain_the_decree_does_not_allow(
    client, db_session, as_person, odi
):
    # The manager may not pass his sub-mandate on.
    assert (
        await _give_manager(client, as_person, odi, may_pass_on=False)
    ).status_code == 201
    as_person(odi.manager)
    body = (await client.get(f"/api/people/{odi.manager.id}/mandate")).json()
    resp = await client.post(
        f"/api/people/{odi.lead.id}/sub-mandates",
        json=_body(odi.manager, "manager organisatie-eenheid", "teamleider"),
    )
    assert resp.status_code == 403
    # The owner records it for him anyway: the engine says no.
    as_person(odi.owner)
    resp = await client.post(
        f"/api/people/{odi.lead.id}/sub-mandates",
        json=_body(
            odi.manager,
            "manager organisatie-eenheid",
            "teamleider",
            consent=_consent(),
        ),
    )
    assert resp.status_code == 422, resp.text
    assert resp.json()["detail"].startswith(NOT_IN_DECREE)
    assert "chains" not in resp.json()
    assert body["chains"]


async def test_a_part_must_be_one_the_decree_knows(client, db_session, as_person, odi):
    resp = await _give_manager(client, as_person, odi, part="Directie Nergens")
    assert resp.status_code == 422
    unknown = "Dit organisatieonderdeel staat niet in het besluit."
    assert resp.json()["detail"] == unknown
    # A directeur grants only within his own part (7.7 lid 1).
    resp = await _give_manager(
        client, as_person, odi, part="BZK Kerndepartement en ABD", maximum=100
    )
    assert resp.status_code == 422
    assert resp.json()["detail"].startswith(NOT_IN_DECREE)
    resp = await _give_manager(client, as_person, odi, part=" ODI ", maximum=100)
    assert resp.status_code == 201, resp.text
    assert await _rows(db_session) == 1


async def test_withdraw_by_someone_above_in_the_chain(
    client, db_session, as_person, odi
):
    assert (await _give_manager(client, as_person, odi)).status_code == 201
    as_person(odi.manager)
    resp = await client.post(
        f"/api/people/{odi.lead.id}/sub-mandates",
        json=_body(
            odi.manager,
            "manager organisatie-eenheid",
            "teamleider",
            maximum=1_500_000,
            consent=_consent(),
        ),
    )
    assert resp.status_code == 201, resp.text
    row = await db_session.scalar(
        select(SubMandate).where(SubMandate.receiver_id == odi.lead.id)
    )

    as_person(odi.director)
    body = (await client.get(f"/api/people/{odi.lead.id}/mandate")).json()
    assert [link["may_withdraw"] for link in body["chains"][0]["links"]] == [
        False,
        True,
        True,
    ]
    resp = await client.post(
        f"/api/sub-mandates/{row.id}/withdrawal",
        json={"on": clock.today().isoformat()},
    )
    assert resp.status_code == 200, resp.text
    # He no longer stands in the teamleider's chain, so he reads none of it.
    assert resp.content == b""
    assert row.withdrawn_on == clock.today()
    assert row.withdrawn_by_id == odi.director.id
    as_person(odi.owner)
    assert (await client.get(f"/api/people/{odi.lead.id}/mandate")).json() == {
        "chains": [],
        "outside_chains": [],
        "may_grant": True,
        "may_choose_giver": True,
    }


async def test_a_withdrawal_happens_once_from_today_and_not_before_it_started(
    client, db_session, as_person, odi
):
    tomorrow = clock.today() + timedelta(days=1)
    assert (await _give_manager(client, as_person, odi, on=tomorrow)).status_code == 201
    row = await db_session.scalar(select(SubMandate))
    url = f"/api/sub-mandates/{row.id}/withdrawal"
    resp = await client.post(url, json={"on": clock.today().isoformat()})
    assert resp.status_code == 422
    assert "ingangsdatum" in resp.json()["detail"]
    # Not backwards, for the owner neither.
    yesterday = clock.today() - timedelta(days=1)
    for person in (odi.director, odi.owner):
        as_person(person)
        resp = await client.post(url, json={"on": yesterday.isoformat()})
        assert resp.status_code == 422
        assert resp.json()["detail"] == (
            "Een ondermandaat trek je in per vandaag of later."
        )
    assert row.withdrawn_on is None
    resp = await client.post(url, json={"on": tomorrow.isoformat()})
    assert resp.status_code == 200, resp.text
    resp = await client.post(url, json={"on": tomorrow.isoformat()})
    assert resp.status_code == 409
    assert resp.json()["detail"] == "Dit ondermandaat is al ingetrokken."
    assert row.withdrawn_on == tomorrow


async def test_an_unknown_sub_mandate_shows_as_a_known_one_to_who_may_not(
    client, db_session, as_person, odi
):
    assert (await _give_manager(client, as_person, odi)).status_code == 201
    row = await db_session.scalar(select(SubMandate))
    today = {"on": clock.today().isoformat()}
    known = f"/api/sub-mandates/{row.id}/withdrawal"
    unknown = f"/api/sub-mandates/{uuid4()}/withdrawal"
    for person in (odi.lezer, odi.lead, odi.director):
        as_person(person)
        assert (await client.post(unknown, json=today)).status_code == 403
    as_person(odi.lezer)
    assert (await client.post(known, json=today)).status_code == 403
    as_person(odi.owner)
    assert (await client.post(unknown, json=today)).status_code == 404


async def test_only_the_owner_records_a_sub_mandate_that_went_in_earlier(
    client, db_session, as_person, odi
):
    earlier = clock.today() - timedelta(days=10)
    resp = await _give_manager(client, as_person, odi, on=earlier)
    assert resp.status_code == 422
    assert resp.json()["detail"] == (
        "Een ondermandaat gaat vandaag of later in. Een eerder besluit op papier "
        "legt de eigenaar van de organisatie vast."
    )
    # Who may not give at all gets no hint about the date.
    as_person(odi.lead)
    resp = await client.post(
        f"/api/people/{odi.manager.id}/sub-mandates",
        json=_body(odi.lead, "teamleider", "manager organisatie-eenheid", on=earlier),
    )
    assert resp.status_code == 403
    assert await _rows(db_session) == 0

    as_person(odi.owner)
    resp = await client.post(
        f"/api/people/{odi.manager.id}/sub-mandates",
        json=_body(
            odi.director,
            "directeur",
            "manager organisatie-eenheid",
            maximum=5_000_000,
            on=earlier,
        ),
    )
    assert resp.status_code == 201, resp.text
    row = await db_session.scalar(select(SubMandate))
    assert (row.effective_from, row.recorded_by_id) == (earlier, odi.owner.id)
    assert row.recorded_at is not None


async def test_without_a_part_a_grant_names_what_is_missing(
    client, db_session, as_person, odi
):
    await instance_settings.set_values(
        db_session, {service.ORGANISATION_PART.key: ""}, actor=None
    )
    as_person(odi.owner)
    resp = await client.post(
        f"/api/people/{odi.manager.id}/sub-mandates",
        json=_body(odi.director, "directeur", "manager organisatie-eenheid"),
    )
    assert resp.status_code == 422
    assert "organisatieonderdeel" in resp.json()["detail"]
    assert "platform" in resp.json()["detail"]


async def test_without_the_engine_a_grant_is_503_and_writes_nothing(
    client, db_session, as_person, odi, monkeypatch
):
    def gone(*_a, **_k):
        raise regelrecht.RuleEngineUnavailable("gone")

    monkeypatch.setattr(regelrecht, "evaluate", gone)
    service.reset_engine_breaker()
    as_person(odi.owner)
    resp = await client.post(
        f"/api/people/{odi.manager.id}/sub-mandates",
        json=_body(odi.director, "directeur", "manager organisatie-eenheid"),
    )
    assert resp.status_code == 503
    assert await _rows(db_session) == 0
    resp = await client.get(f"/api/people/{odi.manager.id}/mandate")
    assert resp.status_code == 503
    assert "chains" not in resp.json()
    # The giver himself hears the same, not that he may not.
    service.reset_engine_breaker()
    resp = await _give_manager(client, as_person, odi)
    assert resp.status_code == 503
    assert await _rows(db_session) == 0
    # Who has no part in it still gets no more than a 403.
    as_person(odi.lezer)
    resp = await client.post(
        f"/api/people/{odi.lead.id}/sub-mandates",
        json=_body(odi.manager, "manager organisatie-eenheid", "teamleider"),
    )
    assert resp.status_code == 403
    service.reset_engine_breaker()


async def test_the_trial_reckons_with_a_persons_chain(
    client, db_session, as_person, odi
):
    assert (
        await _give_manager(client, as_person, odi, maximum=2_000_000)
    ).status_code == 201
    as_person(odi.beheerder)
    url = "/api/instance-settings/mandate-regulation/trials"
    trial = {
        "version": VALID_FROM.isoformat(),
        "person_id": str(odi.manager.id),
        "amount_cents": 2_000_000,
    }
    resp = await client.post(url, json=trial)
    assert resp.status_code == 200, resp.text
    body = resp.json()
    assert (body["covers"], body["maximum_cents"]) == (True, 2_000_000)
    assert [link["function_title"] for link in body["chain"]] == [
        "directeur",
        "manager organisatie-eenheid",
    ]
    assert body["chain"][1]["person_name"] == "Mila Voorbeeld"
    assert body["joint_required"] is False
    assert body["co_signers"] == 0
    resp = await client.post(url, json={**trial, "amount_cents": 2_000_001})
    assert resp.json()["covers"] is False

    as_person(odi.lezer)
    resp = await client.post(url, json=trial)
    assert resp.status_code == 403
    assert "chain" not in resp.json()


async def test_a_temporary_sub_mandate_shows_its_end_and_stops_after_it(
    client, db_session, as_person, odi
):
    today = clock.today()
    until = today + timedelta(days=3)
    resp = await _give_manager(client, as_person, odi, until=until)
    assert resp.status_code == 201, resp.text
    row = await db_session.scalar(select(SubMandate))
    assert row.effective_until == until
    as_person(odi.manager)
    body = (await client.get(f"/api/people/{odi.manager.id}/mandate")).json()
    assert body["chains"][0]["links"][1]["until"] == until.isoformat()
    assert body["chains"][0]["links"][0]["until"] is None

    last = await grants.chain_members(db_session, odi.manager.id, until)
    after = await grants.chain_members(
        db_session, odi.manager.id, until + timedelta(days=1)
    )
    assert [len(members) for members in last] == [2]
    assert after == ()
    service.clear_covers_cache()
    again = await grants.chain_members(db_session, odi.manager.id, until)
    assert [len(members) for members in again] == [2]
    assert (
        await grants.chain_members(
            db_session, odi.manager.id, until + timedelta(days=1)
        )
        == ()
    )


async def test_an_end_before_the_start_is_refused_and_writes_nothing(
    client, db_session, as_person, odi
):
    resp = await _give_manager(
        client, as_person, odi, until=clock.today() - timedelta(days=1)
    )
    assert resp.status_code == 422
    assert await _rows(db_session) == 0


async def test_a_temporary_sub_mandate_counts_once_the_givers_manager_approved(
    client, db_session, create_person, as_person, odi
):
    dg = await _holding(
        db_session,
        create_person,
        "dg@example.org",
        "directeur-generaal",
        name="Dora Voorbeeld",
    )
    odi.director.manager_id = dg.id
    await db_session.flush()
    resp = await _give_manager(
        client, as_person, odi, until=clock.today() + timedelta(days=5)
    )
    assert resp.status_code == 201, resp.text
    row = await db_session.scalar(select(SubMandate))
    assert row.needs_approval
    assert await grants.chain_members(db_session, odi.manager.id, clock.today()) == ()

    as_person(dg)
    body = (await client.get(f"/api/people/{odi.manager.id}/mandate")).json()
    assert [
        (item["approval"], item["may_approve"]) for item in body["outside_chains"]
    ] == [("awaiting", True)]
    resp = await client.post(f"/api/sub-mandates/{row.id}/approval")
    assert resp.status_code == 200, resp.text
    (chain,) = resp.json()["chains"]
    assert [link["approval"] for link in chain["links"]] == [None, "approved"]
    # The consent the decree asks stays as given: up to EUR 50.000 none.
    await db_session.refresh(row)
    assert row.consent_function is None


async def _with_manager(db_session, create_person, odi, title):
    boss = await _holding(
        db_session, create_person, "dg@example.org", title, name="Dora Voorbeeld"
    )
    odi.director.manager_id = boss.id
    await db_session.flush()
    return boss


def _named_consent(function="directeur-generaal"):
    return {"function": function, "on": None, "reference": None}


async def test_the_approval_is_the_consent_when_the_manager_holds_the_function(
    client, db_session, create_person, as_person, odi
):
    dg = await _with_manager(db_session, create_person, odi, "directeur-generaal")
    resp = await _give_manager(
        client,
        as_person,
        odi,
        maximum=10_000_000,
        until=clock.today() + timedelta(days=5),
        consent=_named_consent(),
    )
    assert resp.status_code == 201, resp.text
    row = await db_session.scalar(select(SubMandate))
    assert (row.consent_function, row.consent_on, row.consent_reference) == (
        "directeur-generaal",
        None,
        None,
    )
    as_person(dg)
    resp = await client.post(f"/api/sub-mandates/{row.id}/approval")
    assert resp.status_code == 200, resp.text
    (chain,) = resp.json()["chains"]
    assert chain["maximum_cents"] == 10_000_000
    await db_session.refresh(row)
    assert row.consent_on == clock.today()
    assert row.consent_reference == (
        f"Goedkeuring in grip van ondermandaat {row.id}, {clock.today().isoformat()}"
    )
    (event,) = (
        await db_session.scalars(
            select(StreamEvent).where(
                StreamEvent.type == event_type(sub_mandates.APPROVED)
            )
        )
    ).all()
    fields = event.new_value["fields"]
    assert fields["consent_function"] == "directeur-generaal"
    assert fields["consent_on"] == clock.today().isoformat()
    assert "consent_reference" not in fields


async def test_an_approver_without_the_consenting_function_is_refused(
    client, db_session, create_person, as_person, odi
):
    manager = await _with_manager(
        db_session, create_person, odi, "plaatsvervangend secretaris-generaal"
    )
    resp = await _give_manager(
        client,
        as_person,
        odi,
        maximum=10_000_000,
        until=clock.today() + timedelta(days=5),
        consent=_named_consent(),
    )
    assert resp.status_code == 201, resp.text
    row = await db_session.scalar(select(SubMandate))
    as_person(manager)
    resp = await client.post(f"/api/sub-mandates/{row.id}/approval")
    assert resp.status_code == 422, resp.text
    assert "instemming van de directeur-generaal" in resp.json()["detail"]
    await db_session.refresh(row)
    assert row.approved_at is None
    assert row.consent_on is None


async def test_without_the_function_the_approval_holds_where_no_consent_is_needed(
    client, db_session, create_person, as_person, odi
):
    manager = await _with_manager(
        db_session, create_person, odi, "plaatsvervangend secretaris-generaal"
    )
    # Up to EUR 50.000 a first sub-mandate needs no consent (7.8 lid 3).
    resp = await _give_manager(
        client,
        as_person,
        odi,
        maximum=5_000_000,
        until=clock.today() + timedelta(days=5),
        consent=_named_consent(),
    )
    assert resp.status_code == 201, resp.text
    row = await db_session.scalar(select(SubMandate))
    as_person(manager)
    resp = await client.post(f"/api/sub-mandates/{row.id}/approval")
    assert resp.status_code == 200, resp.text
    await db_session.refresh(row)
    assert row.approved_by_id == manager.id
    assert (row.consent_on, row.consent_reference) == (None, None)


async def test_only_a_temporary_sub_mandate_with_approval_leaves_the_consent_open(
    client, db_session, as_person, odi
):
    # Without an end, or without a manager of the giver: the consent now.
    for kw in ({}, {"until": clock.today() + timedelta(days=5)}):
        resp = await _give_manager(
            client, as_person, odi, maximum=10_000_000, consent=_named_consent(), **kw
        )
        assert resp.status_code == 422, resp.text
        assert "datum en het kenmerk van de instemming" in resp.json()["detail"]
    half = {"function": "directeur-generaal", "on": clock.today().isoformat()}
    resp = await _give_manager(
        client,
        as_person,
        odi,
        maximum=10_000_000,
        until=clock.today() + timedelta(days=5),
        consent=half,
    )
    assert resp.status_code == 422, resp.text
    assert await _rows(db_session) == 0
