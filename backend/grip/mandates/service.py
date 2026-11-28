"""Choosing a mandate regulation and adopting a version of it."""

from __future__ import annotations

import asyncio
from dataclasses import dataclass
from datetime import date
from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from grip.core import clock
from grip.core.audit import CREATE, record_audit
from grip.integrations import regelrecht
from grip.mandates import regulations
from grip.models.mandate_adoption import MandateAdoption
from grip.models.person import Person
from grip.repositories.mandate_adoption import MandateAdoptionRepository
from grip.services import function_titles, instance_settings
from grip.services.errors import DomainValidationError

MANDATE_REGULATION = instance_settings.declare(
    "mandate.regulation",
    "",
    instance_settings.one_of("", *regulations.available()),
    "Mandaatregeling",
)

ADOPT_HANDLING = "offerte_aanvaarden"


@dataclass(frozen=True)
class InForce:
    regulation: regulations.RegulationVersion
    adoption: MandateAdoption


async def chosen(session: AsyncSession) -> str:
    return str(await instance_settings.get(session, MANDATE_REGULATION.key))


async def adoptions(session: AsyncSession) -> list[MandateAdoption]:
    regulation_id = await chosen(session)
    if not regulation_id:
        return []
    return await MandateAdoptionRepository(session).history(regulation_id)


async def in_force(session: AsyncSession, day: date) -> InForce | None:
    """The latest adoption of the chosen regulation that applies on the day."""
    regulation_id = await chosen(session)
    if not regulation_id:
        return None
    adoption = await MandateAdoptionRepository(session).latest_effective(
        regulation_id, day
    )
    if adoption is None:
        return None
    return InForce(regulations.version(regulation_id, adoption.version), adoption)


async def may_adopt(session: AsyncSession, person_id: UUID) -> bool:
    """Whether the function the person holds today may adopt the regulation.

    Fails closed: no regulation chosen, no function or no engine is no.
    """
    regulation_id = await chosen(session)
    if not regulation_id:
        return False
    today = clock.today()
    held = await function_titles.held_on(session, person_id, today)
    if held is None:
        return False
    try:
        current = await in_force(session, today)
        if current is not None:
            law = current.regulation
        else:
            found = regulations.versions(regulation_id)
            if not found:
                return False
            law = found[-1]
        evaluation = await asyncio.to_thread(
            regelrecht.evaluate,
            law.yaml,
            ["mag_vaststellen"],
            {"functie": held.title, "handeling": ADOPT_HANDLING, "bedrag": 0},
            today,
        )
        return evaluation.outputs["mag_vaststellen"] is True
    except (regelrecht.RuleEngineError, KeyError, ValueError, OSError, TypeError):
        # UnicodeDecodeError is a ValueError.
        return False


async def adopt(
    session: AsyncSession, version: date, effective_from: date, *, actor: Person
) -> MandateAdoption:
    regulation_id = await chosen(session)
    if not regulation_id:
        raise DomainValidationError("Er is nog geen mandaatregeling gekozen.")
    try:
        found = regulations.version(regulation_id, version)
    except KeyError:
        raise DomainValidationError(
            "Deze versie van de mandaatregeling bestaat niet."
        ) from None
    if effective_from < found.valid_from:
        raise DomainValidationError(
            "De regeling kan niet ingaan vóór de datum waarop deze versie geldt."
        )
    held = await function_titles.held_on(session, actor.id, clock.today())
    if held is None:
        raise DomainValidationError("Je hebt vandaag geen functie in de organisatie.")
    row = await MandateAdoptionRepository(session).add(
        MandateAdoption(
            regulation_id=regulation_id,
            version=found.valid_from,
            regulation_sha256=found.sha256,
            effective_from=effective_from,
            function_title=held.title,
            adopted_by_id=actor.id,
        )
    )
    record_audit(
        session,
        actor=actor,
        action=CREATE,
        entity="mandate_adoption",
        entity_id=row.id,
        new_value={
            "regulation_id": row.regulation_id,
            "version": row.version.isoformat(),
            "regulation_sha256": row.regulation_sha256,
            "effective_from": row.effective_from.isoformat(),
            "function_title": row.function_title,
        },
    )
    return row
