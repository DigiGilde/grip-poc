"""A tekenbevoegde accepts a received quote, with proof, in the own instance.

The statement stays in this instance. What goes to the contractor is the
message of the contract, signed as before, and nothing more.
"""

from __future__ import annotations

import json
import subprocess
import sys
from datetime import date, timedelta
from urllib.parse import parse_qs, urlsplit

from sqlalchemy import select

from grip.core import clock
from grip.federation import signing, terms
from grip.federation.events import register_event_handlers
from grip.federation.models import FederationOutbox
from grip.mandates import regulations
from grip.models.decision_proof import DecisionEvidence
from grip.models.quote import QuoteAcceptance, QuoteRejection
from grip.proof.statement import MANDATE_BASIS_NOTE, columns, parse_statement
from grip.proof.verify import format_report, verify_bundle
from grip.services import events as domain_events

from .conftest import MANDATE_REGULATION, adopt_mandate


def _evidence_id(response) -> str:
    assert response.status_code == 302, response.text
    query = parse_qs(urlsplit(response.headers["location"]).query)
    assert "bewijs" in query, query
    return query["bewijs"][0]


async def _decide(client, quote, kind: str, **extra) -> str:
    created = await client.post(
        "/api/proof/intents",
        json={
            "kind": kind,
            "quote_id": str(quote.id),
            "quote_hash": quote.snapshot_hash,
            **extra,
        },
    )
    assert created.status_code == 201, created.text
    return _evidence_id(await client.get(created.json()["authorize_url"]))


async def test_acceptance_in_the_own_instance_is_one_statement(
    client, db_session, cast, act_as, received, federated
):
    register_event_handlers()
    seen: list[dict] = []

    async def remember(_db, _name, payload):
        seen.append(payload)

    domain_events.register_handler(domain_events.QUOTE_ACCEPTED, remember)

    act_as(cast.signer)
    evidence_id = await _decide(
        client, received.quote, "accept_received", signer_function="Directeur"
    )

    acceptance = (
        await db_session.execute(
            select(QuoteAcceptance).where(QuoteAcceptance.quote_id == received.quote.id)
        )
    ).scalar_one()
    evidence = await db_session.get(DecisionEvidence, acceptance.evidence_id)
    assert str(evidence.id) == evidence_id
    statement = parse_statement(bytes(evidence.statement))
    values = columns(statement)
    # One representation: the record, and the message that was signed for
    # the contractor, carry the time and the signer of the statement.
    assert acceptance.signed_at == values["decided_at"]
    assert acceptance.signer_name == values["signer_name"] == cast.signer.name
    assert acceptance.signer_function == "Directeur"
    assert acceptance.form == "own_instance" == values["channel"]
    assert acceptance.organisation == values["organisation"]

    authority = statement["bevoegdheid"]
    assert authority["grondslag"] == "recht"
    assert authority["recht"] == "tekenbevoegde"
    assert authority["sinds"] is not None

    # The event refers to the statement by hash.
    assert seen[-1]["statement_hash"] == evidence.statement_hash

    # What goes to the contractor is the contract's message, signed as
    # before and still verifiable, with nothing of the proof in it.
    queued = await db_session.scalar(
        select(FederationOutbox).where(FederationOutbox.operation == "sendAcceptance")
    )
    assert queued is not None
    message = queued.payload
    signing.verify_acceptance(message, signing.own_jwks(federated))
    assert set(message) == {
        terms.term(name)
        for name in (
            "id",
            "quote_id",
            "quote_hash",
            "signer",
            "organisation",
            "signed_at",
            "form",
            "jws",
        )
    }
    sent = json.dumps(message)
    for private in (
        evidence.statement_hash,
        "verklaring",
        "id_token",
        "bevoegdheid",
        "grondslag",
        "nonce",
    ):
        assert private not in sent, private

    bundle = (await client.get(f"/api/proof/evidence/{evidence_id}/bundle")).json()
    assert verify_bundle(bundle).sound


