from __future__ import annotations

from datetime import date, timedelta
from uuid import uuid4

import pytest
from sqlalchemy import select

from grip.chronicle.writer import SUBJECT_KIND, event_type
from grip.core import clock
from grip.integrations import regelrecht
from grip.mandates import regulations, service
from grip.models.cost import InvoiceLine
from grip.models.mandate_adoption import MandateAdoption
from grip.models.person import Person
from grip.models.stream_event import StreamEvent
from grip.repositories.mandate_adoption import MandateAdoptionRepository
from grip.services import (
    cost_overview,
    costs,
    function_titles,
    instance_settings,
    purchase_invoices,
)
from grip.services.errors import DomainValidationError
from grip.services.purchase_invoices import UploadedDocument
from tests.mandates.stub_engine import contract_engine

pytestmark = pytest.mark.usefixtures("example_regulation")
REGULATION = "mandaatregeling_voorbeeld"
VALID_FROM = date(2026, 1, 1)
MAXIMA = {"teamleider": 1_000_000, "directeur": 5_000_000}
PDF = UploadedDocument(b"%PDF-1.4 test", "factuur.pdf", "application/pdf")


async def _titled(db, create_person, email, title, **kw):
    person = await create_person(email, name=email.split("@")[0], functions=[], **kw)
    await function_titles.record(
        db, person.id, title, clock.today() - timedelta(days=30), None, actor=person
    )
    return person


@pytest.fixture
async def org(db_session, create_person, monkeypatch):
    monkeypatch.setattr(regelrecht, "evaluate", contract_engine(MAXIMA))
    await instance_settings.set_values(
        db_session,
        {
            service.MANDATE_REGULATIONS.key: [REGULATION],
            service.ORGANISATION_PART.key: "odi",
        },
        actor=None,
    )
    found = regulations.version(REGULATION, VALID_FROM)
    await MandateAdoptionRepository(db_session).add(
        MandateAdoption(
            regulation_id=REGULATION,
            version=VALID_FROM,
            regulation_sha256=found.sha256,
            effective_from=VALID_FROM,
            function_title="",
            adopted_by_id=None,
        )
    )
    director = await _titled(db_session, create_person, "d@example.org", "directeur")
    lead = await _titled(
        db_session, create_person, "t@example.org", "teamleider", manager_id=director.id
    )
    clerk = await create_person(
        "c@example.org", name="c", functions=[], manager_id=lead.id
    )
    admin = await create_person("a@example.org", name="a", functions=[])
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


async def _lines(db, invoice):
    return (
        (
            await db.execute(
                select(InvoiceLine).where(
                    InvoiceLine.cost_item_id == invoice.cost_item_id
                )
            )
        )
        .scalars()
        .all()
    )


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


async def test_statement_then_approval_writes_actual_line(db_session, org):
    director, _, clerk, admin = org
    invoice = await _invoice(db_session, clerk, admin, 1_200_000)
    await purchase_invoices.declare_performance(db_session, invoice, actor=clerk)
    assert invoice.status == "awaiting"
    assert invoice.first_approver_id == director.id
    assert await _lines(db_session, invoice) == []
    assert len(await _facts(db_session, "prestatie_verklaard")) == 1
    await purchase_invoices.approve(db_session, invoice, actor=director)
    assert invoice.status == "approved"
    (line,) = await _lines(db_session, invoice)
    assert (line.kind, line.amount_cents) == ("actual", 1_200_000)
    assert line.period == date(2026, 3, 10)
    assert line.reference == "2026-001"
    assert line.purchase_invoice_id == invoice.id
    (fact,) = await _facts(db_session, "inkoopfactuur_goedgekeurd")
    fields = fact.new_value["fields"]
    assert fields["performance"] is False
    assert fields["regulation"] == REGULATION
    assert fields["regulation_sha256"]
    assert fields["basis"] == "line"
    assert fields["chain"][0]["functie"] == "directeur"
    assert set(fields["chain"][0]) <= {
        "positie",
        "functie",
        "organisatieonderdeel",
        "sinds",
        "ondermandaat",
    }
    assert invoice.approval_proof["regulation_sha256"] == fields["regulation_sha256"]
    assert "2026-001" not in str(fact.new_value)


