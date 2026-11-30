"""The tasks of a purchase invoice: its own kind of case, one per invoice.

The facts come from the invoice, its cost item and the approver that grip
derives today from the line and the mandates (spec 2026-11-29-inkoopfacturen).
"""

from __future__ import annotations

from datetime import date, timedelta

import pytest

from grip.core import clock
from grip.integrations import regelrecht
from grip.mandates import regulations, service, sub_mandates
from grip.models.absence import Absence
from grip.models.mandate_adoption import MandateAdoption
from grip.repositories.mandate_adoption import MandateAdoptionRepository
from grip.services import costs, function_titles, instance_settings, purchase_invoices
from grip.services.purchase_invoices import UploadedDocument
from grip.tasks import engine, telling
from grip.tasks.plan import current_plan
from tests.mandates.stub_engine import contract_engine

from .test_engine import tasks

pytestmark = pytest.mark.usefixtures("example_regulation")
REGULATION = "mandaatregeling_voorbeeld"
VALID_FROM = date(2026, 1, 1)
MAXIMA = {"teamleider": 1_000_000, "directeur": 5_000_000}
PDF = UploadedDocument(b"%PDF-1.4 test", "factuur.pdf", "application/pdf")

STATEMENT = "factuur.prestatie_verklaren"
APPROVAL = "factuur.akkoord_geven"
NO_APPROVER = "factuur.boven_mandaat"
FOLLOW_UP = "factuur.vervolg"
PAY = "factuur.betalen"
OVERRULED = "factuur.overrule_lezen"
LAPSED = "factuur.mandaat_vervallen_lezen"
KEYS = {STATEMENT, APPROVAL, NO_APPROVER, FOLLOW_UP, PAY, OVERRULED, LAPSED}


async def _titled(db, create_person, email, title, **kw):
    person = await create_person(email, name=email.split("@")[0], functions=[], **kw)
    await function_titles.record(
        db, person.id, title, clock.today() - timedelta(days=30), None, actor=person
    )
    return person


async def _adopt(db) -> None:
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
def mandates(monkeypatch):
    monkeypatch.setattr(regelrecht, "evaluate", contract_engine(MAXIMA))


@pytest.fixture
async def org(db_session, create_person, mandates):
    await _adopt(db_session)
    director = await _titled(db_session, create_person, "d@example.org", "directeur")
    lead = await _titled(
        db_session, create_person, "t@example.org", "teamleider", manager_id=director.id
    )
    clerk = await create_person(
        "c@example.org", name="Voorbeeld Collega", functions=[], manager_id=lead.id
    )
    admin = await create_person(
        "a@example.org", name="Voorbeeld Administratie", functions=["administratie"]
    )
    return director, lead, clerk, admin


async def _invoice(db, who, admin, amount, **overrides):
    item = await costs.create_cost_item(
        db, description="Hosting", actor=admin, responsible_id=who.id
    )
    values = {
        "cost_item_id": item.id,
        "supplier": "Leverancier BV (voorbeeld)",
        "invoice_number": "2026-001",
        "invoice_date": date(2026, 3, 10),
        "amount_cents": amount,
        "obligation_kind": "overig",
        "document": PDF,
        "actor": admin,
    }
    values.update(overrides)
    return await purchase_invoices.record(db, **values)


async def _evaluate(db, invoice) -> engine.Outcome:
    return await engine.evaluate_purchase_invoices(db, {invoice.id})


async def _open(db) -> dict[str, object]:
    return {
        task.template_key: task
        for task in await tasks(db)
        if task.template_key in KEYS and task.is_open
    }


async def _status(db, key):
    (task,) = await tasks(db, key=key)
    return task.status


# --- the plan --------------------------------------------------------------------


def test_templates_have_guidance():
    plan = current_plan()
    templates = {t.key: t for t in plan.templates["purchase_invoice"]}
    assert set(templates) == KEYS
    assert telling.templates_without_guidance() == []
    guides = telling.guidance()
    for key in KEYS:
        assert guides.templates[key].destination == "purchase_invoice"
    assert (
        guides.destinations["purchase_invoice"]
        == "/geld/kosten/{cost_item_id}?factuur={subject_id}"
    )
    assert templates[STATEMENT].separation
    assert templates[APPROVAL].separation
    assert templates[OVERRULED].done_when is None
    assert templates[LAPSED].done_when is None
    assert set(guides.templates[NO_APPROVER].situations) >= {
        "colleague_missing",
        "beyond_organisation",
        "joint_required",
        "engine_unavailable",
    }