async def test_rejection_in_the_own_instance(
    client, db_session, cast, act_as, received
):
    register_event_handlers()
    act_as(cast.signer)
    evidence_id = await _decide(
        client, received.quote, "reject_received", note="Het past niet in de begroting."
    )
    rejection = (
        await db_session.execute(
            select(QuoteRejection).where(QuoteRejection.quote_id == received.quote.id)
        )
    ).scalar_one()
    assert str(rejection.evidence_id) == evidence_id
    assert rejection.reason == "Het past niet in de begroting."
    queued = await db_session.scalar(
        select(FederationOutbox).where(FederationOutbox.operation == "sendRejection")
    )
    assert queued is not None
    sent = json.dumps(queued.payload)
    assert "verklaring" not in sent
    assert "bevoegdheid" not in sent


async def test_the_browser_comes_back_on_the_received_quote(
    client, cast, act_as, received
):
    act_as(cast.signer)
    created = await client.post(
        "/api/proof/intents",
        json={
            "kind": "accept_received",
            "quote_id": str(received.quote.id),
            "quote_hash": received.quote.snapshot_hash,
        },
    )
    back = await client.get(created.json()["authorize_url"])
    assert (
        urlsplit(back.headers["location"]).path
        == f"/aanvragen/offerte/{received.quote.id}"
    )


async def test_only_a_tekenbevoegde_starts_the_decision(client, cast, act_as, received):
    body = {
        "kind": "accept_received",
        "quote_id": str(received.quote.id),
        "quote_hash": received.quote.snapshot_hash,
    }
    for person in (cast.requester, cast.lezer, cast.planner, cast.outsider):
        act_as(person)
        response = await client.post("/api/proof/intents", json=body)
        assert response.status_code == 404, person.name
    act_as(cast.signer)
    assert (await client.post("/api/proof/intents", json=body)).status_code == 201


async def test_an_acceptance_on_the_mandate_names_the_mandate(
    client, db_session, cast, act_as, received, mandate_engine, tmp_path
):
    register_event_handlers()
    await adopt_mandate(db_session, cast, [(cast.requester, "directeur")])
    act_as(cast.requester)
    evidence_id = await _decide(
        client, received.quote, "accept_received", signer_function="Directeur"
    )
    evidence = await db_session.get(DecisionEvidence, evidence_id)
    statement = parse_statement(bytes(evidence.statement))
    authority = statement["bevoegdheid"]
    found = regulations.version(MANDATE_REGULATION, date(2026, 1, 1))
    assert authority == {
        "grondslag": "mandaat",
        "recht": "directeur",
        "sinds": (clock.today() - timedelta(days=30)).isoformat(),
        "toegekend_door": cast.beheerder.name,
        "verklaring_ondertekenaar": None,
        "regeling": MANDATE_REGULATION,
        "regeling_versie": "2026-01-01",
        "regeling_sha256": found.sha256,
        "engine": "test-engine",
        "keten": [
            {
                "positie": 0,
                "functie": "directeur",
                "organisatieonderdeel": "odi",
                "sinds": (clock.today() - timedelta(days=30)).isoformat(),
            }
        ],
        "toelichting": MANDATE_BASIS_NOTE,
    }

    bundle = (await client.get(f"/api/proof/evidence/{evidence_id}/bundle")).json()
    report = verify_bundle(bundle)
    assert report.sound
    assert "mandaatregeling_voorbeeld" in format_report(report)
    path = tmp_path / "bundel.json"
    path.write_text(json.dumps(bundle))
    checked = subprocess.run(
        [sys.executable, "-m", "grip.proof.verify", str(path)],
        capture_output=True,
        text=True,
        check=False,
    )
    assert checked.returncode == 0, checked.stdout + checked.stderr
    assert "regeling mandaatregeling_voorbeeld" in checked.stdout


