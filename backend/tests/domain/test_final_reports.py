"""The final report: its internal shape and the draft taken from the assignment."""

from datetime import date
from decimal import Decimal

import pytest

from grip.calc import Month
from grip.services import assignments, month_close, quotes
from grip.services.errors import DomainValidationError
from grip.services.final_reports import (
    NotDelivered,
    draft,
    normalise,
    not_delivered_items,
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
    assert (
        out["agreed"] == ["A"] and out["delivered"] == ["B"] and out["summary"] is None
    )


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
    assert out["period"] is None and out["total_cost"] is None


def test_normalise_keeps_period_and_total_cost():
    period = {"start_date": "2026-01-01", "end_date": "2026-06-30"}
    cost = {"amount_cents": 123, "currency": "EUR"}
    out = normalise({"period": period, "total_cost": cost})
    assert out["period"] == period and out["total_cost"] == cost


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
    assert d["delivered"] == [] and d["not_delivered"] == []
    assert d["summary"] is None
