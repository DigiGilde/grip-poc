"""The mandate regulations of the instance, their adoption and a person's mandate."""

from __future__ import annotations

import asyncio
import logging
import time
from collections import OrderedDict
from collections.abc import Hashable, Mapping
from dataclasses import dataclass
from datetime import date
from decimal import Decimal
from typing import Any
from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from grip.core import clock
from grip.core.audit import CREATE, record_audit
from grip.integrations import regelrecht
from grip.mandates import chain, regulations
from grip.mandates.chain import Link, normalised
from grip.models.mandate_adoption import MandateAdoption
from grip.models.person import Person
from grip.repositories.function_title import FunctionTitleRepository
from grip.repositories.mandate_adoption import MandateAdoptionRepository
from grip.services import function_titles, instance_settings
from grip.services.errors import DomainValidationError


async def _stays_chosen(session: AsyncSession, before: object, value: object) -> None:  # noqa: ARG001 - the shape of a setting check
    """After an adoption the regulations can be switched, never cleared."""
    if not value and await has_adoption(session):
        raise DomainValidationError(
            "Na een vaststelling blijft er een mandaatregeling gekozen."
        )


def _regulation_ids(value: Any) -> list[str]:
    if not isinstance(value, list) or not all(isinstance(v, str) for v in value):
        raise DomainValidationError("Geef de mandaatregelingen als lijst.")
    ids = [v.strip() for v in value]
    known = set(regulations.available())
    unknown = [v for v in ids if v not in known]
    if unknown:
        raise DomainValidationError(f"Onbekende regeling: {', '.join(unknown)}.")
    if len(set(ids)) != len(ids):
        raise DomainValidationError("Noem elke regeling één keer.")
    return ids


def _name(value: Any) -> str:
    if not isinstance(value, str):
        raise DomainValidationError("Vul een naam in.")
    return normalised(value)


def _label(value: Any) -> str:
    """The part as the platform spells it; compared and sent normalised."""
    if not isinstance(value, str):
        raise DomainValidationError("Vul een naam in.")
    return " ".join(value.split())


# The first is the decree; the others are regulations it refers to.
MANDATE_REGULATIONS = instance_settings.declare(
    "mandate.regulations",
    [],
    _regulation_ids,
    "Mandaatregelingen: eerst het mandaatbesluit, dan de regelingen waarnaar het "
    "verwijst",
    guard=_stays_chosen,
)
ORGANISATION_PART = instance_settings.declare(
    "mandate.organisation_part",
    "",
    _label,
    "Organisatieonderdeel zoals het mandaatbesluit het noemt",
)
HEAD_FUNCTION = instance_settings.declare(
    "mandate.head_function",
    "",
    _name,
    "Functie van het hoofd van het organisatieonderdeel",
)

logger = logging.getLogger(__name__)

ACCEPT_QUOTE = "offerte_aanvaarden"
# The reason of an outcome the chain covers only together with a co-signer.
JOINT_REQUIRED = "joint_required"
OTHER_KIND = "overig"
CACHE_SIZE = 4096
# After the engine could not be run or did not answer, every engine question
# in this many seconds fails at once, so a hanging engine does not hold each
# decision of a request for the whole timeout.
ENGINE_BREAK_SECONDS = 10.0
_engine_broken_until = 0.0

JUDGE_OUTPUTS = [
    "keten_toegestaan",
    "maximum_via_keten",
    "bedrag_binnen_mandaat",
    "medeondertekening_vereist",
    "aantal_medeondertekenaars",
    "medeondertekenaar_functies",
]


def reset_engine_breaker() -> None:
    global _engine_broken_until  # noqa: PLW0603 - the engine back-off
    _engine_broken_until = 0.0


async def _evaluate(
    law_yaml: str,
    outputs: list[str],
    params: dict[str, object],
    on: date,
    extra_laws: tuple[str, ...] = (),
) -> regelrecht.Evaluation:
    """Ask the engine; raises `RuleEngineUnavailable` at once while it is broken."""
    global _engine_broken_until  # noqa: PLW0603 - the engine back-off
    if time.monotonic() < _engine_broken_until:
        raise regelrecht.RuleEngineUnavailable(
            "the engine was unavailable a moment ago"
        )
    try:
        return await asyncio.to_thread(
            regelrecht.evaluate, law_yaml, outputs, params, on, extra_laws=extra_laws
        )
    except regelrecht.RuleEngineUnavailable:
        _engine_broken_until = time.monotonic() + ENGINE_BREAK_SECONDS
        raise


