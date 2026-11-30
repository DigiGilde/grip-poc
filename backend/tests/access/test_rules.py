"""The reasoning behind the matrix, and the actions that are not read or edit."""

from datetime import date
from uuid import uuid4

import pytest

from grip.access import (
    CORE_DATA_CLASSES,
    AccessRequest,
    Action,
    Context,
    DataClass,
    Decision,
    Resource,
    Subject,
    decide,
    permitted_classes,
)
from grip.access.decider import PROPERTY_EXAMPLE_DATA
from grip.access.types import ResourceKind
from grip.mandates.service import MandateOutcome
from grip.models import role as role_model


async def _read(
    world,
    subject: str,
    resource: Resource,
    data_class: DataClass,
    context: Context | None = None,
):
    return await decide(
        world.decider,
        world.subject(subject),
        Action.READ,
        resource,
        data_class,
        context or world.context,
    )


def test_function_ids_match_the_seeded_roles() -> None:
    from grip.access import AANVRAGER, BEHEERDER, HR, LEZER, PLANNER, TEKENBEVOEGDE
    from grip.access.quote_approval import OFFERTEGOEDKEURDER

    assert {
        BEHEERDER,
        PLANNER,
        LEZER,
        AANVRAGER,
        TEKENBEVOEGDE,
        HR,
        OFFERTEGOEDKEURDER,
        role_model.ADMINISTRATIE,
    } == set(role_model.FUNCTIONS)


# --- planner ---------------------------------------------------------------


async def test_planner_sees_no_amounts_and_no_category(world) -> None:
    allocation = Resource.allocation(world.own, world.member)
    assert not await _read(world, "planner", allocation, DataClass.PERSON_RATE)
    assert not await _read(world, "planner", allocation, DataClass.PERSON_COST)
    assert not await _read(
        world, "planner", Resource.assignment(world.own), DataClass.ASSIGNMENT_FINANCIAL
    )
    assert not await _read(
        world, "planner", Resource.person(world.member), DataClass.PERSON_KPI
    )


async def test_planner_gets_the_mismatch_signal_without_the_category(world) -> None:
    allocation = Resource.allocation(world.own, world.member)
    signal = await _read(world, "planner", allocation, DataClass.RATE_MISMATCH_SIGNAL)
    assert signal.allowed
    assert signal.reason == "function:planner"
    assert not await _read(world, "planner", allocation, DataClass.PERSON_RATE)


async def test_mismatch_signal_follows_from_the_rate_class(world) -> None:
    allocation = Resource.allocation(world.own, world.member)
    for name in ("beheerder", "owner", "manager", "boss", "member"):
        assert await _read(world, name, allocation, DataClass.RATE_MISMATCH_SIGNAL), (
            name
        )
    for name in (
        "lezer",
        "colleague",
        "outsider",
        "peer_client",
        "peer_parent",
        "guest",
    ):
        assert not await _read(
            world, name, allocation, DataClass.RATE_MISMATCH_SIGNAL
        ), name


async def test_planner_edits_staffing_everywhere(world) -> None:
    planner = world.subject("planner")
    for assignment in (world.own, world.other):
        assert await decide(
            world.decider,
            planner,
            Action.EDIT,
            Resource.assignment(assignment),
            DataClass.STAFFING,
            world.context,
        )


# --- member ----------------------------------------------------------------


async def test_member_sees_the_roster_but_no_percentages_and_no_money(world) -> None:
    team = Resource.assignment(world.own)
    roster = await _read(world, "colleague", team, DataClass.STAFFING_ROSTER)
    assert roster.allowed
    assert roster.reason == "relation:member"
    assert not await _read(world, "colleague", team, DataClass.STAFFING)
    assert not await _read(world, "colleague", team, DataClass.STAFFING_COUNTS)
    assert not await _read(world, "colleague", team, DataClass.ASSIGNMENT_FINANCIAL)
    assert not await _read(
        world,
        "colleague",
        Resource.allocation(world.own, world.member),
        DataClass.PERSON_RATE,
    )


async def test_membership_ends_with_the_allocation(world) -> None:
    team = Resource.assignment(world.own)
    assert not await _read(world, "former", team, DataClass.ASSIGNMENT_BASIC)
    assert not await _read(world, "former", team, DataClass.STAFFING_ROSTER)
    back_then = Context(today=date(2025, 6, 1))
    assert await _read(world, "former", team, DataClass.ASSIGNMENT_BASIC, back_then)


async def test_roster_is_implied_by_full_staffing(world) -> None:
    team = Resource.assignment(world.own)
    for name in ("beheerder", "planner", "owner", "manager"):
        assert await _read(world, name, team, DataClass.STAFFING_ROSTER), name
        assert await _read(world, name, team, DataClass.STAFFING_COUNTS), name
    assert not await _read(world, "lezer", team, DataClass.STAFFING_ROSTER)
    assert not await _read(world, "lezer", team, DataClass.STAFFING_COUNTS)


# --- owner and manager -----------------------------------------------------


async def test_owner_cannot_read_the_kpi_of_someone_on_the_assignment(world) -> None:
    for resource in (
        Resource.person(world.member),
        Resource.allocation(world.own, world.member),
    ):
        for name in ("owner", "manager"):
            assert not await _read(world, name, resource, DataClass.PERSON_KPI)


async def test_owner_reads_rate_only_of_people_on_the_own_assignment(world) -> None:
    assert await _read(
        world,
        "owner",
        Resource.allocation(world.own, world.member),
        DataClass.PERSON_RATE,
    )
    not_staffed = await _read(
        world,
        "owner",
        Resource.allocation(world.own, world.solo),
        DataClass.PERSON_RATE,
    )
    assert not not_staffed.allowed
    assert not_staffed.reason == "not_allocated"
    # Outside the context of the assignment there is no relation at all.
    assert not await _read(
        world, "owner", Resource.person(world.member), DataClass.PERSON_RATE
    )
    # The whole assignment at once: every row is someone staffed on it.
    assert await _read(
        world, "owner", Resource.assignment(world.own), DataClass.PERSON_RATE
    )


async def test_cost_and_margin_only_for_people_staffed_in_the_period_shown(
    world,
) -> None:
    member = Resource.allocation(world.own, world.member)
    former = Resource.allocation(world.own, world.former)

    assert await _read(world, "owner", member, DataClass.PERSON_COST)

    now = await _read(world, "owner", former, DataClass.PERSON_COST)
    assert not now.allowed
    assert now.reason == "not_allocated_in_period"

    last_year = Context(
        today=world.context.today, period=(date(2025, 1, 1), date(2025, 12, 31))
    )
    assert await _read(world, "owner", former, DataClass.PERSON_COST, last_year)

    next_year = Context(
        today=world.context.today, period=(date(2027, 1, 1), date(2027, 12, 31))
    )
    assert not await _read(world, "owner", member, DataClass.PERSON_COST, next_year)

    whole = await _read(
        world, "owner", Resource.assignment(world.own), DataClass.PERSON_COST
    )
    assert not whole.allowed
    assert whole.reason == "person_required"

    for name in ("boss", "member", "planner", "lezer", "colleague"):
        assert not await _read(world, name, member, DataClass.PERSON_COST), name


