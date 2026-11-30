"""Purchase invoices through the API: the course, access and stale saves."""

from __future__ import annotations

import pytest

PDF = b"%PDF-1.4 voorbeeld"
SECRETS = (
    "Leverancier Ünïcode & Zonen",
    "2026/ä-001",
    "Niet geleverd",
    "Argument voor akkoord",
    "factuur ä.pdf",
    "Dora Directeur",
    "Cor Medewerker",
    "approver_name",
)


def _base(item_id) -> str:
    return f"/api/costs/{item_id}/purchase-invoices"


def _fields(amount: int = 1_200_000, **overrides) -> dict[str, str]:
    values = {
        "supplier": "Leverancier Ünïcode & Zonen",
        "invoice_number": "2026/ä-001",
        "invoice_date": "2026-03-10",
        "amount_cents": str(amount),
        "obligation_kind": "overig",
    }
    values.update({k: str(v) for k, v in overrides.items()})
    return values


async def _record(client, org, as_person, amount: int = 1_200_000) -> dict:
    as_person(org.admin)
    response = await client.post(
        _base(org.item_id),
        data=_fields(amount),
        files={"file": ("factuur ä.pdf", PDF, "application/pdf")},
    )
    assert response.status_code == 201, response.text
    return response.json()


def _url(org, invoice: dict, tail: str = "") -> str:
    return f"{_base(org.item_id)}/{invoice['id']}{tail}"


def _header(invoice: dict) -> dict[str, str]:
    return {"If-Match": f'"{invoice["id"]}:{invoice["version"]}"'}


async def test_full_course_over_http(client, org, as_person):
    invoice = await _record(client, org, as_person)
    assert invoice["status"] == "awaiting"
    assert invoice["supplier"] == "Leverancier Ünïcode & Zonen"
    assert invoice["document"]["filename"].endswith(".pdf")
    assert invoice["approver_name"] == "Dora Directeur"
    assert invoice["may_pay"] is False

    as_person(org.clerk)
    response = await client.post(_url(org, invoice, "/performance"))
    assert response.status_code == 200, response.text
    assert response.json()["status"] == "awaiting"

    as_person(org.admin)
    response = await client.post(_url(org, invoice, "/approval-request"))
    assert response.status_code == 200, response.text

    as_person(org.lead)
    refused = await client.post(_url(org, invoice, "/approval"))
    assert refused.status_code == 403

    as_person(org.director)
    response = await client.post(_url(org, invoice, "/approval"))
    assert response.status_code == 200, response.text
    assert response.json()["status"] == "approved"
    assert response.json()["may_pay"] is False

    as_person(org.admin)
    shown = (await client.get(_url(org, invoice))).json()
    assert shown["may_pay"] is True
    response = await client.post(
        _url(org, invoice, "/payment"), json={"paid_on": "2026-04-01"}
    )
    assert response.status_code == 200, response.text
    paid = response.json()
    assert (paid["status"], paid["paid_on"]) == ("paid", "2026-04-01")
    assert [entry["fact"] for entry in paid["course"]] == [
        "inkoopfactuur_opgevoerd",
        "prestatie_verklaard",
        "akkoord_gevraagd",
        "inkoopfactuur_goedgekeurd",
        "inkoopfactuur_betaald",
    ]
    assert paid["course"][1]["by_name"] == "Cor Medewerker"
    assert paid["course"][3]["by_name"] == "Dora Directeur"

    document = await client.get(_url(org, invoice, "/document"))
    assert document.status_code == 200
    assert document.content == PDF
    assert document.headers["x-content-type-options"] == "nosniff"

    listed = (await client.get(_base(org.item_id))).json()
    assert [row["id"] for row in listed["items"]] == [invoice["id"]]
    assert listed["may_record"] is True


async def test_rejection_overrule_and_replacement(client, org, as_person):
    invoice = await _record(client, org, as_person)
    as_person(org.clerk)
    response = await client.post(
        _url(org, invoice, "/rejection"),
        json={"reason": "Niet geleverd", "follow_up": "administratie"},
    )
    assert response.status_code == 200, response.text
    rejected = response.json()
    assert rejected["status"] == "rejected"
    assert rejected["course"][-1]["reason"] == "Niet geleverd"
    assert rejected["may_retract_rejection"] is True
    assert rejected["may_overrule"] is False

    as_person(org.director)
    assert (await client.get(_url(org, invoice))).json()["may_overrule"] is True
    response = await client.post(
        _url(org, invoice, "/overrule"), json={"argument": "Argument voor akkoord"}
    )
    assert response.status_code == 200, response.text
    overruled = response.json()
    assert overruled["status"] == "approved"
    assert overruled["course"][-1]["argument"] == "Argument voor akkoord"

    second = await _record(client, org, as_person)
    as_person(org.clerk)
    await client.post(
        _url(org, second, "/rejection"),
        json={"reason": "Fout bedrag", "follow_up": "administratie"},
    )
    as_person(org.admin)
    response = await client.post(
        _url(org, second, "/replacement"),
        data=_fields(900_000, invoice_number="2026-002"),
        files={"file": ("nieuw.pdf", PDF, "application/pdf")},
    )
    assert response.status_code == 201, response.text
    assert response.json()["status"] == "awaiting"
    assert (await client.get(_url(org, second))).json()["status"] == "replaced"