class _Remembered:
    """Answers of the engine, the oldest forgotten first; a failure never kept."""

    def __init__(self, size: int) -> None:
        self._size = size
        self._items: OrderedDict[Hashable, Any] = OrderedDict()

    def get(self, key: Hashable) -> Any:
        found = self._items.get(key)
        if found is not None:
            self._items.move_to_end(key)
        return found

    def put(self, key: Hashable, value: Any) -> None:
        self._items[key] = value
        self._items.move_to_end(key)
        while len(self._items) > self._size:
            self._items.popitem(last=False)

    def clear(self) -> None:
        self._items.clear()


_REMEMBERED = _Remembered(CACHE_SIZE)


def clear_covers_cache() -> None:
    _REMEMBERED.clear()


@dataclass(frozen=True)
class InForce:
    regulation: regulations.RegulationVersion
    adoption: MandateAdoption


@dataclass(frozen=True)
class LawsInForce:
    """The adopted versions that apply on a day: the decree and the others."""

    main: InForce
    others: tuple[InForce, ...]

    @property
    def key(self) -> tuple[str, ...]:
        return (
            self.main.regulation.sha256,
            *(other.regulation.sha256 for other in self.others),
        )

    @property
    def extra_laws(self) -> tuple[str, ...]:
        return tuple(other.regulation.yaml for other in self.others)


async def regulation_ids(session: AsyncSession) -> list[str]:
    return list(await instance_settings.get(session, MANDATE_REGULATIONS.key))


async def chosen(session: AsyncSession) -> str:
    """The decree: the first of the regulations; empty without one."""
    ids = await regulation_ids(session)
    return ids[0] if ids else ""


async def organisation_part(session: AsyncSession) -> str:
    """The part as the platform spells it; normalise it to compare or to ask."""
    return str(await instance_settings.get(session, ORGANISATION_PART.key))


async def head_function(session: AsyncSession) -> str:
    return str(await instance_settings.get(session, HEAD_FUNCTION.key))


async def adoptions(session: AsyncSession) -> list[MandateAdoption]:
    repo = MandateAdoptionRepository(session)
    found: list[MandateAdoption] = []
    for regulation_id in await regulation_ids(session):
        found.extend(await repo.history(regulation_id))
    return found


class RegulationChanged(Exception):  # noqa: N818
    """The regulation file no longer matches the hash that was adopted."""

    def __init__(self, adoption: MandateAdoption) -> None:
        super().__init__(
            f"{adoption.regulation_id} {adoption.version} differs from its adoption"
        )
        self.adoption = adoption


class NotInForce(Exception):  # noqa: N818
    """No adopted version of the regulations applies on the day."""


def verified(adoption: MandateAdoption) -> InForce:
    """The adopted version, only while its file still has the adopted hash."""
    found = regulations.version(adoption.regulation_id, adoption.version)
    if found.sha256 != adoption.regulation_sha256:
        raise RegulationChanged(adoption)
    return InForce(found, adoption)


async def in_force(session: AsyncSession, day: date) -> InForce | None:
    """The adoption of the decree that applies on the day.

    Raises `RegulationChanged` when the file was edited after the adoption.
    """
    main = await chosen(session)
    if not main:
        return None
    adoption = await MandateAdoptionRepository(session).latest_effective(main, day)
    return verified(adoption) if adoption is not None else None


async def laws_in_force(session: AsyncSession, day: date) -> LawsInForce | None:
    """The adopted version of each regulation that applies on the day.

    None while the decree has no adoption for the day, or another regulation
    was never adopted. One adopted later than the day is left out: the decree
    of that day does not refer to it. Raises `RegulationChanged` when any file
    differs from its adoption.
    """
    ids = await regulation_ids(session)
    if not ids:
        return None
    repo = MandateAdoptionRepository(session)
    main = await repo.latest_effective(ids[0], day)
    if main is None:
        return None
    others = []
    for regulation_id in ids[1:]:
        adoption = await repo.latest_effective(regulation_id, day)
        if adoption is None:
            if not await repo.history(regulation_id):
                return None
            continue
        others.append(verified(adoption))
    return LawsInForce(verified(main), tuple(others))