async def test_person_master_data_is_not_changed_with_edit(world) -> None:
    for name in ("beheerder", "owner", "boss", "member"):
        for data_class in (
            DataClass.PERSON_RATE,
            DataClass.PERSON_COST,
            DataClass.PERSON_KPI,
        ):
            decision = await decide(
                world.decider,
                world.subject(name),
                Action.EDIT,
                Resource.person(world.member),
                data_class,
            )
            assert not decision.allowed
            assert decision.reason == "use_manage_users"


# --- line manager and self -------------------------------------------------


async def test_line_manager_reads_own_staff_only(world) -> None:
    for data_class in (DataClass.STAFFING, DataClass.PERSON_RATE, DataClass.PERSON_KPI):
        assert await _read(world, "boss", Resource.person(world.member), data_class)
        assert await _read(world, "boss", Resource.person(world.solo), data_class)
        assert not await _read(world, "boss", Resource.person(world.former), data_class)
        assert not await _read(world, "boss", Resource.person(None), data_class)
    assert not await _read(
        world, "boss", Resource.person(world.member), DataClass.PERSON_COST
    )


async def test_nobody_reads_the_kpi_of_a_colleague(world) -> None:
    for name in (
        "colleague",
        "planner",
        "lezer",
        "owner",
        "manager",
        "outsider",
        "solo",
    ):
        assert not await _read(
            world, name, Resource.person(world.member), DataClass.PERSON_KPI
        ), name


# --- person directory, cost items, rate cards ------------------------------


async def test_names_are_readable_by_whoever_staffs(world) -> None:
    anyone = Resource.person(None)
    for name in ("beheerder", "planner", "owner", "manager"):
        assert await _read(world, name, anyone, DataClass.STAFFING_ROSTER), name
    for name in ("lezer", "colleague", "outsider", "aanvrager", "tekenbevoegde"):
        assert not await _read(world, name, anyone, DataClass.STAFFING_ROSTER), name


async def test_hr_reads_the_roster_view_of_a_person_and_nothing_else(world) -> None:
    person = Resource.person(world.member)
    assert await _read(world, "hr", person, DataClass.STAFFING_ROSTER)
    decision = await decide(
        world.decider,
        world.subject("hr"),
        Action.READ,
        person,
        DataClass.STAFFING_ROSTER,
        world.context,
    )
    assert decision.reason == "function:hr"
    for data_class in CORE_DATA_CLASSES:
        assert not await _read(world, "hr", person, data_class), data_class
    for data_class in (DataClass.STAFFING_COUNTS, DataClass.PERSON_RATE):
        assert not await _read(world, "hr", person, data_class), data_class


async def test_cost_items(world) -> None:
    covered = Resource.cost_item(world.cost_item)
    elsewhere = Resource.cost_item(world.other_cost_item)
    financial = DataClass.ASSIGNMENT_FINANCIAL
    for name in ("beheerder", "lezer", "owner", "manager"):
        assert await _read(world, name, covered, financial), name
    for name in ("planner", "colleague", "boss", "outsider"):
        assert not await _read(world, name, covered, financial), name
    assert not await _read(world, "owner", elsewhere, financial)

    edit = Action.EDIT
    assert await decide(world.decider, world.subject("owner"), edit, covered, financial)
    assert await decide(
        world.decider, world.subject("owner"), edit, Resource.cost_item(None), financial
    )
    assert not await decide(
        world.decider, world.subject("owner"), edit, elsewhere, financial
    )
    # Cost items are shared between assignments: the beheerder may add and
    # change them, also where nobody manages an assignment that covers them.
    for resource in (covered, elsewhere, Resource.cost_item(None)):
        assert await decide(
            world.decider, world.subject("beheerder"), edit, resource, financial
        )
    assert not await decide(
        world.decider, world.subject("lezer"), edit, covered, financial
    )
    for name in ("lezer", "planner", "colleague", "outsider"):
        assert not await decide(
            world.decider,
            world.subject(name),
            edit,
            Resource.cost_item(None),
            financial,
        ), name


async def test_rate_cards(world) -> None:
    card = Resource.rate_card()
    for name in ("beheerder", "lezer", "planner", "owner", "colleague", "outsider"):
        assert await _read(world, name, card, DataClass.MASTER_DATA), name
        expected = name == "beheerder"
        assert (
            await decide(world.decider, world.subject(name), Action.MANAGE_RATES, card)
        ).allowed is expected
        assert not await decide(
            world.decider, world.subject(name), Action.EDIT, card, DataClass.MASTER_DATA
        )
    for name in ("guest", "peer_client", "peer_parent"):
        assert not await _read(world, name, card, DataClass.MASTER_DATA), name


# --- specific actions ------------------------------------------------------

ALL_SUBJECTS = [
    "beheerder",
    "lezer",
    "planner",
    "aanvrager",
    "tekenbevoegde",
    "hr",
    "owner",
    "manager",
    "member",
    "colleague",
    "boss",
    "solo",
    "former",
    "outsider",
    "guest",
    "uninvited_guest",
    "peer_client",
    "peer_contractor",
    "peer_stranger",
    "peer_parent",
    "peer_child",
    "peer_corpus",
    "peer_unknown",
    "machine",
]


async def _allowed_subjects(world, action: Action, resource: Resource) -> set[str]:
    return {
        name
        for name in ALL_SUBJECTS
        if await decide(
            world.decider, world.subject(name), action, resource, None, world.context
        )
    }


async def test_subject_list_is_complete(world) -> None:
    assert set(ALL_SUBJECTS) == set(world.subjects)


async def test_only_the_bootstrap_registers_a_peer(world) -> None:
    instance = Resource(
        ResourceKind.INSTANCE, properties=((PROPERTY_EXAMPLE_DATA, "true"),)
    )
    assert await _allowed_subjects(world, Action.REGISTER_PEER, instance) == {"machine"}
    plain = Resource.instance()
    assert await _allowed_subjects(world, Action.REGISTER_PEER, plain) == set()