async def test_an_acceptance_on_a_sub_mandate_names_the_chain(
    client, db_session, cast, act_as, received, mandate_engine, create_person
):
    from grip.mandates import sub_mandates

    register_event_handlers()
    director = await create_person("dirk@example.org", name="Dirk Directeur")
    await adopt_mandate(
        db_session, cast, [(director, "directeur"), (cast.requester, "afdelingshoofd")]
    )
    since = clock.today() - timedelta(days=5)
    given = await sub_mandates.record_grant(
        db_session,
        giver=director,
        giver_function="directeur",
        receiver=cast.requester,
        receiver_function="afdelingshoofd",
        organisation_part="odi",
        maximum_cents=None,
        may_pass_on=False,
        effective_from=since,
        decision_reference="Besluit kenmerk 4711 (voorbeeld)",
        consent=None,
        recorded_by=director,
    )
    act_as(cast.requester)
    evidence_id = await _decide(client, received.quote, "accept_received")
    evidence = await db_session.get(DecisionEvidence, evidence_id)
    authority = parse_statement(bytes(evidence.statement))["bevoegdheid"]
    assert (authority["grondslag"], authority["recht"]) == ("mandaat", "afdelingshoofd")
    assert authority["keten"] == [
        {
            "positie": 0,
            "functie": "directeur",
            "organisatieonderdeel": "odi",
            "sinds": (clock.today() - timedelta(days=30)).isoformat(),
        },
        {
            "positie": 1,
            "functie": "afdelingshoofd",
            "organisatieonderdeel": "odi",
            "sinds": since.isoformat(),
            "ondermandaat": str(given.id),
        },
    ]
    raw = bytes(evidence.statement).decode()
    for absent in ("Besluit kenmerk 4711", "Dirk Directeur", "dirk@example.org"):
        assert absent not in raw
    assert str(director.id) not in raw


async def test_quote_accepted_by_decree_substitute(
    client, db_session, cast, act_as, received, monkeypatch, create_person
):
    from grip.integrations import regelrecht
    from grip.mandates import service
    from grip.services import absences
    from tests.mandates.stub_engine import contract_engine

    from .conftest import MANDATE_MAXIMA

    register_event_handlers()
    service.clear_covers_cache()
    monkeypatch.setattr(
        regelrecht,
        "evaluate",
        contract_engine(
            MANDATE_MAXIMA,
            substitutes={"directeur": (["plaatsvervangend directeur"], "7.10")},
        ),
    )
    director = await create_person("dirk@example.org", name="Dirk Directeur")
    cast.requester.manager_id = director.id
    await adopt_mandate(
        db_session,
        cast,
        [(director, "directeur"), (cast.requester, "plaatsvervangend directeur")],
    )
    # The substitute in the absence is a colleague; the decree names who
    # stands in for the mandate.
    colleague = await create_person("cor@example.org", name="Cor Collega")
    await absences.record(
        db_session,
        person_id=director.id,
        starts_on=clock.today(),
        ends_on=clock.today() + timedelta(days=5),
        substitute_id=colleague.id,
        actor=None,
    )
    act_as(cast.requester)
    evidence_id = await _decide(client, received.quote, "accept_received")
    evidence = await db_session.get(DecisionEvidence, evidence_id)
    authority = parse_statement(bytes(evidence.statement))["bevoegdheid"]
    assert (authority["grondslag"], authority["recht"]) == ("mandaat", "directeur")
    assert authority["keten"][0]["functie"] == "directeur"
    assert authority["vervanging"] == {
        "grondslag": "besluit",
        "artikel": "7.10",
        "functie": "directeur",
        "organisatieonderdeel": "odi",
    }
    raw = bytes(evidence.statement).decode()
    for absent in (str(director.id), "Dirk Directeur", "dirk@example.org"):
        assert absent not in raw
    service.clear_covers_cache()


