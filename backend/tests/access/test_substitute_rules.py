"""The rights of the substitute in an absence: the work without a mandate.

During the absence he may do in place of the absent person: the monthly
close and recording the invoice of an assignment the absent owns or manages,
and the statement on an invoice of which the absent is the responsible
colleague. He reads what that work needs, and nothing else. On a vacancy
where the absent is named he reads but does not decide: there the substitute
under the decree and whoever is above the absent in the line decide.
"""

from __future__ import annotations

from uuid import uuid4

import pytest

from grip.access import (
    Action,
    AssignmentRole,
    DataClass,
    InMemoryRelationSource,
    LocalDecider,
    Resource,
    Subject,
    decide,
)
from grip.access.purchase_invoices import invoice_resource
from grip.access.vacancies import vacancy_resource

B = DataClass.ASSIGNMENT_FINANCIAL


class World:
    def __init__(self) -> None:
        self.absent, self.substitute, self.other = uuid4(), uuid4(), uuid4()
        self.assignment, self.vacancy = uuid4(), uuid4()
        self.invoice, self.cost_item = uuid4(), uuid4()
        self.relations = InMemoryRelationSource(
            assignment_roles={(self.absent, self.assignment): AssignmentRole.MANAGER},
            substituting={self.substitute: frozenset({self.absent})},
        )
        self.decider = LocalDecider(self.relations)
        self.subjects = {
            "absent": Subject.for_person(self.absent),
            "substitute": Subject.for_person(self.substitute),
            "other": Subject.for_person(self.other),
        }

    def back(self) -> None:
        """The absence is over: he replaces nobody today."""
        self.relations.substituting = {}

    async def who(self, action, resource, data_class=None) -> dict[str, str]:
        found = {}
        for name, subject in self.subjects.items():
            decision = await decide(self.decider, subject, action, resource, data_class)
            if decision.allowed:
                found[name] = decision.reason
        return found


@pytest.fixture
def world() -> World:
    return World()


def _vacancy(world: World, kind: str) -> Resource:
    return vacancy_resource(
        world.vacancy,
        named={"approval": world.absent, "hr_advice": world.other},
        decision_kind=kind,
    )


async def test_the_substitute_reads_but_does_not_decide_on_a_vacancy(world) -> None:
    # A vacancy is no work under a mandate: the freely chosen substitute does
    # not decide in place of the absent (owner, 30 November 2026).
    assert await world.who(Action.RECORD_DECISION, _vacancy(world, "approval")) == {
        "absent": "relation:named_decider",
    }
    # He reads the vacancy of the task he sees, names included; he does not
    # edit it.
    resource = _vacancy(world, "approval")
    for data_class in (DataClass.STAFFING, DataClass.STAFFING_COUNTS):
        assert "substitute" in await world.who(Action.READ, resource, data_class)
    assert "substitute" not in await world.who(Action.EDIT, resource)
    assert "substitute" not in await world.who(Action.REVIEW_TEXT, resource)


async def test_by_decree_or_from_above_in_the_line_one_decides(world) -> None:
    decree, above = uuid4(), uuid4()
    world.relations.acting_for_absent = {
        (decree, world.absent): "decree_substitute",
        (above, world.absent): "line_above_absent",
    }
    world.subjects["decree"] = Subject.for_person(decree)
    world.subjects["above"] = Subject.for_person(above)
    resource = _vacancy(world, "approval")
    assert await world.who(Action.RECORD_DECISION, resource) == {
        "absent": "relation:named_decider",
        "decree": "relation:decree_substitute",
        "above": "relation:line_above_absent",
    }
    for data_class in (DataClass.STAFFING, DataClass.STAFFING_COUNTS):
        found = await world.who(Action.READ, resource, data_class)
        assert {"decree", "above"} <= set(found)
    assert {"decree", "above"}.isdisjoint(await world.who(Action.EDIT, resource))
    # Named for another decision: not theirs.
    assert {"decree", "above"}.isdisjoint(
        await world.who(Action.RECORD_DECISION, _vacancy(world, "hr_advice"))
    )
    # The absence is over: the relation says nothing any more.
    world.relations.acting_for_absent = {}
    assert {"decree", "above"}.isdisjoint(
        await world.who(Action.RECORD_DECISION, resource)
    )
    assert {"decree", "above"}.isdisjoint(
        await world.who(Action.READ, resource, DataClass.STAFFING_COUNTS)
    )