async def test_manage_users_and_rates_are_for_the_beheerder(world) -> None:
    assert await _allowed_subjects(
        world, Action.MANAGE_USERS, Resource.person(world.member)
    ) == {"beheerder"}
    assert await _allowed_subjects(world, Action.MANAGE_USERS, Resource.instance()) == {
        "beheerder"
    }
    assert await _allowed_subjects(
        world, Action.MANAGE_RATES, Resource.rate_card()
    ) == {"beheerder"}


async def test_month_close(world) -> None:
    own = Resource.assignment(world.own)
    assert await _allowed_subjects(world, Action.CLOSE_MONTH, own) == {
        "owner",
        "manager",
    }
    assert (
        await _allowed_subjects(
            world, Action.CLOSE_MONTH, Resource.assignment(world.other)
        )
        == set()
    )
    assert await _allowed_subjects(world, Action.REOPEN_MONTH, own) == {"beheerder"}


async def test_create_and_request_assignment(world) -> None:
    new = Resource.assignment(None)
    assert await _allowed_subjects(world, Action.CREATE_ASSIGNMENT, new) == {
        "beheerder",
        "planner",
        "owner",
        "manager",
    }
    assert await _allowed_subjects(world, Action.REQUEST_ASSIGNMENT, new) == {
        "aanvrager",
        "peer_client",
        "peer_contractor",
        "peer_stranger",
        "peer_parent",
        "peer_child",
    }


async def test_issue_quote_and_deliver_report(world) -> None:
    own = Resource.quote(None, world.own)
    assert await _allowed_subjects(world, Action.ISSUE_QUOTE, own) == {
        "owner",
        "manager",
    }
    assert await _allowed_subjects(
        world, Action.DELIVER_REPORT, Resource.assignment(world.own)
    ) == {
        "owner",
        "manager",
    }
    # Incoming: only the contractor of that assignment pushes a quote or a report.
    commissioned = Resource.quote(None, world.commissioned)
    assert await _allowed_subjects(world, Action.ISSUE_QUOTE, commissioned) == {
        "peer_contractor"
    }
    assert await _allowed_subjects(
        world, Action.DELIVER_REPORT, Resource.assignment(world.commissioned)
    ) == {"peer_contractor"}
    # A quote on the contractor's initiative: any registered instance.
    unsolicited = Resource.quote(None, None)
    assert await _allowed_subjects(world, Action.ISSUE_QUOTE, unsolicited) == {
        "peer_client",
        "peer_contractor",
        "peer_stranger",
        "peer_parent",
        "peer_child",
    }
    assert (
        await _allowed_subjects(world, Action.DELIVER_REPORT, Resource.assignment(None))
        == set()
    )


async def test_request_and_read_a_cost_item(world) -> None:
    # A new request: any registered instance, not a corpus.
    new = Resource.cost_item(None)
    assert await _allowed_subjects(world, Action.REQUEST_COST_ITEM, new) == {
        "peer_client",
        "peer_contractor",
        "peer_stranger",
        "peer_parent",
        "peer_child",
    }
    # An item asked for here: changed only by the peer that asked for it.
    asked = Resource.cost_item(world.other_cost_item)
    assert await _allowed_subjects(world, Action.REQUEST_COST_ITEM, asked) == {
        "peer_client"
    }
    other = Resource.cost_item(world.cost_item)
    assert await _allowed_subjects(world, Action.REQUEST_COST_ITEM, other) == set()
    # Read by the peer that asked for it, only class B; and by the parent.
    peers = [name for name in ALL_SUBJECTS if name.startswith("peer_")]
    readers = {
        name
        for name in peers
        if await _read(world, name, asked, DataClass.ASSIGNMENT_FINANCIAL)
    }
    assert readers == {"peer_client", "peer_parent"}
    for data_class in (DataClass.ASSIGNMENT_BASIC, DataClass.STAFFING):
        assert not await _read(world, "peer_client", asked, data_class)
    assert not await _read(world, "peer_client", other, DataClass.ASSIGNMENT_FINANCIAL)


async def test_accept_quote(world) -> None:
    # A quote this instance issued: the client signs, as peer or as guest.
    issued = Resource.quote(world.quote, world.own)
    assert await _allowed_subjects(world, Action.ACCEPT_QUOTE, issued) == {
        "guest",
        "peer_client",
    }
    # A quote this instance received: its own tekenbevoegde signs.
    received = Resource.quote(world.commissioned_quote, world.commissioned)
    assert await _allowed_subjects(world, Action.ACCEPT_QUOTE, received) == {
        "tekenbevoegde"
    }
    # Without a quote there is nothing to accept.
    assert (
        await _allowed_subjects(
            world, Action.ACCEPT_QUOTE, Resource.assignment(world.commissioned)
        )
        == set()
    )


def _outcome(reason: str, *, maximum: int = 3_000_000) -> MandateOutcome:
    return MandateOutcome(
        covered=reason == "covered",
        reason=reason,
        maximum_cents=maximum,
        function_title="afdelingshoofd",
        title_since=date(2025, 1, 1),
        title_recorded_by_id=uuid4(),
        regulation_id="mandaatregeling_voorbeeld",
        version=date(2026, 1, 1),
        regulation_sha256="0" * 64,
        engine_version="" if reason == "unavailable" else "0.3.0",
    )


async def _accepts(world, name: str, resource: Resource) -> Decision:
    return await decide(
        world.decider, world.subject(name), Action.ACCEPT_QUOTE, resource
    )


async def test_a_mandate_in_force_decides_the_acceptance(world) -> None:
    received = Resource.quote(world.commissioned_quote, world.commissioned)
    person = world.subject("owner").person_id
    mandates = world.relations.quote_mandates

    mandates[(person, world.commissioned_quote)] = _outcome("covered")
    decision = await _accepts(world, "owner", received)
    assert decision.allowed
    assert decision.reason == "mandate:mandaatregeling_voorbeeld@2026-01-01"
    # The same mandate gives where the invoice goes with the acceptance.
    assert await decide(
        world.decider,
        world.subject("owner"),
        Action.GIVE_BILLING_DETAILS,
        received,
    )

    mandates[(person, world.commissioned_quote)] = _outcome("insufficient")
    decision = await _accepts(world, "owner", received)
    assert not decision.allowed
    assert decision.reason == "mandate_insufficient"

    mandates[(person, world.commissioned_quote)] = _outcome("no_function_title")
    decision = await _accepts(world, "owner", received)
    assert not decision.allowed
    assert decision.reason == "mandate_insufficient"

    mandates[(person, world.commissioned_quote)] = _outcome("unavailable")
    decision = await _accepts(world, "owner", received)
    assert not decision.allowed
    assert decision.reason == "mandate_unavailable"


