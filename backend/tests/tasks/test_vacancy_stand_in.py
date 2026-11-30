"""A decision on a vacancy while the person named for it is away.

The decision falls under no mandate regulation: the freely chosen substitute
of the absence sees the task but does not decide. The substitute under the
decree and whoever is above the absent in the line decide in his place; the
task also goes to his manager (owner, 30 November 2026).
"""

from __future__ import annotations

import pytest
from sqlalchemy import select

from grip.integrations import regelrecht
from grip.models.vacancy import VacancyDecision
from tests.mandates.test_substitution import _deputy, org  # noqa: F401

from .test_engine import one
from .test_substitute_tasks import (
    _after,
    _away,
    _item,
    _mine,
    _vacancy_awaiting_approval,
)

pytestmark = pytest.mark.usefixtures("example_regulation")

PATH = "/api/vacancies/{}/decisions/approval"


@pytest.fixture
async def waiting(db_session, build, evaluate, create_person, org):  # noqa: F811
    """A vacancy whose approval is asked of the director, who is away with
    a freely chosen substitute."""
    boss, director, _clerk = org
    vacancy, _ = await _vacancy_awaiting_approval(
        db_session, build, evaluate, create_person, approver=director
    )
    free = await create_person("vrij@example.org", name="Voorbeeld Vervanger")
    deputy = await _deputy(db_session, create_person, director)
    await _away(db_session, director, free)
    task = await one(db_session, "werving.akkoord")
    return vacancy, task, boss, director, free, deputy


async def _decision(db, vacancy) -> VacancyDecision:
    return (
        await db.scalars(
            select(VacancyDecision)
            .where(
                VacancyDecision.vacancy_id == vacancy.id,
                VacancyDecision.kind == "approval",
            )
            .execution_options(populate_existing=True)
        )
    ).one()


async def test_the_free_substitute_sees_the_task_and_does_not_decide(
    waiting, as_person
):
    vacancy, task, _boss, director, free, _deputy = waiting
    item = _item(await _mine(as_person(free)), task)
    assert item is not None
    assert item["needs_me"] is False
    assert "Je vervangt d, die afwezig is." in item["instruction"]
    assert "niet de vervanger volgens het besluit" in item["blocked"]
    # He still reads the vacancy, names included.
    read = await as_person(free).get(f"/api/vacancies/{vacancy.id}")
    assert read.status_code == 200, read.text
    assert read.json()["permissions"]["can_record_approval"] is False
    refused = await as_person(free).put(
        PATH.format(vacancy.id), json={"person_name": director.name, "agreed": True}
    )
    assert refused.status_code == 403, refused.text


async def test_the_substitute_under_the_decree_decides(db_session, waiting, as_person):
    vacancy, _task, _boss, director, _free, deputy = waiting
    response = await as_person(deputy).put(
        PATH.format(vacancy.id), json={"person_name": director.name, "agreed": True}
    )
    assert response.status_code == 200, response.text
    decision = await _decision(db_session, vacancy)
    assert decision.agreed is True
    assert (decision.person_id, decision.decided_by_id) == (director.id, deputy.id)
    assert decision.substitutes_for_id == director.id


async def test_the_manager_of_the_absent_gets_the_task_and_decides(
    db_session, waiting, as_person
):
    vacancy, task, boss, director, _free, _deputy = waiting
    item = _item(await _mine(as_person(boss)), task)
    assert item is not None
    assert item["needs_me"] is True
    assert item["instruction"].endswith("Je vervangt d, die afwezig is.")
    board = await as_person(boss).get("/api/tasks", params={"mine": "true"})
    assert _item(board.json()["items"], task) is not None
    response = await as_person(boss).put(
        PATH.format(vacancy.id), json={"person_name": director.name, "agreed": False}
    )
    assert response.status_code == 200, response.text
    decision = await _decision(db_session, vacancy)
    assert decision.agreed is False
    assert (decision.person_id, decision.decided_by_id) == (director.id, boss.id)
    assert decision.substitutes_for_id == director.id


async def test_without_the_engine_only_the_line_decides(
    waiting, as_person, monkeypatch
):
    vacancy, _task, boss, director, _free, deputy = waiting

    def down(*_args, **_kwargs):
        raise regelrecht.RuleEngineUnavailable("down")

    monkeypatch.setattr(regelrecht, "evaluate", down)
    body = {"person_name": director.name, "agreed": True}
    refused = await as_person(deputy).put(PATH.format(vacancy.id), json=body)
    assert refused.status_code in (403, 404), refused.text
    allowed = await as_person(boss).put(PATH.format(vacancy.id), json=body)
    assert allowed.status_code == 200, allowed.text


async def test_after_the_absence_none_of_them_decides(waiting, as_person):
    vacancy, task, boss, director, free, deputy = waiting
    body = {"person_name": director.name, "agreed": True}
    with _after():
        for person in (free, deputy, boss):
            assert _item(await _mine(as_person(person)), task) is None
            refused = await as_person(person).put(PATH.format(vacancy.id), json=body)
            assert refused.status_code in (403, 404), refused.text


async def test_whoever_requested_does_not_decide_from_above(
    db_session,
    build,
    evaluate,
    create_person,
    as_person,
    org,  # noqa: F811
):
    boss, director, _clerk = org
    vacancy, _ = await _vacancy_awaiting_approval(
        db_session, build, evaluate, create_person, approver=director, requester=boss
    )
    free = await create_person("vrij@example.org", name="Voorbeeld Vervanger")
    await _away(db_session, director, free, days=3)
    response = await as_person(boss).put(
        PATH.format(vacancy.id), json={"person_name": director.name, "agreed": True}
    )
    assert response.status_code == 422, response.text
    assert "aanvrager kan niet zelf" in response.json()["detail"]
