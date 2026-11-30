"""During an absence the work of running the organisation goes to the substitute.

Every step of a purchase invoice, a received quote, the monthly close, the
billing period, a period correction and an advice or approval on a vacancy
where the absent is named. Other work, such as reviewing a text, stays with
the absent. The substitute does the work without a mandate in place of the
absent; what he decided says so (spec 2026-11-29-inkoopfacturen).
"""

from __future__ import annotations

from datetime import UTC, date, datetime, time, timedelta
from decimal import Decimal

import pytest
from sqlalchemy import select

from grip.chronicle.writer import SUBJECT_KIND, event_type
from grip.core import clock
from grip.integrations import regelrecht
from grip.models.absence import Absence
from grip.models.assignment import AssignmentRole
from grip.models.audit_log import AuditLog
from grip.models.stream_event import StreamEvent
from grip.models.task import Task
from grip.models.vacancy import StepKind, VacancyDecision, VacancyStep
from grip.services import absences, assignments, purchase_invoices, rates
from grip.services.vacancies.procedure import step_position
from grip.tasks import engine
from grip.tasks.plan import current_plan
from tests.api.quotes.conftest import RATES, SCALES
from tests.lifecycle import accept
from tests.mandates.stub_engine import contract_engine

from .conftest import INSTANCE
from .test_engine import one, tasks
from .test_purchase_invoice_tasks import MAXIMA, STATEMENT, _adopt, _invoice, _titled

pytestmark = pytest.mark.usefixtures("example_regulation")


@pytest.fixture
def mandates(monkeypatch):
    monkeypatch.setattr(regelrecht, "evaluate", contract_engine(MAXIMA))


async def _away(db, person, substitute, days=7):
    today = clock.today()
    return await absences.record(
        db,
        person_id=person.id,
        starts_on=today,
        ends_on=today + timedelta(days=days),
        substitute_id=substitute.id,
        actor=None,
    )


def _after(days=8):
    """A moment after the absence of ``_away`` ended."""
    day = clock.today() + timedelta(days=days)
    return clock.at(datetime.combine(day, time(9), tzinfo=UTC))


async def _mine(client) -> list[dict]:
    response = await client.get("/api/tasks/mine")
    assert response.status_code == 200, response.text
    return response.json()["items"]


def _item(items: list[dict], task: Task) -> dict | None:
    return next((item for item in items if item["id"] == str(task.id)), None)


# --- a vacancy ------------------------------------------------------------------


async def _vacancy_awaiting_approval(
    db, build, evaluate, create_person, *, approver=None, requester=None
):
    if requester is None:
        requester = await create_person("vraag@example.org", name="Voorbeeld Aanvrager")
    if approver is None:
        approver = await create_person(
            "akkoord@example.org", name="Voorbeeld Directeur"
        )
    vacancy = await build.vacancy(status="requested", requester=requester)
    await build.decision(vacancy, "hr_advice", agreed=True)
    await build.decision(vacancy, "control_advice", agreed=True)
    await build.decision(vacancy, "approval", person=approver)
    for kind in ("request", "hr_advice", "control_advice"):
        db.add(
            VacancyStep(
                vacancy_id=vacancy.id,
                kind=kind,
                position=step_position(StepKind(kind)),
                started_on=date(2026, 10, 1),
                ended_on=date(2026, 10, 1),
            )
        )
    await db.flush()
    await db.refresh(vacancy, ["steps"])
    await evaluate()
    return vacancy, approver