# --- the engine ------------------------------------------------------------------


async def test_statement_task_for_colleague(db_session, org):
    _, _, clerk, admin = org
    invoice = await _invoice(db_session, clerk, admin, 1_200_000)
    await _evaluate(db_session, invoice)
    found = await _open(db_session)
    assert set(found) == {STATEMENT}
    task = found[STATEMENT]
    assert (task.case_kind, task.assignment_id, task.vacancy_id) == (
        "purchase_invoice",
        None,
        None,
    )
    assert task.subject_id == str(invoice.id)
    assert (task.assignee_person_id, task.status) == (clerk.id, "todo")
    assert task.link == f"/geld/kosten/{invoice.cost_item_id}?factuur={invoice.id}"
    outcome = await _evaluate(db_session, invoice)
    assert outcome.changes == 0


async def test_approval_task_after_statement_or_request(db_session, org):
    director, _, clerk, admin = org
    stated = await _invoice(db_session, clerk, admin, 1_200_000)
    await _evaluate(db_session, stated)
    await purchase_invoices.declare_performance(db_session, stated, actor=clerk)
    await _evaluate(db_session, stated)
    assert await _status(db_session, STATEMENT) == "done"
    found = await _open(db_session)
    assert set(found) == {APPROVAL}
    assert found[APPROVAL].assignee_person_id == director.id
    await purchase_invoices.approve(db_session, stated, actor=director)
    await _evaluate(db_session, stated)
    assert await _status(db_session, APPROVAL) == "done"


async def test_approval_task_on_request_before_the_statement(db_session, org):
    _, lead, clerk, admin = org
    invoice = await _invoice(db_session, clerk, admin, 800_000)
    await purchase_invoices.request_approval(db_session, invoice, actor=admin)
    await _evaluate(db_session, invoice)
    found = await _open(db_session)
    assert set(found) == {STATEMENT, APPROVAL}
    assert found[APPROVAL].assignee_person_id == lead.id
    # Approved early: the statement is still to come.
    await purchase_invoices.approve(db_session, invoice, actor=lead)
    await _evaluate(db_session, invoice)
    assert set(await _open(db_session)) == {STATEMENT}


async def test_a_colleague_who_covers_has_one_task(db_session, org):
    _, lead, _, admin = org
    invoice = await _invoice(db_session, lead, admin, 800_000)
    await purchase_invoices.request_approval(db_session, invoice, actor=admin)
    await _evaluate(db_session, invoice)
    assert set(await _open(db_session)) == {STATEMENT}
    await purchase_invoices.declare_performance(db_session, invoice, actor=lead)
    await _evaluate(db_session, invoice)
    assert set(await _open(db_session)) == {PAY}


async def test_beyond_organisation_task_for_administratie(db_session, org):
    _, _, clerk, admin = org
    invoice = await _invoice(db_session, clerk, admin, 5_000_001)
    await _evaluate(db_session, invoice)
    found = await _open(db_session)
    assert set(found) == {STATEMENT, NO_APPROVER}
    task = found[NO_APPROVER]
    assert (task.assignee_person_id, task.assignee_role) == (None, "administratie")
    assert task.situation == "beyond_organisation"


async def test_no_approver_says_why(db_session, org, monkeypatch):
    _, _, clerk, admin = org
    invoice = await _invoice(db_session, clerk, admin, 100_000)

    def down(*args, **kwargs):
        raise regelrecht.RuleEngineError("down")

    monkeypatch.setattr(regelrecht, "evaluate", down)
    service.clear_covers_cache()
    await _evaluate(db_session, invoice)
    (task,) = await tasks(db_session, key=NO_APPROVER)
    assert (task.status, task.situation) == ("todo", "engine_unavailable")

    stub = contract_engine(MAXIMA)

    def joint(law_yaml, outputs, params, on, **kwargs):
        result = stub(law_yaml, outputs, params, on, **kwargs)
        if "medeondertekening_vereist" in result.outputs:
            result.outputs["medeondertekening_vereist"] = True
        return result

    monkeypatch.setattr(regelrecht, "evaluate", joint)
    service.clear_covers_cache()
    await _evaluate(db_session, invoice)
    (task,) = await tasks(db_session, key=NO_APPROVER)
    assert (task.status, task.situation) == ("todo", "joint_required")

    monkeypatch.setattr(regelrecht, "evaluate", stub)
    service.clear_covers_cache()
    await _evaluate(db_session, invoice)
    (task,) = await tasks(db_session, key=NO_APPROVER)
    assert (task.status, task.completed_by_fact) == ("done", "approver_known")