async def test_colleague_who_covers_approves_in_one_act(db_session, org):
    _, lead, _, admin = org
    invoice = await _invoice(db_session, lead, admin, 800_000)
    await purchase_invoices.declare_performance(db_session, invoice, actor=lead)
    assert invoice.status == "approved"
    assert invoice.performance_by_id == invoice.approved_by_id == lead.id
    assert len(await _lines(db_session, invoice)) == 1
    assert await _facts(db_session, "prestatie_verklaard") == []
    (fact,) = await _facts(db_session, "inkoopfactuur_goedgekeurd")
    assert fact.new_value["fields"]["performance"] is True


async def test_early_approval_waits_for_statement(db_session, org):
    _, lead, clerk, admin = org
    invoice = await _invoice(db_session, clerk, admin, 800_000)
    await purchase_invoices.approve(db_session, invoice, actor=lead)
    assert invoice.status == "awaiting"
    assert invoice.approved_by_id == lead.id
    assert await _lines(db_session, invoice) == []
    await purchase_invoices.declare_performance(db_session, invoice, actor=clerk)
    assert invoice.status == "approved"
    assert len(await _lines(db_session, invoice)) == 1
    assert len(await _facts(db_session, "prestatie_verklaard")) == 1


async def test_approval_refused_beyond_mandate(db_session, org):
    _, lead, clerk, admin = org
    invoice = await _invoice(db_session, clerk, admin, 1_200_000)
    with pytest.raises(DomainValidationError, match="dekt dit bedrag niet"):
        await purchase_invoices.approve(db_session, invoice, actor=lead)
    with pytest.raises(DomainValidationError, match="dekt dit bedrag niet"):
        await purchase_invoices.approve(db_session, invoice, actor=clerk)


async def test_reject_needs_reason_and_follow_up(db_session, org):
    _, _, clerk, admin = org
    invoice = await _invoice(db_session, clerk, admin, 1_200_000)
    for overrides in (
        {"reason": " "},
        {"follow_up": "anders"},
        {"follow_up": "colleague", "follow_up_person_id": None},
    ):
        values = {
            "reason": "Niet geleverd",
            "follow_up": "administratie",
            "follow_up_person_id": None,
            "actor": clerk,
        }
        values.update(overrides)
        with pytest.raises(DomainValidationError):
            await purchase_invoices.reject(db_session, invoice, **values)
    await purchase_invoices.reject(
        db_session,
        invoice,
        reason="Niet geleverd",
        follow_up="colleague",
        follow_up_person_id=admin.id,
        actor=clerk,
    )
    assert invoice.status == "rejected"
    (fact,) = await _facts(db_session, "inkoopfactuur_afgekeurd")
    assert "Niet geleverd" not in str(fact.new_value)


async def test_follow_up_goes_to_an_internal_colleague(db_session, org, create_person):
    _, _, clerk, admin = org
    invoice = await _invoice(db_session, clerk, admin, 1_200_000)
    gone = await create_person("weg@example.org", name="Wim Weg", is_active=False)
    signer = await create_person(
        "teken@example.org", name="Tes Tekenaar", functions=["tekenbevoegde"]
    )

    async def reject_to(person_id):
        await purchase_invoices.reject(
            db_session,
            invoice,
            reason="Niet geleverd",
            follow_up="colleague",
            follow_up_person_id=person_id,
            actor=clerk,
        )

    for person_id in (uuid4(), gone.id):
        with pytest.raises(DomainValidationError, match="niet \\(meer\\) actief"):
            await reject_to(person_id)
    with pytest.raises(DomainValidationError, match="Tes Tekenaar heeft in grip"):
        await reject_to(signer.id)
    newcomer = Person(name="Nina Nieuw", email=None)
    db_session.add(newcomer)
    await db_session.flush()
    with pytest.raises(DomainValidationError, match="Nina Nieuw kan zonder account"):
        await reject_to(newcomer.id)
    assert invoice.status == "awaiting"
    await reject_to(admin.id)
    assert invoice.status == "rejected"


