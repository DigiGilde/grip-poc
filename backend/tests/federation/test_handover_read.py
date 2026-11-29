"""A parent instance reads the hand-over of its child instances.

Two instances in this process, as in ``test_two_instances``: the parent
reads its child through a stand-in outway that forwards to the child's
federation listener. A child that hangs, refuses or answers outside the
contract is a stand-in behind the same outway.
"""

from __future__ import annotations

import asyncio
from collections.abc import Awaitable, Callable
from datetime import date
from typing import Any

import httpx
import pytest
from httpx import ASGITransport, AsyncClient
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine
from sqlalchemy.pool import NullPool

from grip.core.config import get_settings
from grip.federation import registry
from grip.federation.bridge.handover import ChildReading, child_peers, read_children
from grip.federation.bridge.organisations import own_organisation
from grip.federation.contract_loader import SERVICE_OPDRACHTVERKEER
from grip.federation.events import register_event_handlers
from grip.federation.models import PEER_ROLE_CHILD, PEER_ROLE_PARENT, Peer
from grip.federation.outway import OutwayClient
from grip.services import assignments
from grip.services import events as domain_events
from tests import databases as test_databases
from tests.federation.test_two_instances import (
    PEER_HEADER,
    Instance,
    _empty,
    _listener,
    _restore,
    acting_as,
)

Handler = Callable[[httpx.Request], Awaitable[httpx.Response]]


@pytest.fixture
async def family():
    parent = Instance(
        key="moeder",
        name="Ministerie van Voorbeeld",
        base_uri="https://grip.moeder.example",
        peer_id="00000000000000000070",
        tooi_uri="https://identifier.overheid.nl/tooi/id/ministerie/mnre0000",
        database="handover_parent",
        grant="$1$4$naar-moeder",
    )
    child = Instance(
        key="dochter",
        name="Voorbeelddienst",
        base_uri="https://grip.dochter.example",
        peer_id="00000000000000000080",
        tooi_uri="https://identifier.overheid.nl/tooi/id/oorg/oorg00000",
        database="handover_child",
        grant="$1$4$naar-dochter",
    )
    for instance in (parent, child):
        url = test_databases.ensure(instance.database)
        instance.engine = create_async_engine(url, poolclass=NullPool)
        instance.sessions = async_sessionmaker(instance.engine, expire_on_commit=False)
        await _empty(instance.engine)
        instance.app = _listener(instance)
    registry.clear_registries()
    domain_events.clear_handlers()
    register_event_handlers()
    try:
        yield parent, child
    finally:
        domain_events.clear_handlers()
        registry.clear_registries()
        for instance in (parent, child):
            assert instance.engine is not None
            await instance.engine.dispose()
        _restore()


def _forward_to(parent: Instance, target: Instance) -> Handler:
    """What an outway and inway do: deliver at the listener of ``target``."""

    async def forward(request: httpx.Request) -> httpx.Response:
        with acting_as(target):
            async with AsyncClient(
                transport=ASGITransport(app=target.app, raise_app_exceptions=False),
                base_url="http://inway.test",
            ) as inway:
                response = await inway.request(
                    request.method,
                    request.url.raw_path.decode(),
                    headers={PEER_HEADER: parent.peer_id},
                )
        return httpx.Response(
            response.status_code,
            content=response.content,
            headers={"content-type": response.headers.get("content-type", "")},
        )

    return forward


async def _hang(_request: httpx.Request) -> httpx.Response:
    await asyncio.Event().wait()
    raise AssertionError("never answered")


async def _outside_the_contract(_request: httpx.Request) -> httpx.Response:
    return httpx.Response(200, json={"peilmoment": "2026-11-29", "opdrachten": []})


def _outway(
    parent: Instance, by_grant: dict[str, Handler], called: list[str] | None = None
) -> OutwayClient:
    """The outway of ``parent``: by grant hash to a child or a stand-in."""

    async def route(request: httpx.Request) -> httpx.Response:
        grant = request.headers.get("Fsc-Grant-Hash", "")
        if called is not None:
            called.append(grant)
        handler = by_grant.get(grant)
        if handler is None:
            return httpx.Response(403, text="no contract for this grant hash")
        return await handler(request)

    with acting_as(parent):
        return OutwayClient(
            get_settings(),
            http_client=httpx.AsyncClient(transport=httpx.MockTransport(route)),
        )