async def test_with_a_mandate_in_force_the_right_tekenbevoegde_does_not_sign(
    world,
) -> None:
    received = Resource.quote(world.commissioned_quote, world.commissioned)
    signer = world.subject("tekenbevoegde").person_id
    world.relations.quote_mandates[(signer, world.commissioned_quote)] = _outcome(
        "insufficient"
    )
    decision = await _accepts(world, "tekenbevoegde", received)
    assert not decision.allowed
    assert decision.reason == "mandate_insufficient"


async def test_without_a_regulation_in_force_the_right_tekenbevoegde_signs(
    world,
) -> None:
    received = Resource.quote(world.commissioned_quote, world.commissioned)
    decision = await _accepts(world, "tekenbevoegde", received)
    assert decision.allowed
    assert decision.reason == "function:tekenbevoegde"


async def test_an_invited_signer_signs_whatever_the_mandate_says(world) -> None:
    received = Resource.quote(world.commissioned_quote, world.commissioned)
    person = world.subject("owner").person_id
    world.relations.invitations[world.commissioned_quote] = [(None, None, person)]
    for reason in ("insufficient", "unavailable"):
        world.relations.quote_mandates[(person, world.commissioned_quote)] = _outcome(
            reason
        )
        decision = await _accepts(world, "owner", received)
        assert decision.allowed
        assert decision.reason == "relation:guest_signer"


async def test_a_mandate_does_not_reach_a_quote_this_instance_issued(world) -> None:
    issued = Resource.quote(world.quote, world.own)
    person = world.subject("owner").person_id
    world.relations.quote_mandates[(person, world.quote)] = _outcome("covered")
    assert not await _accepts(world, "owner", issued)


async def test_a_mandate_reads_a_received_quote_as_a_tekenbevoegde_does(world) -> None:
    received = Resource.quote(world.commissioned_quote, world.commissioned)
    person = world.subject("outsider").person_id
    mandates = world.relations.quote_mandates
    assert not await _read(world, "outsider", received, DataClass.ASSIGNMENT_BASIC)

    for reason in ("covered", "insufficient"):
        mandates[(person, world.commissioned_quote)] = _outcome(reason)
        for data_class in CORE_DATA_CLASSES:
            mandated = await _read(world, "outsider", received, data_class)
            signer = await _read(world, "tekenbevoegde", received, data_class)
            assert mandated.allowed is signer.allowed, (reason, data_class)
        decision = await _read(world, "outsider", received, DataClass.ASSIGNMENT_BASIC)
        assert decision.reason == "mandate:mandaatregeling_voorbeeld@2026-01-01"

    # Nothing beyond the quote: not the assignment, not its people.
    for data_class in CORE_DATA_CLASSES:
        assert not await _read(
            world, "outsider", Resource.assignment(world.commissioned), data_class
        ), data_class


async def test_no_read_on_a_mandate_that_reaches_nothing_or_cannot_be_checked(
    world,
) -> None:
    received = Resource.quote(world.commissioned_quote, world.commissioned)
    person = world.subject("outsider").person_id
    for reason, maximum in (
        ("unavailable", 0),
        ("unavailable", 3_000_000),
        ("no_function_title", 0),
        ("insufficient", 0),
    ):
        world.relations.quote_mandates[(person, world.commissioned_quote)] = _outcome(
            reason, maximum=maximum
        )
        assert not await _read(
            world, "outsider", received, DataClass.ASSIGNMENT_BASIC
        ), reason
    # A quote this instance issued is the client's to read, not the mandate's.
    issued = Resource.quote(world.quote, world.own)
    world.relations.quote_mandates[(person, world.quote)] = _outcome("covered")
    assert not await _read(world, "outsider", issued, DataClass.ASSIGNMENT_BASIC)


async def test_hr_records_a_function_title_for_someone_else(world) -> None:
    from dataclasses import replace

    from grip.access.decider import PROPERTY_FUNCTION_TITLE

    def titled(person_id):
        return replace(
            Resource.person(person_id),
            properties=((PROPERTY_FUNCTION_TITLE, "jurist"),),
        )

    other = titled(world.member)
    assert await _allowed_subjects(world, Action.RECORD_FUNCTION_TITLE, other) == {"hr"}
    # Without a title only the owner is asked: HR is not enough.
    bare = Resource.person(world.member)
    assert await _allowed_subjects(world, Action.RECORD_FUNCTION_TITLE, bare) == set()
    own = titled(world.subject("hr").person_id)
    assert await _allowed_subjects(world, Action.RECORD_FUNCTION_TITLE, own) == set()
    decision = await decide(
        world.decider,
        world.subject("hr"),
        Action.RECORD_FUNCTION_TITLE,
        own,
        None,
        world.context,
    )
    assert decision.reason == "own_person"


async def test_tekenbevoegde_reads_a_received_quote_in_full(world) -> None:
    received = Resource.quote(world.commissioned_quote, world.commissioned)
    assert await _read(world, "tekenbevoegde", received, DataClass.ASSIGNMENT_BASIC)
    assert await _read(world, "tekenbevoegde", received, DataClass.ASSIGNMENT_FINANCIAL)
    issued = Resource.quote(world.quote, world.own)
    assert not await _read(world, "tekenbevoegde", issued, DataClass.ASSIGNMENT_BASIC)
    assert not await _read(
        world,
        "tekenbevoegde",
        Resource.assignment(world.commissioned),
        DataClass.STAFFING,
    )


# --- guest -----------------------------------------------------------------


async def test_guest_sees_and_signs_exactly_one_quote(world) -> None:
    invited = Resource.quote(world.quote, world.own)
    for data_class in (DataClass.ASSIGNMENT_BASIC, DataClass.ASSIGNMENT_FINANCIAL):
        decision = await _read(world, "guest", invited, data_class)
        assert decision.allowed
        assert decision.reason == "relation:guest_signer"
    for data_class in set(DataClass) - {
        DataClass.ASSIGNMENT_BASIC,
        DataClass.ASSIGNMENT_FINANCIAL,
    }:
        assert not await _read(world, "guest", invited, data_class), data_class

    other_quote = Resource.quote(uuid4(), world.own)
    assert not await _read(world, "guest", other_quote, DataClass.ASSIGNMENT_BASIC)
    assert not await decide(
        world.decider, world.subject("guest"), Action.ACCEPT_QUOTE, other_quote
    )
    assert not await _read(
        world, "guest", Resource.assignment(world.own), DataClass.ASSIGNMENT_BASIC
    )
    # Accepting may give where the invoice goes; only for that quote.
    gives = Action.GIVE_BILLING_DETAILS
    assert await decide(world.decider, world.subject("guest"), gives, invited)
    assert not await decide(world.decider, world.subject("guest"), gives, other_quote)
    assert not await decide(
        world.decider, world.subject("guest"), gives, Resource.assignment(world.own)
    )
    for action in set(Action) - {Action.READ, Action.ACCEPT_QUOTE, gives}:
        assert not await decide(
            world.decider,
            world.subject("guest"),
            action,
            invited,
            DataClass.ASSIGNMENT_BASIC,
        ), action


