"""The regulation as the Mandaatregeling screen reads it: functions and a trial."""

from __future__ import annotations

import hashlib
from datetime import date, timedelta

import pytest
from sqlalchemy import func, select

from grip.core import clock
from grip.core.auth import DEV_PERSON_COOKIE
from grip.events.reading import READ_TYPE
from grip.integrations import regelrecht
from grip.mandates import regulations, service
from grip.models.audit_log import AuditLog
from grip.models.function_title import PersonFunctionTitle
from grip.models.stream_event import StreamEvent
from grip.services import function_titles, instance_settings

REGULATION = "mandaatbesluit_bzk_2025"
VALID_FROM = date(2026, 2, 23)
URL = "/api/instance-settings/mandate-regulation"
DETAIL = f"{URL}/versions/{VALID_FROM.isoformat()}"
TRIALS = f"{URL}/trials"
UNAVAILABLE = "De regeling kan nu niet worden uitgerekend."
NEW_FIELDS = {
    "name",
    "available",
    "in_force",
    "organisation_part",
    "head_function",
    "regulations",
    "sources",
}


async def _choose(db) -> None:
    await instance_settings.set_values(
        db,
        {
            service.MANDATE_REGULATIONS.key: [REGULATION],
            service.ORGANISATION_PART.key: " ODI ",
            service.HEAD_FUNCTION.key: "directeur",
        },
        actor=None,
    )


async def _holding(db, create_person, email: str, title: str, functions=()):
    person = await create_person(email, name=email, functions=list(functions))
    db.add(
        PersonFunctionTitle(
            person_id=person.id,
            title=function_titles.normalise(title),
            start_date=clock.today() - timedelta(days=30),
        )
    )
    await db.flush()
    return person


@pytest.fixture
def as_person(client):
    def _as(person):
        client.cookies.set(DEV_PERSON_COOKIE, str(person.id))
        return client

    return _as


@pytest.fixture
async def beheerder(db_session, create_person):
    return await create_person("b@example.org", name="B", functions=["beheerder"])


@pytest.fixture
async def adopted(db_session, create_person):
    """The decree chosen, its version adopted by the platform, and the owner."""
    await _choose(db_session)
    director = await _holding(db_session, create_person, "d@example.org", "directeur")
    await service.adopt(db_session, REGULATION, VALID_FROM, VALID_FROM)
    return director


@pytest.fixture
def engine_down(monkeypatch):
    def unavailable(*_a, **_k):
        raise regelrecht.RuleEngineUnavailable("gone")

    monkeypatch.setattr(regelrecht, "evaluate", unavailable)
    yield
    service.reset_engine_breaker()


def _trial(title: str, amount_cents: int, version: date = VALID_FROM) -> dict:
    return {
        "version": version.isoformat(),
        "function_title": title,
        "amount_cents": amount_cents,
    }


@pytest.mark.needs_regelrecht
async def test_version_detail_gives_articles_and_the_mandate_per_function(
    client, db_session, create_person, as_person, beheerder, adopted
):
    await _holding(db_session, create_person, "p@example.org", "Projectleider")
    as_person(beheerder)
    resp = await client.get(DETAIL)
    assert resp.status_code == 200, resp.text
    body = resp.json()
    assert body["valid_from"] == "2026-02-23"
    assert body["sha256"] == regulations.version(REGULATION, VALID_FROM).sha256
    assert body["source"] == (
        regulations.directory_of(REGULATION) / "2026-02-23.yaml"
    ).read_text(encoding="utf-8")
    assert body["articles"][0]["number"] == "1.1"
    rows = {row["function_title"]: row for row in body["functions"]}
    assert [row["function_title"] for row in body["functions"]][:4] == [
        "directeur",
        "manager organisatie-eenheid",
        "afdelingshoofd",
        "teamleider",
    ]
    assert rows["teamleider"] == {
        "function_title": "teamleider",
        "maximum_cents": 1_500_000,
        "in_regulation": True,
    }
    assert rows["directeur"]["maximum_cents"] == 500_000_000
    assert body["functions"][-1] == {
        "function_title": "projectleider",
        "maximum_cents": 0,
        "in_regulation": False,
    }
    assert [row["function_title"] for row in body["functions"]].count("directeur") == 1


