"""Received quotes: the list, the frozen snapshot, deciding and delivery."""

from __future__ import annotations

from datetime import date

import pytest
from sqlalchemy import select

from grip.federation.events import register_event_handlers
from grip.federation.models import OUTBOX_SENT, FederationOutbox

from .conftest import adopt_mandate


async def test_list_shows_received_quotes_and_who_may_decide(
    client, cast, act_as, received
):
    act_as(cast.signer)
    (row,) = (await client.get("/api/received-quotes")).json()["items"]
    assert row["id"] == str(received.quote.id)
    assert row["status"] == "issued"
    assert row["assignment_name"] == "Opdracht Alfa"
    assert row["contractor_name"] == "Voorbeeldgilde"
    assert row["total_cents"] == received.quote.total_cents
    assert row["may_decide"] is True

    # The requester owns the assignment and reads the quote, but does not sign.
    act_as(cast.requester)
    (row,) = (await client.get("/api/received-quotes")).json()["items"]
    assert row["may_decide"] is False
    assert "total_cents" in row

    act_as(cast.planner)
    (row,) = (await client.get("/api/received-quotes")).json()["items"]
    assert "total_cents" not in row
    assert row["may_decide"] is False

    act_as(cast.outsider)
    assert (await client.get("/api/received-quotes")).json()["items"] == []


async def test_detail_is_the_snapshot_as_issued_with_its_hash(
    client, cast, act_as, received
):
    act_as(cast.signer)
    response = await client.get(f"/api/received-quotes/{received.quote.id}")
    assert response.status_code == 200, response.text
    body = response.json()
    assert body["may_decide"] is True
    assert body["deliveries"] == []
    quote = body["quote"]
    assert quote["snapshot_hash"] == received.quote.snapshot_hash
    assert quote["total_cents"] == 6 * 1440000
    (line,) = quote["content"]["lines"]
    assert line["description"] == "Productmanager"
    assert line["fte"] == "0.8"

    # Without class B the content, the hash and the amounts are absent.
    act_as(cast.planner)
    body = (await client.get(f"/api/received-quotes/{received.quote.id}")).json()
    assert "snapshot_hash" not in body["quote"]
    assert "content" not in body["quote"]
    assert "6 * 1440000" not in str(body)
    assert str(6 * 1440000) not in str(body)

    act_as(cast.outsider)
    hidden = await client.get(f"/api/received-quotes/{received.quote.id}")
    assert hidden.status_code == 404
    missing = await client.get(
        "/api/received-quotes/00000000-0000-4000-8000-000000000000"
    )
    assert missing.status_code == 404


async def test_decision_and_its_delivery_show_on_the_quote(
    client, db_session, cast, act_as, received
):
    register_event_handlers()
    act_as(cast.signer)
    accepted = await client.post(
        f"/api/received-quotes/{received.quote.id}/acceptance",
        json={"signer_function": "Directeur"},
    )
    assert accepted.status_code == 201, accepted.text

    body = (await client.get(f"/api/received-quotes/{received.quote.id}")).json()
    assert body["quote"]["status"] == "accepted"
    assert body["may_decide"] is False
    assert body["quote"]["acceptance"]["form"] == "own_instance"
    (delivery,) = body["deliveries"]
    assert delivery["operation"] == "sendAcceptance"
    assert delivery["status"] == "pending"
    assert delivery["sent_at"] is None

    # The worker delivered it.
    queued = await db_session.scalar(
        select(FederationOutbox).where(FederationOutbox.operation == "sendAcceptance")
    )
    queued.status = OUTBOX_SENT
    await db_session.flush()
    body = (await client.get(f"/api/received-quotes/{received.quote.id}")).json()
    assert body["deliveries"][0]["status"] == "sent"

    (row,) = (await client.get("/api/received-quotes")).json()["items"]
    assert row["status"] == "accepted"
    assert row["may_decide"] is False


