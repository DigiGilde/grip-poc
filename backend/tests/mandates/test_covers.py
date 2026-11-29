from __future__ import annotations

import shutil
from datetime import date, timedelta
from decimal import Decimal
from types import SimpleNamespace

import pytest

from grip.core import clock
from grip.integrations import regelrecht
from grip.mandates import regulations, service
from grip.models.mandate_adoption import MandateAdoption
from grip.repositories.mandate_adoption import MandateAdoptionRepository
from grip.services import function_titles, instance_settings
from tests.mandates.stub_engine import contract_engine

pytestmark = pytest.mark.usefixtures("example_regulation")
REGULATION = "mandaatregeling_voorbeeld"
VALID_FROM = date(2026, 1, 1)
BZK = "mandaatbesluit_bzk_2025"
ACT = "offerte_aanvaarden"
REAL_ENGINE = regelrecht.evaluate


def _evaluation(outputs, engine_version="test-engine"):
    return regelrecht.Evaluation(
        outputs=outputs,
        law_id=REGULATION,
        article=None,
        engine_version=engine_version,
        regulation_hash=None,
        receipt={},
    )


def _remembered() -> int:
    return len(service._REMEMBERED._items)


@pytest.fixture
def calls(monkeypatch):
    """Stub engine: an afdelingshoofd has mandate from the decree up to
    3 000 000; records the questions about a chain."""
    seen: list[tuple] = []
    asked: list = []
    stub = contract_engine({"afdelingshoofd": 3_000_000}, seen=asked)

    def evaluate(law_yaml, outputs, params, on, **kwargs):
        if "keten" in params:
            seen.append((params["functie"], params["handeling"], params["bedrag"]))
        return stub(law_yaml, outputs, params, on, **kwargs)

    monkeypatch.setattr(regelrecht, "evaluate", evaluate)
    return seen


async def _adopted(
    db,
    create_person,
    title="afdelingshoofd",
    start=None,
    end=None,
    regulation=REGULATION,
    valid_from=VALID_FROM,
    part="odi",
):
    person = await create_person("p@example.org", name="P", functions=[])
    if title:
        await function_titles.record(
            db,
            person.id,
            title,
            start or clock.today() - timedelta(days=30),
            end,
            actor=person,
        )
    await instance_settings.set_values(
        db,
        {
            service.MANDATE_REGULATIONS.key: [regulation],
            service.ORGANISATION_PART.key: part,
        },
        actor=None,
    )
    found = regulations.version(regulation, valid_from)
    await MandateAdoptionRepository(db).add(
        MandateAdoption(
            regulation_id=regulation,
            version=valid_from,
            regulation_sha256=found.sha256,
            effective_from=valid_from,
            function_title="",
            adopted_by_id=None,
        )
    )
    return person


async def test_none_without_a_regulation_in_force(db_session, create_person, calls):
    person = await create_person("p@example.org", name="P", functions=[])
    assert await service.covers(db_session, person.id, ACT, 1, clock.today()) is None


async def test_exactly_at_the_maximum_is_covered_one_cent_over_is_not(
    db_session, create_person, calls
):
    person = await _adopted(db_session, create_person)
    today = clock.today()
    ok = await service.covers(db_session, person.id, ACT, 3_000_000, today)
    over = await service.covers(db_session, person.id, ACT, 3_000_001, today)
    assert (ok.covered, ok.reason, ok.maximum_cents) == (True, "covered", 3_000_000)
    assert isinstance(ok.maximum_cents, int)
    assert (over.covered, over.reason) == (False, "insufficient")
    assert ok.function_title == "afdelingshoofd"
    assert ok.title_since == today - timedelta(days=30)
    assert ok.title_recorded_by_id == person.id
    assert ok.regulation_id == REGULATION
    assert ok.version == VALID_FROM
    assert ok.regulation_sha256 == regulations.version(REGULATION, VALID_FROM).sha256
    assert ok.engine_version == "test-engine"


async def test_without_a_function_title_there_is_no_mandate(
    db_session, create_person, calls
):
    person = await _adopted(db_session, create_person, title=None)
    out = await service.covers(db_session, person.id, ACT, 1, clock.today())
    assert (out.covered, out.reason, out.maximum_cents) == (False, "insufficient", 0)
    assert out.function_title is None
    assert out.chain == ()
    assert calls == []


async def test_a_function_that_ended_yesterday_gives_no_mandate(
    db_session, create_person, calls
):
    today = clock.today()
    person = await _adopted(
        db_session,
        create_person,
        start=today - timedelta(days=30),
        end=today - timedelta(days=1),
    )
    out = await service.covers(db_session, person.id, ACT, 1, today)
    assert out.reason == "insufficient"
    assert not out.covered
    assert out.chain == ()


async def test_a_function_ending_today_still_counts_today(
    db_session, create_person, calls
):
    today = clock.today()
    person = await _adopted(db_session, create_person, end=today)
    out = await service.covers(db_session, person.id, ACT, 1, today)
    assert out.covered