async def test_without_a_colleague_the_administratie_has_the_task(db_session, org):
    _, _, clerk, admin = org
    invoice = await _invoice(db_session, clerk, admin, 100_000)
    item = await costs.get_cost_item(db_session, invoice.cost_item_id)
    item.responsible_id = None
    await db_session.flush()
    await _evaluate(db_session, invoice)
    found = await _open(db_session)
    assert set(found) == {NO_APPROVER}
    assert found[NO_APPROVER].situation == "colleague_missing"


@pytest.mark.parametrize("follow_up", ["administratie", "colleague", "self"])
async def test_follow_up_task_after_rejection(
    db_session, org, create_person, follow_up
):
    _, _, clerk, admin = org
    support = await create_person("mo@example.org", name="Voorbeeld Ondersteuning")
    invoice = await _invoice(db_session, clerk, admin, 1_200_000)
    await _evaluate(db_session, invoice)
    await purchase_invoices.reject(
        db_session,
        invoice,
        reason="Niet geleverd",
        follow_up=follow_up,
        follow_up_person_id=support.id if follow_up == "colleague" else None,
        actor=clerk,
    )
    await _evaluate(db_session, invoice)
    assert await _status(db_session, STATEMENT) == "obsolete"
    found = await _open(db_session)
    assert set(found) == {FOLLOW_UP}
    task = found[FOLLOW_UP]
    expected = {
        "administratie": (None, "administratie"),
        "colleague": (support.id, None),
        "self": (clerk.id, None),
    }[follow_up]
    assert (task.assignee_person_id, task.assignee_role) == expected
    await purchase_invoices.withdraw(
        db_session, invoice, reason="Creditnota ontvangen", actor=admin
    )
    await _evaluate(db_session, invoice)
    (task,) = await tasks(db_session, key=FOLLOW_UP)
    assert (task.status, task.completed_by_fact) == ("done", "rejection_handled")
    assert await _open(db_session) == {}


async def test_taking_a_rejection_back_brings_the_statement_back(db_session, org):
    _, _, clerk, admin = org
    invoice = await _invoice(db_session, clerk, admin, 1_200_000)
    await _evaluate(db_session, invoice)
    await purchase_invoices.reject(
        db_session,
        invoice,
        reason="Niet geleverd",
        follow_up="self",
        follow_up_person_id=None,
        actor=clerk,
    )
    await _evaluate(db_session, invoice)
    await purchase_invoices.retract_rejection(db_session, invoice, actor=clerk)
    await _evaluate(db_session, invoice)
    assert set(await _open(db_session)) == {STATEMENT}
    assert await _status(db_session, FOLLOW_UP) == "obsolete"


async def test_pay_task_after_approval(db_session, org, create_person):
    director, _, clerk, admin = org
    invoice = await _invoice(db_session, clerk, admin, 1_200_000)
    await purchase_invoices.declare_performance(db_session, invoice, actor=clerk)
    await purchase_invoices.approve(db_session, invoice, actor=director)
    await _evaluate(db_session, invoice)
    found = await _open(db_session)
    assert set(found) == {PAY}
    assert (found[PAY].assignee_person_id, found[PAY].assignee_role) == (
        None,
        "administratie",
    )
    await purchase_invoices.mark_paid(
        db_session, invoice, paid_on=date(2026, 4, 1), actor=admin
    )
    await _evaluate(db_session, invoice)
    (task,) = await tasks(db_session, key=PAY)
    assert (task.status, task.completed_by_fact) == ("done", "paid")


