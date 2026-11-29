"""An agency gives its owner an overview: own assignments and totals.

Two instances in this process, as in ``test_two_instances``: the owner pulls
``getOwnerOverview`` from the agency through a stand-in outway. The owner
must never be able to recognise an assignment of another client, so the
totals leave out the owner's own assignments, only the brands carry amounts
and a small brand loses them.
"""

from __future__ import annotations

import logging
from datetime import date
from decimal import Decimal
from typing import Any

import pytest
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine
from sqlalchemy.pool import NullPool

from grip.federation import registry
from grip.federation.bridge.organisations import from_reference, own_organisation
from grip.federation.contract_loader import SERVICE_OPDRACHTVERKEER
from grip.federation.events import register_event_handlers
from grip.federation.models import (
    PEER_ROLE_AGENCY,
    PEER_ROLE_OWNER,
    PEER_ROLE_PARENT,
    Peer,
)
from grip.models.organisation import Organisation
from grip.services import assignments
from grip.services import events as domain_events
from tests import databases as test_databases
from tests.federation.test_two_instances import (
    Instance,
    _empty,
    _listener,
    _pull,
    _restore,
    _stand_in_outway,
)

OTHER_MINISTRY = "https://identifier.overheid.nl/tooi/id/ministerie/mnre1111"
AMOUNT = 1_000_000


@pytest.fixture
async def pair():
    owner = Instance(
        key="eigenaar",
        name="Ministerie van Voorbeeld",
        base_uri="https://grip.eigenaar.example",
        peer_id="00000000000000000110",
        tooi_uri="https://identifier.overheid.nl/tooi/id/ministerie/mnre0000",
        database="owner_overview_owner",
        grant="$1$4$naar-eigenaar",
    )
    agency = Instance(
        key="agentschap",
        name="Voorbeeldagentschap",
        base_uri="https://grip.agentschap.example",
        peer_id="00000000000000000120",
        tooi_uri="https://identifier.overheid.nl/tooi/id/oorg/oorg00000",
        database="owner_overview_agency",
        grant="$1$4$naar-agentschap",
    )
    for instance in (owner, agency):
        url = test_databases.ensure(instance.database)
        instance.engine = create_async_engine(url, poolclass=NullPool)
        instance.sessions = async_sessionmaker(instance.engine, expire_on_commit=False)
        await _empty(instance.engine)
        instance.app = _listener(instance)
    by_grant = {owner.grant: owner, agency.grant: agency}
    owner.outway = _stand_in_outway(owner, by_grant)
    agency.outway = _stand_in_outway(agency, by_grant)
    registry.clear_registries()
    domain_events.clear_handlers()
    register_event_handlers()
    try:
        yield owner, agency
    finally:
        domain_events.clear_handlers()
        registry.clear_registries()
        for instance in (owner, agency):
            assert instance.engine is not None
            await instance.engine.dispose()
        _restore()


async def _relate(owner: Instance, agency: Instance, *, as_role: str) -> None:
    """The owner knows the agency; the agency knows the owner as ``as_role``.

    Financial inspection stays off: the owner reads its own amounts anyway.
    """
    async with owner.session() as db:
        db.add(
            Peer(
                peer_id=agency.peer_id,
                name=agency.name,
                organisation_tooi_uri=agency.tooi_uri,
                base_uri=agency.base_uri,
                role=PEER_ROLE_AGENCY,
                grant_hashes={SERVICE_OPDRACHTVERKEER: agency.grant},
            )
        )
    async with agency.session() as db:
        db.add(
            Peer(
                peer_id=owner.peer_id,
                name=owner.name,
                organisation_tooi_uri=owner.tooi_uri,
                base_uri=owner.base_uri,
                role=as_role,
                grant_hashes={SERVICE_OPDRACHTVERKEER: owner.grant},
                financial_inspection=False,
            )
        )