async def test_vacancy_approval_task_for_substitute_decided_from_the_line(
    db_session, build, evaluate, create_person, as_person
):
    manager = await create_person("dg@example.org", name="Voorbeeld Leidinggevende")
    approver = await create_person(
        "akkoord@example.org", name="Voorbeeld Directeur", manager_id=manager.id
    )
    vacancy, approver = await _vacancy_awaiting_approval(
        db_session, build, evaluate, create_person, approver=approver
    )
    substitute = await create_person("pd@example.org", name="Voorbeeld Vervanger")
    outsider = await create_person("x@example.org", name="Voorbeeld Buitenstaander")
    task = await one(db_session, "werving.akkoord")
    assert task.assignee_person_id == approver.id
    assert _item(await _mine(as_person(substitute)), task) is None
    assert _item(await _mine(as_person(manager)), task) is None

    await _away(db_session, approver, substitute)
    # The substitute sees it and does not decide; the manager decides.
    item = _item(await _mine(as_person(substitute)), task)
    assert item is not None
    assert item["needs_me"] is False
    assert "Je vervangt Voorbeeld Directeur, die afwezig is." in item["instruction"]
    item = _item(await _mine(as_person(manager)), task)
    assert item is not None
    assert item["needs_me"] is True
    assert item["instruction"].endswith(
        "Je vervangt Voorbeeld Directeur, die afwezig is."
    )
    # The absent keeps it in his own list; it does not say he replaces anyone.
    own = _item(await _mine(as_person(approver)), task)
    assert own is not None
    assert "vervangt" not in own["instruction"]
    assert _item(await _mine(as_person(outsider)), task) is None

    path = f"/api/vacancies/{vacancy.id}/decisions/approval"
    body = {"person_name": "Voorbeeld Directeur", "agreed": True}
    for other in (outsider, substitute):
        refused = await as_person(other).put(path, json=body)
        assert refused.status_code in (403, 404), refused.text
    response = await as_person(manager).put(path, json=body)
    assert response.status_code == 200, response.text
    shown = next(
        entry for entry in response.json()["decisions"] if entry["kind"] == "approval"
    )
    assert (shown["decided_by_name"], shown["substitutes_for_name"]) == (
        "Voorbeeld Leidinggevende",
        "Voorbeeld Directeur",
    )
    lezer = await create_person("l@example.org", name="Lies Lezer", functions=["lezer"])
    read = await as_person(lezer).get(f"/api/vacancies/{vacancy.id}")
    assert read.status_code == 200, read.text
    assert read.json()["decisions"]
    for entry in read.json()["decisions"]:
        assert "decided_by_name" not in entry
        assert "substitutes_for_name" not in entry
    assert "Voorbeeld Leidinggevende" not in read.text

    decision = (
        await db_session.scalars(
            select(VacancyDecision)
            .where(
                VacancyDecision.vacancy_id == vacancy.id,
                VacancyDecision.kind == "approval",
            )
            .execution_options(populate_existing=True)
        )
    ).one()
    assert decision.agreed is True
    # Who is named stays named; the decision says who decided for him.
    assert (decision.person_id, decision.person_name) == (
        approver.id,
        "Voorbeeld Directeur",
    )
    assert (decision.decided_by_id, decision.substitutes_for_id) == (
        manager.id,
        approver.id,
    )
    assert decision.recorded_by_id == manager.id
    audit = (
        await db_session.scalars(
            select(AuditLog).where(
                AuditLog.entity == "vacancy_decision",
                AuditLog.entity_id == str(decision.id),
            )
        )
    ).all()
    assert audit[-1].new_value["substitutes_for"] == str(approver.id)

    # After the absence the right is the named person's again, not his.
    with _after():
        repeated = await as_person(manager).put(path, json=body)
        assert repeated.status_code in (403, 404), repeated.text
        back = await as_person(approver).put(
            path, json={**body, "note": "Gezien na terugkomst."}
        )
        assert back.status_code == 200, back.text
    await db_session.refresh(decision)
    assert (decision.person_id, decision.decided_by_id) == (approver.id, None)
    assert decision.substitutes_for_id is None


