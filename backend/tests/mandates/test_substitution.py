from __future__ import annotations

from dataclasses import replace
from datetime import UTC, date, datetime, time, timedelta
from uuid import uuid4

import pytest
from sqlalchemy import select

from grip.access import Action, Resource, Subject, decide
from grip.access.decider import PROPERTY_FUNCTION_TITLE, LocalDecider
from grip.access.sql import SqlRelationSource
from grip.chronicle.writer import SUBJECT_KIND, event_type
from grip.core import clock
from grip.integrations import regelrecht
from grip.mandates import approval, regulations, service, sub_mandates, substitution
from grip.models.mandate_adoption import MandateAdoption
from grip.models.person import Person
from grip.models.stream_event import StreamEvent
from grip.repositories.mandate_adoption import MandateAdoptionRepository
from grip.services import (
    absences,
    costs,
    function_titles,
    instance_settings,
    purchase_invoice_overview,
    purchase_invoices,
)
from grip.services.errors import DomainValidationError
from grip.services.purchase_invoices import UploadedDocument
from grip.tasks import engine
from tests.mandates.stub_engine import contract_engine
from tests.tasks.test_engine import tasks

pytestmark = pytest.mark.usefixtures("example_regulation")
REGULATION = "mandaatregeling_voorbeeld"
VALID_FROM = date(2026, 1, 1)
KIND = "overig"
MAXIMA = {"directeur": 10_000_000, "directeur-generaal": None}
SUBSTITUTES = {"directeur": (["plaatsvervangend directeur", "leidinggevende"], "7.10")}
PDF = UploadedDocument(b"%PDF-1.4 test", "factuur.pdf", "application/pdf")


async def _titled(db, create_person, email, title, **kw):
    person = await create_person(email, name=email.split("@")[0], functions=[], **kw)
    await function_titles.record(
        db, person.id, title, clock.today() - timedelta(days=30), None, actor=person
    )
    return person


@pytest.fixture
async def org(db_session, create_person, monkeypatch):
    """A clerk under a director under a directeur-generaal, at ODI."""
    service.clear_covers_cache()
    monkeypatch.setattr(
        regelrecht, "evaluate", contract_engine(MAXIMA, substitutes=SUBSTITUTES)
    )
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
    boss = await _titled(
        db_session, create_person, "g@example.org", "directeur-generaal"
    )
    director = await _titled(
        db_session, create_person, "d@example.org", "directeur", manager_id=boss.id
    )
    clerk = await create_person(
        "c@example.org", name="c", functions=[], manager_id=director.id
    )
    yield boss, director, clerk
    service.clear_covers_cache()


async def _deputy(db, create_person, director, email="p@example.org"):
    return await _titled(
        db, create_person, email, "plaatsvervangend directeur", manager_id=director.id
    )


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


async def _temporary(db, giver, receiver, maximum, days=7, *, approved=True):
    """A temporary sub-mandate, approved by the giver's manager unless not."""
    today = clock.today()
    row = await sub_mandates.record_grant(
        db,
        giver=giver,
        giver_function="directeur",
        receiver=receiver,
        receiver_function="afdelingshoofd",
        organisation_part="odi",
        maximum_cents=maximum,
        may_pass_on=False,
        effective_from=today,
        effective_until=today + timedelta(days=days),
        decision_reference="Besluit kenmerk 2026-77 (voorbeeld)",
        consent=None,
        recorded_by=giver,
    )
    if approved and row.needs_approval:
        manager = await db.get(Person, giver.manager_id)
        await sub_mandates.record_approval(db, row, by=manager)
    return row


async def _approver(db, who, amount, day=None):
    return await approval.approver_for(db, who.id, amount, KIND, day or clock.today())


async def _invoice(db, who, amount):
    admin = Person(name="a", email=f"a-{uuid4()}@example.org")
    db.add(admin)
    await db.flush()
    item = await costs.create_cost_item(
        db, description="Hosting", actor=admin, responsible_id=who.id
    )
    return await purchase_invoices.record(
        db,
        cost_item_id=item.id,
        supplier="Leverancier BV (voorbeeld)",
        invoice_number="2026-001",
        invoice_date=date(2026, 3, 10),
        amount_cents=amount,
        obligation_kind=KIND,
        document=PDF,
        actor=admin,
    )


async def _fact(db, name):
    return (
        await db.execute(
            select(StreamEvent).where(
                StreamEvent.subject_kind == SUBJECT_KIND,
                StreamEvent.type == event_type(name),
            )
        )
    ).scalar_one()


