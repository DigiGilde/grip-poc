"""The access rules for purchase invoices: who may do what, per action."""

from __future__ import annotations

from uuid import uuid4

import pytest

from grip.access import (
    Action,
    DataClass,
    InMemoryRelationSource,
    LocalDecider,
    Resource,
    Subject,
    decide,
)
from grip.access.purchase_invoices import invoice_resource

B = DataClass.ASSIGNMENT_FINANCIAL


class World:
    def __init__(self) -> None:
        self.invoice, self.cost_item = uuid4(), uuid4()
        self.colleague, self.lead, self.director = uuid4(), uuid4(), uuid4()
        self.above, self.recorder, self.owner = uuid4(), uuid4(), uuid4()
        self.relations = InMemoryRelationSource(
            organisation_owners={self.owner},
            invoice_authorities={
                (self.lead, self.invoice): "mandate:line",
                (self.above, self.invoice): "mandate:line",
            },
        )
        self.decider = LocalDecider(self.relations)
        self.subjects = {
            "administratie": Subject.for_person(self.recorder, {"administratie"}),
            "beheerder": Subject.for_person(uuid4(), {"beheerder"}),
            "colleague": Subject.for_person(self.colleague),
            "lead": Subject.for_person(self.lead),
            "above": Subject.for_person(self.above),
            "director": Subject.for_person(self.director),
            "owner": Subject.for_person(self.owner),
            "lezer": Subject.for_person(uuid4(), {"lezer"}),
            "planner": Subject.for_person(uuid4(), {"planner"}),
            "nobody": Subject.for_person(uuid4()),
            "guest": Subject.for_guest(email="gast@klant.example"),
            "peer": Subject.for_peer("00000000000000000010"),
        }

    def resource(self, **overrides):
        values = {
            "colleague_id": self.colleague,
            "line": [self.colleague, self.lead, self.director],
            "recorded_by_id": self.recorder,
        }
        values.update(overrides)
        return invoice_resource(self.invoice, self.cost_item, **values)

    async def who(self, action, resource=None, data_class=None) -> set[str]:
        resource = resource or self.resource()
        return {
            name
            for name, subject in self.subjects.items()
            if await decide(self.decider, subject, action, resource, data_class)
        }


@pytest.fixture
def world() -> World:
    return World()


async def test_only_administratie_records(world) -> None:
    for resource in (world.resource(), invoice_resource(None, world.cost_item)):
        assert await world.who(Action.RECORD_PURCHASE_INVOICE, resource) == {
            "administratie"
        }


async def test_colleague_and_authority_declare_performance(world) -> None:
    assert await world.who(Action.DECLARE_PERFORMANCE) == {
        "colleague",
        "lead",
        "above",
    }


async def test_only_authority_approves(world) -> None:
    assert await world.who(Action.APPROVE_PURCHASE_INVOICE) == {"lead", "above"}


async def test_whoever_recorded_or_paid_declares_and_approves_nothing(world) -> None:
    world.relations.invoice_authorities[(world.recorder, world.invoice)] = (
        "mandate:line"
    )
    for action in (Action.DECLARE_PERFORMANCE, Action.APPROVE_PURCHASE_INVOICE):
        assert "administratie" not in await world.who(action)
    payer = world.resource(paid_by_id=world.lead)
    assert "lead" not in await world.who(Action.APPROVE_PURCHASE_INVOICE, payer)
    colleague_recorded = world.resource(recorded_by_id=world.colleague)
    assert "colleague" not in await world.who(
        Action.DECLARE_PERFORMANCE, colleague_recorded
    )


async def test_an_invoice_that_does_not_exist_yet_is_not_declared(world) -> None:
    resource = invoice_resource(None, world.cost_item)
    for action in (Action.DECLARE_PERFORMANCE, Action.APPROVE_PURCHASE_INVOICE):
        assert await world.who(action, resource) == set()


async def test_reading_class_b(world) -> None:
    assert await world.who(Action.READ, data_class=B) == {
        "administratie",
        "beheerder",
        "colleague",
        "lead",
        "director",
        "owner",
        "above",
    }


async def test_the_colleague_chosen_to_follow_up_reads_class_b(world) -> None:
    support = uuid4()
    world.subjects["support"] = Subject.for_person(support)
    resource = world.resource(follow_up_person_id=support, status="rejected")
    assert "support" in await world.who(Action.READ, resource, B)
    assert "support" not in await world.who(Action.READ, data_class=B)
    for action in (Action.DECLARE_PERFORMANCE, Action.APPROVE_PURCHASE_INVOICE):
        assert "support" not in await world.who(action, resource)


async def test_who_reads_a_cost_item_with_invoices() -> None:
    own, external = uuid4(), uuid4()
    colleague, approver, admin, nobody = uuid4(), uuid4(), uuid4(), uuid4()
    relations = InMemoryRelationSource(
        own_cost_items={own},
        cost_item_responsibles={(colleague, own)},
        cost_item_invoice_readers={(approver, own)},
    )
    decider = LocalDecider(relations)
    subjects = {
        "colleague": Subject.for_person(colleague),
        "approver": Subject.for_person(approver),
        "administratie": Subject.for_person(admin, {"administratie"}),
        "nobody": Subject.for_person(nobody),
    }

    async def readers(resource) -> dict[str, str]:
        found = {}
        for name, subject in subjects.items():
            decision = await decide(decider, subject, Action.READ, resource, B)
            if decision.allowed:
                found[name] = decision.reason
        return found

    assert await readers(Resource.cost_item(own)) == {
        "colleague": "relation:responsible",
        "approver": "relation:invoice_reader",
        "administratie": "function:administratie",
    }
    # Not an own item, and no item at all: the administratie sees nothing more.
    assert await readers(Resource.cost_item(external)) == {}
    assert await readers(Resource.cost_item(uuid4())) == {}
    for name, subject in subjects.items():
        for resource in (Resource.cost_item(own), Resource.cost_item(None)):
            assert not await decide(decider, subject, Action.EDIT, resource, B), name
    for data_class in (DataClass.ASSIGNMENT_BASIC, DataClass.STAFFING):
        assert await readers_of_class(decider, subjects, own, data_class) == set()


async def readers_of_class(decider, subjects, item, data_class) -> set[str]:
    return {
        name
        for name, subject in subjects.items()
        if await decide(
            decider, subject, Action.READ, Resource.cost_item(item), data_class
        )
    }


@pytest.mark.parametrize("data_class", [c for c in DataClass if c is not B])
async def test_no_other_class_is_readable(world, data_class) -> None:
    assert await world.who(Action.READ, data_class=data_class) == set()


async def test_reading_needs_a_class(world) -> None:
    assert await world.who(Action.READ) == set()


async def test_lezer_planner_and_outsiders_read_nothing(world) -> None:
    readers = await world.who(Action.READ, data_class=B)
    assert not {"lezer", "planner", "nobody", "guest", "peer"} & readers


@pytest.mark.parametrize(
    "action", [Action.EDIT, Action.MANAGE_USERS, Action.CLOSE_MONTH]
)
async def test_other_actions_do_not_apply(world, action) -> None:
    assert await world.who(action, data_class=B) == set()
