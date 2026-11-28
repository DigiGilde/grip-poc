"""Choosing a mandate regulation and adopting a version of it."""

from __future__ import annotations

import asyncio
import logging
from collections import OrderedDict
from dataclasses import dataclass
from datetime import date
from decimal import Decimal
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

logger = logging.getLogger(__name__)

ADOPT_HANDLING = "offerte_aanvaarden"
ACCEPT_QUOTE = "offerte_aanvaarden"
COVERS_CACHE_SIZE = 4096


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


class RegulationChanged(Exception):  # noqa: N818
    """The regulation file no longer matches the hash that was adopted."""

    def __init__(self, adoption: MandateAdoption) -> None:
        super().__init__(
            f"{adoption.regulation_id} {adoption.version} differs from its adoption"
        )
        self.adoption = adoption


async def _adoption_in_force(
    session: AsyncSession, day: date
) -> MandateAdoption | None:
    regulation_id = await chosen(session)
    if not regulation_id:
        return None
    return await MandateAdoptionRepository(session).latest_effective(regulation_id, day)


def verified(adoption: MandateAdoption) -> InForce:
    """The adopted version, only while its file still has the adopted hash."""
    found = regulations.version(adoption.regulation_id, adoption.version)
    if found.sha256 != adoption.regulation_sha256:
        raise RegulationChanged(adoption)
    return InForce(found, adoption)


async def in_force(session: AsyncSession, day: date) -> InForce | None:
    """The latest adoption of the chosen regulation that applies on the day.

    Raises `RegulationChanged` when the file was edited after the adoption.
    """
    adoption = await _adoption_in_force(session, day)
    if adoption is None:
        return None
    return verified(adoption)


async def has_adoption(session: AsyncSession) -> bool:
    return await MandateAdoptionRepository(session).any()


async def _title_may_adopt(
    session: AsyncSession, regulation_id: str, title: str
) -> bool:
    """Whether the regulation lets the title adopt it today; raises if it cannot say."""
    today = clock.today()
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
        {"functie": title, "handeling": ADOPT_HANDLING, "bedrag": 0},
        today,
    )
    return evaluation.outputs["mag_vaststellen"] is True


_UNAVAILABLE = (
    regelrecht.RuleEngineError,
    RegulationChanged,
    KeyError,
    ValueError,
    OSError,
    TypeError,
)


async def title_may_adopt(session: AsyncSession, title: str) -> bool:
    """Whether the chosen regulation lets the function title adopt it.

    False when no regulation is chosen. Raises `DomainValidationError` when the
    regulation cannot be read: a caller that gates on the answer must not
    guess.
    """
    regulation_id = await chosen(session)
    if not regulation_id:
        return False
    try:
        return await _title_may_adopt(session, regulation_id, title)
    except _UNAVAILABLE:
        logger.warning("mandate title check failed", exc_info=True)
        raise DomainValidationError(
            "De mandaatregeling kan nu niet worden gelezen. Probeer het later opnieuw."
        ) from None


async def is_adopting_title(session: AsyncSession, title: str) -> bool:
    """Whether any version of any available regulation lets the title adopt it.

    Independent of the regulation that is chosen now, so a title cannot be given
    before the regulation that names it is chosen. Fails closed: a regulation or
    engine that cannot answer counts as adopting.
    """
    today = clock.today()
    try:
        for regulation_id in regulations.available():
            for law in regulations.versions(regulation_id):
                evaluation = await asyncio.to_thread(
                    regelrecht.evaluate,
                    law.yaml,
                    ["mag_vaststellen"],
                    {"functie": title, "handeling": ADOPT_HANDLING, "bedrag": 0},
                    today,
                )
                if evaluation.outputs["mag_vaststellen"] is not False:
                    return True
    except _UNAVAILABLE:
        logger.warning("adopting title check failed closed", exc_info=True)
        return True
    return False


async def may_adopt(session: AsyncSession, person_id: UUID) -> bool:
    """Whether the function the person holds today may adopt the regulation.

    Fails closed: no regulation chosen, no function or no engine is no.
    """
    regulation_id = await chosen(session)
    if not regulation_id:
        return False
    held = await function_titles.held_on(session, person_id, clock.today())
    if held is None:
        return False
    try:
        return await _title_may_adopt(session, regulation_id, held.title)
    except _UNAVAILABLE:
        # UnicodeDecodeError is a ValueError.
        logger.warning("mandate adoption check failed closed", exc_info=True)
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