async def test_overrule_notice_for_colleague(db_session, org):
    director, _, clerk, admin = org
    invoice = await _invoice(db_session, clerk, admin, 1_200_000)
    await purchase_invoices.reject(
        db_session,
        invoice,
        reason="Niet geleverd",
        follow_up="self",
        follow_up_person_id=None,
        actor=clerk,
    )
    await _evaluate(db_session, invoice)
    await purchase_invoices.overrule(
        db_session, invoice, argument="Wel geleverd, zie het verslag.", actor=director
    )
    await _evaluate(db_session, invoice)
    assert await _status(db_session, FOLLOW_UP) == "done"
    found = await _open(db_session)
    assert set(found) == {OVERRULED, PAY}
    notice = found[OVERRULED]
    assert notice.assignee_person_id == clerk.id
    assert notice.closing_fact is None
    # Paid: the notice stays until the colleague read it.
    await purchase_invoices.mark_paid(
        db_session, invoice, paid_on=date(2026, 4, 1), actor=admin
    )
    await _evaluate(db_session, invoice)
    assert set(await _open(db_session)) == {OVERRULED}


async def test_overrule_notice_for_the_approver_who_rejected(db_session, org):
    director, lead, clerk, admin = org
    invoice = await _invoice(db_session, clerk, admin, 800_000)
    await purchase_invoices.declare_performance(db_session, invoice, actor=clerk)
    await purchase_invoices.reject(
        db_session,
        invoice,
        reason="Te duur",
        follow_up="administratie",
        follow_up_person_id=None,
        actor=lead,
    )
    await purchase_invoices.overrule(
        db_session, invoice, argument="Zo afgesproken in het contract.", actor=director
    )
    await _evaluate(db_session, invoice)
    (notice,) = await tasks(db_session, key=OVERRULED)
    assert notice.assignee_person_id == lead.id
    assert notice.assignee_person_id != clerk.id


async def _sub_mandated_org(db_session, create_person):
    await _adopt(db_session)
    director = await _titled(db_session, create_person, "d@example.org", "directeur")
    head = await _titled(
        db_session,
        create_person,
        "h@example.org",
        "afdelingshoofd",
        manager_id=director.id,
    )
    clerk = await create_person(
        "c@example.org", name="Voorbeeld Collega", functions=[], manager_id=head.id
    )
    admin = await create_person(
        "a@example.org", name="Voorbeeld Administratie", functions=["administratie"]
    )
    granted = await sub_mandates.record_grant(
        db_session,
        giver=director,
        giver_function="directeur",
        receiver=head,
        receiver_function="afdelingshoofd",
        organisation_part="odi",
        maximum_cents=1_000_000,
        may_pass_on=False,
        effective_from=clock.today() - timedelta(days=10),
        decision_reference="Besluit 2026/17 (voorbeeld)",
        consent=None,
        recorded_by=director,
    )
    return director, head, clerk, admin, granted


async def test_no_lapsed_notice_once_the_first_approver_approved(
    db_session, create_person, mandates
):
    director, head, clerk, admin, granted = await _sub_mandated_org(
        db_session, create_person
    )
    invoice = await _invoice(db_session, clerk, admin, 800_000)
    await purchase_invoices.declare_performance(db_session, invoice, actor=clerk)
    await purchase_invoices.approve(db_session, invoice, actor=head)
    await _evaluate(db_session, invoice)
    await sub_mandates.record_withdrawal(
        db_session, granted, on=clock.today(), by=director
    )
    service.clear_covers_cache()
    await _evaluate(db_session, invoice)
    assert set(await _open(db_session)) == {PAY}
    assert await tasks(db_session, key=LAPSED) == []


async def test_lapsed_notice_when_sub_mandate_withdrawn(
    db_session, create_person, mandates
):
    director, head, clerk, admin, granted = await _sub_mandated_org(
        db_session, create_person
    )
    invoice = await _invoice(db_session, clerk, admin, 800_000)
    await purchase_invoices.declare_performance(db_session, invoice, actor=clerk)
    assert invoice.first_approver_id == head.id
    await _evaluate(db_session, invoice)
    found = await _open(db_session)
    assert set(found) == {APPROVAL}
    assert found[APPROVAL].assignee_person_id == head.id

    await sub_mandates.record_withdrawal(
        db_session, granted, on=clock.today(), by=director
    )
    service.clear_covers_cache()
    await _evaluate(db_session, invoice)
    found = await _open(db_session)
    assert set(found) == {APPROVAL, LAPSED}
    assert found[APPROVAL].assignee_person_id == director.id
    assert found[LAPSED].assignee_person_id == director.id
    assert found[LAPSED].repeat_key == str(head.id)
    # Approved by the next in line: the notice stays until it is read.
    await purchase_invoices.approve(db_session, invoice, actor=director)
    await _evaluate(db_session, invoice)
    assert set(await _open(db_session)) == {LAPSED, PAY}