class Parties:
    """The organisations at the agency's side."""

    def __init__(self, db: AsyncSession, owner: Instance) -> None:
        self.db = db
        self.owner_instance = owner

    async def load(self) -> Parties:
        db = self.db
        self.agency = await own_organisation(db)
        self.owner = await from_reference(db, self.owner_instance.reference())
        self.ministry = await assignments.upsert_organisation(
            db, name="Ander ministerie voorbeeld", tooi_uri=OTHER_MINISTRY
        )
        self.foundation = await assignments.upsert_organisation(
            db, name="Stichting Voorbeeld"
        )
        self.brand = await assignments.upsert_organisation(
            db,
            name="Voorbeeldmerk",
            tooi_uri=self.agency.tooi_uri,
            unit_key="voorbeeldmerk",
            parent_id=self.agency.id,
        )
        self.second_brand = await assignments.upsert_organisation(
            db,
            name="Tweede voorbeeldmerk",
            tooi_uri=self.agency.tooi_uri,
            unit_key="tweede-voorbeeldmerk",
            parent_id=self.agency.id,
        )
        return self


async def _assignment(
    db: AsyncSession,
    name: str,
    client: Organisation,
    contractor: Organisation,
    status: str,
    *,
    kind: str = "external",
    unpriceable: bool = False,
) -> None:
    assignment = await assignments.create_assignment(
        db,
        name=name,
        actor=None,
        kind=kind,
        client_organisation_id=client.id,
        contractor_organisation_id=contractor.id,
        start_date=date(2026, 1, 1),
        end_date=date(2026, 12, 31),
    )
    if unpriceable:
        # No rate card for this category: the assignment cannot be priced.
        await assignments.add_budget_line(
            db,
            assignment.id,
            description="Adviseur",
            kind="personnel",
            role="Adviseur",
            fte=Decimal("1"),
            rate_category="D",
            actor=None,
        )
    else:
        await assignments.add_budget_line(
            db,
            assignment.id,
            description="Vast bedrag",
            kind="fixed",
            amount_cents=AMOUNT,
            year=2026,
            actor=None,
        )
    assignment.status = status
    await db.flush()


async def _overview(owner: Instance, agency: Instance) -> dict[str, Any]:
    response = await _pull(owner, agency, "getOwnerOverview")
    assert response.status_code == 200, response.text
    body: dict[str, Any] = response.json()
    return body


def _by(groups: list[dict[str, Any]], field: str) -> dict[str, dict[str, Any]]:
    return {
        group[field] if isinstance(group[field], str) else group[field]["naam"]: group
        for group in groups
    }


async def test_owner_gets_own_assignments_and_totals(pair):
    owner, agency = pair
    await _relate(owner, agency, as_role=PEER_ROLE_OWNER)
    async with agency.session() as db:
        p = await Parties(db, owner).load()
        await _assignment(
            db, "Opdracht van de eigenaar", p.owner, p.agency, "in_progress"
        )
        for n in range(3):
            await _assignment(
                db, f"Ministerie {n}", p.ministry, p.agency, "in_progress"
            )
        await _assignment(db, "Ministerie aanvraag", p.ministry, p.agency, "requested")
        await _assignment(
            db, "Ministerie mondeling", p.ministry, p.agency, "verbally_agreed"
        )
        await _assignment(db, "Ministerie klaar", p.ministry, p.agency, "completed")
        await _assignment(db, "Stichting 1", p.foundation, p.brand, "accepted")
        await _assignment(db, "Stichting 2", p.foundation, p.brand, "in_progress")
        await _assignment(db, "Stichting 3", p.foundation, p.agency, "in_progress")
        await _assignment(db, "Stichting afgewezen", p.foundation, p.agency, "rejected")

    body = await _overview(owner, agency)

    # Own assignments one by one, with amounts, although financial
    # inspection is off on the owner's peer.
    (own,) = body["eigen"]
    assert own["opdracht"]["naam"] == "Opdracht van de eigenaar"
    assert own["begroot"]["bedrag_centen"] == AMOUNT
    assert isinstance(own["uitputting"]["bedrag_centen"], int)

    # The owner's assignment is in no group: the owner has a TOOI URI, so it
    # would have been a fourth running government assignment.
    clients = _by(body["per_opdrachtgever"], "soort")
    assert set(clients) == {"overheid", "derden"}
    government, third = clients["overheid"], clients["derden"]
    assert (government["lopend"], government["potentieel"]) == (3, 2)
    assert (government["afgerond"], government["zonder_bedrag"]) == (1, 0)
    assert (third["lopend"], third["potentieel"], third["afgerond"]) == (3, 0, 0)
    # Counts only per kind of client.
    for group in clients.values():
        assert "begroot" not in group
        assert "uitputting" not in group

    # Per brand: the agency 4 running, the brand 2. The brand is small and
    # takes the agency's amounts along.
    brands = _by(body["per_merk"], "merk")
    assert set(brands) == {agency.name, "Voorbeeldmerk"}
    assert brands[agency.name]["lopend"] == 4
    assert brands["Voorbeeldmerk"]["lopend"] == 2
    assert brands["Voorbeeldmerk"]["merk"]["eenheid_kenmerk"] == "voorbeeldmerk"
    for group in brands.values():
        assert "begroot" not in group
        assert "uitputting" not in group

    # Nothing names another client or its assignments.
    text = str(body)
    for leak in ("Ministerie 0", "Stichting", "Ander ministerie", OTHER_MINISTRY):
        assert leak not in text


