from __future__ import annotations

from datetime import date, timedelta

import pytest
from sqlalchemy import select

from grip.access.sql import SqlRelationSource
from grip.chronicle.writer import SUBJECT_KIND, event_type
from grip.core import clock
from grip.models.person import Person
from grip.models.stream_event import StreamEvent
from grip.services import absences
from grip.services.errors import DomainValidationError


@pytest.fixture
async def team(create_person):
    boss = await create_person("boss@example.org", name="Bas Chef", functions=[])
    mine = await create_person(
        "mine@example.org", name="Mia Medewerker", functions=[], manager_id=boss.id
    )
    other = await create_person("other@example.org", name="Olaf Collega", functions=[])
    gone = await create_person(
        "gone@example.org", name="Gerrit Weg", functions=[], is_active=False
    )
    return boss, mine, other, gone


def _day(offset: int) -> date:
    return clock.today() + timedelta(days=offset)


async def _record(db, who, substitute, start: int, end: int):
    return await absences.record(
        db,
        person_id=who.id,
        starts_on=_day(start),
        ends_on=_day(end),
        substitute_id=substitute.id,
        actor=who,
    )


async def test_absence_validations(db_session, team):
    _boss, mine, other, gone = team

    with pytest.raises(DomainValidationError, match="eindigt voor"):
        await _record(db_session, mine, other, 5, 4)
    with pytest.raises(DomainValidationError, match="eigen vervanger"):
        await _record(db_session, mine, mine, 1, 2)
    with pytest.raises(DomainValidationError, match="niet \\(meer\\) actief"):
        await _record(db_session, mine, gone, 1, 2)
    with pytest.raises(DomainValidationError, match="vandaag of later"):
        await _record(db_session, mine, other, -1, 2)
    await _record(db_session, mine, other, 10, 12)
    with pytest.raises(DomainValidationError, match="al een afwezigheid"):
        await _record(db_session, mine, other, 12, 14)
    await _record(db_session, mine, other, 13, 14)


async def test_a_client_side_only_person_substitutes_nobody(
    db_session, team, create_person
):
    _boss, mine, other, _gone = team
    signer = await create_person(
        "teken@example.org", name="Tes Tekenaar", functions=["tekenbevoegde"]
    )
    with pytest.raises(DomainValidationError, match="Tes Tekenaar heeft in grip"):
        await _record(db_session, mine, signer, 1, 2)
    row = await _record(db_session, mine, other, 3, 4)
    with pytest.raises(DomainValidationError, match="niemand vervangen"):
        await absences.change(db_session, row, substitute_id=signer.id, actor=mine)
    # Another function besides the client side: a colleague who may.
    both = await create_person(
        "beide@example.org", name="Bo Beide", functions=["tekenbevoegde", "planner"]
    )
    await _record(db_session, mine, both, 6, 7)


async def test_a_person_without_account_substitutes_nobody(db_session, team):
    _boss, mine, other, _gone = team
    newcomer = Person(name="Nina Nieuw", email=None)
    db_session.add(newcomer)
    await db_session.flush()
    with pytest.raises(DomainValidationError, match="Nina Nieuw kan zonder account"):
        await _record(db_session, mine, newcomer, 1, 2)
    row = await _record(db_session, mine, other, 3, 4)
    with pytest.raises(DomainValidationError, match="Nina Nieuw kan zonder account"):
        await absences.change(db_session, row, substitute_id=newcomer.id, actor=mine)


async def test_cancel_with_inverted_period_is_refused(db_session, team):
    _boss, mine, other, _gone = team
    row = await _record(db_session, mine, other, 5, 6)
    with pytest.raises(DomainValidationError, match="eindigt voor"):
        await absences.change(
            db_session, row, ends_on=_day(4), cancelled=True, actor=mine
        )
    assert (row.ends_on, row.cancelled) == (_day(6), False)


