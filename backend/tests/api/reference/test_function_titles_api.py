from __future__ import annotations

from datetime import date

import pytest

from grip.integrations import regelrecht
from grip.mandates import service
from tests.mandates.stub_engine import contract_engine

EXAMPLE = "mandaatregeling_voorbeeld"


@pytest.fixture(autouse=True)
async def mandate(db_session, monkeypatch, example_regulation):
    """The platform set up and adopted the mandate: titles can be recorded."""
    monkeypatch.setattr(
        regelrecht, "evaluate", contract_engine({"directeur-generaal": None})
    )
    await service.configure(
        db_session,
        organisation_part="odi",
        head_function="directeur-generaal",
        regulation_ids=[EXAMPLE],
    )
    await service.adopt(db_session, EXAMPLE, date(2026, 1, 1), date(2026, 1, 1))


def _url(person) -> str:
    return f"/api/people/{person.id}/function-titles"


async def _hr(create_person):
    return await create_person("hr@example.org", name="Hanna HR", functions=["hr"])


async def test_hr_records_and_ends_a_function_for_someone_else(
    client, world, as_person, create_person
):
    hr = await _hr(create_person)
    as_person(hr)
    resp = await client.post(
        _url(world.report),
        json={"title": " Afdelings  Hoofd ", "start_date": "2026-01-01"},
    )
    assert resp.status_code == 201, resp.text
    body = resp.json()
    assert body["may_record"] is True
    assert [i["title"] for i in body["items"]] == ["afdelings hoofd"]

    title_id = body["items"][0]["id"]
    resp = await client.post(
        f"{_url(world.report)}/{title_id}/end", json={"end_date": "2026-06-30"}
    )
    assert resp.status_code == 200
    assert resp.json()["items"][0]["end_date"] == "2026-06-30"


async def test_overlap_gives_the_dutch_message(client, world, as_person, create_person):
    hr = await _hr(create_person)
    as_person(hr)
    payload = {"title": "jurist", "start_date": "2026-01-01"}
    assert (await client.post(_url(world.report), json=payload)).status_code == 201
    resp = await client.post(_url(world.report), json=payload)
    assert resp.status_code == 422
    assert "al een functie" in resp.json()["detail"]


async def test_hr_cannot_record_for_self(client, as_person, create_person):
    hr = await _hr(create_person)
    as_person(hr)
    resp = await client.post(
        _url(hr), json={"title": "jurist", "start_date": "2026-01-01"}
    )
    assert resp.status_code == 403


async def test_ordinary_employee_cannot_record(client, world, as_person):
    for person in (world.report, world.lead, world.planner, world.outsider):
        as_person(person)
        resp = await client.post(
            _url(world.hired), json={"title": "jurist", "start_date": "2026-01-01"}
        )
        assert resp.status_code == 403, person.name


async def test_end_of_a_title_of_another_person_is_refused_before_it_is_known(
    client, world, as_person, create_person
):
    hr = await _hr(create_person)
    as_person(hr)
    body = (
        await client.post(
            _url(world.report), json={"title": "jurist", "start_date": "2026-01-01"}
        )
    ).json()
    resp = await client.post(
        f"{_url(world.hired)}/{body['items'][0]['id']}/end",
        json={"end_date": "2026-02-01"},
    )
    # An unknown title is asked about with the strictest rule, the owner's.
    assert resp.status_code == 403


async def test_function_titles_follow_the_access_to_the_person(
    client, world, as_person, create_person
):
    """Same refusal as the person route; fields follow the class of the name."""
    hr = await _hr(create_person)
    as_person(hr)
    await client.post(
        _url(world.report), json={"title": "jurist", "start_date": "2026-01-01"}
    )

    as_person(world.beheerder)
    body = (await client.get(_url(world.report))).json()
    assert set(body) == {"items", "may_record"}
    assert set(body["items"][0]) == {
        "id",
        "title",
        "start_date",
        "end_date",
        "may_end",
    }
    # The beheerder records no function, so ends none.
    assert body["items"][0]["may_end"] is False

    as_person(hr)
    assert (await client.get(_url(world.report))).json()["items"][0]["may_end"]

    as_person(world.report)
    own = await client.get(_url(world.report))
    assert own.status_code == 200
    assert own.json()["may_record"] is False
    assert own.json()["items"][0]["may_end"] is False

    # Whoever the person route refuses is refused here alike.
    for person in (world.outsider, world.lead, world.lezer, world.owner):
        as_person(person)
        detail = await client.get(f"/api/people/{world.hired.id}")
        titles = await client.get(_url(world.hired))
        assert titles.status_code == detail.status_code, person.name
        if detail.status_code != 200:
            assert titles.json() == detail.json()
        else:
            assert set(titles.json()) == {"items", "may_record"}, person.name


async def test_a_reader_without_access_is_refused_like_the_person_route(
    client, world, as_person, create_person
):
    outsider = await create_person("buiten@example.org", name="Bas Buiten")
    as_person(outsider)
    detail = await client.get(f"/api/people/{world.hired.id}")
    titles = await client.get(_url(world.hired))
    assert detail.status_code == 404
    assert (titles.status_code, titles.json()) == (404, detail.json())


async def test_hr_alone_reads_titles_and_only_the_roster_of_the_person(
    client, world, as_person, create_person
):
    hr = await _hr(create_person)
    as_person(hr)
    await client.post(
        _url(world.hired), json={"title": "jurist", "start_date": "2026-01-01"}
    )
    resp = await client.get(_url(world.hired))
    assert resp.status_code == 200
    assert resp.json()["items"][0]["title"] == "jurist"
    assert resp.json()["may_record"] is True

    detail = await client.get(f"/api/people/{world.hired.id}")
    assert detail.status_code == 200
    body = detail.json()
    assert body["name"] == world.hired.name
    # Nothing of the other classes: staffing, rate and cost.
    for field in (
        "functions",
        "is_hired",
        "current_fte_pct",
        "billing_scale",
        "monthly_rate_cents",
        "cost_monthly_rate_cents",
        "margin_monthly_cents",
        "hires",
        "scales",
    ):
        assert field not in body, field


async def test_end_cannot_create_an_overlap(client, world, as_person, create_person):
    hr = await _hr(create_person)
    as_person(hr)
    first = (
        await client.post(
            _url(world.report),
            json={
                "title": "jurist",
                "start_date": "2026-01-01",
                "end_date": "2026-03-31",
            },
        )
    ).json()
    await client.post(
        _url(world.report), json={"title": "senior", "start_date": "2026-06-01"}
    )
    title_id = next(i["id"] for i in first["items"] if i["title"] == "jurist")
    resp = await client.post(
        f"{_url(world.report)}/{title_id}/end", json={"end_date": "2026-06-01"}
    )
    assert resp.status_code == 422
    assert "al een functie" in resp.json()["detail"]