async def test_a_client_side_manager_does_not_decide(
    db_session, build, evaluate, create_person, as_person
):
    signer = await create_person(
        "teken@example.org", name="Tes Tekenaar", functions=["tekenbevoegde"]
    )
    approver = await create_person(
        "akkoord@example.org", name="Voorbeeld Directeur", manager_id=signer.id
    )
    vacancy, approver = await _vacancy_awaiting_approval(
        db_session, build, evaluate, create_person, approver=approver
    )
    # Written as a row: recording it now refuses such a substitute.
    db_session.add(
        Absence(
            person_id=approver.id,
            starts_on=clock.today(),
            ends_on=clock.today() + timedelta(days=3),
            substitute_id=signer.id,
        )
    )
    await db_session.flush()
    response = await as_person(signer).put(
        f"/api/vacancies/{vacancy.id}/decisions/approval",
        json={"person_name": "Voorbeeld Directeur", "agreed": True},
    )
    assert response.status_code == 422, response.text
    assert "Tes Tekenaar heeft in grip" in response.json()["detail"]


async def test_text_review_stays_with_absent(
    db_session, build, evaluate, create_person, as_person
):
    vacancy, approver = await _vacancy_awaiting_approval(
        db_session, build, evaluate, create_person
    )
    substitute = await create_person("pd@example.org", name="Voorbeeld Vervanger")
    template = current_plan().template("teksten.beoordelen")
    review = Task(
        case_kind="vacancy",
        vacancy_id=vacancy.id,
        origin="plan",
        template_key=template.key,
        plan_version=current_plan().version,
        title="Beoordeel de vacaturetekst",
        track=template.track,
        subject_kind="text_review",
        subject_id="vacaturetekst",
        assignee_person_id=approver.id,
    )
    db_session.add(review)
    await db_session.flush()
    await _away(db_session, approver, substitute)

    assert _item(await _mine(as_person(approver)), review) is not None
    approval = await one(db_session, "werving.akkoord")
    mine = await _mine(as_person(substitute))
    assert _item(mine, review) is None
    # The approval of the same vacancy does go along.
    assert _item(mine, approval) is not None
    # The board, only my tasks, the same.
    board = await as_person(substitute).get("/api/tasks", params={"mine": "true"})
    assert board.status_code == 200, board.text
    items = board.json()["items"]
    assert _item(items, review) is None
    assert _item(items, approval) is not None


# --- the monthly close ---------------------------------------------------------------


async def _priced_assignment(db, owner, member, beheerder):
    """An agreed assignment with one person on it, and the rates to price it."""
    for year, bands in RATES.items():
        await rates.create_rate_card(db, year, actor=beheerder)
        for category, cents in bands.items():
            await rates.set_rate_band(db, year, category, cents, actor=beheerder)
        for scale, category in SCALES.items():
            await rates.set_scale_band(db, year, scale, category, actor=beheerder)
        await rates.set_rate_card_status(db, year, "active", actor=beheerder)
    await rates.set_person_scale(db, member.id, date(2026, 1, 1), 14, actor=beheerder)
    assignment = await assignments.create_assignment(
        db,
        name="Opdracht Alfa",
        actor=owner,
        start_date=date(2026, 1, 1),
        end_date=date(2026, 12, 31),
    )
    line = await assignments.add_budget_line(
        db,
        assignment.id,
        description="Productmanager",
        kind="personnel",
        role="Productmanager",
        fte=Decimal("0.8"),
        rate_category="D",
        start_date=date(2026, 1, 1),
        end_date=date(2026, 12, 31),
        actor=owner,
    )
    await assignments.add_allocation(
        db,
        line.id,
        member.id,
        start_date=date(2026, 1, 1),
        end_date=date(2026, 12, 31),
        fte_pct=Decimal("80"),
        actor=owner,
    )
    await accept(db, assignment.id)
    return assignment