@pytest.mark.needs_regelrecht
async def test_trial_answers_from_the_engine(
    client, db_session, as_person, beheerder, adopted
):
    as_person(beheerder)
    resp = await client.post(TRIALS, json=_trial("directeur", 500_000_000))
    assert resp.status_code == 200, resp.text
    body = resp.json()
    assert body["covers"] is True
    assert body["maximum_cents"] == 500_000_000
    assert "may_adopt" not in body
    assert (body["chain"], body["joint_required"], body["co_signers"]) == ([], False, 0)
    assert body["co_signer_functions"] == []
    assert body["regulation_id"] == REGULATION
    assert body["valid_from"] == "2026-02-23"
    path = regulations.directory_of(REGULATION) / "2026-02-23.yaml"
    assert body["sha256"] == hashlib.sha256(path.read_bytes()).hexdigest()
    assert body["engine_version"]
    assert body["receipt"]["provenance"]["regulation_id"] == REGULATION

    resp = await client.post(TRIALS, json=_trial("directeur", 500_000_001))
    assert resp.status_code == 200, resp.text
    assert resp.json()["covers"] is False

    resp = await client.post(TRIALS, json=_trial("  Directeur ", 1_400_000))
    assert resp.status_code == 200, resp.text
    assert resp.json()["covers"] is True
    assert resp.json()["maximum_cents"] == 500_000_000

    # A function that only has mandate through a chain does not stand alone.
    resp = await client.post(TRIALS, json=_trial("teamleider", 100))
    assert resp.status_code == 200, resp.text
    assert (resp.json()["covers"], resp.json()["maximum_cents"]) == (False, 0)


@pytest.mark.needs_regelrecht
async def test_an_older_version_is_asked_on_its_last_day_in_force(
    client, db_session, create_person, as_person, beheerder, adopted, monkeypatch
):
    older = date(2025, 7, 1)
    last_day = VALID_FROM - timedelta(days=1)
    await service.adopt(db_session, REGULATION, older, older)
    # In function since 30 days ago: not yet on the last day of the old version.
    await _holding(db_session, create_person, "n@example.org", "Projectleider")
    asked: list[date] = []
    evaluate = regelrecht.evaluate

    def recording(law_yaml, outputs, params, on, **kw):
        asked.append(on)
        return evaluate(law_yaml, outputs, params, on, **kw)

    monkeypatch.setattr(regelrecht, "evaluate", recording)
    service.clear_covers_cache()
    as_person(beheerder)
    resp = await client.get(f"{URL}/versions/{older.isoformat()}")
    assert resp.status_code == 200, resp.text
    titles = [row["function_title"] for row in resp.json()["functions"]]
    assert "directeur" in titles
    assert "projectleider" not in titles
    assert asked
    assert set(asked) == {last_day}

    asked.clear()
    resp = await client.post(TRIALS, json=_trial("directeur", 100, version=older))
    assert resp.status_code == 200, resp.text
    assert resp.json()["valid_from"] == older.isoformat()
    assert set(asked) == {last_day}

    # A person's chains on that day: the directeur took office 30 days ago.
    trial = {"version": older.isoformat(), "person_id": str(adopted.id)}
    resp = await client.post(TRIALS, json={**trial, "amount_cents": 100})
    assert resp.status_code == 200, resp.text
    assert (resp.json()["covers"], resp.json()["chain"]) == (False, [])

    # The version in force today is asked today.
    asked.clear()
    resp = await client.post(TRIALS, json=_trial("directeur", 100))
    assert resp.status_code == 200, resp.text
    assert set(asked) == {clock.today()}


async def _days_asked(client, monkeypatch, version: date) -> set[date]:
    asked: list[date] = []
    evaluate = regelrecht.evaluate

    def recording(law_yaml, outputs, params, on, **kw):
        asked.append(on)
        return evaluate(law_yaml, outputs, params, on, **kw)

    monkeypatch.setattr(regelrecht, "evaluate", recording)
    service.clear_covers_cache()
    resp = await client.get(f"{URL}/versions/{version.isoformat()}")
    assert resp.status_code == 200, resp.text
    monkeypatch.setattr(regelrecht, "evaluate", evaluate)
    return set(asked)


@pytest.mark.needs_regelrecht
async def test_the_version_in_force_is_asked_today_while_a_newer_file_waits(
    client, db_session, create_person, as_person, beheerder, monkeypatch
):
    older = date(2025, 7, 1)
    await _choose(db_session)
    await _holding(db_session, create_person, "d@example.org", "directeur")
    await service.adopt(db_session, REGULATION, older, older)
    as_person(beheerder)
    assert await _days_asked(client, monkeypatch, older) == {clock.today()}