async def test_decree_substitute_order(db_session, org, create_person):
    _, director, clerk = org
    deputy = await _deputy(db_session, create_person, director)
    await _away(db_session, director, deputy)
    today = clock.today()
    assert await substitution.decree_substitute(db_session, director.id, today) == (
        deputy.id,
        "7.10",
    )
    found = await _approver(db_session, clerk, 1_200_000)
    assert (found.reason, found.person_id) == ("covered", deputy.id)

    invoice = await _invoice(db_session, clerk, 1_200_000)
    await purchase_invoices.declare_performance(db_session, invoice, actor=clerk)
    await purchase_invoices.approve(db_session, invoice, actor=deputy)
    assert invoice.status == "approved"
    fields = (await _fact(db_session, "inkoopfactuur_goedgekeurd")).new_value["fields"]
    assert fields["basis"] == "decree"
    assert fields["substitutes_for"] == str(director.id)
    assert fields["article"] == "7.10"
    assert fields["chain"][0]["functie"] == "directeur"
    assert invoice.approval_proof["substitutes_for"] == str(director.id)


async def test_absent_substitute_is_skipped(db_session, org, create_person):
    boss, director, clerk = org
    deputy = await _deputy(db_session, create_person, director)
    other = await create_person("o@example.org", name="o", functions=[])
    await _away(db_session, director, deputy)
    await _away(db_session, deputy, other)
    today = clock.today()
    # 7.10 lid 3: with director and deputy both away, the director's manager.
    assert await substitution.decree_substitute(db_session, director.id, today) == (
        boss.id,
        "7.10",
    )
    found = await _approver(db_session, clerk, 1_200_000)
    assert (found.reason, found.person_id) == ("covered", boss.id)
    authority = await substitution.authority_for(
        db_session, boss.id, approval.SPEND, 1_200_000, KIND, today
    )
    assert authority is not None


async def test_temporary_receiver_with_lowest_covering_maximum_gets_task(
    db_session, org, create_person
):
    _, director, clerk = org
    a = await _titled(db_session, create_person, "a@example.org", "afdelingshoofd")
    b = await _titled(db_session, create_person, "b@example.org", "afdelingshoofd")
    await _temporary(db_session, director, a, 2_500_000)
    await _temporary(db_session, director, b, None)
    await _away(db_session, director, a)
    assert {
        row.receiver_id
        for row in await substitution.temporary_receivers(
            db_session, director.id, clock.today()
        )
    } == {a.id, b.id}

    small = await _approver(db_session, clerk, 1_200_000)
    large = await _approver(db_session, clerk, 6_000_000)
    assert (small.reason, small.person_id) == ("covered", a.id)
    assert (large.reason, large.person_id) == ("covered", b.id)

    invoice = await _invoice(db_session, clerk, 1_200_000)
    for person in (a, b):
        found = await purchase_invoices.authority(
            db_session, invoice, person.id, clock.today()
        )
        assert (found.basis, found.substitutes_for) == (
            "temporary_sub_mandate",
            director.id,
        )
        assert found.outcome.chain[-1].sub_mandate_id is not None
    big = await _invoice(db_session, clerk, 6_000_000)
    assert (
        await purchase_invoices.authority(db_session, big, a.id, clock.today()) is None
    )


async def test_after_absence_back_to_director(db_session, org, create_person):
    _, director, clerk = org
    a = await _titled(db_session, create_person, "a@example.org", "afdelingshoofd")
    b = await _titled(db_session, create_person, "b@example.org", "afdelingshoofd")
    await _temporary(db_session, director, a, 2_500_000)
    await _temporary(db_session, director, b, None)
    await _away(db_session, director, a)
    after = clock.today() + timedelta(days=8)
    for amount in (1_200_000, 6_000_000):
        found = await _approver(db_session, clerk, amount, after)
        assert (found.reason, found.person_id) == ("covered", director.id)


async def test_no_lapsed_notice_when_the_director_is_back(
    db_session, org, create_person
):
    _, director, clerk = org
    a = await _titled(db_session, create_person, "a@example.org", "afdelingshoofd")
    await _temporary(db_session, director, a, 2_500_000)
    await _away(db_session, director, a)
    invoice = await _invoice(db_session, clerk, 1_200_000)
    await purchase_invoices.declare_performance(db_session, invoice, actor=clerk)
    assert invoice.first_approver_id == a.id
    await engine.evaluate_purchase_invoices(db_session, {invoice.id})

    after = clock.today() + timedelta(days=8)
    service.clear_covers_cache()
    with clock.at(datetime.combine(after, time(9), tzinfo=UTC)):
        await engine.evaluate_purchase_invoices(db_session, {invoice.id}, today=after)
    found = {
        task.template_key: task
        for task in await tasks(db_session)
        if task.case_kind == "purchase_invoice" and task.is_open
    }
    assert set(found) == {"factuur.akkoord_geven"}
    assert found["factuur.akkoord_geven"].assignee_person_id == director.id


