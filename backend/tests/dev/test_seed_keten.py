"""The datasets of the example chain: who is in them and what they hold."""

from __future__ import annotations

from datetime import date

import pytest
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from grip.core.bootstrap import DEV_BEHEERDER_NAME
from grip.dev.datasets import bzk, chain, ezk, gdi, nldd, odi
from grip.dev.seed import describe, seed
from grip.federation.models import FederationOutbox
from grip.models.assignment import Assignment, BudgetLine
from grip.models.month_close import MonthClose
from grip.models.organisation import Organisation
from grip.models.person import Person
from grip.models.person_details import Hire, PersonScale
from grip.models.quote import Quote
from grip.models.rates import RateCard
from grip.models.role import PersonRole
from grip.services import events, function_titles

MODULES = {"bzk": bzk, "gdi": gdi, "odi": odi, "ezk": ezk, "nldd": nldd}
# The assignments each instance is party to, and on which side.
SIDES = {
    "bzk": {"delegation": "contractor", "programme": "client", "execution": "client"},
    "gdi": {"delegation": "client"},
    "odi": {"execution": "contractor"},
    "ezk": {},
    "nldd": {"fundament": "client", "regelrecht": "client"},
}


async def _organisations(db: AsyncSession) -> dict[str, Organisation]:
    rows = (await db.execute(select(Organisation))).scalars()
    return {row.name: row for row in rows}


@pytest.fixture(autouse=True)
def _no_event_handlers():
    events.clear_handlers()
    yield
    events.clear_handlers()


async def _functions(db: AsyncSession) -> dict[str, set[str]]:
    rows = await db.execute(
        select(Person.name, PersonRole.role_id).join(
            PersonRole, PersonRole.person_id == Person.id
        )
    )
    held: dict[str, set[str]] = {}
    for name, role in rows:
        held.setdefault(name, set()).add(role)
    return held


@pytest.mark.parametrize("name", list(MODULES))
async def test_the_people_and_their_rights(db_session: AsyncSession, name: str):
    module = MODULES[name]
    result = await seed(db_session, dataset=name)
    held = await _functions(db_session)
    for example in module.PEOPLE:
        assert held.get(example.name, set()) == set(example.functions), example.name
    names = set((await db_session.execute(select(Person.name))).scalars())
    # The stand-in beheerder of dev mode; an example instance has none.
    assert names - {DEV_BEHEERDER_NAME} == {example.name for example in module.PEOPLE}
    assert all(
        example.email.endswith("@voorbeeld.example") for example in module.PEOPLE
    )
    listing = describe(result)
    for example in module.PEOPLE:
        assert str(result.people[example.key].id) in listing


BZK = ("mandaatbesluit_bzk_2025",)
EZK = (
    "besluit_mandaat_volmacht_machtiging_ezk",
    "ondermandaatbesluit_dg_economie_en_digitalisering_2026",
    "tijdelijk_besluit_digitale_zaken_ezk_2026",
    "mandaatbesluit_bzk_2025",
)
KERN = "BZK Kerndepartement en ABD"
DSO = "DG Digitale Samenleving en Overheid"
# Per example: the regulations, the organisation part as the platform spells it,
# the head's function and the first owner, who holds it.
MANDATES = {
    "voorbeeld": (BZK, "ODI", "directeur", "arjan.agentschap"),
    "odi": (BZK, "ODI", "directeur", "arjan.agentschap"),
    "programma": (BZK, KERN, "secretaris-generaal", "dora.directie"),
    "gdi": (BZK, KERN, "secretaris-generaal", "gijs.generaal"),
    "ezk": (EZK, DSO, "directeur-generaal", "sabine.samenleving"),
    "nldd": (EZK, DSO, "directeur-generaal", "nina.directie"),
    "bzk": (BZK, KERN, "secretaris-generaal", "sanne.secretaris"),
}


@pytest.mark.parametrize("name", list(MANDATES))
async def test_every_example_has_a_first_owner_and_the_platform_adopted(
    db_session: AsyncSession, name: str
):
    from grip.mandates import regulations
    from grip.mandates import service as mandates

    chosen, part, head, owner_key = MANDATES[name]
    result = await seed(db_session, dataset=name)
    assert await mandates.regulation_ids(db_session) == list(chosen)
    assert await mandates.organisation_part(db_session) == part
    assert await mandates.head_function(db_session) == head
    adoptions = await mandates.adoptions(db_session)
    # Every version of every regulation, from its own date, by the platform.
    assert sorted((a.regulation_id, a.version) for a in adoptions) == sorted(
        (regulation_id, version.valid_from)
        for regulation_id in chosen
        for version in regulations.versions(regulation_id)
    )
    assert all(a.adopted_by_id is None for a in adoptions)
    assert all(a.effective_from == a.version for a in adoptions)
    owner = result.people[owner_key]
    held = await function_titles.held_on(db_session, owner.id, date(2026, 10, 1))
    assert held is not None
    assert held.recorded_by_id is None
    assert held.title == head
    assert await mandates.is_owner(db_session, owner.id)
    assert await mandates.laws_in_force(db_session, date(2026, 10, 1)) is not None