async def test_a_joint_mandate_refuses_with_its_own_reason(
    client, db_session, cast, act_as, received, mandate_engine, monkeypatch
):
    from grip.integrations import regelrecht
    from grip.mandates import service
    from grip.models.decision_proof import SigningIntent
    from tests.mandates.stub_engine import contract_engine

    from .conftest import MANDATE_MAXIMA

    authorize_url = await _intent_on_the_mandate(
        client, db_session, cast, act_as, received
    )
    answer = contract_engine(MANDATE_MAXIMA)

    # Between the button and the return, the amount comes to need a co-signer.
    def joint(*args, **kwargs):
        evaluation = answer(*args, **kwargs)
        outputs = dict(evaluation.outputs)
        if "medeondertekening_vereist" in outputs:
            outputs["medeondertekening_vereist"] = True
            outputs["aantal_medeondertekenaars"] = 1
        return regelrecht.Evaluation(
            outputs=outputs,
            law_id=evaluation.law_id,
            article=evaluation.article,
            engine_version=evaluation.engine_version,
            regulation_hash=evaluation.regulation_hash,
            receipt=evaluation.receipt,
        )

    service.clear_covers_cache()
    monkeypatch.setattr(regelrecht, "evaluate", joint)
    await _refused_with(
        client, db_session, received, authorize_url, "mandate_joint_required"
    )
    intent = await db_session.scalar(select(SigningIntent))
    assert intent.failure == "mandate_joint_required"
    service.clear_covers_cache()


async def test_a_rejection_on_the_mandate_names_the_mandate(
    client, db_session, cast, act_as, received, mandate_engine
):
    register_event_handlers()
    await adopt_mandate(db_session, cast, [(cast.requester, "directeur")])
    act_as(cast.requester)
    evidence_id = await _decide(
        client, received.quote, "reject_received", note="Te duur voor dit jaar."
    )
    evidence = await db_session.get(DecisionEvidence, evidence_id)
    authority = parse_statement(bytes(evidence.statement))["bevoegdheid"]
    assert authority["grondslag"] == "mandaat"
    assert authority["recht"] == "directeur"


async def test_a_statement_on_the_right_has_no_mandate_members(
    client, db_session, cast, act_as, received
):
    register_event_handlers()
    act_as(cast.signer)
    evidence_id = await _decide(client, received.quote, "accept_received")
    evidence = await db_session.get(DecisionEvidence, evidence_id)
    authority = parse_statement(bytes(evidence.statement))["bevoegdheid"]
    assert authority["grondslag"] == "recht"
    assert not {"regeling", "regeling_versie", "regeling_sha256", "engine"} & set(
        authority
    )


async def _intent_on_the_mandate(client, db_session, cast, act_as, received):
    """A tekenbevoegde with a covering mandate starts an acceptance."""
    register_event_handlers()
    await adopt_mandate(db_session, cast, [(cast.signer, "directeur")])
    act_as(cast.signer)
    created = await client.post(
        "/api/proof/intents",
        json={
            "kind": "accept_received",
            "quote_id": str(received.quote.id),
            "quote_hash": received.quote.snapshot_hash,
        },
    )
    assert created.status_code == 201, created.text
    return created.json()["authorize_url"]


async def _refused_with(client, db_session, received, authorize_url, code):
    back = await client.get(authorize_url)
    assert back.status_code == 302, back.text
    query = parse_qs(urlsplit(back.headers["location"]).query)
    assert query.get("besluit_fout") == [code], query
    accepted = await db_session.scalar(
        select(QuoteAcceptance).where(QuoteAcceptance.quote_id == received.quote.id)
    )
    assert accepted is None


async def test_a_mandate_gone_before_completion_refuses_and_never_uses_the_right(
    client, db_session, cast, act_as, received, mandate_engine, monkeypatch
):
    from grip.integrations import regelrecht
    from grip.mandates import service

    authorize_url = await _intent_on_the_mandate(
        client, db_session, cast, act_as, received
    )

    # Between the button and the return from the login, the engine is gone.
    def gone(*_args, **_kwargs):
        raise regelrecht.RuleEngineUnavailable("gone")

    service.clear_covers_cache()
    monkeypatch.setattr(regelrecht, "evaluate", gone)
    await _refused_with(
        client, db_session, received, authorize_url, "mandate_unavailable"
    )


async def test_a_mandate_short_at_completion_refuses(
    client, db_session, cast, act_as, received, mandate_engine
):
    authorize_url = await _intent_on_the_mandate(
        client, db_session, cast, act_as, received
    )
    received.quote.total_cents = 200_000_001
    await db_session.flush()
    await _refused_with(
        client, db_session, received, authorize_url, "mandate_insufficient"
    )