async def test_guest_is_matched_on_invitation_or_email(world) -> None:
    invited = Resource.quote(world.quote, world.own)
    by_email = Subject.for_guest(email="SIGNER@client.example")
    by_invitation = Subject.for_guest(invitation_id=world.invitation)
    stranger = Subject.for_guest(email="signer@other.example", invitation_id=uuid4())
    assert await decide(world.decider, by_email, Action.ACCEPT_QUOTE, invited)
    assert await decide(world.decider, by_invitation, Action.ACCEPT_QUOTE, invited)
    assert not await decide(world.decider, stranger, Action.ACCEPT_QUOTE, invited)
    assert not await decide(
        world.decider, Subject.for_guest(), Action.ACCEPT_QUOTE, invited
    )


# --- peers -----------------------------------------------------------------

PERSONAL = [
    DataClass.STAFFING,
    DataClass.STAFFING_ROSTER,
    DataClass.STAFFING_COUNTS,
    DataClass.PERSON_RATE,
    DataClass.PERSON_COST,
    DataClass.PERSON_KPI,
    DataClass.RATE_MISMATCH_SIGNAL,
    DataClass.MASTER_DATA,
]


@pytest.mark.parametrize("data_class", PERSONAL)
async def test_counterparty_never_gets_classes_c_to_f(
    world, data_class: DataClass
) -> None:
    generous = Context(
        on_request=True, contract_allows_financial=True, parent_may_see_names=True
    )
    for resource in (
        Resource.assignment(world.own),
        Resource.allocation(world.own, world.member),
        Resource.person(world.member),
        Resource.quote(world.quote, world.own),
    ):
        assert not await _read(world, "peer_client", resource, data_class, generous)


async def test_counterparty_gets_financial_data_only_on_request(world) -> None:
    own = Resource.assignment(world.own)
    financial = DataClass.ASSIGNMENT_FINANCIAL

    default = await _read(world, "peer_client", own, financial)
    assert not default.allowed
    assert default.reason == "not_on_request"

    no_contract = await _read(
        world, "peer_client", own, financial, Context(on_request=True)
    )
    assert not no_contract.allowed
    assert no_contract.reason == "contract_excludes_financial"

    not_pulled = await _read(
        world, "peer_client", own, financial, Context(contract_allows_financial=True)
    )
    assert not not_pulled.allowed

    pulled = Context(on_request=True, contract_allows_financial=True)
    assert await _read(world, "peer_client", own, financial, pulled)
    # Only for assignments it is the client of.
    assert not await _read(
        world, "peer_client", Resource.assignment(world.other), financial, pulled
    )
    assert not await _read(
        world,
        "peer_client",
        Resource.assignment(world.other),
        DataClass.ASSIGNMENT_BASIC,
    )
    assert not await _read(
        world, "peer_stranger", own, DataClass.ASSIGNMENT_BASIC, pulled
    )


async def test_no_peer_can_edit(world) -> None:
    for peer in (
        "peer_client",
        "peer_parent",
        "peer_corpus",
        "peer_contractor",
        "peer_child",
    ):
        for data_class in DataClass:
            for resource in (
                Resource.assignment(world.own),
                Resource.allocation(world.own, world.member),
            ):
                assert not await decide(
                    world.decider,
                    world.subject(peer),
                    Action.EDIT,
                    resource,
                    data_class,
                )
        for action in (
            Action.MANAGE_RATES,
            Action.MANAGE_USERS,
            Action.CLOSE_MONTH,
            Action.CREATE_ASSIGNMENT,
        ):
            assert not await decide(
                world.decider,
                world.subject(peer),
                action,
                Resource.assignment(world.own),
            )


async def test_parent_gets_counts_by_default_and_names_only_when_switched_on(
    world,
) -> None:
    own = Resource.assignment(world.own)

    assert await _read(world, "peer_parent", own, DataClass.STAFFING_COUNTS)
    for data_class in (DataClass.STAFFING, DataClass.STAFFING_ROSTER):
        decision = await _read(world, "peer_parent", own, data_class)
        assert not decision.allowed
        assert decision.reason == "names_not_shared"

    with_names = Context(parent_may_see_names=True)
    for data_class in (
        DataClass.STAFFING,
        DataClass.STAFFING_ROSTER,
        DataClass.STAFFING_COUNTS,
    ):
        assert await _read(world, "peer_parent", own, data_class, with_names)
    assert await _read(
        world,
        "peer_parent",
        Resource.allocation(world.own, world.member),
        DataClass.STAFFING,
        with_names,
    )


async def test_parent_reads_a_and_b_of_every_assignment_and_never_d_to_f(world) -> None:
    generous = Context(
        on_request=True, contract_allows_financial=True, parent_may_see_names=True
    )
    for assignment in (world.own, world.other):
        for data_class in (DataClass.ASSIGNMENT_BASIC, DataClass.ASSIGNMENT_FINANCIAL):
            assert await _read(
                world, "peer_parent", Resource.assignment(assignment), data_class
            )
    assert await _read(
        world,
        "peer_parent",
        Resource.cost_item(world.cost_item),
        DataClass.ASSIGNMENT_FINANCIAL,
    )
    assert await _read(
        world, "peer_parent", Resource.instance(), DataClass.STAFFING_COUNTS
    )
    for data_class in (
        DataClass.PERSON_RATE,
        DataClass.PERSON_COST,
        DataClass.PERSON_KPI,
        DataClass.RATE_MISMATCH_SIGNAL,
    ):
        for resource in (
            Resource.allocation(world.own, world.member),
            Resource.person(world.member),
        ):
            decision = await _read(world, "peer_parent", resource, data_class, generous)
            assert not decision.allowed
            assert decision.reason == "class_never_shared"


async def test_child_and_unknown_peers_read_nothing(world) -> None:
    generous = Context(
        on_request=True, contract_allows_financial=True, parent_may_see_names=True
    )
    for peer in ("peer_child", "peer_unknown"):
        for data_class in DataClass:
            assert not await _read(
                world, peer, Resource.assignment(world.own), data_class, generous
            )
    unknown = await _read(
        world,
        "peer_unknown",
        Resource.assignment(world.own),
        DataClass.ASSIGNMENT_BASIC,
    )
    assert unknown.reason == "unknown_peer"


