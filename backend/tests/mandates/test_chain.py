from __future__ import annotations

import json
import stat
from datetime import date, timedelta
from uuid import uuid4

import pytest
import yaml
from sqlalchemy import select

from grip.access import (
    Action,
    InMemoryRelationSource,
    LocalDecider,
    Resource,
    Subject,
    decide,
)
from grip.access.sql import SqlRelationSource
from grip.core import clock
from grip.integrations import regelrecht
from grip.mandates import adopt_cli, owner, regulations, service, sub_mandates
from grip.mandates.chain import Link, chains_of, engine_rows
from grip.mandates.sub_mandates import Consent
from grip.models.audit_log import AuditLog
from grip.models.mandate_adoption import MandateAdoption
from grip.repositories.mandate_adoption import MandateAdoptionRepository
from grip.services import function_titles, instance_settings
from grip.services.errors import DomainValidationError
from tests.mandates.stub_engine import contract_engine

pytestmark = pytest.mark.usefixtures("example_regulation")
EXAMPLE = "mandaatregeling_voorbeeld"
BZK = "mandaatbesluit_bzk_2025"
EZK = "besluit_mandaat_volmacht_machtiging_ezk"
DG_ED = "ondermandaatbesluit_dg_economie_en_digitalisering_2026"
DIGITAL = "tijdelijk_besluit_digitale_zaken_ezk_2026"
ACT = "offerte_aanvaarden"


async def _settings(db, ids=(EXAMPLE,), part="odi", head="directeur"):
    await instance_settings.set_values(
        db,
        {
            service.MANDATE_REGULATIONS.key: list(ids),
            service.ORGANISATION_PART.key: part,
            service.HEAD_FUNCTION.key: head,
        },
        actor=None,
    )


async def _adopt(db, regulation_id, version, effective_from=None):
    found = regulations.version(regulation_id, version)
    await MandateAdoptionRepository(db).add(
        MandateAdoption(
            regulation_id=regulation_id,
            version=found.valid_from,
            regulation_sha256=found.sha256,
            effective_from=effective_from or found.valid_from,
            function_title="",
            adopted_by_id=None,
        )
    )


async def _titled(
    db, create_person, email, title, *, start=None, end=None, name=None, **kw
):
    person = await create_person(email, name=name or email.split("@")[0], **kw)
    await function_titles.record(
        db,
        person.id,
        title,
        start or clock.today() - timedelta(days=60),
        end,
        actor=person,
    )
    return person


async def _grant(db, giver, giver_function, receiver, receiver_function, **kw):
    return await sub_mandates.record_grant(
        db,
        giver=giver,
        giver_function=giver_function,
        receiver=receiver,
        receiver_function=receiver_function,
        organisation_part=kw.get("part", "odi"),
        maximum_cents=kw.get("maximum"),
        may_pass_on=kw.get("may_pass_on", True),
        effective_from=kw.get("on") or clock.today() - timedelta(days=10),
        decision_reference="Besluit 2026/1 (voorbeeld)",
        consent=kw.get("consent"),
        recorded_by=giver,
    )


@pytest.fixture
def example_engine(monkeypatch):
    seen: list = []
    monkeypatch.setattr(
        regelrecht,
        "evaluate",
        contract_engine({"directeur": 500_000_000}, seen=seen),
    )
    return seen


async def _odi(db, create_person):
    """A directeur, a manager with a sub-mandate, a teamleider one link further."""
    director = await _titled(
        db, create_person, "d@example.org", "Directeur", name="Quirina Zwaanswijk"
    )
    manager = await _titled(
        db,
        create_person,
        "m@example.org",
        "manager organisatie-eenheid",
        manager_id=director.id,
        name="Xander Pluijmakers",
    )
    lead = await _titled(
        db,
        create_person,
        "t@example.org",
        "teamleider",
        manager_id=manager.id,
        name="Yfke Brouwersgracht",
    )
    first = await _grant(
        db,
        director,
        "directeur",
        manager,
        "manager organisatie-eenheid",
        consent=Consent("directeur-generaal", clock.today(), "DG 1"),
    )
    second = await _grant(
        db,
        manager,
        "Manager Organisatie-eenheid",
        lead,
        " Teamleider ",
        part="ODI ",
        maximum=1_000_000,
        may_pass_on=False,
    )
    return director, manager, lead, first, second