async def has_adoption(session: AsyncSession) -> bool:
    return await MandateAdoptionRepository(session).any()


_UNAVAILABLE = (
    regelrecht.RuleEngineError,
    RegulationChanged,
    NotInForce,
    KeyError,
    ValueError,
    OSError,
    TypeError,
    ArithmeticError,
)
# What a caller catches to fail closed when the engine cannot answer.
UNAVAILABLE_ERRORS = _UNAVAILABLE


async def _ask(
    laws: LawsInForce, outputs: list[str], params: dict[str, object], day: date
) -> regelrecht.Evaluation:
    return await _evaluate(
        laws.main.regulation.yaml, outputs, params, day, laws.extra_laws
    )


def _boolean(outputs: Mapping[str, Any], name: str) -> bool:
    value = outputs[name]
    if not isinstance(value, bool):
        raise ValueError(f"{name} is not a boolean")  # noqa: TRY004 - bad content, caught as ValueError
    return value


def _whole_cents(value: object) -> int:
    if isinstance(value, bool) or not isinstance(value, int | Decimal):
        raise ValueError("the maximum is not a number")  # noqa: TRY004 - bad content, caught as ValueError
    number = Decimal(value)
    if number != number.to_integral_value():
        raise ValueError("the maximum is not a whole number of cents")
    return int(number)


def _maximum(value: object) -> int | None:
    """None is no maximum."""
    return None if value is None else _whole_cents(value)


async def decree_mandate(
    laws: LawsInForce, function_title: str, part: str, day: date
) -> bool:
    """Whether the function has mandate from the decree itself in the part.

    Raises when the engine cannot say.
    """
    params: dict[str, object] = {
        "functie": normalised(function_title),
        "organisatieonderdeel": normalised(part),
    }
    key = ("decree", laws.key, params["functie"], params["organisatieonderdeel"], day)
    remembered = _REMEMBERED.get(key)
    if remembered is not None:
        return bool(remembered)
    evaluation = await _ask(laws, ["mandaat_uit_besluit"], params, day)
    answer = _boolean(evaluation.outputs, "mandaat_uit_besluit")
    _REMEMBERED.put(key, answer)
    return answer


async def substitutes_in_decree(
    laws: LawsInForce, function_title: str, part: str, day: date
) -> tuple[tuple[str, ...], str | None]:
    """Who replaces the function in the part during an absence, in order, and
    the article; a function or the word ``leidinggevende``.

    Raises when the engine cannot say.
    """
    params: dict[str, object] = {
        "functie": normalised(function_title),
        "organisatieonderdeel": normalised(part),
    }
    key = (
        "substitutes",
        laws.key,
        params["functie"],
        params["organisatieonderdeel"],
        day,
    )
    remembered = _REMEMBERED.get(key)
    if remembered is not None:
        return remembered  # type: ignore[no-any-return]
    evaluation = await _ask(
        laws, ["vervangende_functies", "vervangingsartikel"], params, day
    )
    functions = evaluation.outputs["vervangende_functies"]
    article = evaluation.outputs["vervangingsartikel"]
    if not isinstance(functions, list) or not all(
        isinstance(f, str) for f in functions
    ):
        raise ValueError("vervangende_functies is not a list of functions")
    if article is not None and not isinstance(article, str):
        raise ValueError("vervangingsartikel is not an article")
    if functions and not article:
        raise ValueError("a substitute without an article")
    answer = (tuple(normalised(f) for f in functions), article)
    _REMEMBERED.put(key, answer)
    return answer