async def test_corpus_peer_reads_basics_of_assignments_that_reference_it(world) -> None:
    generous = Context(on_request=True, contract_allows_financial=True)
    assert await _read(
        world, "peer_corpus", Resource.assignment(world.own), DataClass.ASSIGNMENT_BASIC
    )
    assert not await _read(
        world,
        "peer_corpus",
        Resource.assignment(world.other),
        DataClass.ASSIGNMENT_BASIC,
    )
    assert not await _read(
        world,
        "peer_corpus",
        Resource.assignment(world.own),
        DataClass.ASSIGNMENT_FINANCIAL,
        generous,
    )


# --- shape -----------------------------------------------------------------


async def test_read_and_edit_need_a_data_class(world) -> None:
    for action in (Action.READ, Action.EDIT):
        decision = await decide(
            world.decider,
            world.subject("beheerder"),
            action,
            Resource.assignment(world.own),
        )
        assert not decision.allowed
        assert decision.reason == "data_class_required"


async def test_permitted_classes(world) -> None:
    allocation = Resource.allocation(world.own, world.member)
    wanted = [
        DataClass.STAFFING_ROSTER,
        DataClass.STAFFING,
        DataClass.PERSON_RATE,
        DataClass.PERSON_COST,
        DataClass.PERSON_KPI,
        DataClass.RATE_MISMATCH_SIGNAL,
    ]
    planner = await permitted_classes(
        world.decider, world.subject("planner"), allocation, wanted, world.context
    )
    assert planner == {
        DataClass.STAFFING_ROSTER,
        DataClass.STAFFING,
        DataClass.RATE_MISMATCH_SIGNAL,
    }
    owner = await permitted_classes(
        world.decider, world.subject("owner"), allocation, wanted, world.context
    )
    assert owner == set(wanted) - {DataClass.PERSON_KPI}
    colleague = await permitted_classes(
        world.decider, world.subject("colleague"), allocation, wanted, world.context
    )
    assert colleague == {DataClass.STAFFING_ROSTER}
    editable = await permitted_classes(
        world.decider,
        world.subject("planner"),
        allocation,
        wanted,
        world.context,
        Action.EDIT,
    )
    assert editable == {DataClass.STAFFING}


def test_authzen_shape(world) -> None:
    request = AccessRequest(
        world.subject("planner"),
        Action.READ,
        Resource.allocation(world.own, world.member),
        DataClass.STAFFING,
        Context(
            on_request=True,
            period=(date(2026, 1, 1), date(2026, 12, 31)),
            today=date(2026, 10, 8),
        ),
    )
    body = request.to_authzen()
    assert set(body) == {"subject", "action", "resource", "context"}
    assert body["subject"] == {
        "type": "person",
        "id": str(world.subject("planner").person_id),
        "properties": {"functions": ["planner"]},
    }
    assert body["action"] == {"name": "read"}
    assert body["resource"]["type"] == "allocation"
    assert body["resource"]["properties"] == {
        "data_class": "staffing",
        "assignment_id": str(world.own),
        "person_id": str(world.member),
    }
    assert body["context"]["on_request"] is True
    assert body["context"]["period"] == ["2026-01-01", "2026-12-31"]

    peer = AccessRequest(
        world.subject("peer_client"), Action.READ, Resource.assignment(world.own)
    ).to_authzen()
    assert peer["subject"] == {"type": "peer", "id": "peer-client", "properties": {}}

    assert Decision(True, "relation:owner").to_authzen() == {
        "decision": True,
        "context": {"reason": "relation:owner"},
    }
    assert Decision.from_authzen({"decision": True}) == Decision(True, "external_allow")
    assert Decision.from_authzen(
        {"decision": False, "context": {"reason": "nope"}}
    ) == Decision(False, "nope")
    # Anything but an explicit true denies.
    assert not Decision.from_authzen({"decision": "true"}).allowed
    assert not Decision.from_authzen({}).allowed


async def test_an_external_decider_can_replace_the_local_one(world) -> None:
    class Refuser:
        def __init__(self) -> None:
            self.seen: list[dict] = []

        async def evaluate(self, request: AccessRequest) -> Decision:
            self.seen.append(request.to_authzen())
            return Decision.from_authzen(
                {"decision": False, "context": {"reason": "external"}}
            )

    external = Refuser()
    decision = await decide(
        external,
        world.subject("beheerder"),
        Action.READ,
        Resource.assignment(world.own),
        DataClass.ASSIGNMENT_BASIC,
    )
    assert not decision.allowed
    assert decision.reason == "external"
    assert (
        external.seen[0]["resource"]["properties"]["data_class"] == "assignment_basic"
    )


# --- who owns and manages an assignment ------------------------------------


async def test_manage_roles_is_for_whoever_manages_and_for_the_beheerder(world) -> None:
    own = Resource.assignment(world.own)
    assert await _allowed_subjects(world, Action.MANAGE_ROLES, own) == {
        "beheerder",
        "owner",
        "manager",
    }
    # On an assignment nobody in the cast relates to: only the beheerder.
    other = Resource.assignment(world.other)
    assert await _allowed_subjects(world, Action.MANAGE_ROLES, other) == {"beheerder"}
    # Not without an assignment, and not on something else.
    assert (
        await _allowed_subjects(world, Action.MANAGE_ROLES, Resource.assignment(None))
        == set()
    )
    assert (
        await _allowed_subjects(
            world, Action.MANAGE_ROLES, Resource.person(world.member)
        )
        == set()
    )


async def test_manage_roles_never_implies_editing_content(world) -> None:
    """The beheerder names an owner on any assignment and edits nothing on it."""
    beheerder = world.subject("beheerder")
    for assignment in (world.own, world.other):
        resource = Resource.assignment(assignment)
        granted = await decide(world.decider, beheerder, Action.MANAGE_ROLES, resource)
        assert granted.allowed
        assert granted.reason == "function:beheerder"
        for data_class in (
            DataClass.ASSIGNMENT_BASIC,
            DataClass.ASSIGNMENT_FINANCIAL,
            DataClass.STAFFING,
        ):
            assert not await decide(
                world.decider, beheerder, Action.EDIT, resource, data_class
            )
        for action in (Action.ISSUE_QUOTE, Action.CLOSE_MONTH):
            assert not await decide(world.decider, beheerder, action, resource)


async def test_manage_roles_reason_names_the_relation_when_there_is_one(world) -> None:
    """A beheerder who is also manager acts as manager: nothing to mark."""
    from grip.access import BEHEERDER

    own = Resource.assignment(world.own)
    manager = world.subject("manager")
    both = Subject.for_person(manager.person_id, {BEHEERDER})
    decision = await decide(world.decider, both, Action.MANAGE_ROLES, own)
    assert decision.allowed
    assert decision.reason == "relation:manager"
    owner = await decide(
        world.decider, world.subject("owner"), Action.MANAGE_ROLES, own
    )
    assert owner.reason == "relation:owner"