@pytest.mark.needs_regelrecht
async def test_a_version_adopted_for_later_is_asked_from_that_day(
    client, db_session, create_person, as_person, beheerder, monkeypatch
):
    older = date(2025, 7, 1)
    later = clock.today() + timedelta(days=10)
    await _choose(db_session)
    await _holding(db_session, create_person, "d@example.org", "directeur")
    await service.adopt(db_session, REGULATION, older, older)
    await service.adopt(db_session, REGULATION, VALID_FROM, later)
    as_person(beheerder)
    assert await _days_asked(client, monkeypatch, older) == {clock.today()}
    assert await _days_asked(client, monkeypatch, VALID_FROM) == {later}


@pytest.mark.needs_regelrecht
async def test_a_trial_leaves_no_audit_row_and_no_fact(
    client, db_session, as_person, beheerder, adopted
):
    async def counts() -> tuple[int, int]:
        await db_session.flush()
        audits = await db_session.scalar(select(func.count()).select_from(AuditLog))
        facts = await db_session.scalar(
            select(func.count())
            .select_from(StreamEvent)
            .where(StreamEvent.type != READ_TYPE)
        )
        return audits, facts

    as_person(beheerder)
    before = await counts()
    resp = await client.post(TRIALS, json=_trial("teamleider", 1_400_000))
    assert resp.status_code == 200, resp.text
    assert await counts() == before


@pytest.mark.parametrize(
    "body",
    [
        _trial("teamleider", 0),
        _trial("teamleider", -1),
        _trial("", 100),
        _trial("   ", 100),
    ],
)
async def test_a_trial_needs_a_positive_amount_and_a_function(
    client, db_session, as_person, beheerder, body
):
    await _choose(db_session)
    as_person(beheerder)
    resp = await client.post(TRIALS, json=body)
    assert resp.status_code == 422, resp.text


async def test_without_the_engine_detail_and_trial_are_503_and_the_regulation_200(
    client, db_session, as_person, beheerder, adopted, engine_down
):
    as_person(beheerder)
    resp = await client.get(DETAIL)
    assert resp.status_code == 503
    assert resp.json()["detail"] == UNAVAILABLE
    assert "functions" not in resp.json()
    assert "source" not in resp.json()
    resp = await client.post(TRIALS, json=_trial("teamleider", 1_400_000))
    assert resp.status_code == 503
    assert resp.json()["detail"] == UNAVAILABLE
    assert "maximum_cents" not in resp.json()
    resp = await client.get(URL)
    assert resp.status_code == 200, resp.text
    assert resp.json()["in_force"] == "2026-02-23"


async def test_an_unknown_version_is_404(
    client, db_session, as_person, beheerder, adopted
):
    as_person(beheerder)
    assert (await client.get(f"{URL}/versions/1999-01-01")).status_code == 404
    resp = await client.post(
        TRIALS, json=_trial("teamleider", 100, version=date(1999, 1, 1))
    )
    assert resp.status_code == 404


async def test_without_a_chosen_regulation_both_routes_are_404(
    client, db_session, as_person, beheerder
):
    as_person(beheerder)
    assert (await client.get(DETAIL)).status_code == 404
    assert (
        await client.post(TRIALS, json=_trial("teamleider", 100))
    ).status_code == 404


async def test_a_lezer_gets_403_and_none_of_the_new_fields(
    client, db_session, create_person, as_person, adopted
):
    as_person(await create_person("l@example.org", name="L", functions=["lezer"]))
    resp = await client.get(DETAIL)
    assert resp.status_code == 403
    assert "functions" not in resp.json()
    assert "source" not in resp.json()
    resp = await client.post(TRIALS, json=_trial("teamleider", 100))
    assert resp.status_code == 403
    assert "covers" not in resp.json()
    resp = await client.get(URL)
    assert resp.status_code == 403
    assert not NEW_FIELDS & set(resp.json())
    for field in ("organisation_part", "head_function", "sources", "regulations"):
        assert field not in resp.json()