async def _rejected_by_colleague(db, clerk, admin, amount=1_200_000):
    invoice = await _invoice(db, clerk, admin, amount)
    await purchase_invoices.reject(
        db,
        invoice,
        reason="Niet geleverd",
        follow_up="administratie",
        follow_up_person_id=None,
        actor=clerk,
    )
    return invoice


async def test_overrule_needs_argument(db_session, org):
    director, _, clerk, admin = org
    invoice = await _rejected_by_colleague(db_session, clerk, admin)
    with pytest.raises(DomainValidationError):
        await purchase_invoices.overrule(
            db_session, invoice, argument="  ", actor=director
        )


async def test_overrule_approves_and_writes_line(db_session, org):
    director, lead, clerk, admin = org
    invoice = await _rejected_by_colleague(db_session, clerk, admin)
    with pytest.raises(DomainValidationError):
        await purchase_invoices.overrule(
            db_session, invoice, argument="Wel geleverd", actor=lead
        )
    await purchase_invoices.overrule(
        db_session, invoice, argument="Wel geleverd", actor=director
    )
    assert invoice.status == "approved"
    assert invoice.performance_by_id == invoice.approved_by_id == director.id
    assert invoice.overruled_by_id == director.id
    assert len(await _lines(db_session, invoice)) == 1
    (fact,) = await _facts(db_session, "afkeuring_overruled")
    assert "Wel geleverd" not in str(fact.new_value)


async def test_overrule_only_on_rejection_by_colleague_without_mandate(db_session, org):
    _, lead, clerk, admin = org
    invoice = await _invoice(db_session, clerk, admin, 800_000)
    await purchase_invoices.reject(
        db_session,
        invoice,
        reason="Nee",
        follow_up="self",
        follow_up_person_id=None,
        actor=lead,
    )
    with pytest.raises(DomainValidationError):
        await purchase_invoices.overrule(
            db_session, invoice, argument="Toch", actor=lead
        )
    with pytest.raises(DomainValidationError):
        await purchase_invoices.overrule(
            db_session, invoice, argument="Toch", actor=clerk
        )


async def test_approver_rejection_overruled_by_higher_in_line(db_session, org):
    director, lead, clerk, admin = org
    invoice = await _invoice(db_session, clerk, admin, 800_000)
    await purchase_invoices.reject(
        db_session,
        invoice,
        reason="Nee",
        follow_up="self",
        follow_up_person_id=None,
        actor=lead,
    )
    await purchase_invoices.overrule(
        db_session, invoice, argument="Toch", actor=director
    )
    assert invoice.status == "approved"
    (fact,) = await _facts(db_session, "afkeuring_overruled")
    assert fact.new_value["fields"]["performance"] is True
    assert fact.new_value["fields"]["approval"] is True


async def test_recorder_with_mandate_cannot_reject_or_overrule(db_session, org):
    director, lead, clerk, admin = org
    invoice = await _invoice(db_session, clerk, admin, 800_000, actor=lead)
    with pytest.raises(DomainValidationError, match="opgevoerd of betaald"):
        await purchase_invoices.reject(
            db_session,
            invoice,
            reason="Nee",
            follow_up="self",
            follow_up_person_id=None,
            actor=lead,
        )
    await purchase_invoices.reject(
        db_session,
        invoice,
        reason="Nee",
        follow_up="self",
        follow_up_person_id=None,
        actor=clerk,
    )
    with pytest.raises(DomainValidationError, match="opgevoerd of betaald"):
        await purchase_invoices.overrule(
            db_session, invoice, argument="Toch", actor=lead
        )
    await purchase_invoices.overrule(
        db_session, invoice, argument="Toch", actor=director
    )