async def test_a_unit_of_the_owner_lets_no_other_client_be_derived(pair):
    owner, agency = pair
    await _relate(owner, agency, as_role=PEER_ROLE_OWNER)
    async with agency.session() as db:
        p = await Parties(db, owner).load()
        unit = await assignments.upsert_organisation(
            db,
            name="Directie van de eigenaar",
            tooi_uri=owner.tooi_uri,
            unit_key="directie",
            parent_id=p.owner.id,
        )
        for n in range(2):
            await _assignment(db, f"Directie {n}", unit, p.brand, "in_progress")
        await _assignment(db, "Ministerie 0", p.ministry, p.brand, "in_progress")

    body = await _overview(owner, agency)

    # Not under own: the decider gives the owner only its own instance.
    assert body["eigen"] == []
    # Only the other client counts. The brand then holds one priced
    # assignment and shows no amounts, so the owner, who knows its two,
    # cannot subtract them from a total of three.
    (government,) = body["per_opdrachtgever"]
    assert government["lopend"] == 1
    (brand,) = body["per_merk"]
    assert brand["lopend"] == 1
    assert "begroot" not in brand
    assert "uitputting" not in brand
    assert "Directie" not in str(body)


async def test_every_organisation_on_the_owner_side_is_left_out(pair):
    owner, agency = pair
    await _relate(owner, agency, as_role=PEER_ROLE_OWNER)
    async with agency.session() as db:
        p = await Parties(db, owner).load()
        daughter = await assignments.upsert_organisation(
            db,
            name="Dochter van de eigenaar",
            tooi_uri="https://identifier.overheid.nl/tooi/id/oorg/oorg11111",
            instance_uri="https://grip.dochter.example",
            parent_id=p.owner.id,
        )
        below_daughter = await assignments.upsert_organisation(
            db,
            name="Team van de dochter",
            tooi_uri=daughter.tooi_uri,
            unit_key="team",
            parent_id=daughter.id,
        )
        # Recorded without a parent, but with the owner's TOOI URI.
        loose = await assignments.upsert_organisation(
            db, name="Los onderdeel", tooi_uri=owner.tooi_uri, unit_key="los"
        )
        for client in (daughter, below_daughter, loose):
            await _assignment(db, f"Van {client.name}", client, p.agency, "accepted")
        for n in range(3):
            await _assignment(
                db, f"Ministerie {n}", p.ministry, p.agency, "in_progress"
            )

    body = await _overview(owner, agency)

    assert body["eigen"] == []
    (government,) = body["per_opdrachtgever"]
    assert government["lopend"] == 3
    (brand,) = body["per_merk"]
    assert brand["lopend"] == 3
    assert brand["begroot"]["bedrag_centen"] == 3 * AMOUNT


async def test_an_agency_recorded_below_its_owner_keeps_its_clients(pair):
    owner, agency = pair
    await _relate(owner, agency, as_role=PEER_ROLE_OWNER)
    async with agency.session() as db:
        p = await Parties(db, owner).load()
        p.agency.parent_id = p.owner.id
        daughter = await assignments.upsert_organisation(
            db,
            name="Dochter van het agentschap",
            tooi_uri=p.agency.tooi_uri,
            unit_key="dochter",
            instance_uri="https://grip.agentschapsdochter.example",
            parent_id=p.agency.id,
        )
        for n in range(3):
            await _assignment(db, f"Dochter {n}", daughter, p.agency, "in_progress")

    body = await _overview(owner, agency)

    (brand,) = body["per_merk"]
    assert brand["lopend"] == 3