async def test_an_earlier_absence_hides_no_lapse(db_session, create_person, mandates):
    director, head, clerk, admin, granted = await _sub_mandated_org(
        db_session, create_person
    )
    invoice = await _invoice(db_session, clerk, admin, 800_000)
    invoice.recorded_at = clock.now() - timedelta(days=30)
    # The director was away before the statement, not when the head was set.
    db_session.add(
        Absence(
            person_id=director.id,
            starts_on=clock.today() - timedelta(days=20),
            ends_on=clock.today() - timedelta(days=15),
            substitute_id=admin.id,
        )
    )
    await purchase_invoices.declare_performance(db_session, invoice, actor=clerk)
    assert invoice.first_approver_id == head.id
    await sub_mandates.record_withdrawal(
        db_session, granted, on=clock.today(), by=director
    )
    service.clear_covers_cache()
    await _evaluate(db_session, invoice)
    assert set(await _open(db_session)) == {APPROVAL, LAPSED}


async def test_a_gone_invoice_leaves_no_open_task(db_session, org):
    _, _, clerk, admin = org
    invoice = await _invoice(db_session, clerk, admin, 1_200_000)
    await _evaluate(db_session, invoice)
    invoice_id = invoice.id
    await db_session.delete(invoice)
    await db_session.flush()
    await engine.evaluate_purchase_invoices(db_session, {invoice_id})
    assert await _status(db_session, STATEMENT) == "obsolete"


# --- who reads it, and how it is told ------------------------------------------


async def _mine(client) -> list[dict]:
    response = await client.get("/api/tasks/mine")
    assert response.status_code == 200, response.text
    return response.json()["items"]


async def test_the_colleague_is_told_what_to_do_and_where(db_session, org, as_person):
    _, _, clerk, admin = org
    invoice = await _invoice(db_session, clerk, admin, 1_200_000)
    await _evaluate(db_session, invoice)
    items = await _mine(as_person(clerk))
    (item,) = [i for i in items if i["case_kind"] == "purchase_invoice"]
    assert item["case_label"] == "Factuur Leverancier BV (voorbeeld)"
    assert item["headline"] == (
        "Verklaar de prestatie op de factuur van Leverancier BV (voorbeeld)"
    )
    assert "2026-001" in item["instruction"]
    assert "€ 12.000" in item["why"]
    assert item["action_text"] == "Prestatie verklaren"
    page = f"/geld/kosten/{invoice.cost_item_id}"
    assert item["work_href"] == page
    assert item["step_href"] == f"{page}?factuur={invoice.id}"
    assert item["needs_me"] is True


async def test_the_administratie_is_told_the_reason(db_session, org, as_person):
    _, _, clerk, admin = org
    invoice = await _invoice(db_session, clerk, admin, 5_000_001)
    await _evaluate(db_session, invoice)
    items = await _mine(as_person(admin))
    (item,) = [i for i in items if i["case_kind"] == "purchase_invoice"]
    assert "boven het mandaat van de organisatie" in item["instruction"]
    assert item["assignee_label"] == "Administratie"


async def test_the_follow_up_colleague_reads_the_invoice_and_its_task(
    db_session, org, as_person, create_person
):
    _, _, clerk, admin = org
    support = await create_person("mo@example.org", name="Voorbeeld Ondersteuning")
    outsider = await create_person("x@example.org", name="Voorbeeld Buitenstaander")
    invoice = await _invoice(db_session, clerk, admin, 1_200_000)
    await purchase_invoices.reject(
        db_session,
        invoice,
        reason="Niet geleverd",
        follow_up="colleague",
        follow_up_person_id=support.id,
        actor=clerk,
    )
    await _evaluate(db_session, invoice)
    (task,) = await tasks(db_session, key=FOLLOW_UP)
    (item,) = [i for i in await _mine(as_person(support)) if i["id"] == str(task.id)]
    assert item["needs_me"] is True
    assert 'De reden: "Niet geleverd".' in item["instruction"]
    path = f"/api/costs/{invoice.cost_item_id}/purchase-invoices/{invoice.id}"
    assert (await as_person(support).get(path)).status_code == 200
    stranger = as_person(outsider)
    assert (await stranger.get(f"/api/tasks/{task.id}")).status_code == 404
    assert (await stranger.get(path)).status_code == 404
    assert str(task.id) not in str(await _mine(stranger))


