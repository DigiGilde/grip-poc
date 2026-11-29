"""The totals an agency gives its owner: groups and small-group suppression.

Pure: no database, no clock.
"""

from __future__ import annotations

from grip.services.agency_overview import (
    GroupTotals,
    OverviewRow,
    group_totals,
    suppress,
)


def _running(group: str, count: int, *, unpriced: int = 0) -> list[OverviewRow]:
    rows = [
        OverviewRow("in_progress", "government", group, 100_00, 40_00)
        for _ in range(count - unpriced)
    ]
    rows += [
        OverviewRow("accepted", "government", group, None, None)
        for _ in range(unpriced)
    ]
    return rows


def _by_brand(rows: list[OverviewRow]) -> dict[str, GroupTotals]:
    groups = suppress(group_totals(rows, lambda row: row.brand))
    return {group.key: group for group in groups}


def test_a_group_below_three_shows_no_amounts():
    groups = _by_brand(_running("a", 1) + _running("b", 4))

    assert groups["a"].running == 1
    assert groups["a"].budgeted_cents is None and groups["a"].used_cents is None
    # The only other group loses its amounts too, or the small one follows
    # from the total of the other grouping.
    assert groups["b"].running == 4
    assert groups["b"].budgeted_cents is None and groups["b"].used_cents is None


def test_secondary_suppression_takes_the_smallest_other_group():
    groups = _by_brand(_running("a", 2) + _running("b", 3) + _running("c", 5))

    assert groups["a"].budgeted_cents is None
    assert groups["b"].budgeted_cents is None
    assert groups["c"].budgeted_cents == 5 * 100_00
    assert groups["c"].used_cents == 5 * 40_00


def test_secondary_suppression_breaks_a_tie_on_the_key():
    groups = _by_brand(_running("a", 1) + _running("c", 4) + _running("b", 4))

    assert groups["a"].budgeted_cents is None
    assert groups["b"].budgeted_cents is None
    assert groups["c"].budgeted_cents == 4 * 100_00


def test_two_small_groups_take_no_other_group_along():
    groups = _by_brand(_running("a", 1) + _running("b", 2) + _running("c", 3))

    assert groups["a"].budgeted_cents is None
    assert groups["b"].budgeted_cents is None
    assert groups["c"].budgeted_cents == 3 * 100_00


def test_no_small_group_keeps_all_amounts():
    groups = _by_brand(_running("a", 3) + _running("b", 4))

    assert groups["a"].budgeted_cents == 3 * 100_00
    assert groups["a"].used_cents == 3 * 40_00
    assert groups["b"].budgeted_cents == 4 * 100_00
    assert groups["b"].used_cents == 4 * 40_00


def test_a_single_small_group_shows_no_amounts():
    groups = _by_brand(_running("a", 2))

    assert groups["a"].running == 2
    assert groups["a"].budgeted_cents is None


def test_unpriced_counts_without_amount():
    groups = _by_brand(_running("a", 4, unpriced=1))

    assert groups["a"].running == 4
    assert groups["a"].without_amount == 1
    assert groups["a"].budgeted_cents == 3 * 100_00
    assert groups["a"].used_cents == 3 * 40_00


def test_potential_and_done_are_counted_without_amounts():
    rows = _running("a", 3) + [
        OverviewRow("requested", "government", "a", None, None),
        OverviewRow("quoted", "government", "a", 500_00, 0),
        OverviewRow("completed", "government", "a", 700_00, 700_00),
        OverviewRow("accounted", "government", "a", None, None),
    ]

    (group,) = suppress(group_totals(rows, lambda row: row.brand))

    assert (group.running, group.potential, group.done) == (3, 2, 2)
    assert group.without_amount == 0
    assert group.budgeted_cents == 3 * 100_00
    assert group.used_cents == 3 * 40_00


def test_other_statuses_are_not_counted():
    rows = _running("a", 3) + [
        OverviewRow("draft", "government", "a", None, None),
        OverviewRow("rejected", "government", "a", None, None),
        OverviewRow("cancelled", "government", "b", None, None),
    ]

    groups = _by_brand(rows)

    assert set(groups) == {"a"}
    assert (groups["a"].running, groups["a"].potential, groups["a"].done) == (3, 0, 0)


def test_groups_follow_the_key():
    rows = [
        *_running("x", 3),
        OverviewRow("accepted", "third_party", "x", 100_00, 0),
    ]

    groups = suppress(group_totals(rows, lambda row: row.client_kind))

    assert [(g.key, g.running) for g in groups] == [
        ("government", 3),
        ("third_party", 1),
    ]
