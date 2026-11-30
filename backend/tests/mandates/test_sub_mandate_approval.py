"""A temporary sub-mandate counts once the giver's manager approved it.

Organisation policy, not a requirement of the decrees (owner, 30 November
2026): a giver without a manager, the head, needs no approval; a sub-mandate
without an end follows the decree alone.
"""

from __future__ import annotations

from datetime import timedelta

import pytest
from sqlalchemy import select

from grip.chronicle.writer import SUBJECT_KIND, event_type
from grip.core import clock
from grip.integrations import regelrecht
from grip.mandates import grants, insight, service, sub_mandates, substitution
from grip.mandates.approval import SPEND
from grip.models.stream_event import StreamEvent
from grip.services.errors import DomainValidationError
from tests.mandates.test_substitution import KIND, _titled, org  # noqa: F401

pytestmark = pytest.mark.usefixtures("example_regulation")


@pytest.fixture
async def head(db_session, create_person, org):  # noqa: F811
    """Under the director an afdelingshoofd who receives the sub-mandate."""
    boss, director, _clerk = org
    receiver = await _titled(
        db_session,
        create_person,
        "h@example.org",
        "afdelingshoofd",
        manager_id=director.id,
    )
    return boss, director, receiver


async def _give(db, giver, receiver, *, days=7, function="directeur", **kw):
    today = clock.today()
    return await grants.grant(
        db,
        giver_id=giver.id,
        giver_function=function,
        receiver_id=receiver.id,
        receiver_function="afdelingshoofd",
        organisation_part=None,
        maximum_cents=kw.get("maximum", 2_000_000),
        may_pass_on=False,
        effective_from=today,
        effective_until=today + timedelta(days=days) if days is not None else None,
        decision_reference="Besluit kenmerk 2026-81 (voorbeeld)",
        consent=None,
        recorded_by=giver,
    )


async def _covered(db, person) -> bool:
    found = await service.covers(db, person.id, SPEND, 1_000_000, clock.today(), KIND)
    return found is not None and found.covered


async def _facts(db, name) -> list[dict]:
    rows = await db.scalars(
        select(StreamEvent).where(
            StreamEvent.subject_kind == SUBJECT_KIND,
            StreamEvent.type == event_type(name),
        )
    )
    return [row.new_value["fields"] for row in rows]


async def test_a_waiting_temporary_sub_mandate_does_not_count(db_session, head):
    _boss, director, receiver = head
    row = await _give(db_session, director, receiver)
    assert row.needs_approval
    assert sub_mandates.approval_state(row) == "awaiting"
    assert not await _covered(db_session, receiver)
    assert await grants.chain_members(db_session, receiver.id, clock.today()) == ()
    today = clock.today()
    assert await substitution.temporary_receivers(db_session, director.id, today) == []
    (granted,) = await _facts(db_session, sub_mandates.GRANTED)
    assert granted["needs_approval"] is True
    assert "approved_by_id" not in granted


async def test_an_approved_one_counts(db_session, head):
    boss, director, receiver = head
    row = await _give(db_session, director, receiver)
    await grants.approve_temporary(db_session, row, by=boss)
    assert sub_mandates.approval_state(row) == "approved"
    assert row.approved_by_id == boss.id
    assert await _covered(db_session, receiver)
    today = clock.today()
    assert await substitution.temporary_receivers(db_session, director.id, today) == [
        row
    ]
    (fields,) = await _facts(db_session, sub_mandates.APPROVED)
    assert fields == {
        "id": str(row.id),
        "giver_id": str(director.id),
        "receiver_id": str(receiver.id),
        "approved_by_id": str(boss.id),
    }
    with pytest.raises(grants.NotAwaitingApprovalError):
        await grants.approve_temporary(db_session, row, by=boss)
    with pytest.raises(grants.NotAwaitingApprovalError):
        await grants.refuse_temporary(db_session, row, reason="Toch niet", by=boss)


async def test_a_refused_one_never_counts_and_keeps_its_reason_in_the_row(
    db_session, head
):
    boss, director, receiver = head
    row = await _give(db_session, director, receiver)
    with pytest.raises(DomainValidationError):
        await grants.refuse_temporary(db_session, row, reason="  ", by=boss)
    await grants.refuse_temporary(
        db_session, row, reason=" Liever bij de plaatsvervanger. ", by=boss
    )
    assert sub_mandates.approval_state(row) == "refused"
    assert row.refusal_reason == "Liever bij de plaatsvervanger."
    assert not await _covered(db_session, receiver)
    (fields,) = await _facts(db_session, sub_mandates.REFUSED)
    assert fields == {
        "id": str(row.id),
        "giver_id": str(director.id),
        "receiver_id": str(receiver.id),
        "refused_by_id": str(boss.id),
    }
    assert "plaatsvervanger" not in str(await _facts(db_session, sub_mandates.REFUSED))
    with pytest.raises(grants.NotAwaitingApprovalError):
        await grants.approve_temporary(db_session, row, by=boss)
    # Refused, it no longer stands in the way of giving it again.
    again = await _give(db_session, director, receiver)
    assert sub_mandates.approval_state(again) == "awaiting"


async def test_the_head_and_a_lasting_sub_mandate_need_no_approval(
    db_session, head, create_person
):
    boss, director, receiver = head
    lasting = await _give(db_session, director, receiver, days=None)
    assert not lasting.needs_approval
    assert sub_mandates.approval_state(lasting) is None
    assert await _covered(db_session, receiver)
    # The directeur-generaal has no manager in grip: his temporary one counts.
    deputy = await _titled(
        db_session,
        create_person,
        "p@example.org",
        "afdelingshoofd",
        manager_id=boss.id,
    )
    from_head = await _give(db_session, boss, deputy, function="directeur-generaal")
    assert not from_head.needs_approval
    assert await _covered(db_session, deputy)


async def test_a_later_manager_change_keeps_what_was_given(db_session, head):
    _boss, director, receiver = head
    row = await _give(db_session, director, receiver)
    director.manager_id = None
    await db_session.flush()
    assert row.needs_approval
    assert not await _covered(db_session, receiver)


async def test_the_giver_withdraws_a_waiting_one(db_session, head):
    boss, director, receiver = head
    row = await _give(db_session, director, receiver)
    await grants.withdraw(db_session, row, on=clock.today(), by=director)
    assert not sub_mandates.is_pending(row)
    with pytest.raises(grants.NotAwaitingApprovalError):
        await grants.approve_temporary(db_session, row, by=boss)


async def test_the_approval_asks_the_engine_and_fails_closed(
    db_session, head, monkeypatch
):
    boss, director, receiver = head
    row = await _give(db_session, director, receiver)

    def down(*_args, **_kwargs):
        raise regelrecht.RuleEngineUnavailable("down")

    monkeypatch.setattr(regelrecht, "evaluate", down)
    service.clear_covers_cache()
    with pytest.raises(insight.Unavailable):
        await grants.approve_temporary(db_session, row, by=boss)
    assert sub_mandates.approval_state(row) == "awaiting"
    assert await _facts(db_session, sub_mandates.APPROVED) == []