async def test_a_contractor_unit_with_its_own_grip_does_not_count(pair):
    owner, agency = pair
    await _relate(owner, agency, as_role=PEER_ROLE_OWNER)
    async with agency.session() as db:
        p = await Parties(db, owner).load()
        daughter = await assignments.upsert_organisation(
            db,
            name="Voorbeeldgilde",
            tooi_uri=p.agency.tooi_uri,
            unit_key="voorbeeldgilde",
            instance_uri="https://grip.gilde.example",
            parent_id=p.agency.id,
        )
        for n in range(3):
            await _assignment(db, f"Gilde {n}", p.ministry, daughter, "in_progress")
        await _assignment(
            db, "Gilde voor de eigenaar", p.owner, daughter, "in_progress"
        )

    body = await _overview(owner, agency)

    assert body["eigen"] == []
    assert body["per_opdrachtgever"] == []
    assert body["per_merk"] == []


async def test_an_assignment_the_agency_gives_does_not_count(pair):
    owner, agency = pair
    await _relate(owner, agency, as_role=PEER_ROLE_OWNER)
    async with agency.session() as db:
        p = await Parties(db, owner).load()
        for n in range(3):
            await _assignment(
                db, f"Uitbesteed {n}", p.agency, p.ministry, "in_progress"
            )
            await _assignment(
                db, f"Intern {n}", p.agency, p.agency, "in_progress", kind="internal"
            )
            await _assignment(db, f"Via merk {n}", p.brand, p.agency, "in_progress")

    body = await _overview(owner, agency)

    assert body["per_opdrachtgever"] == []
    assert body["per_merk"] == []


async def test_an_agency_without_other_assignments_answers_empty_groups(pair):
    owner, agency = pair
    await _relate(owner, agency, as_role=PEER_ROLE_OWNER)
    async with agency.session() as db:
        p = await Parties(db, owner).load()
        await _assignment(db, "Opdracht van de eigenaar", p.owner, p.agency, "accepted")

    body = await _overview(owner, agency)

    assert [entry["opdracht"]["naam"] for entry in body["eigen"]] == [
        "Opdracht van de eigenaar"
    ]
    assert body["per_opdrachtgever"] == []
    assert body["per_merk"] == []
    assert date.fromisoformat(body["peilmoment"])


async def test_parent_may_not_call_owner_overview(pair):
    owner, agency = pair
    await _relate(owner, agency, as_role=PEER_ROLE_PARENT)

    response = await _pull(owner, agency, "getOwnerOverview")

    assert response.status_code == 403, response.text


async def test_owner_may_not_call_handover_assignments(pair):
    owner, agency = pair
    await _relate(owner, agency, as_role=PEER_ROLE_OWNER)

    response = await _pull(owner, agency, "getHandoverAssignments")

    assert response.status_code == 403, response.text


async def test_unpriceable_assignment_does_not_fail(pair):
    owner, agency = pair
    await _relate(owner, agency, as_role=PEER_ROLE_OWNER)
    async with agency.session() as db:
        p = await Parties(db, owner).load()
        for n in range(3):
            await _assignment(
                db, f"Ministerie {n}", p.ministry, p.agency, "in_progress"
            )
        await _assignment(
            db, "Zonder tarief", p.ministry, p.agency, "in_progress", unpriceable=True
        )
        await _assignment(
            db,
            "Eigen zonder tarief",
            p.owner,
            p.agency,
            "in_progress",
            unpriceable=True,
        )

    body = await _overview(owner, agency)

    # An own assignment that cannot be priced is left out, not guessed.
    assert body["eigen"] == []
    (government,) = body["per_opdrachtgever"]
    assert (government["lopend"], government["zonder_bedrag"]) == (4, 1)
    (brand,) = body["per_merk"]
    assert (brand["lopend"], brand["zonder_bedrag"]) == (4, 1)
    assert brand["begroot"]["bedrag_centen"] == 3 * AMOUNT