async def test_cancelled_absence_does_not_block_another(db_session, team):
    _boss, mine, other, _gone = team
    first = await _record(db_session, mine, other, 3, 5)
    await absences.change(db_session, first, cancelled=True, actor=mine)
    await _record(db_session, mine, other, 4, 6)


async def test_running_absence_only_gets_another_end(db_session, team):
    _boss, mine, other, _gone = team
    row = await _record(db_session, mine, other, 0, 5)
    with pytest.raises(DomainValidationError, match="alleen een andere einddatum"):
        await absences.change(db_session, row, substitute_id=mine.id, actor=mine)
    with pytest.raises(DomainValidationError, match="alleen een andere einddatum"):
        await absences.change(db_session, row, cancelled=True, actor=mine)
    with pytest.raises(DomainValidationError, match="eindigt vandaag of later"):
        await absences.change(db_session, row, ends_on=_day(-1), actor=mine)
    await absences.change(db_session, row, ends_on=_day(2), actor=mine)
    assert row.ends_on == _day(2)


async def test_future_absence_can_move_change_substitute_and_cancel(db_session, team):
    boss, mine, other, _gone = team
    row = await _record(db_session, mine, other, 5, 6)
    await absences.change(
        db_session,
        row,
        starts_on=_day(7),
        ends_on=_day(9),
        substitute_id=boss.id,
        actor=boss,
    )
    assert (row.starts_on, row.ends_on, row.substitute_id) == (
        _day(7),
        _day(9),
        boss.id,
    )
    with pytest.raises(DomainValidationError, match="vandaag of later"):
        await absences.change(db_session, row, starts_on=_day(-2), actor=mine)
    await absences.change(db_session, row, cancelled=True, actor=mine)
    with pytest.raises(DomainValidationError, match="voorbij of vervallen"):
        await absences.change(db_session, row, ends_on=_day(12), actor=mine)


async def test_substituted_by_today(db_session, team):
    _boss, mine, other, _gone = team
    await _record(db_session, mine, other, 0, 3)
    later = await _record(db_session, mine, other, 10, 12)
    assert await absences.substituted_by(db_session, other.id, _day(0)) == [mine.id]
    assert await absences.substituted_by(db_session, other.id, _day(4)) == []
    assert await absences.substituted_by(db_session, other.id, _day(11)) == [mine.id]
    assert await absences.absent_on(db_session, mine.id, _day(2)) is not None
    assert await absences.absent_on(db_session, mine.id, _day(5)) is None
    await absences.change(db_session, later, cancelled=True, actor=mine)
    assert await absences.substituted_by(db_session, other.id, _day(11)) == []
    assert await absences.absent_on(db_session, other.id, _day(0)) is None


async def test_absence_fact_has_no_names(db_session, team):
    _boss, mine, other, _gone = team
    row = await _record(db_session, mine, other, 2, 4)
    await absences.change(db_session, row, ends_on=_day(6), actor=mine)
    await db_session.flush()
    found = {}
    for name in ("afwezigheid_vastgelegd", "afwezigheid_gewijzigd"):
        events = (
            (
                await db_session.execute(
                    select(StreamEvent).where(
                        StreamEvent.subject_kind == SUBJECT_KIND,
                        StreamEvent.type == event_type(name),
                    )
                )
            )
            .scalars()
            .all()
        )
        assert len(events) == 1
        found[name] = str(events[0].new_value)
    for text in found.values():
        for name in (mine.name, other.name, "Mia", "Olaf", "example.org"):
            assert name not in text
        assert str(other.id) in text


async def test_substitutes_relation_follows_today(db_session, team):
    _boss, mine, other, _gone = team
    await _record(db_session, mine, other, 0, 3)
    await _record(db_session, other, mine, 8, 9)
    relations = SqlRelationSource(db_session, instance_base_uri="https://grip.example")
    today = clock.today()
    assert await relations.substitutes(other.id, today) == frozenset({mine.id})
    assert await relations.substitutes(mine.id, today) == frozenset()
    later = today + timedelta(days=8)
    assert await relations.substitutes(mine.id, later) == frozenset({other.id})
