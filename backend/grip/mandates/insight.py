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

import yaml
from sqlalchemy.ext.asyncio import AsyncSession

from grip.core import clock
from grip.integrations import regelrecht
from grip.mandates import regulations, service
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


def named_functions(version: regulations.RegulationVersion) -> list[str]:
    """The titles a condition compares `$functie` with, in order, each once."""
    found: list[str] = []

    def walk(node: object) -> None:
        if isinstance(node, dict):
            value = node.get("value")
            if (
                node.get("operation") == "EQUALS"
                and node.get("subject") == "$functie"
                and isinstance(value, str)
                and value not in found
            ):
                found.append(value)
            for child in node.values():
                walk(child)
        elif isinstance(node, list):
            for child in node:
                walk(child)

    walk(_document(version))
    return found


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
    maximum_cents: int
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
    maximum_cents: int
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
    """The version of the chosen regulation; KeyError without either."""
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
    for key in ("results", "output_provenance", "mandaat_dekt", "article"):
        if not isinstance(node, Mapping):
            return None
        node = node.get(key)
    return None if node is None else str(node)


async def _ask(
    law: regulations.RegulationVersion,
    title: str,
    amount_cents: int,
    outputs: list[str],
) -> regelrecht.Evaluation:
    return await service._evaluate(
        law.yaml,
        outputs,
        {
            "functie": title,
            "handeling": service.ADOPT_HANDLING,
            "bedrag": amount_cents,
        },
        clock.today(),
    )


async def version_detail(session: AsyncSession, valid_from: date) -> VersionDetail:
    """The articles of a version of the chosen regulation and the mandate per
    function: the functions it names, then those held today that it does not.

    Raises KeyError without a chosen regulation or that version, `Unavailable`
    when the engine cannot answer.
    """
    law = await _chosen_version(session, valid_from)
    try:
        named = named_functions(law)
        held = await FunctionTitleRepository(session).titles_held_on(clock.today())
        functions = []
        for title in [*named, *(t for t in held if t not in named)]:
            evaluation = await _ask(law, title, 0, ["maximum", "mag_vaststellen"])
            functions.append(
                FunctionMandate(
                    function_title=title,
                    maximum_cents=service._whole_cents(
                        evaluation.outputs.get("maximum")
                    ),
                    may_adopt=_boolean(evaluation.outputs, "mag_vaststellen"),
                    in_regulation=title in named,
                )
            )
        return VersionDetail(
            valid_from=law.valid_from,
            sha256=law.sha256,
            source=law.yaml,
            articles=articles(law),
            functions=functions,
        )
    except _CANNOT as exc:
        logger.warning("mandate version detail failed", exc_info=True)
        raise Unavailable from exc


async def trial(
    session: AsyncSession, valid_from: date, title: str, amount_cents: int
) -> Trial:
    """What the engine answers for the function and amount on a version of the
    chosen regulation. Decides nothing and writes nothing.

    Raises `DomainValidationError` for an empty title, KeyError without a
    chosen regulation or that version, `Unavailable` when the engine cannot
    answer.
    """
    key = function_titles.normalise(title)
    law = await _chosen_version(session, valid_from)
    try:
        evaluation = await _ask(
            law, key, amount_cents, ["maximum", "mag_vaststellen", "mandaat_dekt"]
        )
        return Trial(
            covers=_boolean(evaluation.outputs, "mandaat_dekt"),
            maximum_cents=service._whole_cents(evaluation.outputs.get("maximum")),
            may_adopt=_boolean(evaluation.outputs, "mag_vaststellen"),
            article=_article(evaluation.receipt),
            regulation_id=law.regulation_id,
            valid_from=law.valid_from,
            sha256=law.sha256,
            engine_version=evaluation.engine_version,
            receipt=dict(evaluation.receipt),
        )
    except _CANNOT as exc:
        logger.warning("mandate trial failed", exc_info=True)
        raise Unavailable from exc