async def test_a_quote_this_instance_issued_is_not_a_received_one(
    client, db_session, cast, act_as
):
    from datetime import date
    from decimal import Decimal

    from grip.services import assignments, quotes, rates

    await rates.create_rate_card(db_session, 2026, actor=cast.beheerder)
    await rates.set_rate_band(db_session, 2026, "D", 1800000, actor=cast.beheerder)
    await rates.set_rate_card_status(db_session, 2026, "active", actor=cast.beheerder)
    someone = await assignments.upsert_organisation(
        db_session, name="Voorbeeldafnemer", tooi_uri=None
    )
    own_work = await assignments.create_assignment(
        db_session,
        name="Eigen werk",
        actor=cast.beheerder,
        client_organisation_id=someone.id,
    )
    await assignments.add_budget_line(
        db_session,
        own_work.id,
        description="Developer",
        kind="personnel",
        role="Developer",
        fte=Decimal("1"),
        rate_category="D",
        start_date=date(2026, 1, 1),
        end_date=date(2026, 3, 31),
        actor=cast.beheerder,
    )
    issued = await quotes.issue_quote(db_session, own_work.id, actor=cast.beheerder)
    act_as(cast.beheerder)
    assert (await client.get("/api/received-quotes")).json()["items"] == []
    response = await client.get(f"/api/received-quotes/{issued.id}")
    assert response.status_code == 404


# --- the mandate (ADR 0063) --------------------------------------------------


async def _detail(client, received):
    response = await client.get(f"/api/received-quotes/{received.quote.id}")
    assert response.status_code == 200, response.text
    return response.json()


async def test_the_mandate_decides_and_the_screen_learns_why_not(
    client, db_session, cast, act_as, received, mandate_engine
):
    await adopt_mandate(db_session, cast, [(cast.requester, "programmadirecteur")])
    act_as(cast.requester)

    # Exactly at the maximum: covered.
    received.quote.total_cents = 5_000_000
    await db_session.flush()
    body = await _detail(client, received)
    assert body["may_decide"] is True
    assert body["accept_denied"] is None
    assert body["mandate_maximum_cents"] is None

    # One cent over: the screen says to what amount the mandate reaches.
    received.quote.total_cents = 5_000_001
    await db_session.flush()
    body = await _detail(client, received)
    assert body["may_decide"] is False
    assert body["accept_denied"] == "mandate_insufficient"
    assert body["mandate_maximum_cents"] == 5_000_000
    (row,) = (await client.get("/api/received-quotes")).json()["items"]
    assert row["may_decide"] is False
    refused = await client.post(
        f"/api/received-quotes/{received.quote.id}/acceptance",
        json={"signer_function": "Programmadirecteur"},
    )
    assert refused.status_code in (403, 404), refused.text

    # The right tekenbevoegde no longer signs once a regulation is in force;
    # without a function there is no maximum to tell.
    act_as(cast.signer)
    body = await _detail(client, received)
    assert body["may_decide"] is False
    assert body["accept_denied"] is None
    assert body["mandate_maximum_cents"] is None


async def test_the_mandate_accepts_a_received_quote(
    client, db_session, cast, act_as, received, mandate_engine
):
    register_event_handlers()
    await adopt_mandate(db_session, cast, [(cast.requester, "directeur")])
    act_as(cast.requester)
    accepted = await client.post(
        f"/api/received-quotes/{received.quote.id}/acceptance",
        json={"signer_function": "Directeur"},
    )
    assert accepted.status_code == 201, accepted.text


async def test_without_the_engine_the_mandate_is_unavailable(
    client, db_session, cast, act_as, received, monkeypatch, caplog
):
    from types import SimpleNamespace

    from grip.integrations import regelrecht
    from grip.mandates import service

    service.clear_covers_cache()
    monkeypatch.setattr(
        regelrecht,
        "get_settings",
        lambda: SimpleNamespace(REGELRECHT_EVALUATE="/nonexistent/evaluate"),
    )
    await adopt_mandate(db_session, cast, [(cast.requester, "directeur")])
    act_as(cast.requester)
    body = await _detail(client, received)
    assert body["may_decide"] is False
    assert body["accept_denied"] == "mandate_unavailable"
    assert body["mandate_maximum_cents"] is None
    assert any(
        r.exc_info and r.exc_info[0] is regelrecht.RuleEngineUnavailable
        for r in caplog.records
    )
    refused = await client.post(
        f"/api/received-quotes/{received.quote.id}/acceptance",
        json={"signer_function": "Directeur"},
    )
    assert refused.status_code in (403, 404), refused.text