@pytest.mark.parametrize("name", list(MANDATES))
async def test_the_owner_gave_hr(db_session: AsyncSession, name: str):
    result = await seed(db_session, dataset=name)
    grants = (await db_session.execute(select(PersonRole))).scalars().all()
    owner = result.people[MANDATES[name][3]]
    hr = [g for g in grants if g.role_id == "hr"]
    assert hr, name
    assert all(g.granted_by_id == owner.id for g in hr), name


# At the gilde the tekenbevoegde is a guest of the client: she signs on the
# invitation, on the mandate of her own organisation.
GUEST_SIGNERS = {"voorbeeld": {"tess.teken"}}


@pytest.mark.needs_regelrecht
@pytest.mark.parametrize("name", list(MANDATES))
async def test_every_signer_has_a_chain(db_session: AsyncSession, name: str):
    from grip.mandates import chain as mandate_chain

    result = await seed(db_session, dataset=name)
    guests = {result.people[key].id for key in GUEST_SIGNERS.get(name, ())}
    grants = (await db_session.execute(select(PersonRole))).scalars().all()
    signers = {g.person_id for g in grants if g.role_id == "tekenbevoegde"}
    for person_id in signers - guests:
        chains = await mandate_chain.chains_of(db_session, person_id, date(2026, 10, 1))
        assert chains, (name, person_id)


# Who has a chain of two links or more in each example, with the most it
# reaches in cents: the lowest of the annex row and the sub-mandate.
CHAINED = {
    "voorbeeld": {"dana.directie": 50_000_000},
    "odi": {
        "dilara.digitaal": 50_000_000,
        "bas.bedrijfsvoering": 5_000_000,
        "aafke.afdeling": 3_000_000,
        "teun.team": 1_500_000,
    },
    "programma": {"merel.mijlpaal": 5_000_000},
    "gdi": {"stef.stelsel": 5_000_000},
    "ezk": {"ruud.richting": 200_000_000},
    "nldd": {"daphne.dienst": 200_000_000, "hanna.hoofd": 5_000_000},
    "bzk": {"anouk.aanvraag": 5_000_000},
}


@pytest.mark.needs_regelrecht
@pytest.mark.parametrize("name", list(CHAINED))
async def test_each_example_has_an_owner_and_a_chain(
    db_session: AsyncSession, name: str
):
    from grip.mandates import chain as mandate_chain
    from grip.mandates import service as mandates

    result = await seed(db_session, dataset=name)
    assert await mandates.is_owner(db_session, result.people[MANDATES[name][3]].id)
    day = date(2026, 10, 1)
    reached = {}
    for key, person in result.people.items():
        chains = await mandate_chain.chains_of(db_session, person.id, day)
        if any(len(links) >= 2 for links in chains):
            outcome = await mandates.reach(db_session, person.id, day)
            assert outcome is not None
            reached[key] = outcome.maximum_cents
    assert reached == CHAINED[name]
    for key, maximum in reached.items():
        person_id = result.people[key].id
        at = await mandates.covers(
            db_session, person_id, mandates.ACCEPT_QUOTE, maximum, day
        )
        assert at is not None, key
        assert at.covered, key
        assert len(at.chain) >= 2, key
        above = await mandates.covers(
            db_session, person_id, mandates.ACCEPT_QUOTE, maximum + 1, day
        )
        assert above is not None, key
        assert not above.covered, key


@pytest.mark.parametrize("name", list(MODULES))
async def test_no_rate_card_and_nobody_staffed(db_session: AsyncSession, name: str):
    """Only DigiGilde and MOZa price people; the others hold a fixed amount at
    most, or a quote they received."""
    await seed(db_session, dataset=name)
    for model in (RateCard, PersonScale, Hire):
        count = await db_session.scalar(select(func.count()).select_from(model))
        assert count == 0, model.__name__