@dataclass(frozen=True)
class MandateOutcome:
    covered: bool
    reason: str
    maximum_cents: int
    function_title: str | None
    title_since: date | None
    title_recorded_by_id: UUID | None
    regulation_id: str
    version: date
    regulation_sha256: str
    engine_version: str


_COVERS_CACHE: OrderedDict[tuple[str, str, str, int, date], tuple[bool, int, str]] = (
    OrderedDict()
)


def clear_covers_cache() -> None:
    _COVERS_CACHE.clear()


def _remember(
    key: tuple[str, str, str, int, date], value: tuple[bool, int, str]
) -> None:
    _COVERS_CACHE[key] = value
    _COVERS_CACHE.move_to_end(key)
    while len(_COVERS_CACHE) > COVERS_CACHE_SIZE:
        _COVERS_CACHE.popitem(last=False)


def _whole_cents(value: object) -> int:
    if isinstance(value, bool) or not isinstance(value, int | Decimal):
        raise ValueError("the maximum is not a number")
    number = Decimal(value)
    if number != number.to_integral_value():
        raise ValueError("the maximum is not a whole number of cents")
    return int(number)


async def covers(
    session: AsyncSession, person_id: UUID, act: str, amount_cents: int, day: date
) -> MandateOutcome | None:
    """Whether the mandate of the function the person holds covers the amount.

    None only when no regulation is in force. A regulation that is in force but
    cannot be used (file changed, engine gone, unreadable answer) is a refusal
    with reason `unavailable`, never a grant.
    """
    adoption = await _adoption_in_force(session, day)
    if adoption is None:
        return None
    held = await function_titles.held_on(session, person_id, day)
    title = held.title if held else None
    since = held.start_date if held else None
    recorded_by = held.recorded_by_id if held else None

    def outcome(
        covered: bool, reason: str, maximum: int, sha: str, engine: str
    ) -> MandateOutcome:
        return MandateOutcome(
            covered=covered,
            reason=reason,
            maximum_cents=maximum,
            function_title=title,
            title_since=since,
            title_recorded_by_id=recorded_by,
            regulation_id=adoption.regulation_id,
            version=adoption.version,
            regulation_sha256=sha,
            engine_version=engine,
        )

    def unavailable() -> MandateOutcome:
        return outcome(False, "unavailable", 0, adoption.regulation_sha256, "")

    try:
        if isinstance(amount_cents, bool) or not isinstance(amount_cents, int):
            raise ValueError("the amount is not a whole number of cents")
        if amount_cents <= 0:
            raise ValueError("the amount is not positive")
        law = verified(adoption).regulation
        if held is None:
            return outcome(False, "no_function_title", 0, law.sha256, "")
        key = (law.sha256, held.title, act, amount_cents, day)
        remembered = _COVERS_CACHE.get(key)
        if remembered is None:
            evaluation = await asyncio.to_thread(
                regelrecht.evaluate,
                law.yaml,
                ["maximum", "mandaat_dekt"],
                {"functie": held.title, "handeling": act, "bedrag": amount_cents},
                day,
            )
            dekt = evaluation.outputs["mandaat_dekt"]
            if not isinstance(dekt, bool):
                raise ValueError("mandaat_dekt is not a boolean")
            remembered = (
                dekt,
                _whole_cents(evaluation.outputs["maximum"]),
                evaluation.engine_version,
            )
            _remember(key, remembered)
        else:
            _COVERS_CACHE.move_to_end(key)
        dekt, maximum, engine = remembered
        return outcome(
            dekt, "covered" if dekt else "insufficient", maximum, law.sha256, engine
        )
    except (
        regelrecht.RuleEngineError,
        RegulationChanged,
        KeyError,
        ValueError,
        OSError,
        TypeError,
        ArithmeticError,
    ):
        logger.warning("mandate check failed closed", exc_info=True)
        return unavailable()


async def acceptance_refusal(
    session: AsyncSession, person_id: UUID, reason: str, amount_cents: int
) -> tuple[str | None, int | None]:
    """What to tell a person whose acceptance was refused, given the decision's reason.

    An insufficient mandate is told with the most it reaches. A mandate that
    reaches no amount (no function, or a function the regulation gives
    nothing) is not told.
    """
    if reason == "mandate_unavailable":
        return reason, None
    if reason != "mandate_insufficient":
        return None, None
    outcome = await covers(
        session, person_id, ACCEPT_QUOTE, amount_cents, clock.today()
    )
    if (
        outcome is None
        or outcome.reason != "insufficient"
        or outcome.maximum_cents <= 0
    ):
        return None, None
    return reason, outcome.maximum_cents