async def test_billing_details_are_given_by_the_client(world) -> None:
    """Where the invoice goes: with the acceptance, or later for the assignment.

    In this instance as client: a tekenbevoegde, and the owner or a manager
    of the assignment. Of an assignment this instance carries out, nobody
    here gives them; the billing terms are edited with ``edit``. A peer
    gives them for the assignments it is the client of.
    """
    from dataclasses import replace

    from grip.access import TEKENBEVOEGDE, AssignmentRole, LocalDecider

    gives = Action.GIVE_BILLING_DETAILS
    requester = Subject.for_person(uuid4())
    roles = {
        **world.relations.assignment_roles,
        (requester.person_id, world.commissioned): AssignmentRole.OWNER,
    }
    decider = LocalDecider(replace(world.relations, assignment_roles=roles))
    commissioned = Resource.assignment(world.commissioned)
    own = Resource.assignment(world.own)

    signer = world.subject("tekenbevoegde")
    allowed = await decide(decider, signer, gives, commissioned)
    assert allowed.allowed
    assert allowed.reason == "function:tekenbevoegde"
    owner = await decide(decider, requester, gives, commissioned)
    assert owner.allowed
    assert owner.reason == "relation:owner"
    for name in ("tekenbevoegde", "owner", "manager", "beheerder"):
        assert not await decide(decider, world.subject(name), gives, own), name
    for name in ("beheerder", "lezer", "planner", "aanvrager", "outsider", "owner"):
        assert not await decide(decider, world.subject(name), gives, commissioned)
    assert TEKENBEVOEGDE in signer.functions

    # With the acceptance: whoever may accept the quote.
    quote = Resource.quote(world.commissioned_quote, world.commissioned)
    assert await decide(decider, signer, gives, quote)
    assert not await decide(decider, requester, gives, quote)

    peer_client = world.subject("peer_client")
    assert await decide(decider, peer_client, gives, own)
    assert await decide(
        decider, peer_client, gives, Resource.quote(world.quote, own.id)
    )
    for name in ("peer_contractor", "peer_stranger", "peer_parent", "peer_corpus"):
        assert not await decide(decider, world.subject(name), gives, own), name
    assert not await decide(
        decider, world.subject("peer_contractor"), gives, commissioned
    )


async def test_grant_hr_and_choose_regulation_rules():
    from grip.access import InMemoryRelationSource, LocalDecider

    boss = Subject.for_person(uuid4(), frozenset())
    beheerder = Subject.for_person(uuid4(), frozenset({"beheerder"}))
    relations = InMemoryRelationSource(organisation_owners={boss.person_id})
    decider = LocalDecider(relations)
    target = Resource.person(uuid4())
    for resource in (target, Resource.person(boss.person_id)):
        got = await decide(decider, boss, Action.GRANT_HR, resource)
        assert got.allowed
        assert got.reason == "organisation:owner"
    assert not (await decide(decider, beheerder, Action.GRANT_HR, target)).allowed
    # The platform sets the mandate: nobody in the instance chooses.
    choose = Action.CHOOSE_MANDATE_REGULATION
    for subject in (boss, beheerder):
        assert not (await decide(decider, subject, choose, Resource.instance())).allowed


async def test_sub_mandate_rules():
    from dataclasses import replace

    from grip.access import InMemoryRelationSource, LocalDecider
    from grip.access.decider import PROPERTY_BACKDATED

    def person(*functions):
        return Subject.for_person(uuid4(), frozenset(functions))

    boss, director, manager, lead = person(), person(), person(), person()
    stranger, beheerder = person("lezer", "hr"), person("beheerder")
    newcomer = person()
    chain = (director.person_id, manager.person_id)
    relations = InMemoryRelationSource(
        organisation_owners={boss.person_id},
        chains={
            manager.person_id: (chain,),
            lead.person_id: ((*chain, lead.person_id),),
        },
        passing_on={director.person_id},
        line_managers={(director.person_id, newcomer.person_id)},
    )
    decider = LocalDecider(relations)

    async def reason(subject, action, resource, data_class=None):
        got = await decide(decider, subject, action, resource, data_class)
        return got.reason if got.allowed else None

    grant = Action.GRANT_SUB_MANDATE
    from_director = Resource.sub_mandate(None, director.person_id)
    assert await reason(director, grant, from_director) == "mandate:giver"
    assert await reason(boss, grant, from_director) == "organisation:owner"
    for subject in (manager, stranger, beheerder):
        assert await reason(subject, grant, from_director) is None
    # Whoever may not pass his mandate on gives nothing, not even for himself.
    from_manager = Resource.sub_mandate(None, manager.person_id)
    assert await reason(manager, grant, from_manager) is None
    assert await reason(director, grant, Resource.person(director.person_id)) is None
    # A decision that went in earlier is the owner's to record.
    earlier = replace(from_director, properties=((PROPERTY_BACKDATED, "true"),))
    got = await decide(decider, director, grant, earlier)
    assert not got.allowed
    assert got.reason == "backdated"
    assert await reason(boss, grant, earlier) == "organisation:owner"
    later = replace(from_manager, properties=((PROPERTY_BACKDATED, "true"),))
    assert (await decide(decider, manager, grant, later)).reason == "no_grant"
    # While the regulation cannot say, the giver is told so, the owner not.
    unsure = LocalDecider(replace(relations, passing_on_unknown={director.person_id}))
    got = await decide(unsure, director, grant, from_director)
    assert not got.allowed
    assert got.reason == "mandate_unavailable"
    assert (await decide(unsure, boss, grant, from_director)).allowed
    got = await decide(unsure, stranger, grant, from_director)
    assert got.reason == "no_grant"

    withdraw = Action.WITHDRAW_SUB_MANDATE
    given = Resource.sub_mandate(uuid4(), manager.person_id)
    assert await reason(manager, withdraw, given) == "mandate:giver"
    assert await reason(director, withdraw, given) == "mandate:above_giver"
    assert await reason(boss, withdraw, given) == "organisation:owner"
    for subject in (lead, stranger, beheerder):
        assert await reason(subject, withdraw, given) is None
    assert await reason(manager, withdraw, from_manager) is None

    read = Action.READ_PERSON_MANDATE
    about = Resource.person(lead.person_id)
    roster = DataClass.STAFFING_ROSTER
    assert await reason(lead, read, about, roster) == "relation:self"
    assert await reason(manager, read, about, roster) == "mandate:in_chain"
    assert await reason(director, read, about) == "mandate:in_chain"
    assert await reason(boss, read, about, roster) == "organisation:owner"
    assert await reason(beheerder, read, about, roster) == "function:beheerder"
    assert await reason(stranger, read, about, roster) is None
    assert await reason(lead, read, about, DataClass.PERSON_RATE) is None
    assert await reason(lead, read, Resource.person(None), roster) is None
    # Before any chain reaches him, his line manager reads it, to give the first.
    first = Resource.person(newcomer.person_id)
    assert await reason(director, read, first, roster) == "relation:line_manager"
    assert await reason(manager, read, first, roster) is None


