"""The agency under Geld, for the holder of its continuity function (ADR 0066).

The agency answers through a stand-in outway, in contract terms, so the
route reads it the way it reads a real agency: checked against the contract
and translated.
"""

from __future__ import annotations

from datetime import date, timedelta
from typing import Any

import httpx
import pytest

from grip.access import (
    DataClass,
    build_response,
    schema_classes,
    unclassified_fields,
)
from grip.core import clock
from grip.core.config import get_settings
from grip.federation.contract_loader import SERVICE_OPDRACHTVERKEER
from grip.federation.models import PEER_ROLE_AGENCY, PEER_ROLE_CHILD, Peer
from grip.federation.outway import OutwayClient
from grip.federation.routes import get_outway_client
from grip.schema.children import (
    AgencyGroupOut,
    AgencyOut,
    AgencyUnitOut,
    ChildAssignmentOut,
    ChildrenOut,
)
from grip.services import assignments, function_titles

URL = "/api/reports/children"
COUNT_URL = "/api/reports/children/count"
STATUS_URL = "/api/auth/status"

A = DataClass.ASSIGNMENT_BASIC
B = DataClass.ASSIGNMENT_FINANCIAL

AGENCY = "00000000000000000090"
CHILD = "00000000000000000080"
FUNCTION = "plaatsvervangend directeur-generaal vbr"
TOOI = "https://identifier.overheid.nl/tooi/id/oorg/oorg00000"


def _amount(cents: int) -> dict[str, Any]:
    return {"bedrag_centen": cents, "valuta": "EUR"}


def _result(
    name: str, status: str, budgeted: int, used: int, quoted: int | None = None
) -> dict[str, Any]:
    return {
        "opdracht": {
            "uri": f"https://grip.agentschap.example/id/opdracht/{len(name)}",
            "naam": name,
            "soort": "extern",
            "opdrachtgever": {
                "tooi_uri": "https://identifier.overheid.nl/tooi/id/ministerie/mnre0000",
                "naam": "Voorbeeldministerie",
            },
            "opdrachtnemer": {"tooi_uri": TOOI, "naam": "Voorbeeldagentschap"},
            "status": status,
            "periode": {"begindatum": "2026-01-01", "einddatum": "2026-12-31"},
            "context_uris": [],
        },
        "offertebedrag": None if quoted is None else _amount(quoted),
        "begroot": _amount(budgeted),
        "uitputting": _amount(used),
        "beschikbaar": _amount(budgeted - used),
    }


def _counts(running: int, potential: int, done: int, without: int) -> dict[str, int]:
    return {
        "lopend": running,
        "potentieel": potential,
        "afgerond": done,
        "zonder_bedrag": without,
    }


OVERVIEW = {
    "peilmoment": "2026-11-29",
    "eigen": [
        _result("Opdracht Alfa", "in_uitvoering", 1_000_000, 120_000),
        _result("Opdracht Beta", "offerte_uitgegeven", 250_050, 0),
        _result("Opdracht Delta", "in_uitvoering", 0, 30_000, quoted=500_000),
        _result("Opdracht Epsilon", "afgerond", 400_000, 400_000),
    ],
    "per_opdrachtgever": [
        {"soort": "overheid", **_counts(8, 2, 3, 1)},
        {"soort": "derden", **_counts(1, 0, 1, 1)},
    ],
    "per_merk": [
        {
            "merk": {"tooi_uri": TOOI, "naam": "Voorbeeldagentschap"},
            **_counts(6, 1, 3, 1),
            "begroot": _amount(300_000_000),
            "uitputting": _amount(210_000_000),
        },
        {
            "merk": {
                "tooi_uri": TOOI,
                "naam": "Voorbeeldmerk",
                "eenheid_kenmerk": "voorbeeldmerk",
            },
            **_counts(3, 1, 1, 1),
        },
    ],
}

HANDOVER = {"peilmoment": "2026-11-29", "resultaten": []}


def _outway(handler) -> OutwayClient:
    settings = get_settings().model_copy(update={"OUTWAY_URL": "http://outway.test"})
    return OutwayClient(
        settings, http_client=httpx.AsyncClient(transport=httpx.MockTransport(handler))
    )


@pytest.fixture
def answers() -> dict[str, Any]:
    """What the agency answers; a test may replace it."""
    return {"overview": OVERVIEW}


@pytest.fixture
def outway(_test_app, answers):
    """The outway the route uses; records the grant hashes it was asked for."""
    asked: list[str] = []

    def answer(request: httpx.Request) -> httpx.Response:
        grant = request.headers["Fsc-Grant-Hash"]
        asked.append(grant)
        if request.url.path.endswith("/doorgifte/eigenaar"):
            overview = answers["overview"]
            if isinstance(overview, Exception):
                raise overview
            return httpx.Response(200, json=overview)
        return httpx.Response(200, json=HANDOVER)

    _test_app.dependency_overrides[get_outway_client] = lambda: _outway(answer)
    return asked