async def _knows_child(
    parent: Instance, name: str, peer_id: str, grant: str | None, **kwargs: Any
) -> None:
    async with parent.session() as db:
        db.add(
            Peer(
                peer_id=peer_id,
                name=name,
                base_uri=f"https://grip.{peer_id}.example",
                role=kwargs.pop("role", PEER_ROLE_CHILD),
                grant_hashes={SERVICE_OPDRACHTVERKEER: grant} if grant else {},
                **kwargs,
            )
        )


async def _related(parent: Instance, child: Instance, *, as_role: str) -> None:
    """The parent knows the child; the child knows the parent as ``as_role``."""
    await _knows_child(parent, child.name, child.peer_id, child.grant)
    async with child.session() as db:
        db.add(
            Peer(
                peer_id=parent.peer_id,
                name=parent.name,
                organisation_tooi_uri=parent.tooi_uri,
                base_uri=parent.base_uri,
                role=as_role,
                grant_hashes={SERVICE_OPDRACHTVERKEER: parent.grant},
            )
        )


async def _two_assignments(child: Instance) -> None:
    async with child.session() as db:
        own = await own_organisation(db)
        for name, cents in (("Opdracht Alfa", 1_000_000), ("Opdracht Beta", 250_050)):
            assignment = await assignments.create_assignment(
                db,
                name=name,
                actor=None,
                client_organisation_id=own.id,
                contractor_organisation_id=own.id,
                start_date=date(2026, 1, 1),
                end_date=date(2026, 12, 31),
            )
            await assignments.add_budget_line(
                db,
                assignment.id,
                description="Vast bedrag",
                kind="fixed",
                amount_cents=cents,
                year=2026,
                actor=None,
            )


async def _read(parent: Instance, outway: OutwayClient, **kwargs: Any):
    async with parent.session() as db:
        return await read_children(await child_peers(db), outway, **kwargs)


async def test_the_parent_reads_the_assignments_of_its_child(family):
    parent, child = family
    await _related(parent, child, as_role=PEER_ROLE_PARENT)
    await _two_assignments(child)
    outway = _outway(parent, {child.grant: _forward_to(parent, child)})

    (reading,) = await _read(parent, outway)

    assert isinstance(reading, ChildReading)
    assert (reading.peer_id, reading.name, reading.problem) == (
        child.peer_id,
        child.name,
        None,
    )
    assert isinstance(reading.as_of, date)
    by_name = {entry["assignment"]["name"]: entry for entry in reading.assignments}
    assert set(by_name) == {"Opdracht Alfa", "Opdracht Beta"}
    alfa, beta = by_name["Opdracht Alfa"], by_name["Opdracht Beta"]
    assert alfa["budgeted"]["amount_cents"] == 1_000_000
    assert beta["budgeted"]["amount_cents"] == 250_050
    for entry in (alfa, beta):
        assert set(entry["assignment"]) >= {
            "name",
            "status",
            "period",
            "client",
            "contractor",
        }
        assert isinstance(entry["used"]["amount_cents"], int)
        assert isinstance(entry["available"]["amount_cents"], int)