async def substitute_titles(laws: LawsInForce, part: str, day: date) -> frozenset[str]:
    """Every function the decree names as a substitute in the part.

    Raises when the engine cannot say.
    """
    params: dict[str, object] = {
        "functie": "",
        "organisatieonderdeel": normalised(part),
    }
    key = ("substitute_titles", laws.key, params["organisatieonderdeel"], day)
    remembered = _REMEMBERED.get(key)
    if remembered is not None:
        return remembered  # type: ignore[no-any-return]
    evaluation = await _ask(laws, ["vervangende_functies_in_besluit"], params, day)
    functions = evaluation.outputs["vervangende_functies_in_besluit"]
    if not isinstance(functions, list) or not all(
        isinstance(f, str) for f in functions
    ):
        raise ValueError("vervangende_functies_in_besluit is not a list of functions")
    answer = frozenset(normalised(f) for f in functions)
    _REMEMBERED.put(key, answer)
    return answer


@dataclass(frozen=True)
class Judgement:
    chain_allowed: bool
    # None is no maximum.
    maximum_cents: int | None
    covered: bool
    joint_required: bool
    co_signers: int
    co_signer_functions: tuple[str, ...]
    regulation_id: str
    version: date
    regulation_sha256: str
    engine_version: str
    receipt: Mapping[str, Any]


def _frozen(rows: list[dict[str, Any]]) -> tuple[tuple[tuple[str, Any], ...], ...]:
    return tuple(tuple(sorted(row.items())) for row in rows)


async def judge(
    session: AsyncSession,
    links: tuple[Link, ...],
    act: str,
    amount_cents: int,
    kind: str,
    day: date,
) -> Judgement:
    """What the adopted regulations say of the chain, the act and the amount.

    One engine call, remembered per regulations, chain, act, amount, kind and
    day. Raises when the engine cannot answer, or no adopted version applies.
    """
    if not links:
        raise ValueError("a chain has at least one link")
    laws = await laws_in_force(session, day)
    if laws is None:
        raise NotInForce(f"no adopted version applies on {day}")
    rows = chain.engine_rows(links)
    key = ("judge", laws.key, _frozen(rows), act, amount_cents, kind, day)
    remembered = _REMEMBERED.get(key)
    if remembered is not None:
        return remembered  # type: ignore[no-any-return]
    acting = rows[-1]
    evaluation = await _ask(
        laws,
        JUDGE_OUTPUTS,
        {
            "handeling": act,
            "functie": acting["functie"],
            "organisatieonderdeel": acting["organisatieonderdeel"],
            "soort_verplichting": kind,
            "bedrag": amount_cents,
            "keten": rows,
        },
        day,
    )
    outputs = evaluation.outputs
    allowed = _boolean(outputs, "keten_toegestaan")
    functions = outputs["medeondertekenaar_functies"]
    if not isinstance(functions, list) or not all(
        isinstance(f, str) for f in functions
    ):
        raise ValueError("medeondertekenaar_functies is not a list of functions")
    judgement = Judgement(
        chain_allowed=allowed,
        maximum_cents=_maximum(outputs["maximum_via_keten"]) if allowed else 0,
        covered=allowed and _boolean(outputs, "bedrag_binnen_mandaat"),
        joint_required=_boolean(outputs, "medeondertekening_vereist"),
        co_signers=_whole_cents(outputs["aantal_medeondertekenaars"]),
        co_signer_functions=tuple(functions),
        regulation_id=laws.main.adoption.regulation_id,
        version=laws.main.adoption.version,
        regulation_sha256=laws.main.regulation.sha256,
        engine_version=evaluation.engine_version,
        receipt=evaluation.receipt,
    )
    _REMEMBERED.put(key, judgement)
    return judgement


async def is_configured(session: AsyncSession) -> bool:
    """The platform set the regulations, the part and the head's function."""
    return bool(
        await regulation_ids(session)
        and await organisation_part(session)
        and await head_function(session)
    )


async def configure(
    session: AsyncSession,
    *,
    organisation_part: str,
    head_function: str,
    regulation_ids: list[str],
) -> None:
    """The platform sets the mandate of the organisation; nobody in it can."""
    if not normalised(organisation_part) or not normalised(head_function):
        raise DomainValidationError("Noem het organisatieonderdeel en het hoofd.")
    if not regulation_ids:
        raise DomainValidationError("Noem ten minste één mandaatregeling.")
    await instance_settings.set_values(
        session,
        {
            MANDATE_REGULATIONS.key: regulation_ids,
            ORGANISATION_PART.key: organisation_part,
            HEAD_FUNCTION.key: head_function,
        },
        actor=None,
        note="platform",
    )


