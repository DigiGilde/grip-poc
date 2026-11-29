"""The final report: its internal shape and the draft taken from the assignment."""

from datetime import date
from decimal import Decimal
from uuid import NAMESPACE_URL, uuid5

import pytest

from grip.calc import Month
from grip.core import clock
from grip.services import assignments, month_close, quotes, terms
from grip.services.canonical import canonical_json, hash_of
from grip.services.errors import DomainValidationError
from grip.services.final_reports import (
    NotDelivered,
    draft,
    identity,
    message,
    normalise,
    not_delivered_items,
    open_months,
)


def test_normalise_strips_and_drops_empty_lines():
    out = normalise(
        {
            "agreed": [" A ", ""],
            "delivered": ["B"],
            "not_delivered": [],
            "summary": "  ",
        }
    )
    assert out["agreed"] == ["A"]
    assert out["delivered"] == ["B"]
    assert out["summary"] is None


def test_normalise_refuses_an_empty_description():
    with pytest.raises(DomainValidationError, match="omschrijving"):
        normalise({"not_delivered": [{"description": "  ", "reason": "x"}]})


def test_normalise_keeps_reason_optional():
    out = normalise({"not_delivered": [{"description": "Koppeling", "reason": ""}]})
    assert out["not_delivered"] == [{"description": "Koppeling", "reason": None}]


def test_normalise_trims_text_and_reads_the_old_string_form():
    out = normalise(
        {
            "summary": " Klaar ",
            "not_delivered": [
                "Oud",
                {"description": " Nieuw ", "reason": " Geen tijd "},
            ],
        }
    )
    assert out["summary"] == "Klaar"
    assert out["not_delivered"] == [
        {"description": "Oud", "reason": None},
        {"description": "Nieuw", "reason": "Geen tijd"},
    ]
    assert out["period"] is None
    assert out["total_cost"] is None


def test_normalise_keeps_period_and_total_cost():
    period = {"start_date": "2026-01-01", "end_date": "2026-06-30"}
    cost = {"amount_cents": 123, "currency": "EUR"}
    out = normalise({"period": period, "total_cost": cost})
    assert out["period"] == period
    assert out["total_cost"] == cost


def test_old_reports_with_strings_still_read():
    assert not_delivered_items(["Koppeling"]) == (NotDelivered("Koppeling", None),)


def test_new_reports_read_with_and_without_reason():
    items = not_delivered_items(
        [{"description": "A", "reason": "B"}, {"description": "C"}, "", None]
    )
    assert items == (NotDelivered("A", "B"), NotDelivered("C", None))
    assert not_delivered_items(None) == ()


@pytest.fixture
async def completed_assignment(
    db_session,
    rate_cards,
    beheerder,
    make_person,
    make_assignment,
    add_personnel_line,
):
    person = await make_person(14)
    assignment = await make_assignment(end_date=date(2026, 6, 30))
    line = await add_personnel_line(
        assignment, fte="1", start=date(2026, 1, 1), end=date(2026, 6, 30)
    )
    await assignments.add_allocation(
        db_session,
        line.id,
        person.id,
        start_date=date(2026, 1, 1),
        end_date=date(2026, 6, 30),
        fte_pct=Decimal(100),
        actor=beheerder,
    )
    quote = await quotes.issue_quote(db_session, assignment.id, actor=beheerder)
    await quotes.accept_quote(
        db_session,
        quote.id,
        quote_hash=quote.snapshot_hash,
        signer_name="Tekenaar Voorbeeld",
        signer_email="tekenaar@opdrachtgever.example",
        organisation={"name": "Voorbeeldministerie"},
        form="uploaded_pdf",
        document_sha256="0" * 64,
        actor=beheerder,
    )
    await assignments.transition(
        db_session, assignment.id, "in_progress", actor=beheerder
    )
    for month in range(1, 7):
        await month_close.close_month(
            db_session, assignment.id, Month(2026, month), actor=beheerder
        )
    await assignments.transition(
        db_session, assignment.id, "completed", actor=beheerder
    )
    return assignment


async def test_draft_fills_agreed_period_and_cost(db_session, completed_assignment):
    d = await draft(db_session, completed_assignment.id)
    assert d["agreed"] == ["Productmanager"]
    assert d["period"] == {"start_date": "2026-01-01", "end_date": "2026-06-30"}
    assert d["total_cost"]["currency"] == "EUR"
    assert d["total_cost"]["amount_cents"] == 6 * 18_000_00
    assert d["delivered"] == []
    assert d["not_delivered"] == []
    assert d["summary"] is None
    assert d["open_months"] == []