async def test_chains_of_follows_sub_mandates_to_the_decree(
    db_session, create_person, example_engine
):
    await _settings(db_session)
    await _adopt(db_session, EXAMPLE, date(2026, 1, 1))
    director, manager, lead, first, second = await _odi(db_session, create_person)
    today = clock.today()
    since = today - timedelta(days=60)

    root = Link(
        position=0,
        person_id=director.id,
        function_title="directeur",
        organisation_part="odi",
        maximum_cents=None,
        may_pass_on=True,
        direct_report=False,
        consent_recorded=False,
        sub_mandate_id=None,
        since=since,
    )
    middle = Link(
        position=1,
        person_id=manager.id,
        function_title="manager organisatie-eenheid",
        organisation_part="odi",
        maximum_cents=None,
        may_pass_on=True,
        direct_report=True,
        consent_recorded=True,
        sub_mandate_id=first.id,
        since=first.effective_from,
    )
    end = Link(
        position=2,
        person_id=lead.id,
        function_title="teamleider",
        # The row's spelling, trimmed; the engine gets it lowered.
        organisation_part="ODI",
        maximum_cents=1_000_000,
        may_pass_on=False,
        direct_report=True,
        consent_recorded=False,
        sub_mandate_id=second.id,
        since=second.effective_from,
    )
    assert await chains_of(db_session, lead.id, today) == [(root, middle, end)]
    assert await chains_of(db_session, manager.id, today) == [(root, middle)]
    assert await chains_of(db_session, director.id, today) == [(root,)]

    # The engine is asked about functions, parts, amounts and booleans only.
    example_engine.clear()
    outcome = await service.covers(db_session, lead.id, ACT, 100, today)
    assert outcome.covered
    assert len(outcome.chain) == 3
    sent = [json.dumps(params, default=str) for _outputs, params in example_engine]
    assert any('"keten"' in request for request in sent)
    people = (director, manager, lead)
    forbidden = [str(p.id) for p in people] + [p.id.hex for p in people]
    forbidden += [part for p in people for part in (p.name, *p.name.split())]
    forbidden += [p.email for p in people]
    for request in sent:
        for value in forbidden:
            assert value not in request, value


@pytest.mark.parametrize(
    "broken", ["withdrawn", "giver_left", "starts_tomorrow", "giver_inactive"]
)
async def test_chain_with_a_broken_link_is_not_returned(
    db_session, create_person, example_engine, broken
):
    await _settings(db_session)
    await _adopt(db_session, EXAMPLE, date(2026, 1, 1))
    today = clock.today()
    director = await _titled(db_session, create_person, "d@example.org", "directeur")
    manager = await _titled(
        db_session,
        create_person,
        "m@example.org",
        "manager organisatie-eenheid",
        manager_id=director.id,
        end=today - timedelta(days=1) if broken == "giver_left" else None,
    )
    lead = await _titled(
        db_session, create_person, "t@example.org", "teamleider", manager_id=manager.id
    )
    await _grant(
        db_session, director, "directeur", manager, "manager organisatie-eenheid"
    )
    row = await _grant(
        db_session,
        manager,
        "manager organisatie-eenheid",
        lead,
        "teamleider",
        on=today + timedelta(days=1) if broken == "starts_tomorrow" else None,
    )
    if broken == "withdrawn":
        await sub_mandates.record_withdrawal(db_session, row, on=today, by=manager)
    if broken == "giver_inactive":
        manager.is_active = False
        await db_session.flush()
    assert await chains_of(db_session, lead.id, today) == []


def test_chain_rows_are_normalised():
    link = Link(
        position=0,
        person_id=uuid4(),
        function_title=" Afdelingshoofd ",
        organisation_part="BZK  Kerndepartement en ABD ",
        maximum_cents=None,
        may_pass_on=True,
        direct_report=False,
        consent_recorded=True,
        sub_mandate_id=None,
        since=date(2026, 1, 1),
    )
    assert engine_rows((link,)) == [
        {
            "positie": 0,
            "functie": "afdelingshoofd",
            "organisatieonderdeel": "bzk kerndepartement en abd",
            "maximum_in_besluit": None,
            "mag_verder_ondermandateren": True,
            "rechtstreeks_ondergeschikt": False,
            "instemming_vastgelegd": True,
        }
    ]


