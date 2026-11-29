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

REGULATION = "mandaatregeling_voorbeeld"
VALID_FROM = date(2026, 1, 1)
ACT = "offerte_aanvaarden"


def _evaluation(outputs, engine_version="test-engine"):
    return regelrecht.Evaluation(
        outputs=outputs,
        law_id=REGULATION,
        article=None,
        engine_version=engine_version,
        regulation_hash=None,
        receipt={},
    )


@pytest.fixture
def calls(monkeypatch):
    """Stub engine: afdelingshoofd may sign up to 3 000 000; counts its calls."""
    seen: list[tuple] = []

    def evaluate(law_yaml, outputs, params, on, **_):
        seen.append((params["functie"], params["handeling"], params["bedrag"]))
        maximum = 3_000_000 if params["functie"] == "afdelingshoofd" else 0
        return _evaluation(
            {"maximum": maximum, "mandaat_dekt": params["bedrag"] <= maximum}
        )

    monkeypatch.setattr(regelrecht, "evaluate", evaluate)
    return seen


async def _adopted(db, create_person, title="afdelingshoofd", start=None, end=None):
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
        db, {service.MANDATE_REGULATION.key: REGULATION}, actor=None
    )
    found = regulations.version(REGULATION, VALID_FROM)
    await MandateAdoptionRepository(db).add(
        MandateAdoption(
            regulation_id=REGULATION,
            version=VALID_FROM,
            regulation_sha256=found.sha256,
            effective_from=VALID_FROM,
            function_title="directeur-generaal",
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
    assert ok.regulation_id == REGULATION and ok.version == VALID_FROM
    assert ok.regulation_sha256 == regulations.version(REGULATION, VALID_FROM).sha256
    assert ok.engine_version == "test-engine"


async def test_without_a_function_title_there_is_no_mandate(
    db_session, create_person, calls
):
    person = await _adopted(db_session, create_person, title=None)
    out = await service.covers(db_session, person.id, ACT, 1, clock.today())
    assert (out.covered, out.reason, out.maximum_cents) == (
        False,
        "no_function_title",
        0,
    )
    assert out.function_title is None and calls == []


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
    assert out.reason == "no_function_title" and not out.covered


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
    assert out.regulation_id == REGULATION and out.version == VALID_FROM
    assert calls == []
    assert not await service.may_adopt(db_session, person.id)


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
    assert len(service._COVERS_CACHE) == 0


async def test_non_integral_maximum_is_unavailable(
    db_session, create_person, monkeypatch
):
    person = await _adopted(db_session, create_person)
    monkeypatch.setattr(
        regelrecht,
        "evaluate",
        lambda *a, **k: _evaluation({"maximum": Decimal("10.5"), "mandaat_dekt": True}),
    )
    out = await service.covers(db_session, person.id, ACT, 1, clock.today())
    assert out.reason == "unavailable" and not out.covered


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
    assert calls == [] and len(service._COVERS_CACHE) == 0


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
    monkeypatch.setattr(regelrecht, "evaluate", regelrecht.evaluate.real)
    monkeypatch.setitem(regelrecht.evaluate.__kwdefaults__, "timeout", 0.3)
    out = await service.covers(db_session, person.id, ACT, 1, clock.today())
    assert (out.covered, out.reason) == (False, "unavailable")
    assert len(service._COVERS_CACHE) == 0


@pytest.mark.needs_regelrecht
async def test_real_engine_boundary(db_session, create_person):
    person = await _adopted(db_session, create_person)
    today = clock.today()
    ok = await service.covers(db_session, person.id, ACT, 3_000_000, today)
    over = await service.covers(db_session, person.id, ACT, 3_000_001, today)
    assert ok.covered and ok.maximum_cents == 3_000_000 and ok.engine_version
    assert over.reason == "insufficient"
