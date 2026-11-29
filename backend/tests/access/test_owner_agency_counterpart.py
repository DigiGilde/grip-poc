"""An owner or an agency is also a counterpart for assignment traffic.

The peer branch of ``decide()`` answers for a peer with role ``owner`` or
``agency`` what it answers for a ``counterpart`` with the same relations.
"""

from uuid import uuid4

import pytest

from grip.access import (
    Action,
    Context,
    DataClass,
    InMemoryRelationSource,
    LocalDecider,
    PeerRole,
    Resource,
    Subject,
    decide,
)

PEER = "peer-under-test"


def _decider(role: PeerRole, client_of, contractor_of, requested) -> LocalDecider:
    return LocalDecider(
        InMemoryRelationSource(
            peers={PEER: frozenset({role})},
            peer_clients={(PEER, client_of)},
            peer_contractors={(PEER, contractor_of)},
            peer_cost_item_requesters={(PEER, requested)},
        )
    )


def _questions(client_of, contractor_of, quote, requested):
    """Every peer question, with a context that allows class B on request."""
    on_request = Context(on_request=True, contract_allows_financial=True)
    closed = Context(on_request=True, contract_allows_financial=False)
    pushed = Context(on_request=False, contract_allows_financial=True)
    questions = [
        (Action.REQUEST_ASSIGNMENT, Resource.assignment(), None, on_request),
        (Action.ISSUE_QUOTE, Resource.quote(None, None), None, on_request),
        (Action.REQUEST_COST_ITEM, Resource.cost_item(), None, on_request),
        (Action.REQUEST_COST_ITEM, Resource.cost_item(requested), None, on_request),
    ]
    for assignment_id in (client_of, contractor_of, uuid4()):
        questions += [
            (Action.ISSUE_QUOTE, Resource.quote(None, assignment_id), None, on_request),
            (Action.DELIVER_REPORT, Resource.assignment(assignment_id), None, None),
            (Action.ACCEPT_QUOTE, Resource.quote(quote, assignment_id), None, None),
            (
                Action.GIVE_BILLING_DETAILS,
                Resource.assignment(assignment_id),
                None,
                None,
            ),
        ]
        for resource in (
            Resource.assignment(assignment_id),
            Resource.quote(quote, assignment_id),
        ):
            for data_class in (
                DataClass.ASSIGNMENT_BASIC,
                DataClass.ASSIGNMENT_FINANCIAL,
                DataClass.STAFFING,
            ):
                for context in (on_request, closed, pushed):
                    questions.append((Action.READ, resource, data_class, context))
    questions.append(
        (
            Action.READ,
            Resource.cost_item(requested),
            DataClass.ASSIGNMENT_FINANCIAL,
            on_request,
        )
    )
    return questions


@pytest.mark.parametrize("role", [PeerRole.OWNER, PeerRole.AGENCY])
async def test_owner_and_agency_act_as_counterpart(role):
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
        assert actual == expected, (role, action, resource, data_class, context)
        allowed += expected.allowed
    assert allowed > 0


@pytest.mark.parametrize("role", [PeerRole.OWNER, PeerRole.AGENCY])
async def test_the_client_reads_a_and_on_request_b(role):
    client_of, contractor_of, quote, requested = uuid4(), uuid4(), uuid4(), uuid4()
    decider = _decider(role, client_of, contractor_of, requested)
    subject = Subject.for_peer(PEER)
    own = Resource.assignment(client_of)
    inspection = Context(on_request=True, contract_allows_financial=True)

    assert await decide(
        decider, subject, Action.READ, own, DataClass.ASSIGNMENT_BASIC, Context()
    )
    assert await decide(
        decider, subject, Action.READ, own, DataClass.ASSIGNMENT_FINANCIAL, inspection
    )
    assert not await decide(
        decider,
        subject,
        Action.READ,
        own,
        DataClass.ASSIGNMENT_FINANCIAL,
        Context(on_request=True),
    )
    assert await decide(
        decider,
        subject,
        Action.ACCEPT_QUOTE,
        Resource.quote(quote, client_of),
    )
    assert await decide(
        decider,
        subject,
        Action.ISSUE_QUOTE,
        Resource.quote(None, contractor_of),
    )
