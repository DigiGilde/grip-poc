"""The assignments of the children under Geld, for who reads every amount.

The children answer through a stand-in outway, in contract terms, so the
route reads them the way it reads a real child: checked against the
contract and translated.
"""

from __future__ import annotations

from datetime import date
from typing import Any
from uuid import UUID

import httpx
import pytest

from grip.access import (
    DataClass,
    build_response,
    schema_classes,
    unclassified_fields,
)
from grip.core.config import get_settings
from grip.federation.bridge.organisations import own_organisation
from grip.federation.contract_loader import SERVICE_OPDRACHTVERKEER
from grip.federation.models import PEER_ROLE_CHILD, Peer
from grip.federation.outway import OutwayClient
from grip.federation.routes import get_outway_client
from grip.schema.children import ChildAssignmentOut, ChildOut, ChildrenOut
from grip.services import assignments, function_titles

URL = "/api/reports/children"
COUNT_URL = "/api/reports/children/count"

A = DataClass.ASSIGNMENT_BASIC
B = DataClass.ASSIGNMENT_FINANCIAL


def _amount(cents: int) -> dict[str, Any]:
    return {"bedrag_centen": cents, "valuta": "EUR"}


def _result(
    name: str, status: str, budgeted: int, used: int, quoted: int | None = None
) -> dict[str, Any]:
    return {
        "opdracht": {
            "uri": f"https://grip.dochter.example/id/opdracht/{len(name)}",
            "naam": name,
            "soort": "extern",
            "opdrachtgever": {
                "tooi_uri": "https://identifier.overheid.nl/tooi/id/ministerie/mnre0000",
                "naam": "Voorbeeldministerie",
            },
            "opdrachtnemer": {
                "tooi_uri": "https://identifier.overheid.nl/tooi/id/oorg/oorg00000",
                "naam": "Voorbeelddienst",
            },
            "status": status,
            "periode": {"begindatum": "2026-01-01", "einddatum": "2026-12-31"},
            "context_uris": [],
        },
        "offertebedrag": None if quoted is None else _amount(quoted),
        "begroot": _amount(budgeted),
        "uitputting": _amount(used),
        "beschikbaar": _amount(budgeted - used),
    }


HANDOVER = {
    "peilmoment": "2026-11-29",
    "resultaten": [
        _result("Opdracht Alfa", "in_uitvoering", 1_000_000, 120_000),
        _result("Opdracht Beta", "offerte_uitgegeven", 250_050, 0),
        _result("Opdracht Gamma", "concept", 900_000, 0),
        _result("Opdracht Delta", "in_uitvoering", 0, 30_000, quoted=500_000),
    ],
}


def _outway(handler) -> OutwayClient:
    settings = get_settings().model_copy(update={"OUTWAY_URL": "http://outway.test"})
    return OutwayClient(
        settings, http_client=httpx.AsyncClient(transport=httpx.MockTransport(handler))
    )


@pytest.fixture
def outway(_test_app):
    """The outway the route uses; records the grant hashes it was asked for."""
    asked: list[str] = []

    def answer(request: httpx.Request) -> httpx.Response:
        grant = request.headers["Fsc-Grant-Hash"]
        asked.append(grant)
        if grant == "$weigert":
            return httpx.Response(403, json={"title": "Geen toegang"})
        return httpx.Response(200, json=HANDOVER)

    _test_app.dependency_overrides[get_outway_client] = lambda: _outway(answer)
    return asked


async def _child(
    db_session, name: str, peer_id: str, grant: str, tooi_uri: str = ""
) -> None:
    db_session.add(
        Peer(
            peer_id=peer_id,
            name=name,
            base_uri=f"https://grip.{peer_id}.example",
            role=PEER_ROLE_CHILD,
            grant_hashes={SERVICE_OPDRACHTVERKEER: grant},
            organisation_tooi_uri=tooi_uri,
        )
    )
    await db_session.flush()


@pytest.fixture
async def lezer(create_person):
    return await create_person(
        "lezer@example.org", name="Lex Lezer", functions=["lezer"]
    )


