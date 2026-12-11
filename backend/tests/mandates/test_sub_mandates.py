from __future__ import annotations

from datetime import date, timedelta
from uuid import uuid4

import pytest
from pydantic import ValidationError
from sqlalchemy import select

from grip.chronicle.writer import SUBJECT_KIND, event_type
from grip.core import clock
from grip.mandates import grants, sub_mandates
from grip.mandates.sub_mandates import Consent
from grip.models.audit_log import AuditLog
from grip.models.stream_event import StreamEvent
from grip.repositories.sub_mandate import SubMandateRepository
from grip.schema.mandates import SubMandateIn
from grip.services.errors import DomainValidationError


async def _grant(
    db, create_person, *, on=None, recorder="giver", consent=None, until=None
):
    giver = await create_person("giver@example.org", name="Gerda Gever")
    receiver = await create_person("receiver@example.org", name="Ruud Ontvanger")
    owner = await create_person("owner@example.org", name="Olga Owner")
    row = await sub_mandates.record_grant(
        db,
        giver=giver,
        giver_function="directeur-generaal",
        receiver=receiver,
        receiver_function="afdelingshoofd",
        organisation_part="Directie Voorbeeld",
        maximum_cents=5_000_000,
        may_pass_on=False,
        effective_from=on or clock.today(),
        decision_reference="Besluit 2026/17 (voorbeeld)",
        consent=consent,
        recorded_by=owner if recorder == "owner" else giver,
        effective_until=until,
    )
    return row, giver, receiver, owner


async def _facts(db, name):
    return (
        (
            await db.execute(
                select(StreamEvent).where(
                    StreamEvent.subject_kind == SUBJECT_KIND,
                    StreamEvent.type == event_type(name),
                )
            )
        )
        .scalars()
        .all()
    )


async def test_grant_writes_row_and_fact(db_session, create_person):
    row, giver, receiver, _ = await _grant(
        db_session,
        create_person,
        consent=Consent("secretaris-generaal", date(2026, 3, 1), "Brief SG 12"),
    )
    assert await SubMandateRepository(db_session).get(row.id) is row
    assert row.decision_reference == "Besluit 2026/17 (voorbeeld)"
    assert row.consent_reference == "Brief SG 12"
    (event,) = await _facts(db_session, "ondermandaat_verleend")
    assert str(event.subject_id) == str(row.id)
    fields = event.new_value["fields"]
    assert fields["giver_id"] == str(giver.id)
    assert fields["recorded_by_id"] == str(giver.id)
    assert fields["receiver_id"] == str(receiver.id)
    assert fields["maximum_cents"] == 5_000_000
    assert fields["consent_function"] == "secretaris-generaal"
    assert fields["consent_on"] == "2026-03-01"
    assert "decision_reference" not in fields
    assert "consent_reference" not in fields
    audit = (
        (
            await db_session.execute(
                select(AuditLog).where(AuditLog.entity == "sub_mandate")
            )
        )
        .scalars()
        .all()
    )
    assert len(audit) == 1


async def test_owner_records_for_a_giver(db_session, create_person):
    row, giver, _, owner = await _grant(db_session, create_person, recorder="owner")
    assert row.giver_id == giver.id
    assert row.recorded_by_id == owner.id
    (event,) = await _facts(db_session, "ondermandaat_verleend")
    fields = event.new_value["fields"]
    assert fields["giver_id"] == str(giver.id)
    assert fields["recorded_by_id"] == str(owner.id)
    assert event.actor_person_id == owner.id


async def test_withdrawal_ends_the_sub_mandate(db_session, create_person):
    today = clock.today()
    row, giver, receiver, owner = await _grant(
        db_session, create_person, on=today - timedelta(days=10)
    )
    repo = SubMandateRepository(db_session)
    assert await repo.active_for_receiver(receiver.id, today) == [row]
    assert await repo.given_by(giver.id, today) == [row]
    await sub_mandates.record_withdrawal(db_session, row, on=today, by=owner)
    assert row.withdrawn_on == today
    assert row.withdrawn_by_id == owner.id
    assert row.withdrawn_at is not None
    assert await repo.active_for_receiver(receiver.id, today) == []
    assert await repo.given_by(giver.id, today) == []
    assert await repo.active_for_receiver(receiver.id, today - timedelta(days=1)) == [
        row
    ]
    (event,) = await _facts(db_session, "ondermandaat_ingetrokken")
    assert str(event.subject_id) == str(row.id)
    assert event.new_value["fields"]["withdrawn_by_id"] == str(owner.id)


async def test_future_grant_is_not_active_today(db_session, create_person):
    today = clock.today()
    row, giver, receiver, _ = await _grant(
        db_session, create_person, on=today + timedelta(days=5)
    )
    repo = SubMandateRepository(db_session)
    assert await repo.active_for_receiver(receiver.id, today) == []
    assert await repo.given_by(giver.id, today) == []
    assert await repo.active_for_receiver(receiver.id, today + timedelta(days=5)) == [
        row
    ]


async def test_temporary_sub_mandate_ends_after_until(db_session, create_person):
    today = clock.today()
    until = today + timedelta(days=2)
    row, giver, receiver, _ = await _grant(
        db_session, create_person, on=today, until=until
    )
    repo = SubMandateRepository(db_session)
    assert sub_mandates.is_temporary(row)
    assert await repo.active_for_receiver(receiver.id, until) == [row]
    assert await repo.given_by(giver.id, until) == [row]
    assert await repo.active_for_receiver(receiver.id, until + timedelta(days=1)) == []
    assert await repo.given_by(giver.id, until + timedelta(days=1)) == []


async def test_a_sub_mandate_without_until_is_not_temporary(db_session, create_person):
    row, *_ = await _grant(db_session, create_person)
    assert not sub_mandates.is_temporary(row)


async def test_until_in_fact(db_session, create_person):
    until = clock.today() + timedelta(days=9)
    await _grant(db_session, create_person, until=until)
    (event,) = await _facts(db_session, "ondermandaat_verleend")
    assert event.new_value["fields"]["effective_until"] == until.isoformat()


async def test_until_before_from_refused(db_session, create_person):
    giver = await create_person("giver@example.org", name="Gerda Gever")
    receiver = await create_person("receiver@example.org", name="Ruud Ontvanger")
    today = clock.today()
    with pytest.raises(DomainValidationError, match="mag niet vóór de ingangsdatum"):
        await grants.grant(
            db_session,
            giver_id=giver.id,
            giver_function="directeur-generaal",
            receiver_id=receiver.id,
            receiver_function="afdelingshoofd",
            organisation_part=None,
            maximum_cents=None,
            may_pass_on=False,
            effective_from=today,
            effective_until=today - timedelta(days=1),
            decision_reference="Besluit 1",
            consent=None,
            recorded_by=giver,
        )


def test_schema_refuses_until_before_from():
    today = clock.today()
    with pytest.raises(ValidationError, match="mag niet vóór de ingangsdatum liggen"):
        SubMandateIn(
            giver_id=uuid4(),
            giver_function="directeur",
            receiver_function="afdelingshoofd",
            effective_from=today,
            effective_until=today - timedelta(days=1),
            decision_reference="Besluit 1",
        )
