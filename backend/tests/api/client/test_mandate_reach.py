"""Who decides on received quotes once a mandate does, and what that costs.

The flag for the navigation, one engine question per request, the pause
after a hanging engine, and a regulation chosen without an adoption.
"""

from __future__ import annotations

import shutil
from datetime import timedelta

from grip.access import Action, DataClass, LocalDecider, Resource, Subject, decide
from grip.access.sql import SqlRelationSource
from grip.core import clock
from grip.core.config import get_settings
from grip.integrations import regelrecht
from grip.mandates import regulations, service
from grip.models.function_title import PersonFunctionTitle
from grip.models.instance_setting import InstanceSetting

from .conftest import adopt_mandate


async def _status(client) -> dict:
    response = await client.get("/api/auth/status")
    assert response.status_code == 200, response.text
    return response.json()


async def _detail(client, received) -> dict:
    response = await client.get(f"/api/received-quotes/{received.quote.id}")
    assert response.status_code == 200, response.text
    return response.json()


def _decider(db_session) -> LocalDecider:
    return LocalDecider(
        SqlRelationSource(
            db_session, instance_base_uri=get_settings().INSTANCE_BASE_URI
        )
    )


async def test_the_viewer_learns_whether_received_quotes_are_theirs(
    client, db_session, cast, act_as, received, mandate_engine
):
    # Without a regulation the right decides, with one the mandate.
    act_as(cast.signer)
    assert (await _status(client))["decides_received_quotes"] is True
    act_as(cast.outsider)
    assert (await _status(client))["decides_received_quotes"] is False

    await adopt_mandate(
        db_session,
        cast,
        [(cast.outsider, "programmadirecteur"), (cast.planner, "medewerker")],
    )
    act_as(cast.outsider)
    assert (await _status(client))["decides_received_quotes"] is True
    act_as(cast.signer)
    assert (await _status(client))["decides_received_quotes"] is False
    # A function the regulation gives nothing decides nothing.
    act_as(cast.planner)
    assert (await _status(client))["decides_received_quotes"] is False


async def test_one_request_asks_the_mandate_of_a_quote_once(
    db_session, cast, received, mandate_engine, monkeypatch
):
    await adopt_mandate(db_session, cast, [(cast.outsider, "directeur")])
    asked = []
    covers = service.covers

    async def counted(*args, **kwargs):
        asked.append(args[1:])
        return await covers(*args, **kwargs)

    monkeypatch.setattr(service, "covers", counted)
    decider = _decider(db_session)
    subject = Subject.for_person(cast.outsider.id, frozenset())
    resource = Resource.quote(received.quote.id, received.assignment.id)
    assert await decide(decider, subject, Action.ACCEPT_QUOTE, resource)
    assert await decide(decider, subject, Action.ACCEPT_QUOTE, resource)
    assert await decide(
        decider, subject, Action.READ, resource, DataClass.ASSIGNMENT_BASIC
    )
    assert len(asked) == 1


async def test_a_hanging_engine_is_asked_once_in_the_pause(
    db_session, cast, received, monkeypatch
):
    calls = []

    def hangs(*args, **kwargs):
        calls.append(args[2]["functie"])
        raise regelrecht.RuleEngineUnavailable("no answer in time")

    monkeypatch.setattr(regelrecht, "evaluate", hangs)
    titled = [
        (cast.outsider, "directeur"),
        (cast.planner, "teamleider"),
        (cast.lezer, "afdelingshoofd"),
    ]
    await adopt_mandate(db_session, cast, titled)
    resource = Resource.quote(received.quote.id, received.assignment.id)
    for person, _title in titled:
        # A fresh request each time: nothing is remembered between them.
        decision = await decide(
            _decider(db_session),
            Subject.for_person(person.id, frozenset()),
            Action.ACCEPT_QUOTE,
            resource,
        )
        assert not decision.allowed
        assert decision.reason == "mandate_unavailable"
    # While the engine pauses, a title counts as one only the owner records.
    assert await service.title_needs_owner(db_session, "teamleider")
    assert calls == ["directeur"]


async def test_after_a_switch_without_adoption_the_right_no_longer_decides(
    client, db_session, cast, act_as, received, mandate_engine, monkeypatch, tmp_path
):
    await adopt_mandate(db_session, cast, [(cast.requester, "directeur")])
    copy = tmp_path / "regels"
    shutil.copytree(regulations.REGULATIONS_DIR, copy)
    shutil.copytree(
        copy / "nl" / "beleidsregel" / "mandaatregeling_voorbeeld",
        copy / "nl" / "beleidsregel" / "mandaatregeling_b",
    )
    monkeypatch.setattr(regulations, "REGULATIONS_DIR", copy)
    # The choices of the setting are fixed when grip starts: write the switch.
    row = await db_session.get(InstanceSetting, service.MANDATE_REGULATIONS.key)
    row.value = ["mandaatregeling_b"]
    await db_session.flush()

    act_as(cast.signer)
    body = await _detail(client, received)
    assert body["may_decide"] is False
    assert body["accept_denied"] == "mandate_unavailable"
    refused = await client.post(
        f"/api/received-quotes/{received.quote.id}/acceptance",
        json={"signer_function": "Directeur"},
    )
    assert refused.status_code in (403, 404), refused.text
    assert (await _status(client))["decides_received_quotes"] is False

    # The owner holds the head's function, whatever the regulation.
    db_session.add(
        PersonFunctionTitle(
            person_id=cast.lezer.id,
            title="directeur-generaal",
            start_date=clock.today() - timedelta(days=1),
            end_date=None,
            recorded_by_id=None,
        )
    )
    await db_session.flush()
    assert await service.is_owner(db_session, cast.lezer.id)