async def test_a_reader_with_all_figures_sees_the_children(
    as_person, lezer, db_session, outway
):
    await _child(db_session, "Voorbeelddienst", "00000000000000000080", "$dochter")
    await _child(db_session, "Afwijzende dienst", "00000000000000000081", "$weigert")

    response = await as_person(lezer).get(URL)

    assert response.status_code == 200, response.text
    refused, child = response.json()["children"]
    assert refused == {
        "name": "Afwijzende dienst",
        "as_of": None,
        "problem": "refused",
        "running": [],
        "potential": [],
        "done": [],
        "budgeted_cents": None,
        "used_cents": None,
    }
    assert child["name"] == "Voorbeelddienst"
    assert child["as_of"] == "2026-11-29"
    assert child["problem"] is None
    assert child["running"] == [
        {
            "name": "Opdracht Alfa",
            "status": "in_progress",
            "start_date": "2026-01-01",
            "end_date": "2026-12-31",
            "client_name": "Voorbeeldministerie",
            "budgeted_cents": 1_000_000,
            "used_cents": 120_000,
            "quoted_cents": None,
            "budget_missing": False,
        },
        {
            "name": "Opdracht Delta",
            "status": "in_progress",
            "start_date": "2026-01-01",
            "end_date": "2026-12-31",
            "client_name": "Voorbeeldministerie",
            "budgeted_cents": 500_000,
            "used_cents": 30_000,
            "quoted_cents": 500_000,
            "budget_missing": True,
        },
    ]
    assert [a["status"] for a in child["potential"]] == ["quoted"]
    assert child["done"] == []
    assert (child["budgeted_cents"], child["used_cents"]) == (1_500_000, 150_000)
    assert sorted(outway) == ["$dochter", "$weigert"]


async def test_the_beheerder_sees_the_children_too(
    as_person, create_person, db_session, outway
):
    beheerder = await create_person("beheer@example.org", functions=["beheerder"])
    await _child(db_session, "Voorbeelddienst", "00000000000000000080", "$dochter")

    response = await as_person(beheerder).get(URL)

    assert response.status_code == 200
    assert [c["name"] for c in response.json()["children"]] == ["Voorbeelddienst"]


async def test_an_owner_of_one_assignment_may_not(
    as_person, create_person, db_session, outway
):
    owner = await create_person("eigenaar@example.org", name="Eva Eigenaar")
    await assignments.create_assignment(
        db_session,
        name="Eigen opdracht",
        actor=owner,
        start_date=date(2026, 1, 1),
        end_date=date(2026, 12, 31),
    )
    await _child(db_session, "Voorbeelddienst", "00000000000000000080", "$dochter")

    response = await as_person(owner).get(URL)

    assert response.status_code == 403
    assert outway == []


async def test_no_children_is_an_empty_list(as_person, lezer, outway):
    response = await as_person(lezer).get(URL)

    assert response.status_code == 200
    assert response.json() == {"children": [], "agencies": []}
    assert outway == []


async def test_the_count_needs_no_outway(as_person, lezer, db_session, _test_app):
    def forbidden():
        raise AssertionError("the count must not use the outway")

    _test_app.dependency_overrides[get_outway_client] = forbidden
    await _child(db_session, "Voorbeelddienst", "00000000000000000080", "$dochter")
    await _child(db_session, "Afwijzende dienst", "00000000000000000081", "$weigert")

    response = await as_person(lezer).get(COUNT_URL)

    assert response.status_code == 200, response.text
    assert response.json() == {"count": 2}


async def test_the_count_is_zero_without_children(as_person, lezer, outway):
    response = await as_person(lezer).get(COUNT_URL)

    assert response.status_code == 200
    assert response.json() == {"count": 0}
    assert outway == []


async def test_an_owner_of_one_assignment_counts_none(
    as_person, create_person, db_session, outway
):
    owner = await create_person("eigenaar@example.org", name="Eva Eigenaar")
    await assignments.create_assignment(
        db_session,
        name="Eigen opdracht",
        actor=owner,
        start_date=date(2026, 1, 1),
        end_date=date(2026, 12, 31),
    )
    await _child(db_session, "Voorbeelddienst", "00000000000000000080", "$dochter")

    response = await as_person(owner).get(COUNT_URL)

    assert response.status_code == 200
    assert response.json() == {"count": 0}
    assert outway == []


# -- the client side of a child: the owner and the line up to the director ----

CHILD = "00000000000000000080"
OTHER_CHILD = "00000000000000000082"
TOOI = "https://identifier.overheid.nl/tooi/id/oorg/oorg00000"
OTHER_TOOI = "https://identifier.overheid.nl/tooi/id/oorg/oorg00001"


async def _title(db_session, person, title: str, actor) -> None:
    await function_titles.record(
        db_session, person.id, title, date(2025, 1, 1), None, actor=actor
    )


async def _given(db_session, owner, contractor_id, *steps: str):
    """An assignment this instance asks of the contractor, moved through the steps."""
    own = await own_organisation(db_session)
    assignment, _ = await assignments.create_assignment_request(
        db_session,
        name="Aanvraag Voorbeelddienst 2026",
        contractor_organisation_id=contractor_id,
        client_organisation_id=own.id,
        actor=owner,
    )
    for step in steps:
        await assignments.transition(db_session, assignment.id, step, actor=owner)
    await db_session.flush()
    return assignment


