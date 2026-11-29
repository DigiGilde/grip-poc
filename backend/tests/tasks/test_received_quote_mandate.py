"""Whose task the decision on a received quote is, once a mandate decides.

Without an adopted regulation the right tekenbevoegde decides, as before.
With one, the persons whose mandate covers the quote (ADR 0063).
"""

from __future__ import annotations

from datetime import timedelta

import pytest

from grip.core import clock
from grip.integrations import regelrecht
from grip.mandates import regulations, service
from grip.models.mandate_adoption import MandateAdoption
from grip.repositories.mandate_adoption import MandateAdoptionRepository
from grip.services import function_titles, instance_settings
from tests.mandates.stub_engine import contract_engine
from tests.tasks.conftest import INSTANCE

pytestmark = pytest.mark.usefixtures("example_regulation")
REGULATION = "mandaatregeling_voorbeeld"
MAXIMA = {"directeur": 200_000_000, "teamleider": 1_500}
TITLE = "Beoordeel en teken de ontvangen offerte"


@pytest.fixture
def engine_calls(monkeypatch):
    """The functions the engine was asked about a chain for."""
    seen: list[str] = []
    stub = contract_engine(MAXIMA)

    def evaluate(law_yaml, outputs, params, on, **kwargs):
        if "keten" in params:
            seen.append(params["functie"])
        return stub(law_yaml, outputs, params, on, **kwargs)

    monkeypatch.setattr(regelrecht, "evaluate", evaluate)
    return seen


async def _adopt(db) -> None:
    await instance_settings.set_values(
        db,
        {
            service.MANDATE_REGULATIONS.key: [REGULATION],
            service.ORGANISATION_PART.key: "odi",
        },
        actor=None,
    )
    found = regulations.versions(REGULATION)[0]
    await MandateAdoptionRepository(db).add(
        MandateAdoption(
            regulation_id=REGULATION,
            version=found.valid_from,
            regulation_sha256=found.sha256,
            effective_from=found.valid_from,
            function_title="",
            adopted_by_id=None,
        )
    )


async def _title(db, person, title) -> None:
    await function_titles.record(
        db, person.id, title, clock.today() - timedelta(days=30), None, actor=person
    )


async def _mine(client) -> list[str]:
    response = await client.get("/api/tasks/mine")
    assert response.status_code == 200, response.text
    return [item["title"] for item in response.json()["items"]]


async def _received(build, owner):
    us = await build.organisation("Wij als opdrachtgever", instance_uri=INSTANCE)
    assignment = await build.assignment(status="quoted", client=us, owner=owner)
    await build.line(assignment)
    await build.quote(assignment)
    return assignment


async def test_the_mandate_decides_whose_task_it_is(
    db_session, build, evaluate, create_person, as_person, engine_calls
):
    owner = await create_person("eigenaar@example.org", name="Eva Eigenaar")
    signer = await create_person(
        "teken@example.org", name="Tom Teken", functions=["tekenbevoegde", "lezer"]
    )
    await _title(db_session, owner, "directeur")
    await _received(build, owner)
    await evaluate()

    # Without a regulation: the right tekenbevoegde, not the function.
    assert TITLE in await _mine(as_person(signer))
    assert TITLE not in await _mine(as_person(owner))

    await _adopt(db_session)
    assert TITLE in await _mine(as_person(owner))
    assert TITLE not in await _mine(as_person(signer))


async def test_a_mandate_without_any_relation_sees_the_task(
    db_session, build, evaluate, create_person, as_person, engine_calls
):
    owner = await create_person("eigenaar@example.org", name="Eva Eigenaar")
    mandated = await create_person("dirk@example.org", name="Dirk Directeur")
    short = await create_person("thea@example.org", name="Thea Teamleider")
    await _title(db_session, mandated, "directeur")
    await _title(db_session, short, "teamleider")
    assignment = await _received(build, owner)
    await evaluate()
    await _adopt(db_session)

    assert TITLE in await _mine(as_person(mandated))
    # The task is not the case: neither opens the rest of it.
    for person in (mandated, short):
        client = as_person(person)
        case = await client.get(f"/api/tasks/cases/assignment/{assignment.id}")
        assert case.status_code == 404
    assert TITLE not in await _mine(as_person(short))


async def test_a_quote_no_mandate_covers_says_so(
    db_session, build, evaluate, create_person, as_person, engine_calls
):
    owner = await create_person("eigenaar@example.org", name="Eva Eigenaar")
    await _title(db_session, owner, "teamleider")
    assignment = await _received(build, owner)
    await evaluate()
    await _adopt(db_session)

    client = as_person(owner)
    assert TITLE not in await _mine(client)
    body = (await client.get(f"/api/tasks/cases/assignment/{assignment.id}")).json()
    [task] = [
        task
        for track in body["tracks"]
        for task in track.get("tasks", [])
        if task["title"].startswith("Beoordeel")
    ]
    assert task["blocked"].startswith("Niemand heeft een mandaat")
