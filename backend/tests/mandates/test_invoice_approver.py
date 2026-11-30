from __future__ import annotations

from datetime import date, timedelta

import pytest

from grip.core import clock
from grip.integrations import regelrecht
from grip.mandates import approval, regulations, service, substitution
from grip.models.mandate_adoption import MandateAdoption
from grip.repositories.mandate_adoption import MandateAdoptionRepository
from grip.services import function_titles, instance_settings
from tests.mandates.stub_engine import contract_engine

pytestmark = pytest.mark.usefixtures("example_regulation")
REGULATION = "mandaatregeling_voorbeeld"
VALID_FROM = date(2026, 1, 1)
KIND = "overig"
MAXIMA = {"teamleider": 1_000_000, "directeur": 5_000_000}


async def _titled(db, create_person, email, title, **kw):
    person = await create_person(email, name=email.split("@")[0], functions=[], **kw)
    await function_titles.record(
        db, person.id, title, clock.today() - timedelta(days=30), None, actor=person
    )
    return person


async def _adopt(db):
    await instance_settings.set_values(
        db,
        {
            service.MANDATE_REGULATIONS.key: [REGULATION],
            service.ORGANISATION_PART.key: "odi",
        },
        actor=None,
    )
    found = regulations.version(REGULATION, VALID_FROM)
    await MandateAdoptionRepository(db).add(
        MandateAdoption(
            regulation_id=REGULATION,
            version=VALID_FROM,
            regulation_sha256=found.sha256,
            effective_from=VALID_FROM,
            function_title="",
            adopted_by_id=None,
        )
    )


@pytest.fixture
def engine(monkeypatch):
    monkeypatch.setattr(regelrecht, "evaluate", contract_engine(MAXIMA))


@pytest.fixture
async def org(db_session, create_person, engine):
    await _adopt(db_session)
    director = await _titled(db_session, create_person, "d@example.org", "directeur")
    lead = await _titled(
        db_session, create_person, "t@example.org", "teamleider", manager_id=director.id
    )
    clerk = await create_person(
        "c@example.org", name="c", functions=[], manager_id=lead.id
    )
    return director, lead, clerk


async def _approver(db, who, amount):
    return await approval.approver_for(db, who.id, amount, KIND, clock.today())


async def test_lowest_covering_in_line_is_approver(db_session, org):
    director, lead, clerk = org
    small = await _approver(db_session, clerk, 800_000)
    large = await _approver(db_session, clerk, 1_200_000)
    assert (small.reason, small.person_id) == ("covered", lead.id)
    assert (large.reason, large.person_id) == ("covered", director.id)
    assert large.outcome.covered


async def test_colleague_covers_himself(db_session, org):
    _, lead, _ = org
    result = await _approver(db_session, lead, 100_000)
    assert (result.reason, result.person_id) == ("covered", lead.id)


async def test_beyond_organisation(db_session, org):
    _, _, clerk = org
    result = await _approver(db_session, clerk, 5_000_001)
    assert (result.reason, result.person_id, result.outcome) == (
        "beyond_organisation",
        None,
        None,
    )


async def test_engine_down_is_unavailable(db_session, org, monkeypatch):
    _, _, clerk = org

    def down(*args, **kwargs):
        raise regelrecht.RuleEngineError("down")

    monkeypatch.setattr(regelrecht, "evaluate", down)
    result = await _approver(db_session, clerk, 100_000)
    assert (result.reason, result.person_id) == ("unavailable", None)


async def test_no_adopted_regulation_is_unavailable(db_session, create_person, engine):
    person = await create_person("p@example.org", name="p", functions=[])
    result = await _approver(db_session, person, 100_000)
    assert (result.reason, result.person_id, result.outcome) == (
        "unavailable",
        None,
        None,
    )


async def test_joint_required_stops(db_session, org, monkeypatch):
    _, lead, clerk = org
    stub = contract_engine(MAXIMA)

    def joint(law_yaml, outputs, params, on, **kwargs):
        result = stub(law_yaml, outputs, params, on, **kwargs)
        if "medeondertekening_vereist" in result.outputs:
            result.outputs["medeondertekening_vereist"] = True
        return result

    monkeypatch.setattr(regelrecht, "evaluate", joint)
    result = await _approver(db_session, clerk, 100_000)
    assert (result.reason, result.person_id) == ("joint_required", lead.id)
    assert result.outcome.joint_required


async def _in_line(db, person, colleague, amount):
    return await substitution.authority_for(
        db,
        person.id,
        approval.SPEND,
        amount,
        KIND,
        clock.today(),
        within=await approval.line_of(db, colleague.id),
    )


async def test_higher_in_line_may_approve(db_session, org):
    director, lead, clerk = org
    for person in (lead, director):
        found = await _in_line(db_session, person, clerk, 800_000)
        assert found is not None
        assert found.outcome.covered
    assert await _in_line(db_session, lead, clerk, 1_200_000) is None


async def test_outside_line_may_not(db_session, org, create_person):
    _, _, clerk = org
    other = await _titled(db_session, create_person, "o@example.org", "directeur")
    assert await _in_line(db_session, other, clerk, 100_000) is None


async def test_line_stops_at_a_loop(db_session, org):
    director, lead, clerk = org
    director.manager_id = clerk.id
    await db_session.flush()
    assert await approval.line_of(db_session, clerk.id) == [
        clerk.id,
        lead.id,
        director.id,
    ]