async def test_who_recorded_the_invoice_does_not_declare_it(
    db_session, org, as_person, create_person
):
    _, lead, _, _ = org
    admin = await create_person(
        "ac@example.org",
        name="Voorbeeld Administratie en Collega",
        functions=["administratie"],
        manager_id=lead.id,
    )
    invoice = await _invoice(db_session, admin, admin, 100_000)
    await _evaluate(db_session, invoice)
    (task,) = await tasks(db_session, key=STATEMENT)
    assert task.assignee_person_id == admin.id
    response = await as_person(admin).get(f"/api/tasks/{task.id}")
    assert response.status_code == 200, response.text
    item = response.json()
    assert item["needs_me"] is False
    assert item["blocked"].startswith(purchase_invoices.RECORDER_ON_APPROVAL_SIDE)
    assert str(task.id) not in str(await _mine(as_person(admin)))


async def test_the_pay_separation_is_told_only_to_who_holds_the_role(
    db_session, org, as_person, create_person
):
    director, _, clerk, admin = org
    payer = await create_person(
        "betaal@example.org", name="Voorbeeld Betaler", functions=["administratie"]
    )
    approving_admin = await create_person(
        "aa@example.org", name="Voorbeeld Akkoord", functions=["administratie"]
    )
    invoice = await _invoice(db_session, clerk, admin, 1_200_000)
    await purchase_invoices.declare_performance(db_session, invoice, actor=clerk)
    await purchase_invoices.approve(db_session, invoice, actor=director)
    # As if this holder of the function approved: she may not pay.
    invoice.approved_by_id = approving_admin.id
    await db_session.flush()
    await _evaluate(db_session, invoice)
    (task,) = await tasks(db_session, key=PAY)

    async def told(person) -> dict:
        response = await as_person(person).get(f"/api/tasks/{task.id}")
        assert response.status_code == 200, response.text
        return response.json()

    assert (await told(clerk)).get("blocked") is None
    assert (await told(payer)).get("blocked") is None
    assert (await told(payer))["needs_me"] is True
    blocked = (await told(approving_admin)).get("blocked")
    assert blocked is not None
    assert blocked.startswith(purchase_invoices.APPROVER_PAYS)


async def test_who_declared_or_approved_has_no_pay_task(
    db_session, org, as_person, create_person
):
    director, lead, _, admin = org
    declarer = await create_person(
        "ad@example.org",
        name="Voorbeeld Administratie Verklaart",
        functions=["administratie"],
        manager_id=lead.id,
    )
    approver = await create_person(
        "ak@example.org",
        name="Voorbeeld Administratie Keurt Goed",
        functions=["administratie"],
        manager_id=director.id,
    )
    await function_titles.record(
        db_session,
        approver.id,
        "teamleider",
        clock.today() - timedelta(days=30),
        None,
        actor=approver,
    )
    clerk = await create_person(
        "c2@example.org", name="Voorbeeld Collega Twee", manager_id=approver.id
    )
    declared = await _invoice(db_session, declarer, admin, 100_000)
    await purchase_invoices.declare_performance(db_session, declared, actor=declarer)
    await purchase_invoices.approve(db_session, declared, actor=lead)
    approved = await _invoice(db_session, clerk, admin, 100_000, invoice_number="2")
    await purchase_invoices.declare_performance(db_session, approved, actor=clerk)
    await purchase_invoices.approve(db_session, approved, actor=approver)
    assert (declared.status, approved.status) == ("approved", "approved")
    await engine.evaluate_purchase_invoices(db_session, {declared.id, approved.id})
    pay = {
        task.subject_id: task
        for task in await tasks(db_session, key=PAY)
        if task.is_open
    }
    assert set(pay) == {str(declared.id), str(approved.id)}

    async def mine(person) -> set[str]:
        return {item["id"] for item in await _mine(as_person(person))}

    assert {str(task.id) for task in pay.values()} <= await mine(admin)
    assert str(pay[str(declared.id)].id) not in await mine(declarer)
    assert str(pay[str(approved.id)].id) not in await mine(approver)
    for person, invoice in ((declarer, declared), (approver, approved)):
        response = await as_person(person).get(f"/api/tasks/{pay[str(invoice.id)].id}")
        assert response.status_code == 200, response.text
        assert response.json()["needs_me"] is False
        assert response.json()["blocked"].startswith(purchase_invoices.APPROVER_PAYS)