async def test_substitute_without_mandate_task_goes_on_in_line(
    db_session, org, create_person
):
    boss, director, clerk = org
    stand_in = await create_person("s@example.org", name="s", functions=[])
    await _away(db_session, director, stand_in)
    today = clock.today()
    # No plaatsvervangend directeur here: the decree names nobody grip can find.
    assert await substitution.decree_substitute(db_session, director.id, today) is None
    found = await _approver(db_session, clerk, 1_200_000)
    assert (found.reason, found.person_id) == ("covered", boss.id)
    invoice = await _invoice(db_session, clerk, 1_200_000)
    assert (
        await purchase_invoices.authority(db_session, invoice, stand_in.id, today)
        is None
    )
    own = await purchase_invoices.authority(db_session, invoice, boss.id, today)
    assert (own.basis, own.substitutes_for) == ("line", None)


async def test_substitute_with_own_covering_chain_approves_for_the_absent(
    db_session, org, create_person
):
    _, director, clerk = org
    peer = await _titled(db_session, create_person, "e@example.org", "directeur")
    await _away(db_session, director, peer)
    today = clock.today()
    invoice = await _invoice(db_session, clerk, 1_200_000)
    found = await purchase_invoices.authority(db_session, invoice, peer.id, today)
    assert (found.basis, found.substitutes_for) == ("absence", director.id)


def _substitution_fails(how):
    """The stub, except when asked who substitutes: then it fails or leaves
    the answer out."""
    stub = contract_engine(MAXIMA, substitutes=SUBSTITUTES)

    def evaluate(law_yaml, outputs, params, on, **kwargs):
        if "vervangende_functies" not in outputs:
            return stub(law_yaml, outputs, params, on, **kwargs)
        if how == "raise":
            raise regelrecht.RuleEngineError("down")
        result = stub(law_yaml, outputs, params, on, **kwargs)
        del result.outputs["vervangende_functies"]
        return result

    return evaluate


@pytest.mark.parametrize("how", ["raise", "omit"])
async def test_substitution_the_engine_cannot_answer_fails_closed(
    db_session, org, create_person, monkeypatch, how
):
    _, director, clerk = org
    deputy = await _deputy(db_session, create_person, director)
    await _away(db_session, director, deputy)
    service.clear_covers_cache()
    monkeypatch.setattr(regelrecht, "evaluate", _substitution_fails(how))
    today = clock.today()
    found = await _approver(db_session, clerk, 1_200_000)
    assert (found.reason, found.person_id) == ("unavailable", None)
    assert (
        await substitution.authority_for(
            db_session, deputy.id, approval.SPEND, 1_200_000, KIND, today
        )
        is None
    )
    assert await substitution.stands_in_by_decree(db_session, deputy.id, today) is False


async def test_only_the_absent_directors_own_deputy(db_session, org, create_person):
    boss, director, _ = org
    other = await _titled(
        db_session, create_person, "x@example.org", "directeur", manager_id=boss.id
    )
    others_deputy = await _deputy(db_session, create_person, other, "q@example.org")
    stand_in = await create_person("s@example.org", name="s", functions=[])
    await _away(db_session, director, stand_in)
    today = clock.today()
    # Only the other directie has a deputy: nobody is tied to the absent.
    assert await substitution.decree_substitute(db_session, director.id, today) is None
    own = await _deputy(db_session, create_person, director)
    assert await substitution.decree_substitute(db_session, director.id, today) == (
        own.id,
        "7.10",
    )
    assert (
        await substitution.authority_for(
            db_session, others_deputy.id, approval.SPEND, 1_200_000, KIND, today
        )
        is None
    )


async def test_two_tied_deputies_give_no_substitute(db_session, org, create_person):
    _, director, clerk = org
    first = await _deputy(db_session, create_person, director)
    await _deputy(db_session, create_person, director, "q@example.org")
    await _away(db_session, director, first)
    today = clock.today()
    assert await substitution.decree_substitute(db_session, director.id, today) is None
    found = await _approver(db_session, clerk, 1_200_000)
    assert found.person_id != first.id