async def test_the_regulation_names_itself_what_is_available_and_what_applies(
    client, db_session, create_person, as_person, beheerder
):
    as_person(beheerder)
    body = (await client.get(URL)).json()
    assert body["name"] == ""
    assert body["available"] == [
        "besluit_mandaat_volmacht_machtiging_ezk",
        "mandaatbesluit_bzk_2025",
        "ondermandaatbesluit_dg_economie_en_digitalisering_2026",
        "tijdelijk_besluit_digitale_zaken_ezk_2026",
    ]
    assert body["in_force"] is None
    assert (body["organisation_part"], body["head_function"]) == ("", "")
    assert (body["regulations"], body["sources"]) == ([], [])
    assert not {"may_choose", "may_adopt"} & set(body)

    await _choose(db_session)
    body = (await client.get(URL)).json()
    assert body["name"] == "Mandaatbesluit BZK 2025"
    assert body["in_force"] is None
    # The platform's spelling, trimmed: compared and sent to the engine lowered.
    assert (body["organisation_part"], body["head_function"]) == ("ODI", "directeur")
    assert body["regulations"] == [REGULATION]
    name = "Mandaatbesluit BZK 2025"
    publications = "https://zoek.officielebekendmakingen.nl"
    assert body["sources"] == [
        {"regulation": name, "label": label, "title": f"{name}, {label}", "url": url}
        for label, url in (
            ("Staatscourant 2025, 29696", f"{publications}/stcrt-2025-29696.html"),
            (
                "Wijziging in Staatscourant 2026, 8144",
                f"{publications}/stcrt-2026-8144.html",
            ),
            (
                "Wijziging in Staatscourant 2026, 24207",
                f"{publications}/stcrt-2026-24207.html",
            ),
            (
                "wetten.overheid.nl (BWBR0051453)",
                "https://wetten.overheid.nl/BWBR0051453",
            ),
        )
    ]

    await service.adopt(db_session, REGULATION, VALID_FROM, VALID_FROM)
    body = (await client.get(URL)).json()
    assert body["in_force"] == "2026-02-23"


async def test_in_force_is_none_when_the_file_differs_from_its_adoption(
    client, db_session, as_person, beheerder, adopted, monkeypatch, tmp_path
):
    import shutil

    copy = tmp_path / "regels"
    shutil.copytree(regulations.REGULATIONS_DIR, copy)
    monkeypatch.setattr(regulations, "REGULATIONS_DIR", copy)
    path = copy / "nl" / "ministeriele_regeling" / REGULATION / "2026-02-23.yaml"
    path.write_text(path.read_text(encoding="utf-8") + "\n", encoding="utf-8")
    as_person(beheerder)
    resp = await client.get(URL)
    assert resp.status_code == 200, resp.text
    assert resp.json()["in_force"] is None


async def test_the_status_says_who_reads_the_regulation(
    client, db_session, create_person, as_person, beheerder
):
    as_person(beheerder)
    status = (await client.get("/api/auth/status")).json()
    assert status["reads_mandate_regulation"] is True
    as_person(await create_person("l@example.org", name="L", functions=["lezer"]))
    status = (await client.get("/api/auth/status")).json()
    assert status["reads_mandate_regulation"] is False


@pytest.mark.needs_regelrecht
async def test_a_trial_for_ict_names_the_co_signers(
    client, db_session, as_person, beheerder
):
    await instance_settings.set_values(
        db_session,
        {
            service.MANDATE_REGULATIONS.key: [REGULATION],
            service.ORGANISATION_PART.key: "BZK Kerndepartement en ABD",
            service.HEAD_FUNCTION.key: "secretaris-generaal",
        },
        actor=None,
    )
    await service.adopt(db_session, REGULATION, VALID_FROM, VALID_FROM)
    as_person(beheerder)
    trial = {**_trial("Secretaris-generaal", 1_000_000_001), "kind": "ict"}
    resp = await client.post(TRIALS, json=trial)
    assert resp.status_code == 200, resp.text
    body = resp.json()
    assert (body["covers"], body["maximum_cents"]) == (True, None)
    assert (body["joint_required"], body["co_signers"]) == (True, 1)
    assert sorted(body["co_signer_functions"]) == [
        "directeur-generaal",
        "plaatsvervangend secretaris-generaal",
    ]
    resp = await client.post(TRIALS, json={**trial, "kind": "overig"})
    assert resp.json()["joint_required"] is False
    resp = await client.post(TRIALS, json={**trial, "amount_cents": 1_000_000_000})
    assert (resp.json()["joint_required"], resp.json()["co_signers"]) == (False, 0)


@pytest.mark.parametrize(
    "extra",
    [
        {"kind": "anders"},
        {"person_id": "00000000-0000-0000-0000-000000000001"},
        {"function_title": None},
    ],
)
async def test_a_trial_takes_a_function_or_a_person_and_a_known_kind(
    client, db_session, as_person, beheerder, extra
):
    await _choose(db_session)
    as_person(beheerder)
    resp = await client.post(TRIALS, json={**_trial("teamleider", 100), **extra})
    assert resp.status_code == 422, resp.text