def _fake_engine(tmp_path, monkeypatch):
    """A program in place of the engine that keeps every request it gets."""
    seen = tmp_path / "requests.jsonl"
    receipt = json.dumps(
        {
            "provenance": {
                "engine_version": "fake",
                "regulation_id": "x",
                "regulation_hash": "y",
            },
            "results": {
                "outputs": {
                    "mandaat_uit_besluit": True,
                    "maximum_uit_besluit": None,
                    "keten_toegestaan": True,
                    "maximum_via_keten": None,
                    "bedrag_binnen_mandaat": True,
                    "medeondertekening_vereist": False,
                    "aantal_medeondertekenaars": 0,
                    "medeondertekenaar_functies": [],
                }
            },
        }
    )
    program = tmp_path / "evaluate"
    program.write_text(
        f"#!/bin/sh\ncat >> {seen}\necho >> {seen}\ncat <<'EOF'\n{receipt}\nEOF\n"
    )
    program.chmod(program.stat().st_mode | stat.S_IXUSR)
    real = regelrecht.evaluate
    monkeypatch.setattr(
        regelrecht,
        "evaluate",
        lambda *args, **kwargs: real(*args, binary=str(program), **kwargs),
    )
    return seen


async def test_engine_gets_only_the_adopted_version(
    db_session, create_person, tmp_path, monkeypatch
):
    seen = _fake_engine(tmp_path, monkeypatch)
    await _settings(
        db_session, (EZK, DG_ED, DIGITAL, BZK), "dg economie en digitalisering", "x"
    )
    # 2026-02-02 exists and applies on the day, but was never adopted.
    await _adopt(db_session, EZK, date(2025, 8, 1))
    await _adopt(db_session, EZK, date(2026, 2, 23))
    await _adopt(db_session, DG_ED, date(2025, 8, 1))
    await _adopt(db_session, DIGITAL, date(2026, 2, 23))
    await _adopt(db_session, BZK, date(2025, 7, 1))
    await _adopt(db_session, BZK, date(2026, 2, 23))
    day = date(2026, 2, 10)
    person = await _titled(
        db_session, create_person, "d@example.org", "directeur", start=date(2025, 1, 1)
    )

    outcome = await service.covers(db_session, person.id, ACT, 100, day)
    assert outcome.covered
    assert outcome.version == date(2025, 8, 1)

    requests = [json.loads(line) for line in seen.read_text().splitlines() if line]
    assert requests
    expected_extra = [
        regulations.version(DG_ED, date(2025, 8, 1)).yaml,
        regulations.version(BZK, date(2025, 7, 1)).yaml,
    ]
    for request in requests:
        main = yaml.safe_load(request["law_yaml"])
        assert main["$id"] == EZK
        assert main["valid_from"] == "2025-08-01"
        assert request["law_yaml"] == regulations.version(EZK, date(2025, 8, 1)).yaml
        assert request["extra_laws"] == expected_extra
        assert request["date"] == day.isoformat()


async def test_no_maximum_covers_any_amount(db_session, create_person, monkeypatch):
    monkeypatch.setattr(
        regelrecht, "evaluate", contract_engine({"secretaris-generaal": None})
    )
    await _settings(db_session, part="bzk kerndepartement en abd", head="x")
    await _adopt(db_session, EXAMPLE, date(2026, 1, 1))
    sg = await _titled(
        db_session, create_person, "sg@example.org", "secretaris-generaal"
    )
    today = clock.today()

    big = await service.covers(db_session, sg.id, ACT, 10**13, today)
    assert (big.covered, big.reason, big.maximum_cents) == (True, "covered", None)
    assert [link.function_title for link in big.chain] == ["secretaris-generaal"]
    assert big.joint_required is False
    reach = await service.reach(db_session, sg.id, today)
    assert reach.maximum_cents is None
    assert await service.acceptance_refusal(
        db_session, sg.id, "mandate_insufficient", 10**13
    ) == (None, None)
    # A second signature is told as such, without a maximum.
    assert await service.acceptance_refusal(
        db_session, sg.id, "mandate_joint_required", 10**13
    ) == ("mandate_joint_required", None)

    subject = Subject.for_person(sg.id, frozenset())
    decider = LocalDecider(InMemoryRelationSource(mandate_reaches={sg.id: reach}))
    got = await decide(
        decider, subject, Action.DECIDE_RECEIVED_QUOTES, Resource.instance()
    )
    assert got.allowed
    assert got.reason == reach.grant


