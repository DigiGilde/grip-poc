"""No agreement on the client side without accepting the quote.

Towards a contractor on grip, an agreed status comes only from accepting a
received quote, and the steps of the contractor come from the contractor.
The owner of the assignment cannot take them by hand. Everything is
fictional.
"""

from __future__ import annotations

from datetime import date

import pytest

from grip.federation.bridge.organisations import from_reference, own_organisation
from grip.services import assignments
from grip.services.errors import DomainValidationError

from .conftest import CONTRACTOR


def _url(received) -> str:
    return f"/api/assignments/{received.assignment.id}"


async def test_the_owner_cannot_accept_her_own_request_by_hand(
    client, cast, act_as, received
):
    act_as(cast.requester)
    assert received.assignment.status == "quoted"
    refused = await client.post(
        f"{_url(received)}/transition", json={"target": "accepted"}
    )
    assert refused.status_code == 409, refused.text
    assert refused.json()["code"] == "NotByHandError"
    assert "ontvangen offerte te aanvaarden" in refused.json()["detail"]
    verbal = await client.post(
        f"{_url(received)}/transition",
        json={"target": "verbally_agreed", "reason": "Telefonisch akkoord."},
    )
    assert verbal.status_code == 409, verbal.text
    assert verbal.json()["code"] == "NotByHandError"
    detail = (await client.get(_url(received))).json()
    assert detail["status"] == "quoted"
    assert detail["allowed_transitions"] == ["cancelled"]


async def test_the_owner_cannot_mark_her_request_as_quoted(
    client, db_session, cast, act_as
):
    own = await own_organisation(db_session)
    contractor = await from_reference(db_session, CONTRACTOR)
    asked, _ = await assignments.create_assignment_request(
        db_session,
        name="Opdracht Beta",
        contractor_organisation_id=contractor.id,
        client_organisation_id=own.id,
        actor=cast.requester,
        start_date=date(2026, 7, 1),
        end_date=date(2026, 12, 31),
    )
    await db_session.flush()
    act_as(cast.requester)
    url = f"/api/assignments/{asked.id}"
    assert (await client.get(url)).json()["allowed_transitions"] == ["cancelled"]
    refused = await client.post(f"{url}/transition", json={"target": "quoted"})
    assert refused.status_code == 409, refused.text
    # Stopping the request stays her own step.
    stopped = await client.post(f"{url}/transition", json={"target": "cancelled"})
    assert stopped.status_code == 200, stopped.text


async def test_the_owner_cannot_make_it_internal_and_take_the_shortcut(
    client, cast, act_as, received
):
    act_as(cast.requester)
    refused = await client.patch(_url(received), json={"kind": "internal"})
    assert refused.status_code == 422, refused.text
    assert "intern" in refused.json()["detail"]
    detail = (await client.get(_url(received))).json()
    assert detail["kind"] == "external"
    assert detail["status"] == "quoted"


async def test_accepting_the_received_quote_still_agrees(
    client, cast, act_as, received
):
    act_as(cast.signer)
    accepted = await client.post(
        f"/api/received-quotes/{received.quote.id}/acceptance",
        json={"signer_function": "Directeur"},
    )
    assert accepted.status_code == 201, accepted.text
    act_as(cast.requester)
    detail = (await client.get(_url(received))).json()
    assert detail["status"] == "accepted"
    # What follows the agreement is the contractor's; ending it is hers.
    assert detail["allowed_transitions"] == ["cancelled"]


async def test_a_supplier_not_on_grip_is_still_recorded_by_hand(
    client, db_session, cast, act_as
):
    own = await own_organisation(db_session)
    supplier = await assignments.upsert_organisation(
        db_session, name="Voorbeeldleverancier"
    )
    assignment = await assignments.create_assignment(
        db_session,
        name="Opdracht Gamma",
        actor=cast.requester,
        client_organisation_id=own.id,
        contractor_organisation_id=supplier.id,
        start_date=date(2026, 7, 1),
        end_date=date(2026, 12, 31),
    )
    await db_session.flush()
    act_as(cast.requester)
    url = f"/api/assignments/{assignment.id}"
    for target in ("quoted", "accepted", "in_progress"):
        moved = await client.post(f"{url}/transition", json={"target": target})
        assert moved.status_code == 200, moved.text
    assert (await client.get(url)).json()["status"] == "in_progress"


async def test_the_parties_of_an_agreed_assignment_stay_as_they_are(
    client, db_session, cast, act_as
):
    own = await own_organisation(db_session)
    supplier = await assignments.upsert_organisation(
        db_session, name="Voorbeeldleverancier"
    )
    on_grip = await from_reference(db_session, CONTRACTOR)
    assignment = await assignments.create_assignment(
        db_session,
        name="Opdracht Delta",
        actor=cast.requester,
        client_organisation_id=own.id,
        contractor_organisation_id=supplier.id,
        start_date=date(2026, 7, 1),
        end_date=date(2026, 12, 31),
    )
    await db_session.flush()
    act_as(cast.requester)
    url = f"/api/assignments/{assignment.id}"
    for target in ("requested", "quoted", "accepted"):
        moved = await client.post(f"{url}/transition", json={"target": target})
        assert moved.status_code == 200, moved.text

    swapped = await client.patch(url, json={"client_organisation_id": str(on_grip.id)})
    assert swapped.status_code == 422, swapped.text
    assert "offerte" in swapped.json()["detail"]
    # The screen cannot send the contractor; whoever calls the service cannot
    # change it either.
    ignored = await client.patch(
        url, json={"contractor_organisation_id": str(on_grip.id)}
    )
    assert ignored.status_code == 200, ignored.text
    detail = (await client.get(url)).json()
    assert detail["client_organisation_id"] == str(own.id)
    assert detail["contractor_organisation_id"] == str(supplier.id)
    with pytest.raises(DomainValidationError):
        await assignments.update_assignment(
            db_session,
            assignment.id,
            actor=cast.requester,
            contractor_organisation_id=on_grip.id,
        )
    # Sending what it already is, is no change of party.
    same = await client.patch(
        url, json={"client_organisation_id": str(own.id), "name": "Opdracht Delta 2"}
    )
    assert same.status_code == 200, same.text