async def test_children_are_read_at_the_same_time_and_a_slow_one_does_not_hold_the_rest(
    family,
):
    parent, child = family
    await _related(parent, child, as_role=PEER_ROLE_PARENT)
    await _two_assignments(child)
    await _knows_child(parent, "Achterblijvende dienst", "00000000000000000090", "$h")
    loop = asyncio.get_running_loop()
    forward = _forward_to(parent, child)
    timeout = 1.0
    asked_at: dict[str, float] = {}

    async def answer(request: httpx.Request) -> httpx.Response:
        asked_at["answering"] = loop.time()
        return await forward(request)

    async def hang(request: httpx.Request) -> httpx.Response:
        asked_at["slow"] = loop.time()
        return await _hang(request)

    outway = _outway(parent, {child.grant: answer, "$h": hang})

    started = loop.time()
    readings = await _read(parent, outway, timeout=timeout)
    elapsed = loop.time() - started

    # Sorted by name, so the slow one comes first; the other is asked before
    # the slow one gives up, and the slow one gives up at its timeout.
    assert [reading.name for reading in readings] == [
        "Achterblijvende dienst",
        child.name,
    ]
    slow, answered = readings
    assert slow.problem == "unreachable"
    assert slow.assignments == ()
    assert slow.as_of is None
    assert answered.problem is None
    assert len(answered.assignments) == 2
    # The second child is asked while the slow one is still pending.
    assert set(asked_at) == {"answering", "slow"}
    assert max(asked_at.values()) < min(asked_at.values()) + timeout
    assert timeout <= elapsed < 2 * timeout + 1


async def test_a_child_that_does_not_know_us_as_parent_is_refused(family):
    parent, child = family
    await _related(parent, child, as_role="counterpart")
    await _two_assignments(child)
    outway = _outway(parent, {child.grant: _forward_to(parent, child)})

    (reading,) = await _read(parent, outway)

    assert reading.problem == "refused"
    assert reading.assignments == ()
    assert reading.as_of is None


async def test_an_answer_outside_the_contract_is_a_bad_answer(family):
    parent, _child = family
    await _knows_child(parent, "Eigenwijze dienst", "00000000000000000091", "$x")
    outway = _outway(parent, {"$x": _outside_the_contract})

    (reading,) = await _read(parent, outway)

    assert reading.problem == "bad_answer"
    assert reading.assignments == ()


async def _server_error(_request: httpx.Request) -> httpx.Response:
    return httpx.Response(500, text="Internal Server Error")


async def _not_json(_request: httpx.Request) -> httpx.Response:
    return httpx.Response(
        200, text="<html>onderhoud</html>", headers={"content-type": "text/html"}
    )


async def test_a_child_answering_500_is_unreachable_and_logged(family, caplog):
    parent, _child = family
    await _knows_child(parent, "Haperende dienst", "00000000000000000096", "$s")
    outway = _outway(parent, {"$s": _server_error})

    with caplog.at_level("WARNING", logger="grip.federation.bridge.handover"):
        (reading,) = await _read(parent, outway)

    assert reading.problem == "unreachable"
    assert reading.assignments == ()
    assert reading.as_of is None
    (record,) = caplog.records
    assert "00000000000000000096" in record.getMessage()
    assert "HTTP 500" in record.getMessage()


async def test_a_200_that_is_not_json_is_a_bad_answer_and_logged(family, caplog):
    parent, _child = family
    await _knows_child(parent, "Onderhoudsdienst", "00000000000000000097", "$n")
    outway = _outway(parent, {"$n": _not_json})

    with caplog.at_level("WARNING", logger="grip.federation.bridge.handover"):
        (reading,) = await _read(parent, outway)

    assert reading.problem == "bad_answer"
    assert reading.assignments == ()
    assert reading.as_of is None
    (record,) = caplog.records
    assert "00000000000000000097" in record.getMessage()
    assert "not JSON" in record.getMessage()


async def test_a_counterpart_or_inactive_peer_is_not_a_child(family):
    parent, child = family
    await _related(parent, child, as_role=PEER_ROLE_PARENT)
    await _knows_child(
        parent, "Partner", "00000000000000000092", "$p", role="counterpart"
    )
    await _knows_child(
        parent, "Gesloten dienst", "00000000000000000093", "$i", is_active=False
    )
    await _knows_child(
        parent, "Voorbeeld elders", "00000000000000000094", "$e", is_example=True
    )
    await _knows_child(parent, "Dienst zonder contract", "00000000000000000095", None)
    called: list[str] = []
    outway = _outway(
        parent,
        {
            child.grant: _forward_to(parent, child),
            "$p": _outside_the_contract,
            "$i": _outside_the_contract,
            "$e": _outside_the_contract,
        },
        called,
    )

    readings = await _read(parent, outway)

    assert [reading.name for reading in readings] == [child.name]
    assert readings[0].problem is None
    assert called == [child.grant]