async def is_owner(session: AsyncSession, person_id: UUID) -> bool:
    """Whether the person is active and holds the function of the head today."""
    head = await head_function(session)
    if not head:
        return False
    person = await session.get(Person, person_id)
    if person is None or not person.is_active:
        return False
    held = await function_titles.held_on(session, person_id, clock.today())
    return held is not None and normalised(held.title) == head


async def title_needs_owner(session: AsyncSession, title: str) -> bool:
    """Whether only the owner records the title: the head's function, one
    with mandate from the decree in the instance's part, or one the decree
    names as a substitute there (it then acts on the absent's mandate).

    Fails closed: before the platform configured the mandate, and while the
    regulations cannot answer today, every title counts as one.
    """
    key = normalised(title)
    if not key:
        return False
    if not await is_configured(session):
        return True
    head = await head_function(session)
    if key == head:
        return True
    part = await organisation_part(session)
    today = clock.today()
    try:
        laws = await laws_in_force(session, today)
        if laws is None:
            return True
        return await decree_mandate(
            laws, key, part, today
        ) or key in await substitute_titles(laws, part, today)
    except _UNAVAILABLE:
        logger.warning("owner title check failed closed", exc_info=True)
        return True


async def adopt(
    session: AsyncSession, regulation_id: str, version: date, effective_from: date
) -> MandateAdoption:
    """The platform adopts a version of one of the chosen regulations."""
    if regulation_id not in await regulation_ids(session):
        raise DomainValidationError(
            "Deze regeling staat niet in de mandaatregelingen van de organisatie."
        )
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
    row = await MandateAdoptionRepository(session).add(
        MandateAdoption(
            regulation_id=regulation_id,
            version=found.valid_from,
            regulation_sha256=found.sha256,
            effective_from=effective_from,
            function_title="",
            adopted_by_id=None,
        )
    )
    record_audit(
        session,
        actor=None,
        action=CREATE,
        entity="mandate_adoption",
        entity_id=row.id,
        new_value={
            "regulation_id": row.regulation_id,
            "version": row.version.isoformat(),
            "regulation_sha256": row.regulation_sha256,
            "effective_from": row.effective_from.isoformat(),
            "source": "platform",
        },
        note="platform",
    )
    return row


@dataclass(frozen=True)
class MandateOutcome:
    covered: bool
    reason: str
    # None is no maximum.
    maximum_cents: int | None
    function_title: str | None
    title_since: date | None
    title_recorded_by_id: UUID | None
    regulation_id: str
    # None when no adopted version applies: then the outcome is unavailable.
    version: date | None
    regulation_sha256: str
    engine_version: str
    # The chain that gave the outcome; empty without one.
    chain: tuple[Link, ...] = ()
    joint_required: bool = False

    @property
    def grant(self) -> str:
        """The reason of a decision that rests on this mandate."""
        version = self.version.isoformat() if self.version else ""
        return f"mandate:{self.regulation_id}@{version}"

    @property
    def reaches_an_amount(self) -> bool:
        """A mandate that could be checked and reaches more than nothing."""
        return self.reason in ("covered", "insufficient", JOINT_REQUIRED) and (
            self.maximum_cents is None or self.maximum_cents > 0
        )


def _rank(judgement: Judgement) -> tuple[bool, bool, float]:
    maximum = judgement.maximum_cents
    alone = judgement.covered and not judgement.joint_required
    return alone, judgement.covered, float("inf") if maximum is None else maximum