async def test_the_substitute_closes_months_and_records_invoices(world) -> None:
    resource = Resource.assignment(world.assignment)
    for action in (Action.CLOSE_MONTH, Action.RECORD_INVOICE):
        assert await world.who(action, resource) == {
            "absent": "relation:manager",
            "substitute": "relation:substitute",
        }
    # Nothing else that managing the assignment brings.
    for action in (
        Action.ISSUE_QUOTE,
        Action.DELIVER_REPORT,
        Action.MANAGE_ROLES,
        Action.CLOSE_DOSSIER,
        Action.GIVE_BILLING_DETAILS,
    ):
        assert "substitute" not in await world.who(action, resource), action
    for data_class in (B, DataClass.ASSIGNMENT_BASIC, DataClass.STAFFING):
        assert "substitute" not in await world.who(Action.EDIT, resource, data_class)


async def test_the_substitute_reads_what_the_close_shows(world) -> None:
    resource = Resource.assignment(world.assignment)
    for data_class in (
        DataClass.ASSIGNMENT_BASIC,
        B,
        DataClass.STAFFING,
        DataClass.STAFFING_ROSTER,
    ):
        assert await world.who(Action.READ, resource, data_class) == {
            "absent": "relation:manager",
            "substitute": "relation:substitute",
        }, data_class
    # Not the rate or cost of a person: closing a month does not need it.
    for data_class in (
        DataClass.PERSON_RATE,
        DataClass.RATE_MISMATCH_SIGNAL,
        DataClass.PERSON_COST,
        DataClass.PERSON_KPI,
    ):
        assert "substitute" not in await world.who(Action.READ, resource, data_class)
    allocation = Resource.allocation(world.assignment, uuid4())
    for data_class in (DataClass.STAFFING, DataClass.PERSON_RATE):
        assert "substitute" not in await world.who(Action.READ, allocation, data_class)
    # Another assignment, or a quote of this one: nothing.
    elsewhere = Resource.assignment(uuid4())
    assert "substitute" not in await world.who(
        Action.READ, elsewhere, DataClass.ASSIGNMENT_BASIC
    )
    quote = Resource.quote(uuid4(), world.assignment)
    assert "substitute" not in await world.who(Action.READ, quote, B)


def _invoice(world: World, **values) -> Resource:
    values.setdefault("status", "awaiting")
    return invoice_resource(
        world.invoice,
        world.cost_item,
        colleague_id=world.absent,
        line=[world.absent, uuid4()],
        recorded_by_id=uuid4(),
        **values,
    )


async def test_the_substitute_of_the_colleague_declares_the_performance(world) -> None:
    resource = _invoice(world)
    assert await world.who(Action.DECLARE_PERFORMANCE, resource) == {
        "absent": "relation:colleague",
        "substitute": "relation:substitute",
    }
    assert "substitute" in await world.who(Action.READ, resource, B)
    assert "substitute" not in await world.who(
        Action.APPROVE_PURCHASE_INVOICE, resource
    )
    # Whoever recorded it declares nothing on it, also not as a substitute.
    recorded = invoice_resource(
        world.invoice,
        world.cost_item,
        colleague_id=world.absent,
        recorded_by_id=world.substitute,
        status="awaiting",
    )
    assert "substitute" not in await world.who(Action.DECLARE_PERFORMANCE, recorded)


async def test_the_substitute_reads_an_invoice_only_while_it_is_open(world) -> None:
    for status in ("approved", "paid", "withdrawn", "replaced"):
        resource = _invoice(world, status=status)
        assert "substitute" not in await world.who(Action.READ, resource, B), status
    assert "substitute" in await world.who(
        Action.READ, _invoice(world, status="rejected"), B
    )


async def test_after_the_absence_the_substitute_has_nothing(world) -> None:
    world.back()
    resources = [
        (Action.RECORD_DECISION, _vacancy(world, "approval"), None),
        (Action.READ, _vacancy(world, "approval"), DataClass.STAFFING_COUNTS),
        (Action.CLOSE_MONTH, Resource.assignment(world.assignment), None),
        (Action.RECORD_INVOICE, Resource.assignment(world.assignment), None),
        (
            Action.READ,
            Resource.assignment(world.assignment),
            DataClass.ASSIGNMENT_BASIC,
        ),
        (Action.DECLARE_PERFORMANCE, _invoice(world), None),
        (Action.READ, _invoice(world), B),
    ]
    for action, resource, data_class in resources:
        assert "substitute" not in await world.who(action, resource, data_class), action


async def test_the_follow_up_reads_only_while_the_rejection_stands(world) -> None:
    support = uuid4()
    world.subjects["support"] = Subject.for_person(support)
    rejected = _invoice(world, status="rejected", follow_up_person_id=support)
    found = await world.who(Action.READ, rejected, B)
    assert found.get("support") == "relation:follow_up"
    # Overruled, withdrawn, replaced or taken back: no longer his.
    for status in ("awaiting", "approved", "paid", "withdrawn", "replaced"):
        handled = _invoice(world, status=status, follow_up_person_id=support)
        assert "support" not in await world.who(Action.READ, handled, B), status
