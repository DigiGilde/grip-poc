"""Drawing up and issuing the final report over the API.

All names are fictional.
"""

from __future__ import annotations

import pytest
from sqlalchemy import select

from grip.calc import Month
from grip.core import clock
from grip.models.audit_log import AuditLog
from grip.services import assignments, final_reports, month_close
from tests.lifecycle import accept

BODY = {
    "agreed": ["Werkende voorziening"],
    "delivered": ["Werkende voorziening"],
    "not_delivered": [
        {"description": "Koppeling met het register", "reason": "Register te laat"}
    ],
    "summary": "Fictief eindrapport.",
}


@pytest.fixture
async def completed(world, db_session):
    await accept(db_session, world.assignment.id)
    await assignments.transition(
        db_session,
        world.assignment.id,
        "in_progress",
        actor=world.owner,
        enforce_readiness=False,
    )
    await assignments.transition(
        db_session,
        world.assignment.id,
        "completed",
        actor=world.owner,
        enforce_readiness=False,
    )
    return world


@pytest.fixture
async def closed(completed, db_session):
    for month in await final_reports.open_months(db_session, completed.assignment.id):
        await month_close.close_month(
            db_session, completed.assignment.id, Month.of(month), actor=completed.owner
        )
    return completed


def _url(world, tail: str = "") -> str:
    return f"/api/assignments/{world.assignment.id}/final-report{tail}"


async def _issued_rows(db_session):
    return list(
        await db_session.scalars(
            select(AuditLog).where(AuditLog.entity == "final_report")
        )
    )


async def test_owner_issues_the_report(closed, as_person):
    client = as_person(closed.owner)
    response = await client.post(_url(closed), json=BODY)
    assert response.status_code == 201, response.text
    assert set(response.json()) == {"report_id", "issued_at"}

    report = await client.get(f"/api/reports/assignments/{closed.assignment.id}")
    final = report.json()["final_report"]
    assert final["summary"] == "Fictief eindrapport."
    assert final["not_delivered"] == [
        {"description": "Koppeling met het register", "reason": "Register te laat"}
    ]


async def test_the_server_takes_period_and_total_cost_from_the_draft(
    closed, as_person, db_session
):
    draft = (await as_person(closed.owner).get(_url(closed, "/draft"))).json()
    assert draft["period"] == {"start_date": "2026-01-01", "end_date": "2026-12-31"}
    response = await as_person(closed.owner).post(
        _url(closed),
        json={
            **BODY,
            "period": {"start_date": "1999-01-01", "end_date": "1999-02-01"},
            "total_cost": {"amount_cents": 1, "currency": "USD"},
        },
    )
    assert response.status_code == 201, response.text
    (row,) = await _issued_rows(db_session)
    assert row.new_value["period"] == draft["period"]
    assert row.new_value["total_cost"] == draft["total_cost"]


async def test_the_service_ignores_period_and_total_cost_from_the_caller(
    closed, db_session
):
    draft = await final_reports.draft(db_session, closed.assignment.id)
    await assignments.issue_final_report(
        db_session,
        closed.assignment.id,
        {
            **BODY,
            "period": {"start_date": "1999-01-01", "end_date": "1999-02-01"},
            "total_cost": {"amount_cents": 1, "currency": "USD"},
        },
        actor=closed.owner,
    )
    (row,) = await _issued_rows(db_session)
    assert row.new_value["period"] == draft["period"]
    assert row.new_value["total_cost"] == draft["total_cost"]


async def test_the_draft_prefills_the_report(closed, as_person):
    response = await as_person(closed.owner).get(_url(closed, "/draft"))
    assert response.status_code == 200, response.text
    body = response.json()
    assert body["delivered"] == []
    assert body["not_delivered"] == []
    assert body["total_cost"]["currency"] == "EUR"


async def test_the_draft_names_the_open_months(completed, as_person, db_session):
    months = await final_reports.open_months(db_session, completed.assignment.id)
    assert months
    response = await as_person(completed.owner).get(_url(completed, "/draft"))
    assert response.status_code == 200, response.text
    assert response.json()["open_months"] == [month.isoformat() for month in months]