async def _agency(
    db_session,
    *,
    function: str = FUNCTION,
    peer_id: str = AGENCY,
    is_active: bool = True,
) -> Peer:
    peer = Peer(
        peer_id=peer_id,
        name="Voorbeeldagentschap",
        base_uri=f"https://grip.{peer_id}.example",
        role=PEER_ROLE_AGENCY,
        grant_hashes={SERVICE_OPDRACHTVERKEER: "$agentschap"},
        continuity_function=function,
        is_active=is_active,
    )
    db_session.add(peer)
    await db_session.flush()
    return peer


async def _child(db_session) -> None:
    db_session.add(
        Peer(
            peer_id=CHILD,
            name="Voorbeelddienst",
            base_uri=f"https://grip.{CHILD}.example",
            role=PEER_ROLE_CHILD,
            grant_hashes={SERVICE_OPDRACHTVERKEER: "$dochter"},
        )
    )
    await db_session.flush()


@pytest.fixture
async def hr(create_person):
    return await create_person("hr@example.org", name="Hedy Hr", functions=["hr"])


async def _holder(
    create_person,
    db_session,
    hr,
    title: str = FUNCTION,
    end: date | None = None,
):
    holder = await create_person("pdg@example.org", name="Vera Vastgoed")
    await function_titles.record(
        db_session, holder.id, title, date(2025, 1, 1), end, actor=hr
    )
    await db_session.flush()
    return holder


async def _reads(client) -> tuple[httpx.Response, int, bool]:
    response = await client.get(URL)
    count = (await client.get(COUNT_URL)).json()["count"]
    reads = (await client.get(STATUS_URL)).json()["reads_children"]
    return response, count, reads


async def test_the_continuity_function_holder_reads_the_agency(
    as_person, create_person, db_session, hr, outway
):
    await _agency(db_session)
    await _child(db_session)
    holder = await _holder(create_person, db_session, hr)

    response, count, reads = await _reads(as_person(holder))

    assert response.status_code == 200, response.text
    body = response.json()
    assert body["children"] == []
    (agency,) = body["agencies"]
    assert agency["name"] == "Voorbeeldagentschap"
    assert agency["as_of"] == "2026-11-29"
    assert agency["problem"] is None
    assert [a["name"] for a in agency["running"]] == ["Opdracht Alfa", "Opdracht Delta"]
    assert agency["running"][1]["budget_missing"] is True
    assert [a["name"] for a in agency["potential"]] == ["Opdracht Beta"]
    assert [a["name"] for a in agency["done"]] == ["Opdracht Epsilon"]
    assert (agency["budgeted_cents"], agency["used_cents"]) == (1_500_000, 150_000)
    assert agency["by_client"] == [
        {
            "kind": "government",
            "running_count": 8,
            "potential_count": 2,
            "done_count": 3,
            "without_amount_count": 1,
        },
        {
            "kind": "third_party",
            "running_count": 1,
            "potential_count": 0,
            "done_count": 1,
            "without_amount_count": 1,
        },
    ]
    assert agency["by_unit"] == [
        {
            "name": "Voorbeeldagentschap",
            "unit_key": None,
            "running_count": 6,
            "potential_count": 1,
            "done_count": 3,
            "without_amount_count": 1,
            "budgeted_cents": 300_000_000,
            "used_cents": 210_000_000,
        },
        {
            "name": "Voorbeeldmerk",
            "unit_key": "voorbeeldmerk",
            "running_count": 3,
            "potential_count": 1,
            "done_count": 1,
            "without_amount_count": 1,
            "budgeted_cents": None,
            "used_cents": None,
        },
    ]
    assert count == 1
    assert reads is True
    # Only the agency is asked, and only on the route that reads.
    assert outway == ["$agentschap"]


async def test_a_lezer_and_the_client_line_do_not_read_the_agency(
    as_person, create_person, db_session, outway
):
    await _agency(db_session)
    await _child(db_session)
    lezer = await create_person(
        "lezer@example.org", name="Lex Lezer", functions=["lezer"]
    )
    owner = await create_person(
        "eigen@example.org", name="Eef Eigen", functions=["aanvrager"]
    )
    agency_org = await assignments.upsert_organisation(
        db_session,
        name="Voorbeeldagentschap",
        instance_uri=f"https://grip.{AGENCY}.example",
    )
    assignment, _ = await assignments.create_assignment_request(
        db_session,
        name="Aanvraag Voorbeeldagentschap 2026",
        contractor_organisation_id=agency_org.id,
        actor=owner,
    )
    for step in ("quoted", "accepted"):
        await assignments.transition(db_session, assignment.id, step, actor=owner)
    await db_session.flush()

    # The same reader reads the child.
    response, count, reads = await _reads(as_person(lezer))
    assert response.status_code == 200, response.text
    assert [c["name"] for c in response.json()["children"]] == ["Voorbeelddienst"]
    assert response.json()["agencies"] == []
    assert (count, reads) == (1, True)
    assert outway == ["$dochter"]

    response, count, reads = await _reads(as_person(owner))
    assert response.status_code == 403
    assert (count, reads) == (0, False)
    assert outway == ["$dochter"]