async def test_why_not_is_only_for_who_reads_the_amounts(
    client, db_session, cast, act_as, received, mandate_engine
):
    # The planner reads the quote without its amounts, and a function the
    # regulation gives nothing reads no more. A refusal with a maximum would
    # tell how large the quote is, so it is left out.
    await adopt_mandate(db_session, cast, [(cast.planner, "medewerker")])
    act_as(cast.planner)
    body = await _detail(client, received)
    assert body["may_decide"] is False
    assert "accept_denied" not in body
    assert "mandate_maximum_cents" not in body
    assert "total_cents" not in body["quote"]
    act_as(cast.outsider)
    hidden = await client.get(f"/api/received-quotes/{received.quote.id}")
    assert hidden.status_code == 404
    assert "5000000" not in hidden.text


def _shape(value):
    """The keys of an answer, all the way down, without the values."""
    if isinstance(value, dict):
        return {key: _shape(item) for key, item in value.items()}
    if isinstance(value, list):
        return [_shape(item) for item in value[:1]]
    return None


async def test_a_mandate_reads_what_a_tekenbevoegde_reads_and_no_more(
    client, db_session, cast, act_as, received, mandate_engine
):
    # The outsider holds no right in grip; only the function gives a mandate,
    # which does not reach the total of 86 400 euro.
    await adopt_mandate(db_session, cast, [(cast.outsider, "programmadirecteur")])
    act_as(cast.signer)
    signer = await _detail(client, received)
    signer_list = (await client.get("/api/received-quotes")).json()
    signer_request = await client.get(
        f"/api/client/assignments/{received.assignment.id}/progress"
    )

    act_as(cast.outsider)
    mandated = await _detail(client, received)
    assert _shape(mandated) == _shape(signer)
    assert mandated["quote"]["total_cents"] == received.quote.total_cents
    assert mandated["may_decide"] is False
    assert mandated["accept_denied"] == "mandate_insufficient"
    assert mandated["mandate_maximum_cents"] == 5_000_000
    assert _shape((await client.get("/api/received-quotes")).json()) == _shape(
        signer_list
    )
    request = await client.get(
        f"/api/client/assignments/{received.assignment.id}/progress"
    )
    assert request.status_code == signer_request.status_code


@pytest.mark.needs_regelrecht
async def test_the_real_engine_decides_at_the_boundary(db_session, cast, received):
    from grip.access import Action, LocalDecider, Resource, Subject, decide
    from grip.access.sql import SqlRelationSource
    from grip.core.config import get_settings
    from grip.mandates import service

    service.clear_covers_cache()
    await adopt_mandate(
        db_session,
        cast,
        [(cast.requester, "directeur")],
        regulation="mandaatbesluit_bzk_2025",
        version=date(2026, 2, 23),
    )
    decider = LocalDecider(
        SqlRelationSource(
            db_session, instance_base_uri=get_settings().INSTANCE_BASE_URI
        )
    )
    subject = Subject.for_person(cast.requester.id, frozenset({"aanvrager"}))
    resource = Resource.quote(received.quote.id, received.assignment.id)

    received.quote.total_cents = 500_000_000
    await db_session.flush()
    decision = await decide(decider, subject, Action.ACCEPT_QUOTE, resource)
    assert decision.allowed
    assert decision.reason == "mandate:mandaatbesluit_bzk_2025@2026-02-23"

    received.quote.total_cents = 500_000_001
    await db_session.flush()
    decision = await decide(decider, subject, Action.ACCEPT_QUOTE, resource)
    assert not decision.allowed
    assert decision.reason == "mandate_insufficient"
    service.clear_covers_cache()
