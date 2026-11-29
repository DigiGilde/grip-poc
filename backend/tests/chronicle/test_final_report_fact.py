"""Issuing a final report is a fact; the text of the report stays in the audit row.

All names are fictional.
"""

from __future__ import annotations

import json
from uuid import NAMESPACE_URL, UUID, uuid5

import pytest
from sqlalchemy import select

from grip.chronicle.ledger import Gram
from grip.chronicle.verify import differences
from grip.models.audit_log import AuditLog
from grip.repositories.chronicle import ChronicleRepository
from grip.services import assignments
from tests.lifecycle import accept

SUMMARY = "Voorbeeldsamenvatting van wat is opgeleverd."


@pytest.fixture
async def priya(create_person):
    return await create_person("eigenaar@example.org", name="Priya Voorbeeld")


@pytest.fixture
async def completed(db_session, priya):
    assignment = await assignments.create_assignment(
        db_session, name="Voorbeeldopdracht", actor=priya
    )
    await accept(db_session, assignment.id, actor=priya)
    for step in ("in_progress", "completed"):
        await assignments.transition(
            db_session, assignment.id, step, actor=priya, enforce_readiness=False
        )
    return assignment


async def _last_fact(session, assignment_id: UUID) -> Gram:
    return (await ChronicleRepository(session).grams(assignment_id))[-1]


async def test_issuing_records_the_fact(db_session, priya, completed):
    body = {
        "delivered": ["Voorbeeldproduct"],
        "not_delivered": [{"description": "Voorbeeldkoppeling", "reason": "Te laat"}],
        "summary": SUMMARY,
    }
    issued = await assignments.issue_final_report(
        db_session, completed.id, body, actor=priya
    )

    fact = await _last_fact(db_session, completed.id)
    assert fact.fact == "final_report_issued"
    assert fact.fields == {
        "assignment_id": str(completed.id),
        "report_id": str(issued.report_id),
        "report_hash": issued.report_hash,
    }
    text = json.dumps(fact.fields)
    assert "summary" not in text
    assert SUMMARY not in text
    assert "Voorbeeldkoppeling" not in text
    assert issued.report_id == uuid5(
        NAMESPACE_URL, f"{completed.uri}#{issued.report_hash}"
    )
    assert issued.assignment is completed

    await db_session.flush()
    row = await db_session.scalar(
        select(AuditLog).where(
            AuditLog.entity == "final_report",
            AuditLog.entity_id == str(completed.id),
        )
    )
    assert row is not None
    assert row.new_value["report_id"] == str(issued.report_id)
    assert row.new_value["summary"] == SUMMARY
    assert row.new_value["issued_at"] == issued.issued_at.isoformat()

    report = await differences(db_session, completed.id)
    assert report.checked, report.reason
    assert report.differences == []