async def test_hr_cannot_record_a_substitute_title(db_session, org, create_person):
    boss, _, _ = org
    await instance_settings.set_values(
        db_session, {service.HEAD_FUNCTION.key: "directeur-generaal"}, actor=None
    )
    hr = await create_person("hr@example.org", name="hr", functions=["hr"])
    newcomer = await create_person("n@example.org", name="n", functions=[])
    decider = LocalDecider(
        SqlRelationSource(db_session, instance_base_uri="https://grip.example")
    )

    async def may(subject, title):
        resource = replace(
            Resource.person(newcomer.id),
            properties=((PROPERTY_FUNCTION_TITLE, title),),
        )
        got = await decide(decider, subject, Action.RECORD_FUNCTION_TITLE, resource)
        return got.allowed

    by_hr = Subject.for_person(hr.id, frozenset({"hr"}))
    by_owner = Subject.for_person(boss.id, frozenset())
    assert not await may(by_hr, "Plaatsvervangend directeur")
    assert await may(by_owner, "Plaatsvervangend directeur")
    assert await may(by_hr, "afdelingshoofd")


async def test_substitute_cannot_grant_sub_mandate(db_session, org, create_person):
    _, director, _ = org
    deputy = await _deputy(db_session, create_person, director)
    await _away(db_session, director, deputy)
    decider = LocalDecider(
        SqlRelationSource(db_session, instance_base_uri="https://grip.example")
    )
    for giver in (deputy, director):
        got = await decide(
            decider,
            Subject.for_person(deputy.id, frozenset()),
            Action.GRANT_SUB_MANDATE,
            Resource.sub_mandate(None, giver.id),
        )
        assert not got.allowed
    got = await decide(
        decider,
        Subject.for_person(deputy.id, frozenset()),
        Action.GRANT_SUB_MANDATE,
        Resource.sub_mandate(None, deputy.id),
    )
    assert got.reason == "substitute_gives_no_sub_mandate"
    # The director himself still gives one before he goes.
    got = await decide(
        decider,
        Subject.for_person(director.id, frozenset()),
        Action.GRANT_SUB_MANDATE,
        Resource.sub_mandate(None, director.id),
    )
    assert got.allowed


async def _reject(db, invoice, actor):
    await purchase_invoices.reject(
        db,
        invoice,
        reason="Niet geleverd",
        follow_up="administratie",
        follow_up_person_id=None,
        actor=actor,
    )


async def test_decree_substitutes_rejection_is_overruled_above_the_absent(
    db_session, org, create_person
):
    boss, director, clerk = org
    deputy = await _deputy(db_session, create_person, director)
    await _away(db_session, director, deputy)
    invoice = await _invoice(db_session, clerk, 1_200_000)
    await purchase_invoices.declare_performance(db_session, invoice, actor=clerk)
    await _reject(db_session, invoice, deputy)
    assert invoice.rejected_for_id == director.id
    fields = (await _fact(db_session, "inkoopfactuur_afgekeurd")).new_value["fields"]
    assert fields["substitutes_for"] == str(director.id)
    view = await purchase_invoice_overview.view_of(db_session, invoice)
    assert view.above_rejector == (boss.id,)
    await purchase_invoices.overrule(
        db_session, invoice, argument="De levering is in orde", actor=boss
    )
    assert invoice.status == "approved"


async def test_colleagues_substitute_rejection_is_overruled_and_retracted(
    db_session, org, create_person
):
    _, director, clerk = org
    stand_in = await create_person("s@example.org", name="s", functions=[])
    await _away(db_session, clerk, stand_in)
    invoice = await _invoice(db_session, clerk, 1_200_000)
    await _reject(db_session, invoice, stand_in)
    assert (invoice.rejected_by_id, invoice.rejected_for_id) == (stand_in.id, clerk.id)
    fields = (await _fact(db_session, "inkoopfactuur_afgekeurd")).new_value["fields"]
    assert fields["substitutes_for"] == str(clerk.id)
    view = await purchase_invoice_overview.view_of(db_session, invoice)
    assert director.id in view.above_rejector

    # Back from his absence, the colleague takes the rejection back.
    await purchase_invoices.retract_rejection(db_session, invoice, actor=clerk)
    assert invoice.status == "awaiting"
    assert (invoice.rejected_by_id, invoice.rejected_for_id) == (None, None)

    await _reject(db_session, invoice, stand_in)
    await purchase_invoices.overrule(
        db_session, invoice, argument="De levering is in orde", actor=director
    )
    assert invoice.status == "approved"


async def test_recorder_stood_in_for_does_not_retract(db_session, org, create_person):
    _, _, clerk = org
    stand_in = await create_person("s@example.org", name="s", functions=[])
    await _away(db_session, clerk, stand_in)
    invoice = await _recorded_by(db_session, clerk, 1_200_000, clerk)
    await _reject(db_session, invoice, stand_in)
    assert invoice.rejected_for_id == clerk.id
    with pytest.raises(DomainValidationError, match="opgevoerd"):
        await purchase_invoices.retract_rejection(db_session, invoice, actor=clerk)
    assert invoice.status == "rejected"