async def test_approve_sub_mandate_rule():
    """Only the giver's line manager approves a temporary sub-mandate; never
    the receiver, not the giver, not the owner or the beheerder."""
    from dataclasses import replace

    from grip.access import InMemoryRelationSource, LocalDecider
    from grip.access.decider import PROPERTY_RECEIVER

    def person(*functions):
        return Subject.for_person(uuid4(), frozenset(functions))

    boss, director, receiver = person(), person(), person()
    owner, beheerder, stranger = person(), person("beheerder"), person("hr")
    relations = InMemoryRelationSource(
        organisation_owners={owner.person_id},
        line_managers={
            (boss.person_id, director.person_id),
            (director.person_id, receiver.person_id),
        },
        sub_mandate_approvers={(boss.person_id, receiver.person_id)},
    )
    decider = LocalDecider(relations)
    approve = Action.APPROVE_SUB_MANDATE
    given = replace(
        Resource.sub_mandate(uuid4(), director.person_id),
        properties=((PROPERTY_RECEIVER, str(receiver.person_id)),),
    )

    async def reason(subject, action, resource, data_class=None):
        got = await decide(decider, subject, action, resource, data_class)
        return got.reason if got.allowed else None

    assert await reason(boss, approve, given) == "relation:line_manager"
    for subject in (director, receiver, owner, beheerder, stranger):
        assert await reason(subject, approve, given) is None
    # The receiver who happens to manage the giver still does not approve.
    own = replace(
        Resource.sub_mandate(uuid4(), director.person_id),
        properties=((PROPERTY_RECEIVER, str(boss.person_id)),),
    )
    assert await reason(boss, approve, own) is None
    assert (
        await reason(boss, approve, Resource.sub_mandate(None, director.person_id))
        is None
    )
    # The approver reads the receiver's chains, to decide.
    read = Action.READ_PERSON_MANDATE
    about = Resource.person(receiver.person_id)
    roster = DataClass.STAFFING_ROSTER
    assert await reason(boss, read, about, roster) == "relation:sub_mandate_approver"
    assert await reason(stranger, read, about, roster) is None


async def test_record_function_title_rule_for_an_adopting_title():
    from dataclasses import replace

    from grip.access import InMemoryRelationSource, LocalDecider
    from grip.access.decider import PROPERTY_FUNCTION_TITLE

    boss = Subject.for_person(uuid4(), frozenset())
    hr = Subject.for_person(uuid4(), frozenset({"hr"}))
    relations = InMemoryRelationSource(
        organisation_owners={boss.person_id},
        owner_titles={"directeur-generaal"},
        mandate_is_configured=True,
    )
    decider = LocalDecider(relations)
    about = uuid4()

    def titled(person_id, title):
        return replace(
            Resource.person(person_id), properties=((PROPERTY_FUNCTION_TITLE, title),)
        )

    record = Action.RECORD_FUNCTION_TITLE
    got = await decide(decider, boss, record, titled(about, "directeur-generaal"))
    assert got.allowed
    assert got.reason == "organisation:owner"
    own = await decide(
        decider, boss, record, titled(boss.person_id, "directeur-generaal")
    )
    assert not own.allowed
    assert own.reason == "own_person"
    assert not (
        await decide(decider, hr, record, titled(about, "directeur-generaal"))
    ).allowed
    assert (await decide(decider, hr, record, titled(about, "jurist"))).allowed
    assert not (await decide(decider, boss, record, titled(about, "jurist"))).allowed

    # Before the platform set up the mandate nobody records a title.
    bare = LocalDecider(replace(relations, mandate_is_configured=False))
    for subject in (boss, hr):
        for title in ("jurist", "directeur-generaal"):
            got = await decide(bare, subject, record, titled(about, title))
            assert not got.allowed
            assert got.reason == "mandate_not_configured"


async def test_who_decides_on_received_quotes_at_all() -> None:
    from grip.access import InMemoryRelationSource, LocalDecider

    mandated = Subject.for_person(uuid4(), frozenset())
    short = Subject.for_person(uuid4(), frozenset({"tekenbevoegde"}))
    signer = Subject.for_person(uuid4(), frozenset({"tekenbevoegde"}))
    decides = Action.DECIDE_RECEIVED_QUOTES

    # Without a regulation in force: the right tekenbevoegde.
    without = LocalDecider(InMemoryRelationSource())
    got = await decide(without, signer, decides, Resource.instance())
    assert got.allowed
    assert got.reason == "function:tekenbevoegde"
    assert not (await decide(without, mandated, decides, Resource.instance())).allowed

    # With one: a mandate that reaches some amount, whatever the rights.
    relations = InMemoryRelationSource(
        mandate_reaches={
            mandated.person_id: _outcome("covered"),
            short.person_id: _outcome("insufficient", maximum=0),
            signer.person_id: _outcome("unavailable", maximum=0),
        }
    )
    decider = LocalDecider(relations)
    got = await decide(decider, mandated, decides, Resource.instance())
    assert got.allowed
    assert got.reason == "mandate:mandaatregeling_voorbeeld@2026-01-01"
    got = await decide(decider, short, decides, Resource.instance())
    assert not got.allowed
    assert got.reason == "mandate_insufficient"
    got = await decide(decider, signer, decides, Resource.instance())
    assert not got.allowed
    assert got.reason == "mandate_unavailable"
    assert not (
        await decide(decider, mandated, decides, Resource.person(uuid4()))
    ).allowed


async def test_the_owner_reads_the_roster_view_of_a_person() -> None:
    from grip.access import InMemoryRelationSource, LocalDecider

    boss = Subject.for_person(uuid4(), frozenset())
    other = Subject.for_person(uuid4(), frozenset())
    decider = LocalDecider(InMemoryRelationSource(organisation_owners={boss.person_id}))
    about = Resource.person(uuid4())
    got = await decide(decider, boss, Action.READ, about, DataClass.STAFFING_ROSTER)
    assert got.allowed
    assert got.reason == "organisation:owner"
    for data_class in (DataClass.STAFFING, DataClass.PERSON_RATE):
        assert not (await decide(decider, boss, Action.READ, about, data_class)).allowed
    assert not (
        await decide(decider, other, Action.READ, about, DataClass.STAFFING_ROSTER)
    ).allowed