async def test_the_draft_of_a_closed_assignment_has_no_open_months(closed, as_person):
    response = await as_person(closed.owner).get(_url(closed, "/draft"))
    assert response.json()["open_months"] == []


async def test_a_report_that_names_nothing_answers_422(closed, as_person, db_session):
    response = await as_person(closed.owner).post(
        _url(closed), json={"agreed": ["Werkende voorziening"], "summary": "Klaar."}
    )
    assert response.status_code == 422, response.text
    assert "Noem wat is geleverd of wat niet is geleverd." in response.text
    assert await _issued_rows(db_session) == []


async def test_a_team_member_may_not(closed, as_person, db_session):
    draft = await as_person(closed.member).get(_url(closed, "/draft"))
    assert draft.status_code == 403
    response = await as_person(closed.member).post(_url(closed), json=BODY)
    assert response.status_code == 403
    assert await _issued_rows(db_session) == []


async def test_a_stranger_does_not_learn_it_exists(closed, as_person, db_session):
    draft = await as_person(closed.outsider).get(_url(closed, "/draft"))
    assert draft.status_code == 404
    response = await as_person(closed.outsider).post(_url(closed), json=BODY)
    assert response.status_code == 404
    assert await _issued_rows(db_session) == []


async def test_open_months_answer_422_with_the_months(completed, as_person):
    response = await as_person(completed.owner).post(_url(completed), json=BODY)
    assert response.status_code == 422, response.text
    assert "Sluit eerst de maanden af" in response.text


async def test_an_empty_not_delivered_description_is_refused(closed, as_person):
    response = await as_person(closed.owner).post(
        _url(closed),
        json={"not_delivered": [{"description": "  ", "reason": "Te laat"}]},
    )
    assert response.status_code == 422, response.text


async def test_a_second_tab_on_an_older_version_is_refused(
    closed, as_person, db_session
):
    stale_version = closed.assignment.version
    await assignments.update_assignment(
        db_session, closed.assignment.id, actor=closed.owner, notes="Aangepast"
    )
    response = await as_person(closed.owner).post(
        _url(closed),
        json=BODY,
        headers={"If-Match": f'"{closed.assignment.id}:{stale_version}"'},
    )
    assert response.status_code == 409, response.text
    assert response.json()["code"] == "StaleWriteError"
    assert await _issued_rows(db_session) == []


async def test_the_flag_needs_a_completed_assignment_with_an_open_dossier(
    world, closed, as_person, db_session
):
    from grip.services import dossiers

    url = f"/api/assignments/{world.assignment.id}"
    flag = lambda body: body["permissions"]["deliver_report"]  # noqa: E731
    assert flag((await as_person(world.owner).get(url)).json()) is True
    await dossiers.close_dossier(
        db_session, world.assignment.id, actor=world.owner, closed_on=clock.today()
    )
    assert flag((await as_person(world.owner).get(url)).json()) is False


async def test_the_flag_is_false_while_in_progress(world, as_person, db_session):
    await accept(db_session, world.assignment.id)
    await assignments.transition(
        db_session,
        world.assignment.id,
        "in_progress",
        actor=world.owner,
        enforce_readiness=False,
    )
    body = (
        await as_person(world.owner).get(f"/api/assignments/{world.assignment.id}")
    ).json()
    assert body["permissions"]["deliver_report"] is False


def test_a_draft_without_class_b_has_no_total_cost():
    from grip.access import DataClass, build_response
    from grip.schema.final_reports import FinalReportDraftOut

    value = FinalReportDraftOut.model_validate(
        {
            **final_reports.normalise({}),
            "total_cost": {"amount_cents": 123, "currency": "EUR"},
            "open_months": [],
        }
    )
    body = build_response(value, {DataClass.ASSIGNMENT_BASIC})
    assert "total_cost" not in body
    assert "123" not in str(body)


async def test_permission_flag_follows_decide(closed, as_person):
    url = f"/api/assignments/{closed.assignment.id}"
    owner = (await as_person(closed.owner).get(url)).json()
    assert owner["permissions"]["deliver_report"] is True
    lezer = (await as_person(closed.lezer).get(url)).json()
    assert lezer["permissions"]["deliver_report"] is False