async def test_retract_restores(db_session, org):
    _, lead, clerk, admin = org
    invoice = await _invoice(db_session, clerk, admin, 800_000)
    await purchase_invoices.approve(db_session, invoice, actor=lead)
    await purchase_invoices.reject(
        db_session,
        invoice,
        reason="Nee",
        follow_up="self",
        follow_up_person_id=None,
        actor=clerk,
    )
    with pytest.raises(DomainValidationError):
        await purchase_invoices.retract_rejection(db_session, invoice, actor=lead)
    await purchase_invoices.retract_rejection(db_session, invoice, actor=clerk)
    assert invoice.status == "awaiting"
    assert invoice.rejected_by_id is None
    assert invoice.rejection_reason is None
    assert invoice.approved_by_id == lead.id
    assert len(await _facts(db_session, "afkeuring_teruggenomen")) == 1
    invoice.status = "replaced"
    with pytest.raises(DomainValidationError):
        await purchase_invoices.retract_rejection(db_session, invoice, actor=clerk)


async def test_recorder_cannot_declare_but_approver_can(db_session, org):
    _, lead, clerk, admin = org
    invoice = await _invoice(db_session, clerk, admin, 800_000)
    with pytest.raises(DomainValidationError, match="opgevoerd of betaald"):
        await purchase_invoices.declare_performance(db_session, invoice, actor=admin)
    with pytest.raises(DomainValidationError, match="opgevoerd of betaald"):
        await purchase_invoices.approve(db_session, invoice, actor=admin)
    await purchase_invoices.declare_performance(db_session, invoice, actor=lead)
    assert invoice.performance_by_id == lead.id


async def test_outsider_cannot_declare(db_session, org, create_person):
    _, _, clerk, admin = org
    other = await create_person("o@example.org", name="o", functions=[])
    invoice = await _invoice(db_session, clerk, admin, 800_000)
    with pytest.raises(DomainValidationError):
        await purchase_invoices.declare_performance(db_session, invoice, actor=other)


async def test_withdraw_after_approval_drops_line(db_session, org):
    director, _, clerk, admin = org
    invoice = await _invoice(db_session, clerk, admin, 1_200_000)
    await purchase_invoices.declare_performance(db_session, invoice, actor=clerk)
    await purchase_invoices.approve(db_session, invoice, actor=director)
    assert len(await _lines(db_session, invoice)) == 1
    await purchase_invoices.withdraw(db_session, invoice, reason="Fout", actor=admin)
    assert await _lines(db_session, invoice) == []


async def test_two_invoices_sum_in_month(db_session, org):
    _, lead, clerk, admin = org
    item = await costs.create_cost_item(
        db_session, description="Hosting", actor=admin, responsible_id=clerk.id
    )
    for number, amount in (("1", 300_000), ("2", 450_000)):
        invoice = await purchase_invoices.record(
            db_session,
            cost_item_id=item.id,
            supplier="Leverancier BV (voorbeeld)",
            invoice_number=number,
            invoice_date=date(2026, 3, 12),
            amount_cents=amount,
            obligation_kind="overig",
            document=PDF,
            actor=admin,
        )
        await purchase_invoices.declare_performance(db_session, invoice, actor=clerk)
        await purchase_invoices.approve(db_session, invoice, actor=lead)
    waiting = await purchase_invoices.record(
        db_session,
        cost_item_id=item.id,
        supplier="Leverancier BV (voorbeeld)",
        invoice_number="3",
        invoice_date=date(2026, 3, 20),
        amount_cents=200_000,
        obligation_kind="overig",
        document=PDF,
        actor=admin,
    )
    await purchase_invoices.declare_performance(db_session, waiting, actor=clerk)
    assert waiting.status == "awaiting"
    lines = await _lines(db_session, invoice)
    assert sum(line.amount_cents for line in lines) == 750_000
    assert {(line.period.year, line.period.month) for line in lines} == {(2026, 3)}
    (overview,) = await cost_overview.cost_item_overviews(
        db_session, cost_item_id=item.id
    )
    assert (overview.actual_cents, overview.forecast_cents) == (750_000, 750_000)


async def test_unavailable_engine_refuses_approval(db_session, org, monkeypatch):
    director, _, clerk, admin = org

    def down(*args, **kwargs):
        raise regelrecht.RuleEngineError("down")

    monkeypatch.setattr(regelrecht, "evaluate", down)
    invoice = await _invoice(db_session, clerk, admin, 800_000)
    with pytest.raises(DomainValidationError, match="niet vaststellen"):
        await purchase_invoices.approve(db_session, invoice, actor=director)
    assert invoice.approved_by_id is None