async def test_draft_names_the_open_months(db_session, completed_assignment, reopen):
    await reopen(completed_assignment, date(2026, 3, 1))
    d = await draft(db_session, completed_assignment.id)
    assert d["open_months"] == ["2026-03-01"]


async def test_a_revision_starts_from_the_last_issued_report(
    db_session, completed_assignment
):
    issued = {
        "agreed": ["Productmanager", "Advies"],
        "delivered": ["Productvisie"],
        "not_delivered": [{"description": "Advies", "reason": "Niet gevraagd"}],
        "summary": "Eerste versie.",
    }
    await assignments.issue_final_report(
        db_session, completed_assignment.id, issued, actor=None
    )
    await assignments.issue_final_report(
        db_session,
        completed_assignment.id,
        {**issued, "summary": "Tweede versie."},
        actor=None,
    )

    d = await draft(db_session, completed_assignment.id)
    assert d["agreed"] == ["Productmanager", "Advies"]
    assert d["delivered"] == ["Productvisie"]
    assert d["not_delivered"] == [{"description": "Advies", "reason": "Niet gevraagd"}]
    assert d["summary"] == "Tweede versie."
    assert d["period"] == {"start_date": "2026-01-01", "end_date": "2026-06-30"}
    assert d["total_cost"]["amount_cents"] == 6 * 18_000_00


async def test_a_report_that_names_nothing_is_refused(db_session, completed_assignment):
    with pytest.raises(DomainValidationError) as refused:
        await assignments.issue_final_report(
            db_session,
            completed_assignment.id,
            {"agreed": ["Productmanager"], "delivered": [" "], "summary": "Klaar."},
            actor=None,
        )
    assert str(refused.value) == "Noem wat is geleverd of wat niet is geleverd."


@pytest.fixture
def reopen(db_session, beheerder):
    async def _reopen(assignment, month: date):
        await month_close.reopen_month(
            db_session,
            assignment.id,
            Month(month.year, month.month),
            actor=beheerder,
            reason="Correctie",
        )

    return _reopen


@pytest.fixture
async def assignment_until_this_month(
    db_session, rate_cards, beheerder, make_person, make_assignment, add_personnel_line
):
    person = await make_person(14)
    first = clock.today().replace(day=1)
    assignment = await make_assignment(start_date=first)
    line = await add_personnel_line(assignment, fte="1", start=first, end=first)
    await assignments.add_allocation(
        db_session,
        line.id,
        person.id,
        start_date=first,
        end_date=first,
        fte_pct=Decimal(100),
        actor=beheerder,
    )
    return assignment


@pytest.fixture
async def assignment_with_only_costs(
    db_session, rate_cards, beheerder, make_assignment
):
    assignment = await make_assignment()
    await assignments.add_budget_line(
        db_session,
        assignment.id,
        description="Hosting",
        kind="fixed",
        amount_cents=15_000_00,
        year=2026,
        actor=beheerder,
    )
    return assignment


async def test_open_months_counts_a_reopened_month(
    db_session, completed_assignment, reopen
):
    await reopen(completed_assignment, date(2026, 3, 1))
    assert await open_months(db_session, completed_assignment.id) == (date(2026, 3, 1),)


async def test_open_months_is_empty_when_all_are_closed(
    db_session, completed_assignment
):
    assert await open_months(db_session, completed_assignment.id) == ()


async def test_open_months_includes_the_current_month(
    db_session, assignment_until_this_month
):
    first = clock.today().replace(day=1)
    assert await open_months(db_session, assignment_until_this_month.id) == (first,)


async def test_no_inzet_no_open_months(db_session, assignment_with_only_costs):
    assert await open_months(db_session, assignment_with_only_costs.id) == ()


def test_the_report_hash_covers_the_message_without_its_id():
    report = {
        **normalise(
            {
                "delivered": ["Koppeling met register Bèta"],
                "not_delivered": [
                    {"description": "Handleiding", "reason": "Té laat"},
                    {"description": "Training", "reason": None},
                ],
                "summary": 'Opgeleverd: é, ü, € en "meer".',
            }
        ),
        "issued_at": "2026-11-28T10:00:00+00:00",
    }
    uri = "https://grip.opdrachtgever.example/id/opdracht/3f2a8c54"
    sent = terms.to_contract(message(uri, report))
    assert sent[terms.term("assignment_uri")] == uri
    assert sent[terms.term("issued_at")] == report["issued_at"]
    assert terms.term("period") not in sent
    assert "id" not in sent
    assert sent[terms.term("not_delivered")][1] == {
        terms.term("description"): "Training"
    }
    digest = hash_of(canonical_json(sent))
    assert identity(uri, report) == (uuid5(NAMESPACE_URL, f"{uri}#{digest}"), digest)