@pytest.fixture
async def closing(db_session, create_person, evaluate):
    beheerder = await create_person("beheer@example.org", functions=["beheerder"])
    owner = await create_person("eigenaar@example.org", name="Voorbeeld Eigenaar")
    member = await create_person("lid@example.org", name="Voorbeeld Teamlid")
    substitute = await create_person("pd@example.org", name="Voorbeeld Vervanger")
    outsider = await create_person("x@example.org", name="Voorbeeld Buitenstaander")
    assignment = await _priced_assignment(db_session, owner, member, beheerder)
    assignment.status = "in_progress"
    await db_session.flush()
    await engine.evaluate_all(
        db_session, today=clock.today(), instance_base_uri=INSTANCE
    )
    return assignment, owner, substitute, outsider


async def test_month_close_by_substitute_of_manager(db_session, closing, as_person):
    assignment, owner, substitute, outsider = closing
    month = await one(db_session, "uitvoering.maand_afsluiten")
    assert month.assignee_role == "manager"
    assert month.repeat_key == "2026-01"
    base = f"/api/assignments/{assignment.id}/months/2026-01"
    assert (await as_person(substitute).get(base)).status_code == 404

    await _away(db_session, owner, substitute)
    item = _item(await _mine(as_person(substitute)), month)
    assert item is not None
    assert item["needs_me"] is True
    assert item["instruction"].endswith(
        "Je vervangt Voorbeeld Eigenaar, die afwezig is."
    )
    seen = await as_person(substitute).get(base)
    assert seen.status_code == 200, seen.text
    body = seen.json()
    assert body["may_close"] is True
    assert body["lines"][0]["person_name"] == "Voorbeeld Teamlid"
    assert (await as_person(outsider).get(base)).status_code == 404

    closed = await as_person(substitute).post(f"{base}/close", json={})
    assert closed.status_code == 200, closed.text
    assert closed.json()["closed"] is True
    record = (
        await db_session.scalars(
            select(AuditLog).where(AuditLog.entity == "month_close")
        )
    ).one()
    assert record.new_value["substitutes_for"] == str(owner.id)
    # Nothing beyond the close: not the budget, not the team.
    edit = await as_person(substitute).patch(
        f"/api/assignments/{assignment.id}", json={"name": "Anders"}
    )
    assert edit.status_code in (403, 404, 428), edit.text


async def test_own_right_to_close_is_no_substitution(db_session, closing, as_person):
    assignment, owner, substitute, _ = closing
    db_session.add(
        AssignmentRole(
            assignment_id=assignment.id, person_id=substitute.id, role="manager"
        )
    )
    await db_session.flush()
    await _away(db_session, owner, substitute)
    base = f"/api/assignments/{assignment.id}/months/2026-01"
    closed = await as_person(substitute).post(f"{base}/close", json={})
    assert closed.status_code == 200, closed.text
    record = (
        await db_session.scalars(
            select(AuditLog).where(AuditLog.entity == "month_close")
        )
    ).one()
    assert "substitutes_for" not in record.new_value


async def test_substitute_does_not_get_the_owners_other_work(
    db_session, closing, as_person
):
    assignment, owner, substitute, _ = closing
    await _away(db_session, owner, substitute)
    for task in await tasks(db_session):
        if task.assignment_id != assignment.id or not task.is_open:
            continue
        template = current_plan().template(task.template_key or "")
        found = _item(await _mine(as_person(substitute)), task)
        if template is not None and template.subject in (
            "month_to_close",
            "billing_period",
            "period_correction",
        ):
            assert found is not None, task.template_key
        else:
            assert found is None, task.template_key


# --- a purchase invoice --------------------------------------------------------------


@pytest.fixture
async def invoice_org(db_session, create_person, mandates):
    await _adopt(db_session)
    director = await _titled(db_session, create_person, "d@example.org", "directeur")
    clerk = await create_person(
        "c@example.org", name="Voorbeeld Collega", functions=[], manager_id=director.id
    )
    substitute = await create_person(
        "v@example.org", name="Voorbeeld Vervanger", functions=[]
    )
    admin = await create_person(
        "a@example.org", name="Voorbeeld Administratie", functions=["administratie"]
    )
    outsider = await create_person("x@example.org", name="Voorbeeld Buitenstaander")
    return director, clerk, substitute, admin, outsider