async def test_a_function_that_ended_yesterday_reads_nothing(
    as_person, create_person, db_session, hr, outway
):
    await _agency(db_session)
    holder = await _holder(
        create_person, db_session, hr, end=clock.today() - timedelta(days=1)
    )

    response, count, reads = await _reads(as_person(holder))

    assert response.status_code == 403
    assert count == 0
    assert reads is False
    assert outway == []


async def test_the_title_matches_ignoring_case_and_spaces(
    as_person, create_person, db_session, hr, outway
):
    await _agency(db_session, function="  Plaatsvervangend  Directeur-Generaal VBR")
    holder = await _holder(
        create_person, db_session, hr, title="plaatsvervangend directeur-GENERAAL  vbr "
    )

    response, count, reads = await _reads(as_person(holder))

    assert response.status_code == 200, response.text
    assert [a["name"] for a in response.json()["agencies"]] == ["Voorbeeldagentschap"]
    assert (count, reads) == (1, True)


@pytest.mark.parametrize(
    "peer",
    [{"function": ""}, {"is_active": False}],
    ids=["no-function", "inactive"],
)
async def test_an_agency_without_function_or_inactive_is_read_by_nobody(
    as_person, create_person, db_session, hr, outway, peer
):
    await _agency(db_session, **peer)
    holder = await _holder(create_person, db_session, hr)

    response, count, reads = await _reads(as_person(holder))

    assert response.status_code == 403
    assert (count, reads) == (0, False)
    assert outway == []


async def test_an_unreachable_agency_shows_its_problem(
    as_person, create_person, db_session, hr, outway, answers
):
    await _agency(db_session)
    holder = await _holder(create_person, db_session, hr)
    answers["overview"] = httpx.ConnectError("no route to the agency")

    response = await as_person(holder).get(URL)

    assert response.status_code == 200, response.text
    assert response.json()["agencies"] == [
        {
            "name": "Voorbeeldagentschap",
            "as_of": None,
            "problem": "unreachable",
            "running": [],
            "potential": [],
            "done": [],
            "budgeted_cents": None,
            "used_cents": None,
            "by_client": [],
            "by_unit": [],
        }
    ]


async def test_amounts_per_client_kind_are_a_bad_answer(
    as_person, create_person, db_session, hr, outway, answers
):
    await _agency(db_session)
    holder = await _holder(create_person, db_session, hr)
    leaking = dict(OVERVIEW)
    leaking["per_opdrachtgever"] = [
        {"soort": "overheid", **_counts(1, 0, 0, 0), "begroot": _amount(100)}
    ]
    answers["overview"] = leaking

    response = await as_person(holder).get(URL)

    (agency,) = response.json()["agencies"]
    assert agency["problem"] == "bad_answer"
    assert agency["by_client"] == []


def _amount_keys(value: Any) -> list[str]:
    amount_names = ("budgeted", "used", "quoted", "budget_missing")
    if isinstance(value, dict):
        return [k for k in value if k.startswith(amount_names)] + [
            k for v in value.values() for k in _amount_keys(v)
        ]
    if isinstance(value, list):
        return [k for v in value for k in _amount_keys(v)]
    return []


async def test_amounts_leave_the_answer_without_class_b():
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
    group = AgencyGroupOut(
        kind="government",
        running_count=8,
        potential_count=2,
        done_count=3,
        without_amount_count=1,
    )
    unit = AgencyUnitOut(
        name="Voorbeeldmerk",
        unit_key="voorbeeldmerk",
        running_count=6,
        potential_count=1,
        done_count=3,
        without_amount_count=1,
        budgeted_cents=300_000_000,
        used_cents=210_000_000,
    )
    value = ChildrenOut(
        children=[],
        agencies=[
            AgencyOut(
                name="Voorbeeldagentschap",
                as_of=date(2026, 11, 29),
                problem=None,
                running=[assignment],
                potential=[assignment],
                done=[assignment],
                budgeted_cents=1_000_000,
                used_cents=120_000,
                by_client=[group],
                by_unit=[unit],
            )
        ],
    )
    for schema in (AgencyGroupOut, AgencyUnitOut, AgencyOut, ChildrenOut):
        assert unclassified_fields(schema) == []
    assert schema_classes(AgencyOut) == {A, B}
    # A group per client kind cannot carry an amount at all.
    assert _amount_keys(AgencyGroupOut.model_fields) == []

    without_b = build_response(value, {A})
    with_b = build_response(value, {A, B})

    assert _amount_keys(without_b) == []
    (agency,) = without_b["agencies"]
    assert agency["by_unit"] == [
        {
            "name": "Voorbeeldmerk",
            "unit_key": "voorbeeldmerk",
            "running_count": 6,
            "potential_count": 1,
            "done_count": 3,
            "without_amount_count": 1,
        }
    ]
    assert agency["by_client"] == [group.model_dump()]
    assert with_b["agencies"][0]["by_unit"][0]["budgeted_cents"] == 300_000_000
    assert sorted(set(_amount_keys(with_b))) == [
        "budget_missing",
        "budgeted_cents",
        "quoted_cents",
        "used_cents",
    ]
    assert build_response(value, set()) == {}
