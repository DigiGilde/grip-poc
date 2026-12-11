"""Approving a temporary sub-mandate through the API, and the task for it."""

from __future__ import annotations

from datetime import UTC, datetime, time, timedelta
from uuid import uuid4

import pytest
from sqlalchemy import select

from grip.core import clock
from grip.core.auth import DEV_PERSON_COOKIE
from grip.models.audit_log import AuditLog
from grip.models.stream_event import StreamEvent
from grip.models.sub_mandate import SubMandate
from grip.models.task import Task
from grip.tasks import engine
from tests.mandates.test_sub_mandate_approval import _give, head  # noqa: F401
from tests.mandates.test_substitution import _titled, org  # noqa: F401
from tests.tasks.conftest import INSTANCE

pytestmark = pytest.mark.usefixtures("example_regulation")

REASON = "Liever bij de plaatsvervangend directeur (voorbeeld)."


@pytest.fixture
def as_person(client):
    def _as(person):
        client.cookies.set(DEV_PERSON_COOKIE, str(person.id))
        return client

    return _as


@pytest.fixture
async def waiting(db_session, head):  # noqa: F811
    boss, director, receiver = head
    row = await _give(db_session, director, receiver)
    return boss, director, receiver, row


async def _mandate(client, person) -> dict:
    response = await client.get(f"/api/people/{person.id}/mandate")
    assert response.status_code == 200, response.text
    return response.json()


async def _tasks(db) -> list[Task]:
    await engine.evaluate_all(db, today=clock.today(), instance_base_uri=INSTANCE)
    return list(
        await db.scalars(
            select(Task).where(
                Task.case_kind == "sub_mandate",
                Task.template_key == "mandaat.ondermandaat_goedkeuren",
            )
        )
    )


async def test_the_manager_sees_it_waiting_and_approves(db_session, waiting, as_person):
    boss, director, receiver, row = waiting
    shown = (await _mandate(as_person(boss), receiver))["outside_chains"]
    assert [(item["approval"], item["may_approve"]) for item in shown] == [
        ("awaiting", True)
    ]
    assert (await _mandate(as_person(boss), receiver))["chains"] == []
    for other in (director, receiver):
        body = await _mandate(as_person(other), receiver)
        assert [item["may_approve"] for item in body["outside_chains"]] == [False]
        refused = await as_person(other).post(f"/api/sub-mandates/{row.id}/approval")
        assert refused.status_code == 403, refused.text

    response = await as_person(boss).post(f"/api/sub-mandates/{row.id}/approval")
    assert response.status_code == 200, response.text
    body = response.json()
    assert body["outside_chains"] == []
    (chain,) = body["chains"]
    assert chain["links"][-1]["sub_mandate_id"] == str(row.id)
    assert chain["links"][-1]["approval"] == "approved"
    assert chain["links"][0]["approval"] is None
    again = await as_person(boss).post(f"/api/sub-mandates/{row.id}/approval")
    assert again.status_code == 409, again.text


async def test_the_manager_refuses_with_a_reason(db_session, waiting, as_person):
    boss, _director, _receiver, row = waiting
    url = f"/api/sub-mandates/{row.id}/refusal"
    empty = await as_person(boss).post(url, json={"reason": ""})
    assert empty.status_code == 422, empty.text
    response = await as_person(boss).post(url, json={"reason": REASON})
    assert response.status_code == 200, response.text
    (item,) = response.json()["outside_chains"]
    assert (item["approval"], item["refusal_reason"], item["may_approve"]) == (
        "refused",
        REASON,
        False,
    )
    # The reason stays in the row: not in a fact, an event or the audit.
    stored = await db_session.scalars(
        select(StreamEvent).where(StreamEvent.subject_id == str(row.id))
    )
    assert all("plaatsvervangend" not in str(e.new_value) for e in stored)
    audit = await db_session.scalars(
        select(AuditLog).where(AuditLog.entity_id == str(row.id))
    )
    assert all("plaatsvervangend" not in str(a.new_value) for a in audit)