async def covers(
    session: AsyncSession,
    person_id: UUID,
    act: str,
    amount_cents: int,
    day: date,
    kind: str = OTHER_KIND,
    *,
    through: UUID | None = None,
) -> MandateOutcome | None:
    """Whether one of the person's chains covers the amount; the highest wins.

    ``through`` counts only the chains that end in that sub-mandate. None
    only while no version of any regulation was ever adopted. Once one was,
    regulations without an adopted version for the day, or that cannot be
    used (file changed, engine gone, unreadable answer), are a refusal with
    reason `unavailable`, never a grant.
    """
    if not await has_adoption(session):
        return None
    held = await function_titles.held_on(session, person_id, day)
    main_id = await chosen(session)
    laws: LawsInForce | None = None

    def outcome(
        covered: bool,
        reason: str,
        maximum: int | None,
        engine: str = "",
        links: tuple[Link, ...] = (),
        joint: bool = False,
    ) -> MandateOutcome:
        return MandateOutcome(
            covered=covered,
            reason=reason,
            maximum_cents=maximum,
            function_title=held.title if held else None,
            title_since=held.start_date if held else None,
            title_recorded_by_id=held.recorded_by_id if held else None,
            regulation_id=laws.main.adoption.regulation_id if laws else main_id,
            version=laws.main.adoption.version if laws else None,
            regulation_sha256=laws.main.regulation.sha256 if laws else "",
            engine_version=engine,
            chain=links,
            joint_required=joint,
        )

    try:
        if isinstance(amount_cents, bool) or not isinstance(amount_cents, int):
            raise ValueError("the amount is not a whole number of cents")  # noqa: TRY004 - bad content, caught as ValueError
        if amount_cents <= 0:
            raise ValueError("the amount is not positive")
        laws = await laws_in_force(session, day)
        if laws is None:
            logger.warning("no adopted version of the mandate regulations applies")
            return outcome(False, "unavailable", 0)
        judged = [
            (links, await judge(session, links, act, amount_cents, kind, day))
            for links in await chain.chains_of(session, person_id, day)
            if through is None or links[-1].sub_mandate_id == through
        ]
    except _UNAVAILABLE:
        logger.warning("mandate check failed closed", exc_info=True)
        return outcome(False, "unavailable", 0)
    if not judged:
        return outcome(False, "insufficient", 0)
    links, best = max(judged, key=lambda item: _rank(item[1]))
    if best.covered and best.joint_required:
        # Signing together comes in a later step: until then, no grant.
        return outcome(
            False,
            JOINT_REQUIRED,
            best.maximum_cents,
            best.engine_version,
            links,
            True,
        )
    return outcome(
        best.covered,
        "covered" if best.covered else "insufficient",
        best.maximum_cents,
        best.engine_version,
        links,
        best.joint_required,
    )


async def reach(
    session: AsyncSession, person_id: UUID, day: date
) -> MandateOutcome | None:
    """The mandate of the person for accepting a quote, with the most it covers.

    Asked for one cent: the maximum does not depend on the amount.
    """
    return await covers(session, person_id, ACCEPT_QUOTE, 1, day)


async def quote_deciders(
    session: AsyncSession, amount_cents: int, day: date
) -> frozenset[UUID] | None:
    """Who may accept a quote of this amount on the day on their mandate.

    None while no version of a regulation was ever adopted: then the right
    tekenbevoegde decides. Asks per active person with a function; the
    engine answers once per chain.
    """
    if not await has_adoption(session):
        return None
    deciders = set()
    for person_id in await FunctionTitleRepository(session).holders_on(day):
        outcome = await covers(session, person_id, ACCEPT_QUOTE, amount_cents, day)
        if outcome is not None and outcome.covered:
            deciders.add(person_id)
    return frozenset(deciders)


async def acceptance_refusal(
    session: AsyncSession, person_id: UUID, reason: str, amount_cents: int
) -> tuple[str | None, int | None]:
    """What to tell a person whose acceptance was refused, given the decision's reason.

    An insufficient mandate is told with the most it reaches; one that needs a
    second signature, without. A mandate that
    reaches no amount (no chain, or a chain the regulation gives nothing) is
    not told.
    """
    if reason in ("mandate_unavailable", "mandate_joint_required"):
        return reason, None
    if reason != "mandate_insufficient":
        return None, None
    outcome = await covers(
        session, person_id, ACCEPT_QUOTE, amount_cents, clock.today()
    )
    if (
        outcome is None
        or outcome.reason != "insufficient"
        or outcome.maximum_cents is None
        or outcome.maximum_cents <= 0
    ):
        return None, None
    return reason, outcome.maximum_cents