@pytest.fixture
async def client_line(create_person, db_session):
    """An owner of an assignment given to a child, and the line above her.

    Line: owner, director (directeur), dg (directeur-generaal, no right).
    """
    hr = await create_person("hr@example.org", name="Hedy Hr", functions=["hr"])
    dg = await create_person("dg@example.org", name="Dirk Dg")
    director = await create_person(
        "dir@example.org",
        name="Tara Teken",
        functions=["tekenbevoegde"],
        manager_id=dg.id,
    )
    owner = await create_person(
        "anouk@example.org",
        name="Ada Aanvraag",
        functions=["aanvrager"],
        manager_id=director.id,
    )
    below = await create_person(
        "onder@example.org", name="Olaf Onder", manager_id=owner.id
    )
    await _title(db_session, director, "directeur", hr)
    await _title(db_session, dg, "directeur-generaal", hr)

    await _child(db_session, "Voorbeelddienst", CHILD, "$dochter")
    await _child(db_session, "Andere dienst", OTHER_CHILD, "$andere")
    contractor = await assignments.upsert_organisation(
        db_session,
        name="Voorbeelddienst",
        instance_uri=f"https://grip.{CHILD}.example/",
    )
    await _given(db_session, owner, contractor.id, "quoted", "accepted")
    return {"owner": owner, "director": director, "dg": dg, "below": below}


@pytest.mark.parametrize("who", ["owner", "director"])
async def test_the_client_line_reads_only_its_own_child(
    as_person, client_line, outway, who
):
    client = as_person(client_line[who])

    response = await client.get(URL)
    count = await client.get(COUNT_URL)

    assert response.status_code == 200, response.text
    (child,) = response.json()["children"]
    assert child["name"] == "Voorbeelddienst"
    assert child["budgeted_cents"] == 1_500_000
    assert child["running"][0]["used_cents"] == 120_000
    assert outway == ["$dochter"]
    assert count.json() == {"count": 1}


@pytest.mark.parametrize("who", ["dg", "below"])
async def test_outside_the_client_line_there_is_nothing(
    as_person, client_line, outway, who
):
    client = as_person(client_line[who])

    response = await client.get(URL)
    count = await client.get(COUNT_URL)

    assert response.status_code == 403
    assert outway == []
    assert count.json() == {"count": 0}


@pytest.mark.parametrize(
    ("who", "reads"),
    [("owner", True), ("director", True), ("dg", False), ("below", False)],
)
async def test_the_session_says_whether_any_child_is_readable(
    as_person, client_line, outway, who, reads
):
    response = await as_person(client_line[who]).get("/api/auth/status")

    assert response.status_code == 200
    assert response.json()["reads_children"] is reads
    assert outway == []


async def _owner_reads(as_person, create_person) -> tuple[Any, Any]:
    owner = await create_person(
        "eigen@example.org", name="Eef Eigen", functions=["aanvrager"]
    )
    return owner, lambda: as_person(owner).get(COUNT_URL)


@pytest.mark.parametrize(
    ("steps", "count"),
    [
        ((), 0),
        (("quoted",), 0),
        (("quoted", "verbally_agreed"), 0),
        (("quoted", "rejected"), 0),
        (("quoted", "accepted"), 1),
        (("quoted", "accepted", "cancelled"), 0),
    ],
)
async def test_only_an_agreed_assignment_opens_the_child(
    as_person, create_person, db_session, outway, steps, count
):
    owner, counted = await _owner_reads(as_person, create_person)
    await _child(db_session, "Voorbeelddienst", CHILD, "$dochter")
    contractor = await assignments.upsert_organisation(
        db_session, name="Voorbeelddienst", instance_uri=f"https://grip.{CHILD}.example"
    )
    reason = {"verbally_agreed": "Akkoord van de directeur", "rejected": None}
    assignment = await _given(db_session, owner, contractor.id)
    for step in steps:
        await assignments.transition(
            db_session, assignment.id, step, actor=owner, reason=reason.get(step)
        )
    await db_session.flush()

    assert (await counted()).json() == {"count": count}


async def test_a_draft_to_the_child_opens_nothing(
    as_person, create_person, db_session, outway
):
    owner, counted = await _owner_reads(as_person, create_person)
    await _child(db_session, "Voorbeelddienst", CHILD, "$dochter")
    own = await own_organisation(db_session)
    contractor = await assignments.upsert_organisation(
        db_session, name="Voorbeelddienst", instance_uri=f"https://grip.{CHILD}.example"
    )
    await assignments.create_assignment(
        db_session,
        name="Concept Voorbeelddienst",
        client_organisation_id=own.id,
        contractor_organisation_id=contractor.id,
        actor=owner,
    )
    await db_session.flush()

    assert (await counted()).json() == {"count": 0}


