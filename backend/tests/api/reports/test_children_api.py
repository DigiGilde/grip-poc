"""The assignments of the children under Geld, for who reads every amount.

The children answer through a stand-in outway, in contract terms, so the
route reads them the way it reads a real child: checked against the
contract and translated.
"""

from __future__ import annotations

from datetime import date
from typing import Any

import httpx
import pytest

from grip.access import (
    DataClass,
    build_response,
    schema_classes,
    unclassified_fields,
)
from grip.core.config import get_settings
from grip.federation.contract_loader import SERVICE_OPDRACHTVERKEER
from grip.federation.models import PEER_ROLE_CHILD, Peer
from grip.federation.outway import OutwayClient
from grip.federation.routes import get_outway_client
from grip.schema.children import ChildAssignmentOut, ChildOut, ChildrenOut
from grip.services import assignments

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


async def _child(db_session, name: str, peer_id: str, grant: str) -> None:
    db_session.add(
        Peer(
            peer_id=peer_id,
            name=name,
            base_uri=f"https://grip.{peer_id}.example",
            role=PEER_ROLE_CHILD,
            grant_hashes={SERVICE_OPDRACHTVERKEER: grant},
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
    assert response.json() == {"children": []}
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


async def test_an_owner_of_one_assignment_may_not_count(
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

    assert response.status_code == 403
    assert outway == []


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
        ]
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