async def test_retraction_and_withdrawal(client, org, as_person):
    invoice = await _record(client, org, as_person)
    as_person(org.clerk)
    await client.post(
        _url(org, invoice, "/rejection"),
        json={"reason": "Niet geleverd", "follow_up": "self"},
    )
    response = await client.post(_url(org, invoice, "/retraction"))
    assert response.status_code == 200, response.text
    assert response.json()["status"] == "awaiting"
    as_person(org.admin)
    response = await client.post(
        _url(org, invoice, "/withdrawal"), json={"reason": "Dubbel"}
    )
    assert response.status_code == 200, response.text
    assert response.json()["status"] == "withdrawn"
    assert response.json()["course"][-1]["reason"] == "Dubbel"


async def test_stale_version_conflicts(client, org, as_person):
    invoice = await _record(client, org, as_person)
    as_person(org.admin)
    stale = {"If-Match": f'"{invoice["id"]}:{invoice["version"]}"'}
    response = await client.post(_url(org, invoice, "/approval-request"), headers=stale)
    assert response.status_code == 200, response.text
    again = await client.post(
        _url(org, invoice, "/withdrawal"), headers=stale, json={"reason": "Dubbel"}
    )
    assert again.status_code == 409
    assert (await client.get(_url(org, invoice))).json()["status"] == "awaiting"
    fresh = _header(response.json())
    response = await client.post(
        _url(org, invoice, "/withdrawal"), headers=fresh, json={"reason": "Dubbel"}
    )
    assert response.status_code == 200


@pytest.mark.parametrize("who", ["lezer", "outsider"])
async def test_lezer_without_b_sees_nothing(client, org, as_person, who):
    invoice = await _record(client, org, as_person)
    as_person(org.clerk)
    await client.post(
        _url(org, invoice, "/rejection"),
        json={"reason": "Niet geleverd", "follow_up": "administratie"},
    )
    as_person(org.director)
    response = await client.post(
        _url(org, invoice, "/overrule"), json={"argument": "Argument voor akkoord"}
    )
    assert response.status_code == 200, response.text
    as_person(getattr(org, who))
    listed = await client.get(_base(org.item_id))
    assert listed.status_code == 200
    assert listed.json()["items"] == []
    assert listed.json()["may_record"] is False
    responses = [
        listed,
        await client.get(_url(org, invoice)),
        await client.get(_url(org, invoice, "/document")),
        await client.post(_url(org, invoice, "/performance")),
        await client.post(_url(org, invoice, "/approval")),
        await client.post(
            _url(org, invoice, "/payment"), json={"paid_on": "2026-04-01"}
        ),
    ]
    assert [r.status_code for r in responses[1:]] == [404] * 5
    for response in responses:
        for secret in SECRETS:
            assert secret not in response.text, secret
        assert "1200000" not in response.text


async def test_outsider_gets_404(client, org, as_person):
    invoice = await _record(client, org, as_person)
    as_person(org.outsider)
    assert (await client.get(_url(org, invoice))).status_code == 404
    other = await client.get(
        f"/api/costs/{org.item_id}/purchase-invoices/00000000-0000-4000-8000-000000000001"
    )
    assert other.status_code == 404


async def test_readers_see_the_invoice_and_no_one_else_acts(client, org, as_person):
    invoice = await _record(client, org, as_person)
    for reader in (org.clerk, org.lead, org.director, org.beheerder):
        as_person(reader)
        shown = await client.get(_url(org, invoice))
        assert shown.status_code == 200, reader.name
        assert shown.json()["amount_cents"] == 1_200_000
    as_person(org.beheerder)
    assert (await client.post(_url(org, invoice, "/approval"))).status_code == 403
    assert (
        await client.post(_url(org, invoice, "/approval-request"))
    ).status_code == 403
    as_person(org.clerk)
    assert (await client.post(_url(org, invoice, "/approval"))).status_code == 403


async def test_only_administratie_records(client, org, as_person):
    for person in (org.clerk, org.lead, org.beheerder, org.lezer):
        as_person(person)
        response = await client.post(
            _base(org.item_id),
            data=_fields(),
            files={"file": ("f.pdf", PDF, "application/pdf")},
        )
        assert response.status_code == 403, person.name


async def test_recording_needs_a_valid_file_and_fields(client, org, as_person):
    as_person(org.admin)
    response = await client.post(_base(org.item_id), data=_fields())
    assert response.status_code == 422
    response = await client.post(
        _base(org.item_id),
        data=_fields(amount=0),
        files={"file": ("f.pdf", PDF, "application/pdf")},
    )
    assert response.status_code == 422
    response = await client.post(
        _base(org.item_id),
        data=_fields(),
        files={"file": ("f.pdf", b"geen pdf", "application/pdf")},
    )
    assert response.status_code == 422
    response = await client.post(
        _base(org.item_id),
        data=_fields(supplier="  "),
        files={"file": ("f.pdf", PDF, "application/pdf")},
    )
    assert response.status_code == 422
    for name, value in (("supplier", "x" * 201), ("invoice_number", "y" * 101)):
        response = await client.post(
            _base(org.item_id),
            data=_fields(**{name: value}),
            files={"file": ("f.pdf", PDF, "application/pdf")},
        )
        assert response.status_code == 422, name
    assert (await client.get(_base(org.item_id))).json()["items"] == []


