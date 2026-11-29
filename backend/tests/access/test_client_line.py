"""Who at the parent reads a child: the client side up to the director (ADR 0064)."""

import itertools
from datetime import date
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
from grip.access.relations import MAX_LINE_STEPS, in_line_up_to_director

DAY = date(2026, 11, 29)
CHILD = "peer-child"
OTHER_CHILD = "peer-other-child"


def _line(*people: UUID) -> set[tuple[UUID, UUID]]:
    """(manager, person) pairs for a chain given from the bottom up."""
    return {(above, below) for below, above in itertools.pairwise(people)}


def _source(
    line: set[tuple[UUID, UUID]],
    titles: dict[UUID, list[tuple[str, date, date | None]]],
    owners: set[tuple[UUID, str]],
) -> InMemoryRelationSource:
    return InMemoryRelationSource(
        peers={
            CHILD: frozenset({PeerRole.CHILD}),
            OTHER_CHILD: frozenset({PeerRole.CHILD}),
        },
        line_managers=line,
        function_titles=titles,
        child_client_owners=owners,
    )


async def _reads(source: InMemoryRelationSource, person: UUID) -> bool:
    return await source.is_client_line_of_child(person, CHILD, DAY)


async def test_the_walk_stops_at_the_first_director_and_includes_them():
    owner, head, director, dg = uuid4(), uuid4(), uuid4(), uuid4()
    source = _source(
        _line(owner, head, director, dg),
        {
            head: [("afdelingshoofd", date(2025, 1, 1), None)],
            director: [(" Directeur ", date(2025, 1, 1), None)],
            dg: [("directeur-generaal", date(2025, 1, 1), None)],
        },
        {(owner, CHILD)},
    )

    assert await _reads(source, owner)
    assert await _reads(source, head)
    assert await _reads(source, director)
    assert not await _reads(source, dg)


async def test_without_a_director_the_walk_goes_to_the_top():
    owner, head, top = uuid4(), uuid4(), uuid4()
    source = _source(
        _line(owner, head, top),
        {top: [("directeur-generaal", date(2025, 1, 1), None)]},
        {(owner, CHILD)},
    )

    assert await _reads(source, head)
    assert await _reads(source, top)


async def test_an_owner_who_is_director_has_the_line_to_the_top():
    owner, dg, sg = uuid4(), uuid4(), uuid4()
    source = _source(
        _line(owner, dg, sg),
        {
            owner: [("directeur", date(2025, 1, 1), None)],
            dg: [("directeur-generaal", date(2025, 1, 1), None)],
            sg: [("secretaris-generaal", date(2025, 1, 1), None)],
        },
        {(owner, CHILD)},
    )

    assert await _reads(source, owner)
    assert await _reads(source, dg)
    assert await _reads(source, sg)


async def test_above_a_director_owner_the_next_director_still_ends_the_line():
    owner, director, top = uuid4(), uuid4(), uuid4()
    source = _source(
        _line(owner, director, top),
        {
            owner: [("directeur", date(2025, 1, 1), None)],
            director: [("directeur", date(2025, 1, 1), None)],
        },
        {(owner, CHILD)},
    )

    assert await _reads(source, director)
    assert not await _reads(source, top)


async def test_a_cycle_ends_the_walk():
    owner, a, b, outsider = uuid4(), uuid4(), uuid4(), uuid4()
    line = _line(owner, a, b) | {(a, b)}
    source = _source(line, {}, {(owner, CHILD)})

    assert await _reads(source, a)
    assert await _reads(source, b)
    assert not await _reads(source, outsider)


async def test_the_walk_is_capped():
    people = [uuid4() for _ in range(MAX_LINE_STEPS + 3)]
    source = _source(_line(*people), {}, {(people[0], CHILD)})

    assert await _reads(source, people[MAX_LINE_STEPS])
    assert not await _reads(source, people[MAX_LINE_STEPS + 1])


async def test_a_function_outside_its_period_does_not_count():
    owner, director, dg = uuid4(), uuid4(), uuid4()
    titles = {director: [("directeur", date(2025, 1, 1), date(2026, 6, 30))]}
    source = _source(_line(owner, director, dg), titles, {(owner, CHILD)})

    # The title ended: the walk passes the former director and goes on.
    assert await _reads(source, dg)
    titles[director] = [("directeur", date(2026, 12, 1), None)]
    assert await _reads(source, dg)
    titles[director] = [("directeur", date(2026, 1, 1), DAY)]
    assert not await _reads(source, dg)