async def test_a_lezer_reads_nothing_and_decides_nothing(
    db_session, waiting, as_person, create_person
):
    _boss, _director, receiver, row = waiting
    lezer = await create_person("l@example.org", name="L", functions=["lezer"])
    read = await as_person(lezer).get(f"/api/people/{receiver.id}/mandate")
    assert read.status_code == 403
    assert "approval" not in read.text
    for path, body in (("approval", None), ("refusal", {"reason": REASON})):
        response = await as_person(lezer).post(
            f"/api/sub-mandates/{row.id}/{path}", json=body
        )
        assert response.status_code == 403, response.text
    unknown = await as_person(lezer).post(f"/api/sub-mandates/{uuid4()}/approval")
    assert unknown.status_code == 403


async def test_the_giver_still_withdraws_a_waiting_one(db_session, waiting, as_person):
    boss, director, _receiver, row = waiting
    response = await as_person(director).post(
        f"/api/sub-mandates/{row.id}/withdrawal",
        json={"on": clock.today().isoformat()},
    )
    assert response.status_code == 200, response.text
    refused = await as_person(boss).post(f"/api/sub-mandates/{row.id}/approval")
    assert refused.status_code == 409, refused.text


async def test_the_task_goes_to_the_manager_and_closes_on_the_decision(
    db_session, waiting, as_person
):
    boss, director, receiver, row = waiting
    (task,) = await _tasks(db_session)
    assert (task.assignee_person_id, task.status) == (boss.id, "todo")
    assert task.subject_id == str(row.id)
    mine = (await as_person(boss).get("/api/tasks/mine")).json()["items"]
    (item,) = [entry for entry in mine if entry["id"] == str(task.id)]
    assert item["needs_me"] is True
    assert (
        item["headline"] == f"Keur het tijdelijke ondermandaat aan {receiver.name} goed"
    )
    assert item["step_href"] == f"/mensen/{receiver.id}?ondermandaat={row.id}"
    for other in (director, receiver):
        theirs = (await as_person(other).get("/api/tasks/mine")).json()["items"]
        assert all(entry["id"] != str(task.id) for entry in theirs)

    await as_person(boss).post(f"/api/sub-mandates/{row.id}/approval")
    (task,) = await _tasks(db_session)
    assert task.status == "done"
    assert task.completed_by_fact == "sub_mandate_decided"


async def test_a_refusal_closes_the_task_and_a_withdrawal_lapses_it(
    db_session,
    head,  # noqa: F811
    as_person,
    create_person,
):
    boss, director, receiver = head
    other = await _titled(
        db_session,
        create_person,
        "h2@example.org",
        "afdelingshoofd",
        manager_id=director.id,
    )
    refused = await _give(db_session, director, receiver)
    withdrawn = await _give(db_session, director, other, days=3)
    assert {task.status for task in await _tasks(db_session)} == {"todo"}
    await as_person(boss).post(
        f"/api/sub-mandates/{refused.id}/refusal", json={"reason": REASON}
    )
    await as_person(director).post(
        f"/api/sub-mandates/{withdrawn.id}/withdrawal",
        json={"on": clock.today().isoformat()},
    )
    found = {task.subject_id: task.status for task in await _tasks(db_session)}
    assert found == {str(refused.id): "done", str(withdrawn.id): "obsolete"}


async def test_one_that_ended_while_waiting_lapses(db_session, waiting, as_person):
    boss, _director, _receiver, row = waiting
    (task,) = await _tasks(db_session)
    assert task.status == "todo"
    later = clock.today() + timedelta(days=8)
    with clock.at(datetime.combine(later, time(9), tzinfo=UTC)):
        (task,) = await _tasks(db_session)
        assert task.status == "obsolete"
        response = await as_person(boss).post(f"/api/sub-mandates/{row.id}/approval")
        assert response.status_code == 409, response.text


async def test_a_giver_without_manager_gives_no_task(
    db_session,
    org,  # noqa: F811
    create_person,
):
    boss, _director, _clerk = org
    deputy = await _titled(
        db_session, create_person, "p@example.org", "afdelingshoofd", manager_id=boss.id
    )
    row = await _give(db_session, boss, deputy, function="directeur-generaal")
    assert not row.needs_approval
    assert await _tasks(db_session) == []
    stored = await db_session.get(SubMandate, row.id)
    assert stored is not None
    assert stored.effective_until == clock.today() + timedelta(days=7)
