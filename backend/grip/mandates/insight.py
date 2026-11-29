"""What a mandate regulation says and what the engine answers from it.

Read only: nothing here writes a fact, an audit row or a permission, and
`decide` never reads a trial.
"""

from __future__ import annotations

import logging
from collections.abc import Mapping
from dataclasses import dataclass
from datetime import date
from typing import Any
from uuid import uuid4

import yaml
from sqlalchemy.ext.asyncio import AsyncSession

from grip.core import clock
from grip.integrations import regelrecht
from grip.mandates import regulations, service
from grip.mandates.chain import Link, engine_rows, normalised
from grip.repositories.function_title import FunctionTitleRepository
from grip.services import function_titles

logger = logging.getLogger(__name__)


class Unavailable(Exception):  # noqa: N818
    """The regulation cannot be calculated now: no engine, or no readable answer."""


_CANNOT = (
    regelrecht.RuleEngineError,
    ValueError,
    TypeError,
    OSError,
    ArithmeticError,
    yaml.YAMLError,
)


@dataclass(frozen=True)
class Article:
    number: str
    text: str


def _document(version: regulations.RegulationVersion) -> dict[str, Any]:
    loaded = yaml.safe_load(version.yaml)
    if not isinstance(loaded, dict):
        raise ValueError("the regulation is not a mapping")
    return loaded


def regulation_name(version: regulations.RegulationVersion) -> str:
    name = _document(version).get("name")
    return name if isinstance(name, str) else ""


def articles(version: regulations.RegulationVersion) -> list[Article]:
    found = _document(version).get("articles") or []
    if not isinstance(found, list):
        raise ValueError("the articles are not a list")
    return [
        Article(number=str(item.get("number", "")), text=str(item.get("text", "")))
        for item in found
        if isinstance(item, dict)
    ]


def name_of(found: list[regulations.RegulationVersion]) -> str:
    """The name in the newest of the versions; empty without one or unreadable."""
    if not found:
        return ""
    try:
        return regulation_name(found[-1])
    except _CANNOT:
        logger.warning("mandate regulation name unreadable", exc_info=True)
        return ""


async def in_force_version(session: AsyncSession) -> date | None:
    """The version whose adoption applies today; None while its file differs."""
    try:
        current = await service.in_force(session, clock.today())
    except (service.RegulationChanged, KeyError, ValueError, OSError):
        logger.warning("mandate regulation in force unreadable", exc_info=True)
        return None
    return current.adoption.version if current else None


@dataclass(frozen=True)
class FunctionMandate:
    function_title: str
    # None is no maximum.
    maximum_cents: int | None
    # Only the owner records the title.
    may_adopt: bool
    in_regulation: bool


@dataclass(frozen=True)
class VersionDetail:
    valid_from: date
    sha256: str
    source: str
    articles: list[Article]
    functions: list[FunctionMandate]


@dataclass(frozen=True)
class Trial:
    covers: bool
    # None is no maximum.
    maximum_cents: int | None
    may_adopt: bool
    article: str | None
    regulation_id: str
    valid_from: date
    sha256: str
    engine_version: str
    receipt: dict[str, Any]


async def _chosen_version(
    session: AsyncSession, valid_from: date
) -> regulations.RegulationVersion:
    """The version of the decree; KeyError without either."""
    regulation_id = await service.chosen(session)
    if not regulation_id:
        raise KeyError("no mandate regulation is chosen")
    try:
        return regulations.version(regulation_id, valid_from)
    except KeyError:
        raise
    except _CANNOT as exc:
        raise Unavailable from exc


def _boolean(outputs: Mapping[str, Any], name: str) -> bool:
    value = outputs.get(name)
    if not isinstance(value, bool):
        raise ValueError(f"{name} is not a boolean")
    return value


def _article(receipt: Mapping[str, Any]) -> str | None:
    node: object = receipt
    for key in ("results", "output_provenance", "bedrag_binnen_mandaat", "article"):
        if not isinstance(node, Mapping):
            return None
        node = node.get(key)
    return None if node is None else str(node)


async def _companions(session: AsyncSession) -> tuple[str, ...]:
    """The adopted versions of the other regulations that apply today."""
    laws = await service.laws_in_force(session, clock.today())
    return laws.extra_laws if laws is not None else ()


async def _ask(
    law: regulations.RegulationVersion,
    extra_laws: tuple[str, ...],
    outputs: list[str],
    params: dict[str, object],
) -> regelrecht.Evaluation:
    return await service._evaluate(law.yaml, outputs, params, clock.today(), extra_laws)