async def test_amounts_follow_from_neither_grouping(pair):
    owner, agency = pair
    await _relate(owner, agency, as_role=PEER_ROLE_OWNER)
    async with agency.session() as db:
        p = await Parties(db, owner).load()
        # The reviewer's case: one brand without a running assignment, one
        # with one, the agency with five; government 3 and third parties 3.
        await _assignment(db, "Merk aanvraag", p.ministry, p.brand, "requested")
        await _assignment(db, "Merk twee", p.foundation, p.second_brand, "accepted")
        for n in range(3):
            await _assignment(
                db, f"Ministerie {n}", p.ministry, p.agency, "in_progress"
            )
        for n in range(2):
            await _assignment(db, f"Stichting {n}", p.foundation, p.agency, "accepted")

    body = await _overview(owner, agency)

    clients = _by(body["per_opdrachtgever"], "soort")
    assert (clients["overheid"]["lopend"], clients["derden"]["lopend"]) == (3, 3)
    for group in clients.values():
        assert "begroot" not in group
        assert "uitputting" not in group
    brands = _by(body["per_merk"], "merk")
    assert {name: group["lopend"] for name, group in brands.items()} == {
        agency.name: 5,
        "Voorbeeldmerk": 0,
        "Tweede voorbeeldmerk": 1,
    }
    # One priced assignment in a hidden brand would follow from the
    # agency's total, so the agency loses its amounts too.
    for group in brands.values():
        assert "begroot" not in group
        assert "uitputting" not in group


async def test_brands_large_enough_show_their_amounts(pair):
    owner, agency = pair
    await _relate(owner, agency, as_role=PEER_ROLE_OWNER)
    async with agency.session() as db:
        p = await Parties(db, owner).load()
        for n in range(4):
            await _assignment(
                db, f"Ministerie {n}", p.ministry, p.agency, "in_progress"
            )
        for n in range(3):
            await _assignment(db, f"Stichting {n}", p.foundation, p.brand, "accepted")

    body = await _overview(owner, agency)

    brands = _by(body["per_merk"], "merk")
    assert brands[agency.name]["begroot"]["bedrag_centen"] == 4 * AMOUNT
    assert brands["Voorbeeldmerk"]["begroot"]["bedrag_centen"] == 3 * AMOUNT
    for group in body["per_opdrachtgever"]:
        assert "begroot" not in group
        assert "uitputting" not in group


async def _brand_without_tooi(db: AsyncSession, p: Parties) -> None:
    unit = await assignments.upsert_organisation(
        db, name="Merk zonder TOOI", parent_id=p.agency.id
    )
    for n in range(3):
        await _assignment(db, f"Zonder TOOI {n}", p.ministry, unit, "in_progress")
    for n in range(3):
        await _assignment(db, f"Merk {n}", p.ministry, p.brand, "in_progress")


async def test_a_brand_without_tooi_takes_the_agencys_from_its_row(pair):
    owner, agency = pair
    await _relate(owner, agency, as_role=PEER_ROLE_OWNER)
    async with agency.session() as db:
        p = await Parties(db, owner).load()
        await _brand_without_tooi(db, p)
    agency_tooi = agency.tooi_uri
    # The agency runs without INSTANCE_TOOI_URI; its own row still has one.
    agency.tooi_uri = ""

    body = await _overview(owner, agency)

    brands = _by(body["per_merk"], "merk")
    assert brands["Merk zonder TOOI"]["merk"]["tooi_uri"] == agency_tooi
    assert brands["Merk zonder TOOI"]["lopend"] == 3


async def test_a_brand_without_any_tooi_is_left_out_not_the_answer(pair, caplog):
    owner, agency = pair
    await _relate(owner, agency, as_role=PEER_ROLE_OWNER)
    async with agency.session() as db:
        p = await Parties(db, owner).load()
        await _brand_without_tooi(db, p)
        p.agency.tooi_uri = None
    agency.tooi_uri = ""

    with caplog.at_level(logging.WARNING, logger="grip.federation.bridge.providers"):
        body = await _overview(owner, agency)

    brands = _by(body["per_merk"], "merk")
    assert set(brands) == {"Voorbeeldmerk"}
    assert brands["Voorbeeldmerk"]["lopend"] == 3
    assert "no TOOI URI" in caplog.text
