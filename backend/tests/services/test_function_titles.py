from __future__ import annotations

from datetime import date

import pytest
from sqlalchemy import select

from grip.models.audit_log import AuditLog
from grip.services import function_titles as service
from grip.services.errors import DomainValidationError, NotFoundError


@pytest.fixture
async def hr(create_person):
    return await create_person("hr@example.org", name="Hanna HR", functions=["hr"])


@pytest.fixture
async def worker(create_person):
    return await create_person("werker@example.org", name="Wim Werker")


def test_normalise_makes_a_key():
    assert service.normalise("  Afdelings  Hoofd ") == "afdelings hoofd"


@pytest.mark.parametrize("title", ["", "   ", "x" * 101])
def test_normalise_refuses_empty_and_long(title):
    with pytest.raises(DomainValidationError):
        service.normalise(title)


def test_normalise_accepts_exactly_100():
    assert service.normalise("x" * 100) == "x" * 100


async def test_overlapping_period_is_refused(db_session, hr, worker):
    await service.record(
        db_session, worker.id, "Jurist", date(2026, 1, 1), date(2026, 6, 30), actor=hr
    )
    for start, end in [
        (date(2026, 6, 30), None),
        (date(2025, 1, 1), date(2026, 1, 1)),
        (date(2026, 3, 1), date(2026, 3, 2)),
        (date(2025, 1, 1), None),
    ]:
        with pytest.raises(DomainValidationError) as error:
            await service.record(db_session, worker.id, "Senior", start, end, actor=hr)
        assert str(error.value) == "Deze persoon heeft in die periode al een functie."
    await service.record(
        db_session, worker.id, "Senior", date(2026, 7, 1), None, actor=hr
    )


async def test_open_period_overlaps_everything_after(db_session, hr, worker):
    await service.record(
        db_session, worker.id, "Jurist", date(2026, 1, 1), None, actor=hr
    )
    with pytest.raises(DomainValidationError):
        await service.record(
            db_session,
            worker.id,
            "Senior",
            date(2030, 1, 1),
            date(2030, 2, 1),
            actor=hr,
        )


async def test_end_date_before_start_is_refused(db_session, hr, worker):
    with pytest.raises(DomainValidationError):
        await service.record(
            db_session,
            worker.id,
            "Jurist",
            date(2026, 2, 1),
            date(2026, 1, 1),
            actor=hr,
        )
    row = await service.record(
        db_session, worker.id, "Jurist", date(2026, 2, 1), None, actor=hr
    )
    with pytest.raises(DomainValidationError):
        await service.end(db_session, worker.id, row.id, date(2026, 1, 31), actor=hr)


async def test_held_on_includes_the_end_date(db_session, hr, worker):
    row = await service.record(
        db_session, worker.id, "Jurist", date(2026, 1, 1), None, actor=hr
    )
    await service.end(db_session, worker.id, row.id, date(2026, 6, 30), actor=hr)
    assert await service.held_on(db_session, worker.id, date(2025, 12, 31)) is None
    held = await service.held_on(db_session, worker.id, date(2026, 1, 1))
    assert held is not None
    assert held.id == row.id
    held = await service.held_on(db_session, worker.id, date(2026, 6, 30))
    assert held is not None
    assert held.id == row.id
    assert await service.held_on(db_session, worker.id, date(2026, 7, 1)) is None


async def test_record_and_end_write_audit_lines(db_session, hr, worker):
    row = await service.record(
        db_session, worker.id, " Jurist ", date(2026, 1, 1), None, actor=hr
    )
    assert row.title == "jurist"
    assert row.recorded_by_id == hr.id
    await service.end(db_session, worker.id, row.id, date(2026, 3, 1), actor=hr)
    await db_session.flush()
    rows = (
        (
            await db_session.execute(
                select(AuditLog).where(AuditLog.entity == "person_function_title")
            )
        )
        .scalars()
        .all()
    )
    assert sorted(r.action for r in rows) == ["create", "update"]
    assert len(await service.history(db_session, worker.id)) == 1


async def test_end_cannot_create_an_overlap(db_session, hr, worker):
    first = await service.record(
        db_session, worker.id, "Jurist", date(2026, 1, 1), date(2026, 3, 31), actor=hr
    )
    await service.record(
        db_session, worker.id, "Senior", date(2026, 6, 1), None, actor=hr
    )
    with pytest.raises(DomainValidationError) as error:
        await service.end(db_session, worker.id, first.id, date(2026, 6, 1), actor=hr)
    assert str(error.value) == "Deze persoon heeft in die periode al een functie."
    await service.end(db_session, worker.id, first.id, date(2026, 5, 31), actor=hr)


async def test_end_of_a_title_of_someone_else_is_not_found(
    db_session, hr, worker, create_person
):
    other = await create_person("ander@example.org", name="Anna Ander")
    row = await service.record(
        db_session, worker.id, "Jurist", date(2026, 1, 1), None, actor=hr
    )
    with pytest.raises(NotFoundError):
        await service.end(db_session, other.id, row.id, date(2026, 2, 1), actor=hr)