async def test_someone_in_a_line_below_nobody_reads_nothing():
    owner, below, manager_of_nobody = uuid4(), uuid4(), uuid4()
    source = _source(
        _line(below, owner) | _line(uuid4(), manager_of_nobody),
        {},
        {(owner, CHILD)},
    )

    assert not await _reads(source, below)
    assert not await _reads(source, manager_of_nobody)


async def test_the_walk_starts_at_every_owner():
    first, second, boss = uuid4(), uuid4(), uuid4()

    async def manager_of(someone: UUID) -> UUID | None:
        return boss if someone == second else None

    async def no_title(_someone: UUID) -> str | None:
        return None

    assert await in_line_up_to_director(boss, [first, second], manager_of, no_title)
    assert not await in_line_up_to_director(boss, [first], manager_of, no_title)


async def _decide(decider: LocalDecider, subject: Subject, peer_id: str, data_class):
    return await decide(
        decider,
        subject,
        Action.READ,
        Resource.child_instance(peer_id),
        data_class,
        Context(today=DAY),
    )


async def test_the_decision_reads_one_child_through_the_line():
    owner = Subject.for_person(uuid4(), frozenset({"aanvrager"}))
    director = Subject.for_person(uuid4(), frozenset({"tekenbevoegde"}))
    dg = Subject.for_person(uuid4(), frozenset())
    lezer = Subject.for_person(uuid4(), frozenset({"lezer"}))
    beheerder = Subject.for_person(uuid4(), frozenset({"beheerder"}))
    planner = Subject.for_person(uuid4(), frozenset({"planner"}))
    assert owner.person_id
    assert director.person_id
    assert dg.person_id
    decider = LocalDecider(
        _source(
            _line(owner.person_id, director.person_id, dg.person_id),
            {director.person_id: [("directeur", date(2025, 1, 1), None)]},
            {(owner.person_id, CHILD)},
        )
    )
    a, b = DataClass.ASSIGNMENT_BASIC, DataClass.ASSIGNMENT_FINANCIAL

    for subject in (owner, director):
        for data_class in (a, b):
            got = await _decide(decider, subject, CHILD, data_class)
            assert got.allowed
            assert got.reason == "relation:client_line"
        assert not (await _decide(decider, subject, OTHER_CHILD, a)).allowed
    for subject in (dg, planner):
        assert not (await _decide(decider, subject, CHILD, a)).allowed
    for subject, reason in (
        (lezer, "function:lezer"),
        (beheerder, "function:beheerder"),
    ):
        for peer in (CHILD, OTHER_CHILD):
            got = await _decide(decider, subject, peer, b)
            assert got.allowed
            assert got.reason == reason
    for data_class in (DataClass.STAFFING, DataClass.PERSON_RATE):
        assert not (await _decide(decider, owner, CHILD, data_class)).allowed
        assert not (await _decide(decider, lezer, CHILD, data_class)).allowed
    edit = await decide(
        decider, owner, Action.EDIT, Resource.child_instance(CHILD), a, Context()
    )
    assert not edit.allowed


async def test_a_peer_does_not_read_a_child_resource():
    decider = LocalDecider(InMemoryRelationSource())
    got = await decide(
        decider,
        Subject.for_peer("peer-child"),
        Action.READ,
        Resource.child_instance(CHILD),
        DataClass.ASSIGNMENT_BASIC,
    )
    assert not got.allowed


async def test_an_inactive_or_unknown_peer_is_read_by_nobody():
    lezer = Subject.for_person(uuid4(), frozenset({"lezer"}))
    beheerder = Subject.for_person(uuid4(), frozenset({"beheerder"}))
    owner = Subject.for_person(uuid4(), frozenset({"aanvrager"}))
    assert owner.person_id
    # The relation source knows no role for a peer that is not active.
    decider = LocalDecider(
        InMemoryRelationSource(child_client_owners={(owner.person_id, CHILD)})
    )

    for subject in (lezer, beheerder, owner):
        got = await _decide(decider, subject, CHILD, DataClass.ASSIGNMENT_BASIC)
        assert not got.allowed
        assert got.reason == "no_grant"