async def test_statement_after_early_approval_says_whom_it_stood_in_for(
    db_session, org, create_person
):
    boss, director, clerk = org
    deputy = await _deputy(db_session, create_person, director)
    await _away(db_session, director, deputy)
    invoice = await _invoice(db_session, clerk, 1_200_000)
    await purchase_invoices.approve(db_session, invoice, actor=boss)
    await purchase_invoices.declare_performance(db_session, invoice, actor=deputy)
    assert invoice.status == "approved"
    fields = (await _fact(db_session, "prestatie_verklaard")).new_value["fields"]
    assert fields["substitutes_for"] == str(director.id)


async def _recorded_by(db, who, amount, recorder):
    item = await costs.create_cost_item(
        db, description="Hosting", actor=recorder, responsible_id=who.id
    )
    return await purchase_invoices.record(
        db,
        cost_item_id=item.id,
        supplier="Leverancier BV (voorbeeld)",
        invoice_number="2026-002",
        invoice_date=date(2026, 3, 10),
        amount_cents=amount,
        obligation_kind=KIND,
        document=PDF,
        actor=recorder,
    )


async def _open_invoice_tasks(db):
    return {
        task.template_key: task
        for task in await tasks(db)
        if task.case_kind == "purchase_invoice" and task.is_open
    }


async def test_recorder_who_covers_is_passed_over_for_the_next_in_line(db_session, org):
    boss, director, clerk = org
    invoice = await _recorded_by(db_session, clerk, 1_200_000, director)
    found = await purchase_invoices.derived_approver(db_session, invoice, clock.today())
    assert (found.reason, found.person_id) == ("covered", boss.id)
    await purchase_invoices.declare_performance(db_session, invoice, actor=clerk)
    assert invoice.first_approver_id == boss.id
    await engine.evaluate_purchase_invoices(db_session, {invoice.id})
    found_tasks = await _open_invoice_tasks(db_session)
    assert found_tasks["factuur.akkoord_geven"].assignee_person_id == boss.id
    await purchase_invoices.approve(db_session, invoice, actor=boss)
    assert invoice.status == "approved"


async def test_decree_substitute_who_recorded_is_skipped(
    db_session, org, create_person
):
    boss, director, clerk = org
    deputy = await _deputy(db_session, create_person, director)
    await _away(db_session, director, deputy)
    invoice = await _recorded_by(db_session, clerk, 1_200_000, deputy)
    today = clock.today()
    assert await substitution.decree_substitute(
        db_session, director.id, today, excluded={deputy.id}
    ) == (boss.id, "7.10")
    found = await purchase_invoices.derived_approver(db_session, invoice, today)
    assert (found.reason, found.person_id) == ("covered", boss.id)


async def test_temporary_receiver_who_recorded_is_skipped(
    db_session, org, create_person
):
    _, director, clerk = org
    a = await _titled(db_session, create_person, "a@example.org", "afdelingshoofd")
    b = await _titled(db_session, create_person, "b@example.org", "afdelingshoofd")
    await _temporary(db_session, director, a, 2_500_000)
    await _temporary(db_session, director, b, None)
    await _away(db_session, director, b)
    invoice = await _recorded_by(db_session, clerk, 1_200_000, a)
    found = await purchase_invoices.derived_approver(db_session, invoice, clock.today())
    assert (found.reason, found.person_id) == ("covered", b.id)


async def test_colleagues_substitute_declares_but_does_not_approve_on_absence(
    db_session, org, create_person
):
    _, director, clerk = org
    peer = await _titled(db_session, create_person, "e@example.org", "directeur")
    await _away(db_session, clerk, peer)
    today = clock.today()
    invoice = await _invoice(db_session, clerk, 1_200_000)
    assert (
        await purchase_invoices.authority(db_session, invoice, peer.id, today) is None
    )
    with pytest.raises(DomainValidationError):
        await purchase_invoices.approve(db_session, invoice, actor=peer)
    await purchase_invoices.declare_performance(db_session, invoice, actor=peer)
    assert (invoice.status, invoice.approved_by_id) == ("awaiting", None)
    fields = (await _fact(db_session, "prestatie_verklaard")).new_value["fields"]
    assert fields["substitutes_for"] == str(clerk.id)
    await purchase_invoices.approve(db_session, invoice, actor=director)
    assert invoice.status == "approved"
