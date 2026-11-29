"""The assignments of the children, grouped per child. Pure: no database."""

from datetime import date
from typing import Any

from grip.federation.bridge.handover import ChildReading
from grip.services.children import ChildAssignment, overview_of


def _amount(cents: int) -> dict[str, Any]:
    return {"amount_cents": cents, "currency": "EUR"}


def _entry(
    name: str,
    status: str,
    *,
    budgeted: int = 0,
    used: int = 0,
    quoted: int | None = None,
    client: str | None = "Voorbeeldministerie",
    end: str | None = "2026-12-31",
) -> dict[str, Any]:
    assignment: dict[str, Any] = {
        "uri": f"https://grip.dochter.example/id/opdracht/{name}",
        "name": name,
        "kind": "external",
        "contractor": {
            "tooi_uri": "https://identifier.overheid.nl/tooi/id/x",
            "name": "Dochter",
        },
        "status": status,
        "period": {"start_date": "2026-01-01", "end_date": end},
        "context_uris": [],
    }
    assignment["client"] = (
        {"tooi_uri": "https://identifier.overheid.nl/tooi/id/y", "name": client}
        if client
        else None
    )
    return {
        "assignment": assignment,
        "quoted_amount": _amount(quoted) if quoted is not None else None,
        "budgeted": _amount(budgeted),
        "used": _amount(used),
        "available": _amount(budgeted - used),
    }


def _reading(*entries: dict[str, Any], problem: str | None = None) -> ChildReading:
    return ChildReading(
        peer_id="00000000000000000080",
        name="Voorbeelddienst",
        as_of=None if problem else date(2026, 11, 29),
        assignments=entries,
        problem=problem,
    )


def test_grouping_by_status_and_totals_over_running_only():
    reading = _reading(
        _entry("Concept", "draft", budgeted=900_000),
        _entry("Aangevraagd", "requested", budgeted=100_000),
        _entry("Offerte", "quoted", budgeted=200_000, quoted=200_000),
        _entry("Akkoord", "accepted", budgeted=1_000_000, used=0, quoted=1_000_000),
        _entry("Loopt", "in_progress", budgeted=250_050, used=120_000, client=None),
        _entry("Afgerond", "completed", budgeted=300_000, used=300_000),
        _entry("Verantwoord", "accounted", budgeted=400_000, used=400_000),
        _entry("Afgewezen", "rejected", budgeted=500_000),
        _entry("Geannuleerd", "cancelled", budgeted=600_000),
    )

    overview = overview_of(reading)

    assert overview.name == "Voorbeelddienst"
    assert overview.as_of == date(2026, 11, 29)
    assert overview.problem is None
    assert [a.name for a in overview.running] == ["Akkoord", "Loopt"]
    assert [a.name for a in overview.potential] == ["Aangevraagd", "Offerte"]
    assert [a.name for a in overview.done] == ["Afgerond", "Verantwoord"]
    assert overview.budgeted_cents == 1_000_000 + 250_050
    assert overview.used_cents == 120_000
    assert overview.running[1] == ChildAssignment(
        name="Loopt",
        status="in_progress",
        start_date=date(2026, 1, 1),
        end_date=date(2026, 12, 31),
        client_name=None,
        budgeted_cents=250_050,
        used_cents=120_000,
        quoted_cents=None,
    )
    assert overview.running[0].client_name == "Voorbeeldministerie"
    assert overview.running[0].quoted_cents == 1_000_000


def test_a_running_assignment_without_a_budget_holds_its_quote_amount():
    reading = _reading(
        _entry("Met offerte", "in_progress", used=30_000, quoted=500_000),
        _entry("Zonder offerte", "accepted", used=10_000),
        _entry("Begroot", "in_progress", budgeted=1_000_000, quoted=900_000),
        _entry("Potentieel", "quoted", quoted=200_000),
        _entry("Afgerond", "completed", used=5_000, quoted=100_000),
    )

    overview = overview_of(reading)

    quoted, bare, budgeted = overview.running
    assert (quoted.budgeted_cents, quoted.budget_missing) == (500_000, True)
    assert (bare.budgeted_cents, bare.budget_missing) == (0, True)
    assert (budgeted.budgeted_cents, budgeted.budget_missing) == (1_000_000, False)
    assert overview.budgeted_cents == 500_000 + 1_000_000
    assert overview.used_cents == 40_000
    # Only a running assignment counts as having no budget.
    assert not overview.potential[0].budget_missing
    assert overview.potential[0].budgeted_cents == 0
    assert not overview.done[0].budget_missing
    assert overview.done[0].budgeted_cents == 0


def test_an_open_period_has_no_end_date():
    overview = overview_of(_reading(_entry("Open", "in_progress", end=None)))
    (running,) = overview.running
    assert running.start_date == date(2026, 1, 1)
    assert running.end_date is None


def test_a_child_without_running_assignments_totals_zero():
    overview = overview_of(_reading(_entry("Aangevraagd", "requested", budgeted=1)))
    assert overview.running == ()
    assert (overview.budgeted_cents, overview.used_cents) == (0, 0)


def test_a_child_with_a_problem_has_no_figures():
    for problem in ("unreachable", "refused", "bad_answer"):
        overview = overview_of(_reading(problem=problem))
        assert overview.problem == problem
        assert overview.name == "Voorbeelddienst"
        assert overview.as_of is None
        assert overview.running == overview.potential == overview.done == ()
        assert overview.budgeted_cents is None
        assert overview.used_cents is None
