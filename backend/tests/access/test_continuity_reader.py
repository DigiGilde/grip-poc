"""Who at the owner reads an agency: the continuity function alone (ADR 0066)."""

from datetime import date, timedelta
from uuid import UUID, uuid4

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

DAY = date(2026, 11, 29)
AGENCY = "peer-agency"
CHILD = "peer-child"
FUNCTION = "plaatsvervangend directeur-generaal vbr"

A = DataClass.ASSIGNMENT_BASIC
B = DataClass.ASSIGNMENT_FINANCIAL


def _source(
    titles: dict[UUID, list[tuple[str, date, date | None]]],
    *,
    function: str = FUNCTION,
    owners: set[tuple[UUID, str]] | None = None,
) -> InMemoryRelationSource:
    return InMemoryRelationSource(
        peers={
            AGENCY: frozenset({PeerRole.AGENCY}),
            CHILD: frozenset({PeerRole.CHILD}),
        },
        continuity_functions={AGENCY: function},
        function_titles=titles,
        child_client_owners=owners or set(),
    )


async def _decide(decider, subject: Subject, peer_id: str, data_class, day=DAY):
    return await decide(
        decider,
        subject,
        Action.READ,
        Resource.child_instance(peer_id),
        data_class,
        Context(today=day),
    )


async def test_the_continuity_function_holder_reads_the_agency():
    holder = Subject.for_person(uuid4(), frozenset())
    assert holder.person_id
    decider = LocalDecider(
        _source({holder.person_id: [(FUNCTION, date(2025, 1, 1), None)]})
    )

    for data_class in (A, B):
        got = await _decide(decider, holder, AGENCY, data_class)
        assert got.allowed
        assert got.reason == "relation:continuity"
    assert not (await _decide(decider, holder, CHILD, A)).allowed
    for data_class in (DataClass.STAFFING, DataClass.PERSON_RATE):
        assert not (await _decide(decider, holder, AGENCY, data_class)).allowed
    edit = await decide(
        decider, holder, Action.EDIT, Resource.child_instance(AGENCY), A, Context()
    )
    assert not edit.allowed


async def test_a_lezer_and_the_client_line_do_not_read_the_agency():
    lezer = Subject.for_person(uuid4(), frozenset({"lezer"}))
    beheerder = Subject.for_person(uuid4(), frozenset({"beheerder"}))
    owner = Subject.for_person(uuid4(), frozenset({"aanvrager"}))
    assert owner.person_id
    decider = LocalDecider(
        _source({}, owners={(owner.person_id, AGENCY), (owner.person_id, CHILD)})
    )

    for subject in (lezer, beheerder, owner):
        for data_class in (A, B):
            assert not (await _decide(decider, subject, AGENCY, data_class)).allowed
        # The same reader reads a child.
        assert (await _decide(decider, subject, CHILD, B)).allowed


async def test_a_function_that_ended_yesterday_reads_nothing():
    holder = Subject.for_person(uuid4(), frozenset())
    assert holder.person_id
    yesterday = DAY - timedelta(days=1)
    decider = LocalDecider(
        _source({holder.person_id: [(FUNCTION, date(2025, 1, 1), yesterday)]})
    )

    assert not (await _decide(decider, holder, AGENCY, A)).allowed
    assert (await _decide(decider, holder, AGENCY, A, day=yesterday)).allowed


async def test_the_title_matches_ignoring_case_and_spaces():
    holder = Subject.for_person(uuid4(), frozenset())
    assert holder.person_id
    titles = {
        holder.person_id: [
            ("  Plaatsvervangend   Directeur-Generaal VBR ", date(2025, 1, 1), None)
        ]
    }

    got = await _decide(LocalDecider(_source(titles)), holder, AGENCY, B)

    assert got.allowed
    assert got.reason == "relation:continuity"
    assert not (
        await _decide(
            LocalDecider(_source(titles, function="directeur-generaal vbr")),
            holder,
            AGENCY,
            B,
        )
    ).allowed


async def test_an_empty_continuity_function_lets_nobody_read():
    holder = Subject.for_person(uuid4(), frozenset())
    assert holder.person_id
    source = _source({holder.person_id: [(FUNCTION, date(2025, 1, 1), None)]})
    source.continuity_functions[AGENCY] = ""

    assert not await source.holds_continuity_function(holder.person_id, AGENCY, DAY)
    assert not (await _decide(LocalDecider(source), holder, AGENCY, A)).allowed


async def test_the_function_on_a_peer_that_is_no_agency_reads_nothing():
    holder = Subject.for_person(uuid4(), frozenset())
    assert holder.person_id
    source = _source({holder.person_id: [(FUNCTION, date(2025, 1, 1), None)]})
    source.continuity_functions[CHILD] = FUNCTION

    assert not await source.holds_continuity_function(holder.person_id, CHILD, DAY)
    assert not (await _decide(LocalDecider(source), holder, CHILD, A)).allowed