def _annex_functions(outputs: Mapping[str, Any], part: str) -> dict[str, int | None]:
    """The functions the annex names for the part, in order, with their maximum."""
    rows = outputs.get("maximumbedragen_bijlage")
    if not isinstance(rows, list):
        raise ValueError("maximumbedragen_bijlage is not a list")
    found: dict[str, int | None] = {}
    for row in rows:
        if not isinstance(row, Mapping):
            raise ValueError("a row of the annex is not a mapping")
        if normalised(str(row.get("organisatieonderdeel", ""))) != part:
            continue
        title = normalised(str(row.get("functie", "")))
        found.setdefault(title, service._maximum(row.get("maximum")))
    return found


async def version_detail(session: AsyncSession, valid_from: date) -> VersionDetail:
    """The articles of a version of the decree and the mandate per function in
    the instance's part: the functions its annex names, then those held today
    that it does not.

    Raises KeyError without a chosen regulation or that version, `Unavailable`
    when the engine cannot answer.
    """
    law = await _chosen_version(session, valid_from)
    part = await service.organisation_part(session)
    head = await service.head_function(session)
    try:
        extra = await _companions(session)
        common = {"handeling": service.ACCEPT_QUOTE, "organisatieonderdeel": part}
        annex = _annex_functions(
            (
                await _ask(
                    law, extra, ["maximumbedragen_bijlage"], {**common, "functie": ""}
                )
            ).outputs,
            part,
        )
        held = await FunctionTitleRepository(session).titles_held_on(clock.today())
        functions = []
        for title in [*annex, *(t for t in held if t not in annex)]:
            evaluation = await _ask(
                law,
                extra,
                ["mandaat_uit_besluit", "maximum_uit_besluit"],
                {**common, "functie": title},
            )
            from_decree = _boolean(evaluation.outputs, "mandaat_uit_besluit")
            if title in annex:
                maximum = annex[title]
            elif from_decree:
                maximum = service._maximum(evaluation.outputs["maximum_uit_besluit"])
            else:
                maximum = 0
            functions.append(
                FunctionMandate(
                    function_title=title,
                    maximum_cents=maximum,
                    may_adopt=from_decree or title == head,
                    in_regulation=title in annex or from_decree,
                )
            )
        return VersionDetail(
            valid_from=law.valid_from,
            sha256=law.sha256,
            source=law.yaml,
            articles=articles(law),
            functions=functions,
        )
    except (*_CANNOT, service.RegulationChanged, KeyError) as exc:
        logger.warning("mandate version detail failed", exc_info=True)
        raise Unavailable from exc


async def trial(
    session: AsyncSession, valid_from: date, title: str, amount_cents: int
) -> Trial:
    """What the engine answers for the function, alone at the top of a chain in
    the instance's part, and the amount on a version of the decree. Decides
    nothing and writes nothing.

    Raises `DomainValidationError` for an empty title, KeyError without a
    chosen regulation or that version, `Unavailable` when the engine cannot
    answer.
    """
    key = function_titles.normalise(title)
    law = await _chosen_version(session, valid_from)
    part = await service.organisation_part(session)
    head = await service.head_function(session)
    links = (
        Link(
            position=0,
            person_id=uuid4(),
            function_title=key,
            organisation_part=part,
            maximum_cents=None,
            may_pass_on=True,
            direct_report=False,
            consent_recorded=False,
            sub_mandate_id=None,
            since=clock.today(),
        ),
    )
    try:
        evaluation = await _ask(
            law,
            await _companions(session),
            [*service.JUDGE_OUTPUTS, "mandaat_uit_besluit"],
            {
                "handeling": service.ACCEPT_QUOTE,
                "functie": key,
                "organisatieonderdeel": part,
                "soort_verplichting": service.OTHER_KIND,
                "bedrag": amount_cents,
                "keten": engine_rows(links),
            },
        )
        outputs = evaluation.outputs
        allowed = _boolean(outputs, "keten_toegestaan")
        return Trial(
            covers=allowed and _boolean(outputs, "bedrag_binnen_mandaat"),
            maximum_cents=(
                service._maximum(outputs.get("maximum_via_keten")) if allowed else 0
            ),
            may_adopt=_boolean(outputs, "mandaat_uit_besluit") or key == head,
            article=_article(evaluation.receipt),
            regulation_id=law.regulation_id,
            valid_from=law.valid_from,
            sha256=law.sha256,
            engine_version=evaluation.engine_version,
            receipt=dict(evaluation.receipt),
        )
    except (*_CANNOT, service.RegulationChanged, KeyError) as exc:
        logger.warning("mandate trial failed", exc_info=True)
        raise Unavailable from exc