async def test_changed_file_after_adoption_is_unavailable(
    db_session, create_person, calls, monkeypatch, tmp_path
):
    person = await _adopted(db_session, create_person)
    copy = tmp_path / "regels"
    shutil.copytree(regulations.REGULATIONS_DIR, copy)
    path = copy / "nl" / "beleidsregel" / REGULATION / f"{VALID_FROM.isoformat()}.yaml"
    path.write_text(path.read_text() + "\n# edited\n")
    monkeypatch.setattr(regulations, "REGULATIONS_DIR", copy)
    out = await service.covers(db_session, person.id, ACT, 1, clock.today())
    assert (out.covered, out.reason, out.maximum_cents) == (False, "unavailable", 0)
    assert out.regulation_id == REGULATION
    assert out.version is None
    assert calls == []


async def test_engine_missing_is_unavailable_logged_and_not_remembered(
    db_session, create_person, monkeypatch, caplog
):
    person = await _adopted(db_session, create_person)
    monkeypatch.setattr(
        regelrecht,
        "get_settings",
        lambda: SimpleNamespace(REGELRECHT_EVALUATE="/nonexistent/evaluate"),
    )
    with caplog.at_level("WARNING"):
        out = await service.covers(db_session, person.id, ACT, 1, clock.today())
    assert (out.covered, out.reason, out.maximum_cents) == (False, "unavailable", 0)
    assert out.function_title == "afdelingshoofd"
    assert any(
        r.exc_info and r.exc_info[0] is regelrecht.RuleEngineUnavailable
        for r in caplog.records
    )
    assert _remembered() == 0


async def test_non_integral_maximum_is_unavailable(
    db_session, create_person, monkeypatch
):
    person = await _adopted(db_session, create_person)
    monkeypatch.setattr(
        regelrecht,
        "evaluate",
        lambda law, outputs, *a, **k: _evaluation(
            {
                "mandaat_uit_besluit": True,
                "keten_toegestaan": True,
                "maximum_via_keten": Decimal("10.5"),
                "bedrag_binnen_mandaat": True,
                "medeondertekening_vereist": False,
                "aantal_medeondertekenaars": 0,
                "medeondertekenaar_functies": [],
            }
        ),
    )
    out = await service.covers(db_session, person.id, ACT, 1, clock.today())
    assert out.reason == "unavailable"
    assert not out.covered


async def test_outcomes_are_remembered_per_hash_title_act_amount(
    db_session, create_person, calls
):
    person = await _adopted(db_session, create_person)
    today = clock.today()
    await service.covers(db_session, person.id, ACT, 5, today)
    await service.covers(db_session, person.id, ACT, 5, today)
    await service.covers(db_session, person.id, ACT, 6, today)
    assert calls == [("afdelingshoofd", ACT, 5), ("afdelingshoofd", ACT, 6)]


@pytest.mark.parametrize("amount", [0, -5, True, 1.5, "7"])
async def test_a_bad_amount_is_unavailable_and_never_reaches_the_engine(
    db_session, create_person, calls, amount
):
    person = await _adopted(db_session, create_person)
    out = await service.covers(db_session, person.id, ACT, amount, clock.today())
    assert (out.covered, out.reason, out.maximum_cents) == (False, "unavailable", 0)
    assert calls == []
    assert _remembered() == 0


async def test_the_day_is_part_of_what_is_remembered(db_session, create_person, calls):
    person = await _adopted(db_session, create_person)
    today = clock.today()
    await service.covers(db_session, person.id, ACT, 5, today)
    await service.covers(db_session, person.id, ACT, 5, today + timedelta(days=1))
    assert len(calls) == 2


async def test_a_hanging_engine_is_unavailable_and_not_remembered(
    db_session, create_person, monkeypatch, tmp_path
):
    person = await _adopted(db_session, create_person)
    slow = tmp_path / "evaluate"
    slow.write_text("#!/bin/sh\nsleep 5\n")
    slow.chmod(0o755)
    monkeypatch.setattr(
        regelrecht,
        "get_settings",
        lambda: SimpleNamespace(REGELRECHT_EVALUATE=str(slow)),
    )
    monkeypatch.setattr(regelrecht, "evaluate", REAL_ENGINE)
    monkeypatch.setitem(regelrecht.evaluate.__kwdefaults__, "timeout", 0.3)
    out = await service.covers(db_session, person.id, ACT, 1, clock.today())
    assert (out.covered, out.reason) == (False, "unavailable")
    assert _remembered() == 0


@pytest.mark.needs_regelrecht
async def test_real_engine_boundary(db_session, create_person):
    person = await _adopted(
        db_session,
        create_person,
        title="directeur",
        regulation=BZK,
        valid_from=date(2026, 2, 23),
    )
    today = clock.today()
    ok = await service.covers(db_session, person.id, ACT, 500_000_000, today)
    over = await service.covers(db_session, person.id, ACT, 500_000_001, today)
    assert ok.covered
    assert ok.maximum_cents == 500_000_000
    assert ok.engine_version
    assert over.reason == "insufficient"