@pytest.mark.parametrize("name", list(MODULES))
async def test_the_assignments_of_each_side(db_session: AsyncSession, name: str):
    result = await seed(db_session, dataset=name)
    assignments = {
        a.name: a for a in (await db_session.execute(select(Assignment))).scalars()
    }
    wanted = {chain.SHARED[key].name: side for key, side in SIDES[name].items()}
    # ODI also holds work of clients outside the chain, agreed on paper.
    on_paper = {work.name for work in getattr(MODULES[name], "WORK", ())}
    assert set(assignments) == set(wanted) | on_paper
    assert set(result.assignments) == set(SIDES[name])
    for title, side in wanted.items():
        assignment = assignments[title]
        assert assignment.status == "in_progress"
        assert assignment.shared_with_instance_uri
        lines = (
            (
                await db_session.execute(
                    select(BudgetLine).where(BudgetLine.assignment_id == assignment.id)
                )
            )
            .scalars()
            .all()
        )
        quote = (
            await db_session.execute(
                select(Quote).where(Quote.assignment_id == assignment.id)
            )
        ).scalar_one()
        assert quote.status == "accepted"
        if side == "client":
            # Received and signed here; the budget is the contractor's.
            assert lines == []
            assert quote.issued_by_id is None
        else:
            assert {line.kind for line in lines} == {"fixed"}
    assert (await db_session.execute(select(FederationOutbox))).scalars().all() == []


async def test_ezk_is_the_parent_of_nldd(db_session: AsyncSession):
    await seed(db_session, dataset="ezk")
    rows = {
        row.name: row
        for row in (await db_session.execute(select(Organisation))).scalars()
    }
    assert rows["NLDD voorbeeld"].parent_id == rows["Ministerie van EZK voorbeeld"].id
    assert rows["NLDD voorbeeld"].unit_key == "nldd"


async def test_odi_is_the_parent_of_the_gilde(db_session: AsyncSession):
    await seed(db_session, dataset="odi")
    rows = {
        row.name: row
        for row in (await db_session.execute(select(Organisation))).scalars()
    }
    assert rows["Voorbeeldgilde"].parent_id == rows["ODI voorbeeld"].id
    # The gilde is a unit of ODI: the same TOOI URI and a key of its own.
    assert rows["Voorbeeldgilde"].tooi_uri == rows["ODI voorbeeld"].tooi_uri
    assert rows["ODI voorbeeld"].unit_key is None


async def test_moza_names_bzk_as_parent_and_client(db_session: AsyncSession):
    result = await seed(db_session, dataset="programma")
    rows = {
        row.name: row
        for row in (await db_session.execute(select(Organisation))).scalars()
    }
    ministry = rows["Ministerie van BZK voorbeeld"]
    assert rows["MOZa voorbeeld"].parent_id == ministry.id
    programme = result.assignments["programme"]
    assert programme.client_organisation_id == ministry.id
    assert programme.shared_with_instance_uri == chain.INSTANCES["ministerie"].local_uri
    assert programme.uri.startswith(chain.INSTANCES["ministerie"].local_uri)


async def test_the_gilde_runs_the_work_of_nldd(db_session: AsyncSession):
    result = await seed(db_session)
    assert result.counts["people"] == 22
    assert result.counts["assignments"] == 8
    assert result.counts["organisations"] == 5
    assert result.counts["hires"] == 2
    nldd_base = chain.INSTANCES["nldd"].local_uri
    for key in ("fundament", "regelrecht"):
        assignment = result.assignments[key]
        assert assignment.status == "in_progress"
        assert assignment.uri == f"{nldd_base}/id/opdracht/{chain.SHARED[key].id}"
        assert assignment.shared_with_instance_uri == nldd_base
        closed = set(
            (
                await db_session.execute(
                    select(MonthClose.month).where(
                        MonthClose.assignment_id == assignment.id
                    )
                )
            ).scalars()
        )
        assert closed == {date(2026, 8, 1), date(2026, 9, 1)}
    hire = (
        await db_session.execute(
            select(Hire).where(Hire.person_id == result.people["erik.extern"].id)
        )
    ).scalar_one()
    assert hire.supplier == "Voorbeeld Detachering B.V."
    rows = {
        row.name: row
        for row in (await db_session.execute(select(Organisation))).scalars()
    }
    assert rows["Voorbeeldgilde"].parent_id == rows["ODI voorbeeld"].id
    assert rows["NLDD voorbeeld"].instance_uri == nldd_base
    # Nothing waits for NLDD: its instance holds its own half.
    assert (await db_session.execute(select(FederationOutbox))).scalars().all() == []