async def test_who_reads_an_invoice_reads_its_cost_item(
    db_session, org, as_person, create_person
):
    director, lead, clerk, admin = org
    outsider = await create_person("x@example.org", name="Voorbeeld Buitenstaander")
    support = await create_person("mo@example.org", name="Voorbeeld Ondersteuning")
    invoice = await _invoice(db_session, clerk, admin, 1_200_000)
    path = f"/api/costs/{invoice.cost_item_id}"
    for person in (clerk, lead, director, admin):
        response = await as_person(person).get(path)
        assert response.status_code == 200, (person.email, response.text)
    for person in (outsider, support):
        assert (await as_person(person).get(path)).status_code == 404, person.email
    await purchase_invoices.reject(
        db_session,
        invoice,
        reason="Niet geleverd",
        follow_up="colleague",
        follow_up_person_id=support.id,
        actor=clerk,
    )
    await db_session.flush()
    assert (await as_person(support).get(path)).status_code == 200
    assert (await as_person(outsider).get(path)).status_code == 404
    # Once the rejection is dealt with, the follow-up is not his any more.
    await purchase_invoices.withdraw(
        db_session, invoice, reason="Dubbel opgevoerd", actor=admin
    )
    await db_session.flush()
    assert invoice.follow_up_person_id == support.id
    invoice_path = f"{path}/purchase-invoices/{invoice.id}"
    for where in (path, invoice_path):
        assert (await as_person(support).get(where)).status_code == 404, where
    # Reading is not editing.
    item = (await as_person(clerk).get(path)).json()
    patched = await as_person(clerk).patch(
        path,
        json={"description": "Anders"},
        headers={"If-Match": f'"{item["version"]}"'},
    )
    assert patched.status_code == 403, patched.text


async def test_the_organisation_owner_reaches_an_invoice_on_its_cost_item(
    db_session, org, as_person, create_person
):
    _, _, clerk, admin = org
    await instance_settings.set_values(
        db_session, {service.HEAD_FUNCTION.key: "secretaris-generaal"}, actor=None
    )
    owner = await _titled(
        db_session, create_person, "sg@example.org", "secretaris-generaal"
    )
    empty = await costs.create_cost_item(
        db_session, description="Zonder facturen", actor=admin, responsible_id=clerk.id
    )
    invoice = await _invoice(db_session, clerk, admin, 100_000)
    path = f"/api/costs/{invoice.cost_item_id}"
    assert (await as_person(owner).get(path)).status_code == 200
    invoice_path = f"{path}/purchase-invoices/{invoice.id}"
    assert (await as_person(owner).get(invoice_path)).status_code == 200
    assert (await as_person(owner).get(f"/api/costs/{empty.id}")).status_code == 404


async def test_the_start_page_shows_each_invoice_as_its_own_case(
    db_session, org, as_person
):
    _, _, clerk, admin = org
    first = await _invoice(db_session, clerk, admin, 1_200_000)
    second = await _invoice(db_session, clerk, admin, 300_000, invoice_number="2")
    await engine.evaluate_purchase_invoices(db_session, {first.id, second.id})
    response = await as_person(clerk).get("/api/start")
    assert response.status_code == 200, response.text
    groups = [
        group
        for group in response.json()["to_do"]["groups"]
        if group["case_kind"] == "purchase_invoice"
    ]
    assert {group["case_id"] for group in groups} == {str(first.id), str(second.id)}
    assert {group["href"] for group in groups} == {
        f"/geld/kosten/{first.cost_item_id}",
        f"/geld/kosten/{second.cost_item_id}",
    }


async def test_evaluate_all_looks_at_live_invoices(db_session, org, evaluate):
    _, _, clerk, admin = org
    invoice = await _invoice(db_session, clerk, admin, 1_200_000)
    await evaluate()
    (task,) = await tasks(db_session, key=STATEMENT)
    assert (task.subject_id, task.status) == (str(invoice.id), "todo")