async def test_invoice_statement_by_substitute(db_session, invoice_org, as_person):
    _, clerk, substitute, admin, outsider = invoice_org
    invoice = await _invoice(db_session, clerk, admin, 1_200_000)
    await engine.evaluate_purchase_invoices(db_session, {invoice.id})
    (task,) = await tasks(db_session, key=STATEMENT)
    path = f"/api/costs/{invoice.cost_item_id}/purchase-invoices/{invoice.id}"
    assert (await as_person(substitute).get(path)).status_code == 404

    await _away(db_session, clerk, substitute)
    item = _item(await _mine(as_person(substitute)), task)
    assert item is not None
    assert item["needs_me"] is True
    assert item["instruction"].endswith(
        "Je vervangt Voorbeeld Collega, die afwezig is."
    )
    seen = await as_person(substitute).get(path)
    assert seen.status_code == 200, seen.text
    assert seen.json()["may_declare_performance"] is True
    assert seen.json()["may_approve"] is False
    item_path = f"/api/costs/{invoice.cost_item_id}"
    assert (await as_person(substitute).get(item_path)).status_code == 200
    for where in (path, item_path):
        assert (await as_person(outsider).get(where)).status_code == 404

    declared = await as_person(substitute).post(f"{path}/performance")
    assert declared.status_code == 200, declared.text
    body = declared.json()
    (entry,) = [e for e in body["course"] if e["fact"] == "prestatie_verklaard"]
    assert entry["by_name"] == "Voorbeeld Vervanger"
    assert entry["substitutes_for_name"] == "Voorbeeld Collega"
    fact = (
        await db_session.scalars(
            select(StreamEvent).where(
                StreamEvent.subject_kind == SUBJECT_KIND,
                StreamEvent.type == event_type("prestatie_verklaard"),
            )
        )
    ).one()
    assert fact.new_value["fields"]["substitutes_for"] == str(clerk.id)


async def test_a_stranger_does_not_declare_for_the_colleague(db_session, invoice_org):
    _, clerk, substitute, admin, outsider = invoice_org
    invoice = await _invoice(db_session, clerk, admin, 1_200_000)
    await _away(db_session, clerk, substitute)
    with pytest.raises(Exception, match="verantwoordelijke collega"):
        await purchase_invoices.declare_performance(db_session, invoice, actor=outsider)


# --- after the absence ----------------------------------------------------------------


async def test_substitute_after_period_sees_nothing(
    db_session, build, evaluate, create_person, as_person, mandates
):
    vacancy, approver = await _vacancy_awaiting_approval(
        db_session, build, evaluate, create_person
    )
    await _adopt(db_session)
    director = await _titled(db_session, create_person, "d@example.org", "directeur")
    clerk = await create_person(
        "c@example.org", name="Voorbeeld Collega", functions=[], manager_id=director.id
    )
    admin = await create_person(
        "a@example.org", name="Voorbeeld Administratie", functions=["administratie"]
    )
    substitute = await create_person("pd@example.org", name="Voorbeeld Vervanger")
    invoice = await _invoice(db_session, clerk, admin, 1_200_000)
    await engine.evaluate_purchase_invoices(db_session, {invoice.id})
    await _away(db_session, approver, substitute)
    await _away(db_session, clerk, substitute)
    client = as_person(substitute)
    assert len(await _mine(client)) == 2

    path = f"/api/costs/{invoice.cost_item_id}/purchase-invoices/{invoice.id}"
    with _after():
        assert await _mine(client) == []
        assert (await client.get(path)).status_code == 404
        assert (
            await client.get(f"/api/costs/{invoice.cost_item_id}")
        ).status_code == 404
        decided = await client.put(
            f"/api/vacancies/{vacancy.id}/decisions/approval",
            json={"person_name": "Voorbeeld Directeur", "agreed": True},
        )
        assert decided.status_code in (403, 404), decided.text
