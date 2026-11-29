"""A parent or a child is also a counterpart for assignment traffic.

The peer branch of ``decide()`` answers for a peer with role ``parent`` or
``child`` what it answers for a ``counterpart`` with the same relations. A
parent keeps on top of that what it reads of its child by right (ADR 0016,
ADR 0064); a child gets nothing more.
"""

from uuid import uuid4

import pytest

from grip.access import (
    Action,
    Context,
    DataClass,
    PeerRole,
    Resource,
    Subject,
    decide,
)
from tests.access.test_owner_agency_counterpart import PEER, _decider, _questions


@pytest.mark.parametrize("role", [PeerRole.PARENT, PeerRole.CHILD])
async def test_parent_and_child_act_as_counterpart(role):
    client_of, contractor_of, quote, requested = uuid4(), uuid4(), uuid4(), uuid4()
    counterpart = _decider(PeerRole.COUNTERPART, client_of, contractor_of, requested)
    other = _decider(role, client_of, contractor_of, requested)
    subject = Subject.for_peer(PEER)

    allowed = 0
    for action, resource, data_class, context in _questions(
        client_of, contractor_of, quote, requested
    ):
        expected = await decide(
            counterpart, subject, action, resource, data_class, context
        )
        actual = await decide(other, subject, action, resource, data_class, context)
        if role is PeerRole.PARENT and action is Action.READ:
            # What a counterpart reads, a parent reads; the rest only as parent.
            assert actual.allowed or not expected.allowed, (
                action,
                resource,
                data_class,
                context,
            )
            if actual.allowed and not expected.allowed:
                assert actual.reason == "relation:parent"
        else:
            assert actual == expected, (role, action, resource, data_class, context)
        allowed += expected.allowed
    assert allowed > 0


@pytest.mark.parametrize("role", [PeerRole.PARENT, PeerRole.CHILD])
async def test_the_other_side_of_a_parent_and_child_deals_as_client_and_contractor(
    role,
):
    client_of, contractor_of, quote, requested = uuid4(), uuid4(), uuid4(), uuid4()
    decider = _decider(role, client_of, contractor_of, requested)
    subject = Subject.for_peer(PEER)

    for action, resource in (
        (Action.REQUEST_ASSIGNMENT, Resource.assignment()),
        (Action.ISSUE_QUOTE, Resource.quote(None, None)),
        (Action.ISSUE_QUOTE, Resource.quote(None, contractor_of)),
        (Action.DELIVER_REPORT, Resource.assignment(contractor_of)),
        (Action.ACCEPT_QUOTE, Resource.quote(quote, client_of)),
        (Action.GIVE_BILLING_DETAILS, Resource.assignment(client_of)),
        (Action.REQUEST_COST_ITEM, Resource.cost_item()),
        (Action.REQUEST_COST_ITEM, Resource.cost_item(requested)),
    ):
        assert await decide(decider, subject, action, resource), (action, resource)
    assert await decide(
        decider,
        subject,
        Action.READ,
        Resource.cost_item(requested),
        DataClass.ASSIGNMENT_FINANCIAL,
        Context(on_request=True),
    )
    # The roles stay apart: a contractor does not accept, a client does not
    # quote on the assignment.
    assert not await decide(
        decider, subject, Action.ACCEPT_QUOTE, Resource.quote(quote, contractor_of)
    )
    assert not await decide(
        decider, subject, Action.ISSUE_QUOTE, Resource.quote(None, client_of)
    )


async def test_a_child_as_client_reads_what_a_client_reads_and_no_more():
    client_of, contractor_of, requested = uuid4(), uuid4(), uuid4()
    decider = _decider(PeerRole.CHILD, client_of, contractor_of, requested)
    subject = Subject.for_peer(PEER)
    own = Resource.assignment(client_of)
    generous = Context(
        on_request=True, contract_allows_financial=True, parent_may_see_names=True
    )

    basic = await decide(
        decider, subject, Action.READ, own, DataClass.ASSIGNMENT_BASIC, Context()
    )
    assert basic.allowed
    assert basic.reason == "relation:counterparty"
    assert await decide(
        decider, subject, Action.READ, own, DataClass.ASSIGNMENT_FINANCIAL, generous
    )
    # Class B only with financial inspection, as for any client.
    assert not await decide(
        decider,
        subject,
        Action.READ,
        own,
        DataClass.ASSIGNMENT_FINANCIAL,
        Context(on_request=True),
    )
    shared = (DataClass.ASSIGNMENT_BASIC, DataClass.ASSIGNMENT_FINANCIAL)
    for data_class in set(DataClass) - set(shared):
        assert not await decide(
            decider, subject, Action.READ, own, data_class, generous
        ), data_class
    # Not its own: nothing, also not with every switch on.
    for resource in (
        Resource.assignment(contractor_of),
        Resource.assignment(uuid4()),
        Resource.instance(),
        Resource.agency_totals(),
    ):
        for data_class in DataClass:
            assert not await decide(
                decider, subject, Action.READ, resource, data_class, generous
            ), (resource, data_class)


async def test_a_parent_as_client_keeps_reading_its_child_by_right():
    client_of, contractor_of, quote, requested = uuid4(), uuid4(), uuid4(), uuid4()
    decider = _decider(PeerRole.PARENT, client_of, contractor_of, requested)
    subject = Subject.for_peer(PEER)
    closed = Context(on_request=True, contract_allows_financial=False)

    # Its own assignment and any other of the child: A and B without the
    # switch for financial inspection, as parent.
    for assignment_id in (client_of, contractor_of, uuid4()):
        for resource in (
            Resource.assignment(assignment_id),
            Resource.quote(quote, assignment_id),
        ):
            for data_class in (
                DataClass.ASSIGNMENT_BASIC,
                DataClass.ASSIGNMENT_FINANCIAL,
            ):
                decision = await decide(
                    decider, subject, Action.READ, resource, data_class, closed
                )
                assert decision.allowed
                assert decision.reason == "relation:parent"
    # Staffing with names only when the child shares them.
    own = Resource.assignment(client_of)
    names = await decide(decider, subject, Action.READ, own, DataClass.STAFFING, closed)
    assert not names.allowed
    assert names.reason == "names_not_shared"
    assert await decide(
        decider,
        subject,
        Action.READ,
        own,
        DataClass.STAFFING,
        Context(parent_may_see_names=True),
    )
    # It does not become an owner.
    assert not await decide(
        decider,
        subject,
        Action.READ,
        Resource.agency_totals(),
        DataClass.ASSIGNMENT_FINANCIAL,
        Context(on_request=True, contract_allows_financial=True),
    )