async def test_a_hand_made_organisation_with_the_child_uri_and_a_draft_opens_nothing(
    as_person, create_person, db_session, outway
):
    maker = await create_person(
        "maker@example.org", name="Mo Maker", functions=["aanvrager", "planner"]
    )
    await _child(db_session, "Voorbeelddienst", CHILD, "$dochter")
    client = as_person(maker)
    made = await client.post(
        "/api/organisations",
        json={"name": "Nagemaakt", "instance_uri": f"https://grip.{CHILD}.example"},
    )
    assert made.status_code == 201, made.text
    own = await own_organisation(db_session)
    await assignments.create_assignment(
        db_session,
        name="Nep 2026",
        client_organisation_id=own.id,
        contractor_organisation_id=UUID(made.json()["id"]),
        actor=maker,
    )
    await db_session.flush()

    assert (await client.get(COUNT_URL)).json() == {"count": 0}
    assert (await client.get(URL)).status_code == 403
    assert outway == []


@pytest.mark.parametrize(("tooi", "count"), [(TOOI, 1), (OTHER_TOOI, 0)])
async def test_the_contractor_carries_the_tooi_uri_the_child_names(
    as_person, create_person, db_session, outway, tooi, count
):
    owner, counted = await _owner_reads(as_person, create_person)
    await _child(db_session, "Voorbeelddienst", CHILD, "$dochter", tooi_uri=TOOI)
    contractor = await assignments.upsert_organisation(
        db_session,
        name="Voorbeelddienst",
        tooi_uri=tooi,
        instance_uri=f"https://grip.{CHILD}.example",
    )
    await _given(db_session, owner, contractor.id, "quoted", "accepted")

    assert (await counted()).json() == {"count": count}


async def test_a_reader_of_all_figures_still_reads_every_child(
    as_person, client_line, lezer, outway
):
    response = await as_person(lezer).get(URL)
    count = await as_person(lezer).get(COUNT_URL)

    assert [c["name"] for c in response.json()["children"]] == [
        "Andere dienst",
        "Voorbeelddienst",
    ]
    assert sorted(outway) == ["$andere", "$dochter"]
    assert count.json() == {"count": 2}


async def test_a_planner_without_a_rule_gets_a_403(
    as_person, client_line, create_person, outway
):
    planner = await create_person(
        "planner@example.org", name="Pim Planner", functions=["planner"]
    )

    response = await as_person(planner).get(URL)

    assert response.status_code == 403
    assert outway == []
    assert (await as_person(planner).get(COUNT_URL)).json() == {"count": 0}
    status = await as_person(planner).get("/api/auth/status")
    assert status.json()["reads_children"] is False


def _cents_keys(value: Any) -> list[str]:
    if isinstance(value, dict):
        return [k for k in value if k.endswith("_cents")] + [
            k for v in value.values() for k in _cents_keys(v)
        ]
    if isinstance(value, list):
        return [k for v in value for k in _cents_keys(v)]
    return []


async def test_without_class_b_there_are_no_amounts():
    assignment = ChildAssignmentOut(
        name="Opdracht Alfa",
        status="in_progress",
        start_date=date(2026, 1, 1),
        end_date=None,
        client_name="Voorbeeldministerie",
        budgeted_cents=1_000_000,
        used_cents=120_000,
        quoted_cents=900_000,
        budget_missing=True,
    )
    value = ChildrenOut(
        children=[
            ChildOut(
                name="Voorbeelddienst",
                as_of=date(2026, 11, 29),
                problem=None,
                running=[assignment],
                potential=[assignment],
                done=[assignment],
                budgeted_cents=1_000_000,
                used_cents=120_000,
            )
        ],
        agencies=[],
    )
    for schema in (ChildAssignmentOut, ChildOut, ChildrenOut):
        assert unclassified_fields(schema) == []
    assert schema_classes(ChildrenOut) == {A, B}

    without_b = build_response(value, {A})
    with_b = build_response(value, {A, B})

    assert _cents_keys(without_b) == []
    (child,) = without_b["children"]
    assert child["running"][0] == {
        "name": "Opdracht Alfa",
        "status": "in_progress",
        "start_date": "2026-01-01",
        "end_date": None,
        "client_name": "Voorbeeldministerie",
    }
    assert sorted(set(_cents_keys(with_b))) == [
        "budgeted_cents",
        "quoted_cents",
        "used_cents",
    ]
    assert with_b["children"][0]["running"][0]["budget_missing"] is True
    assert build_response(value, set()) == {}