async def test_without_a_chain_the_mandate_is_insufficient_with_no_maximum(
    db_session, create_person, example_engine
):
    await _settings(db_session)
    await _adopt(db_session, EXAMPLE, date(2026, 1, 1))
    lead = await _titled(db_session, create_person, "t@example.org", "teamleider")
    outcome = await service.covers(db_session, lead.id, ACT, 1, clock.today())
    assert (outcome.covered, outcome.reason, outcome.maximum_cents) == (
        False,
        "insufficient",
        0,
    )
    assert outcome.chain == ()


async def test_the_highest_chain_that_covers_wins(
    db_session, create_person, example_engine
):
    await _settings(db_session)
    await _adopt(db_session, EXAMPLE, date(2026, 1, 1))
    director = await _titled(db_session, create_person, "d@example.org", "directeur")
    other = await _titled(db_session, create_person, "o@example.org", "directeur")
    lead = await _titled(
        db_session, create_person, "t@example.org", "teamleider", manager_id=director.id
    )
    await _grant(db_session, director, "directeur", lead, "teamleider", maximum=1_000)
    await _grant(db_session, other, "directeur", lead, "teamleider", maximum=9_000)
    today = clock.today()
    outcome = await service.covers(db_session, lead.id, ACT, 5_000, today)
    assert outcome.covered
    assert outcome.maximum_cents == 9_000
    assert outcome.chain[0].person_id == other.id
    low = await service.covers(db_session, lead.id, ACT, 9_001, today)
    assert not low.covered
    assert low.reason == "insufficient"
    assert low.maximum_cents == 9_000


async def test_owner_is_the_head_function_holder(db_session, create_person):
    await _settings(db_session)
    today = clock.today()
    head = await _titled(db_session, create_person, "d@example.org", "Directeur")
    lead = await _titled(db_session, create_person, "t@example.org", "teamleider")
    gone = await _titled(
        db_session,
        create_person,
        "old@example.org",
        "directeur",
        start=today - timedelta(days=400),
        end=today - timedelta(days=1),
    )
    assert await service.is_owner(db_session, head.id)
    assert not await service.is_owner(db_session, lead.id)
    assert not await service.is_owner(db_session, gone.id)
    relations = SqlRelationSource(db_session, instance_base_uri="https://x.example")
    assert await relations.is_organisation_owner(head.id)
    assert not await relations.is_organisation_owner(lead.id)

    await create_person("new@example.org", name="New")
    with pytest.raises(DomainValidationError):
        await owner.set_first_owner(db_session, "new@example.org", "teamleider")


async def test_nobody_adopts_through_decide():
    boss = Subject.for_person(uuid4(), frozenset())
    beheerder = Subject.for_person(uuid4(), frozenset({"beheerder"}))
    decider = LocalDecider(InMemoryRelationSource(organisation_owners={boss.person_id}))
    for subject in (boss, beheerder):
        got = await decide(
            decider, subject, Action.ADOPT_MANDATE_REGULATION, Resource.instance()
        )
        assert not got.allowed


async def test_the_platform_adopts_from_the_command_line(db_session):
    await _settings(db_session, (BZK,))
    row = await adopt_cli.adopt(db_session, BZK, date(2026, 2, 23), date(2026, 3, 1))
    assert row.adopted_by_id is None
    assert row.regulation_sha256 == regulations.version(BZK, date(2026, 2, 23)).sha256
    audit = (
        await db_session.execute(
            select(AuditLog).where(AuditLog.entity == "mandate_adoption")
        )
    ).scalar_one()
    assert audit.new_value["source"] == "platform"
    with pytest.raises(DomainValidationError):
        await adopt_cli.adopt(db_session, BZK, date(2026, 2, 23), date(2026, 2, 1))
    with pytest.raises(DomainValidationError):
        await adopt_cli.adopt(db_session, EZK, date(2026, 2, 23), date(2026, 3, 1))


