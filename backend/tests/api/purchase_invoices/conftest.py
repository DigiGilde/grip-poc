"""A fictional organisation with a mandate regulation, for the purchase invoice API.

All names and amounts are made up. A teamleider approves up to 10,000 euro,
a directeur up to 50,000.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date, timedelta

import pytest

from grip.core import clock
from grip.core.auth import DEV_PERSON_COOKIE
from grip.integrations import regelrecht
from grip.mandates import regulations, service
from grip.models.mandate_adoption import MandateAdoption
from grip.models.person import Person
from grip.repositories.mandate_adoption import MandateAdoptionRepository
from grip.services import costs, events, function_titles, instance_settings
from tests.mandates.stub_engine import contract_engine

REGULATION = "mandaatregeling_voorbeeld"
VALID_FROM = date(2026, 1, 1)
MAXIMA = {"teamleider": 1_000_000, "directeur": 5_000_000}


@pytest.fixture(autouse=True)
def _no_event_handlers():
    events.clear_handlers()
    yield
    events.clear_handlers()


@pytest.fixture
def as_person(client):
    def _switch(person: Person) -> None:
        client.cookies.set(DEV_PERSON_COOKIE, str(person.id))

    return _switch


@dataclass
class Org:
    director: Person
    lead: Person
    clerk: Person
    admin: Person
    second_admin: Person
    beheerder: Person
    lezer: Person
    outsider: Person
    item_id: object


async def _titled(db, create_person, email, name, title, **kw):
    person = await create_person(email, name=name, functions=[], **kw)
    await function_titles.record(
        db, person.id, title, clock.today() - timedelta(days=30), None, actor=person
    )
    return person


@pytest.fixture
async def org(db_session, create_person, example_regulation, monkeypatch) -> Org:
    monkeypatch.setattr(regelrecht, "evaluate", contract_engine(MAXIMA))
    await instance_settings.set_values(
        db_session,
        {
            service.MANDATE_REGULATIONS.key: [REGULATION],
            service.ORGANISATION_PART.key: "odi",
        },
        actor=None,
    )
    found = regulations.version(REGULATION, VALID_FROM)
    await MandateAdoptionRepository(db_session).add(
        MandateAdoption(
            regulation_id=REGULATION,
            version=VALID_FROM,
            regulation_sha256=found.sha256,
            effective_from=VALID_FROM,
            function_title="",
            adopted_by_id=None,
        )
    )
    director = await _titled(
        db_session, create_person, "d@example.org", "Dora Directeur", "directeur"
    )
    lead = await _titled(
        db_session,
        create_person,
        "t@example.org",
        "Tom Teamleider",
        "teamleider",
        manager_id=director.id,
    )
    clerk = await create_person(
        "c@example.org", name="Cor Medewerker", functions=[], manager_id=lead.id
    )
    admin = await create_person(
        "a@example.org", name="Ada Administratie", functions=["administratie"]
    )
    second_admin = await create_person(
        "a2@example.org", name="Ans Administratie", functions=["administratie"]
    )
    beheerder = await create_person(
        "b@example.org", name="Bea Beheerder", functions=["beheerder"]
    )
    lezer = await create_person("l@example.org", name="Lot Lezer", functions=["lezer"])
    outsider = await create_person("o@example.org", name="Otto Overig", functions=[])
    item = await costs.create_cost_item(
        db_session, description="Hosting", actor=admin, responsible_id=clerk.id
    )
    return Org(
        director, lead, clerk, admin, second_admin, beheerder, lezer, outsider, item.id
    )