async def test_invoice_stays_readable_without_a_responsible_colleague(
    client, org, as_person
):
    invoice = await _record(client, org, as_person)
    as_person(org.beheerder)
    cleared = await client.patch(
        f"/api/costs/{org.item_id}", json={"responsible_id": None}
    )
    assert cleared.status_code == 200, cleared.text
    as_person(org.admin)
    shown = await client.get(_url(org, invoice))
    assert shown.status_code == 200, shown.text
    assert shown.json()["approver_name"] is None
    assert "geen verantwoordelijke" in shown.json()["approver_reason"]
    assert (await client.get(_base(org.item_id))).status_code == 200
    as_person(org.outsider)
    assert (await client.get(_url(org, invoice))).status_code == 404


async def test_recorder_cannot_declare_performance_and_says_why(
    client, org, as_person, db_session
):
    from grip.services import costs

    item = await costs.create_cost_item(
        db_session,
        description="Beheer",
        actor=org.admin,
        responsible_id=org.admin.id,
    )
    as_person(org.admin)
    response = await client.post(
        _base(item.id),
        data=_fields(),
        files={"file": ("f.pdf", PDF, "application/pdf")},
    )
    invoice = response.json()
    response = await client.post(f"{_base(item.id)}/{invoice['id']}/performance")
    assert response.status_code == 422
    assert "geeft er geen prestatieverklaring" in response.text


async def test_payer_cannot_have_approved(client, org, as_person, db_session):
    from grip.models.role import PersonRole

    invoice = await _record(client, org, as_person)
    as_person(org.clerk)
    await client.post(_url(org, invoice, "/performance"))
    as_person(org.director)
    await client.post(_url(org, invoice, "/approval"))
    db_session.add(PersonRole(person_id=org.director.id, role_id="administratie"))
    await db_session.flush()
    as_person(org.director)
    response = await client.post(
        _url(org, invoice, "/payment"), json={"paid_on": "2026-04-01"}
    )
    assert response.status_code == 422
    assert "zet de factuur niet op betaald" in response.text
    assert (await client.get(_url(org, invoice))).json()["may_pay"] is False


async def test_one_act_shows_the_performance_in_the_course(
    client, org, as_person, db_session
):
    from grip.services import costs

    # The teamleider covers 5,000 euro himself: his statement is the approval.
    item = await costs.create_cost_item(
        db_session, description="Licenties", actor=org.admin, responsible_id=org.lead.id
    )
    as_person(org.admin)
    response = await client.post(
        _base(item.id),
        data=_fields(500_000),
        files={"file": ("f.pdf", PDF, "application/pdf")},
    )
    invoice = response.json()
    as_person(org.lead)
    response = await client.post(f"{_base(item.id)}/{invoice['id']}/performance")
    assert response.status_code == 200, response.text
    approved = response.json()
    assert approved["status"] == "approved"
    last = approved["course"][-1]
    assert last["fact"] == "inkoopfactuur_goedgekeurd"
    assert (last["by_name"], last["with_performance"]) == ("Tom Teamleider", True)
    assert approved["course"][0]["with_performance"] is False


async def test_separate_approval_does_not_claim_the_performance(client, org, as_person):
    invoice = await _record(client, org, as_person)
    as_person(org.clerk)
    await client.post(_url(org, invoice, "/performance"))
    as_person(org.director)
    approved = (await client.post(_url(org, invoice, "/approval"))).json()
    assert approved["course"][-1]["fact"] == "inkoopfactuur_goedgekeurd"
    assert approved["course"][-1]["with_performance"] is False


async def test_follow_up_candidates_for_who_may_reject(
    client, org, as_person, create_person
):
    await create_person(
        "teken@example.org", name="Tes Tekenaar", functions=["tekenbevoegde"]
    )
    invoice = await _record(client, org, as_person)
    as_person(org.clerk)
    resp = await client.get(_url(org, invoice, "/follow-up-candidates"))
    assert resp.status_code == 200, resp.text
    items = resp.json()["items"]
    names = [item["name"] for item in items]
    assert {org.lead.name, org.director.name, org.admin.name} <= set(names)
    assert "Tes Tekenaar" not in names
    assert all(set(item) == {"id", "name"} for item in items)


async def test_no_follow_up_candidates_without_the_right_to_reject(
    client, org, as_person
):
    invoice = await _record(client, org, as_person)
    # A reader who may not reject, and the recorder (separation of duties).
    for reader in (org.beheerder, org.admin):
        as_person(reader)
        resp = await client.get(_url(org, invoice, "/follow-up-candidates"))
        assert resp.status_code == 403, reader.name
    as_person(org.outsider)
    resp = await client.get(_url(org, invoice, "/follow-up-candidates"))
    assert resp.status_code == 404