@pytest.mark.needs_regelrecht
async def test_odi_teamleider_accepts_15000_via_two_sub_mandates(
    db_session, create_person
):
    await _settings(db_session, (BZK,))
    await _adopt(db_session, BZK, date(2025, 7, 1))
    await _adopt(db_session, BZK, date(2026, 2, 23))
    director = await _titled(db_session, create_person, "d@example.org", "directeur")
    manager = await _titled(
        db_session,
        create_person,
        "m@example.org",
        "manager organisatie-eenheid",
        manager_id=director.id,
    )
    lead = await _titled(
        db_session, create_person, "t@example.org", "teamleider", manager_id=manager.id
    )
    consent = Consent("directeur-generaal", clock.today(), "DG 1")
    await _grant(
        db_session,
        director,
        "directeur",
        manager,
        "manager organisatie-eenheid",
        consent=consent,
    )
    await _grant(
        db_session,
        manager,
        "manager organisatie-eenheid",
        lead,
        "teamleider",
        consent=Consent("directeur", clock.today(), "D 1"),
    )
    today = clock.today()
    ok = await service.covers(db_session, lead.id, ACT, 1_500_000, today)
    over = await service.covers(db_session, lead.id, ACT, 1_500_001, today)
    assert (ok.covered, ok.reason, ok.maximum_cents) == (True, "covered", 1_500_000)
    assert len(ok.chain) == 3
    assert (over.covered, over.reason) == (False, "insufficient")
    assert ok.version == date(2026, 2, 23)
    assert ok.regulation_id == BZK


@pytest.mark.needs_regelrecht
async def test_dso_chain_goes_through_four_adopted_regulations(
    db_session, create_person
):
    dso = "dg digitale samenleving en overheid"
    await _settings(db_session, (EZK, DG_ED, DIGITAL, BZK), dso, "directeur-generaal")
    await _adopt(db_session, EZK, date(2026, 7, 8))
    await _adopt(db_session, DG_ED, date(2025, 8, 1))
    await _adopt(db_session, DIGITAL, date(2026, 2, 23))
    await _adopt(db_session, BZK, date(2026, 2, 23))
    general = await _titled(
        db_session, create_person, "dg@example.org", "directeur-generaal"
    )
    director = await _titled(
        db_session, create_person, "d@example.org", "directeur", manager_id=general.id
    )
    await _grant(
        db_session,
        general,
        "directeur-generaal",
        director,
        "directeur",
        part=dso,
        consent=Consent("secretaris-generaal", clock.today(), "SG 1"),
    )
    today = clock.today()
    top = await service.covers(db_session, general.id, ACT, 1_000_000_000, today)
    above = await service.covers(db_session, general.id, ACT, 1_000_000_001, today)
    assert (top.covered, top.maximum_cents, top.regulation_id) == (
        True,
        1_000_000_000,
        EZK,
    )
    assert not above.covered
    assert above.reason == "insufficient"
    below = await service.covers(db_session, director.id, ACT, 200_000_000, today)
    over = await service.covers(db_session, director.id, ACT, 200_000_001, today)
    assert below.covered
    assert below.maximum_cents == 200_000_000
    assert [link.function_title for link in below.chain] == [
        "directeur-generaal",
        "directeur",
    ]
    assert not over.covered


async def test_an_inactive_person_has_no_chain(
    db_session, create_person, example_engine
):
    await _settings(db_session)
    await _adopt(db_session, EXAMPLE, date(2026, 1, 1))
    director = await _titled(db_session, create_person, "d@example.org", "directeur")
    director.is_active = False
    await db_session.flush()
    assert await chains_of(db_session, director.id, clock.today()) == []


@pytest.mark.needs_regelrecht
async def test_ict_above_ten_million_at_the_sg_needs_a_co_signer(
    db_session, create_person
):
    await _settings(db_session, (BZK,), "bzk kerndepartement en abd", "x")
    await _adopt(db_session, BZK, date(2026, 2, 23))
    sg = await _titled(
        db_session, create_person, "sg@example.org", "secretaris-generaal"
    )
    today = clock.today()
    above = await service.covers(
        db_session, sg.id, ACT, 1_000_000_001, today, kind="ict"
    )
    assert (above.covered, above.reason, above.joint_required) == (
        False,
        "joint_required",
        True,
    )
    assert above.maximum_cents is None
    assert above.reaches_an_amount
    at = await service.covers(db_session, sg.id, ACT, 1_000_000_000, today, kind="ict")
    assert (at.covered, at.reason, at.joint_required) == (True, "covered", False)
    other = await service.covers(db_session, sg.id, ACT, 1_000_000_001, today)
    assert other.covered
    assert not other.joint_required

    subject = Subject.for_person(sg.id, frozenset())
    quote_id, assignment = uuid4(), uuid4()
    relations = InMemoryRelationSource(
        quote_mandates={(sg.id, quote_id): above},
        client_assignments={assignment},
    )
    got = await decide(
        LocalDecider(relations),
        subject,
        Action.ACCEPT_QUOTE,
        Resource.quote(quote_id, assignment),
    )
    assert not got.allowed
    assert got.reason == "mandate_joint_required"
