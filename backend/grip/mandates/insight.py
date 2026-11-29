"""What a mandate regulation says and what the engine answers from it.

Read only: nothing here writes a fact, an audit row or a permission, and
`decide` never reads a trial.
"""

from __future__ import annotations

import logging
from collections.abc import Mapping
from dataclasses import dataclass
from datetime import date, timedelta
from typing import Any
from uuid import UUID, uuid4

import yaml
from sqlalchemy.ext.asyncio import AsyncSession

from grip.core import clock
from grip.integrations import regelrecht
from grip.mandates import regulations, service
from grip.mandates.chain import Link, chains_of, engine_rows, normalised
from grip.models.person import Person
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
        raise ValueError("the regulation is not a mapping")  # noqa: TRY004 - bad content, caught as ValueError
    return loaded


def regulation_name(version: regulations.RegulationVersion) -> str:
    name = _document(version).get("name")
    return name if isinstance(name, str) else ""


def articles(version: regulations.RegulationVersion) -> list[Article]:
    found = _document(version).get("articles") or []
    if not isinstance(found, list):
        raise ValueError("the articles are not a list")  # noqa: TRY004 - bad content, caught as ValueError
    return [
        Article(number=str(item.get("number", "")), text=str(item.get("text", "")))
        for item in found
        if isinstance(item, dict)
    ]


@dataclass(frozen=True)
class Source:
    # The regulation the publication belongs to, to group the links by.
    regulation: str
    # The link text, and the same with the regulation for a full name.
    label: str
    title: str
    url: str


BWB = "https://wetten.overheid.nl/"
PUBLICATIONS = "https://zoek.officielebekendmakingen.nl/"


def _staatscourant(stcrt_id: object) -> str | None:
    """``stcrt-2025-29696`` as "Staatscourant 2025, 29696"."""
    if not isinstance(stcrt_id, str):
        return None
    prefix, _, rest = stcrt_id.partition("-")
    year, _, number = rest.partition("-")
    if prefix != "stcrt" or not year or not number:
        return None
    return f"Staatscourant {year}, {number}"


def sources(regulation_ids: list[str]) -> list[Source]:
    """Where each regulation is published, from its newest version: the
    publication it names, the amendments in its text and, with a BWB number,
    the consolidated text."""
    found = []
    for regulation_id in regulation_ids:
        try:
            versions = regulations.versions(regulation_id)
            document = _document(versions[-1]) if versions else {}
        except (*_CANNOT, IndexError):
            logger.warning("mandate regulation source unreadable", exc_info=True)
            continue
        name = document.get("officiele_titel") or document.get("name")
        if not isinstance(name, str) or not name:
            name = regulation_id
        links: list[tuple[str, str]] = []
        url = document.get("url")
        if isinstance(url, str) and url:
            links.append(
                (_staatscourant(document.get("stcrt_id")) or "Bekendmaking", url)
            )
        amended_by = document.get("amended_by")
        for amendment in amended_by if isinstance(amended_by, list) else []:
            label = _staatscourant(amendment)
            if label is not None:
                links.append(
                    (f"Wijziging in {label}", f"{PUBLICATIONS}{amendment}.html")
                )
        bwb = document.get("bwb_id")
        if isinstance(bwb, str) and bwb:
            links.append((f"wetten.overheid.nl ({bwb})", f"{BWB}{bwb}"))
        found.extend(
            Source(regulation=name, label=label, title=f"{name}, {label}", url=link)
            for label, link in links
        )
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
    # None is no maximum.
    maximum_cents: int | None
    in_regulation: bool


@dataclass(frozen=True)
class VersionDetail:
    valid_from: date
    sha256: str
    source: str
    articles: list[Article]
    functions: list[FunctionMandate]


@dataclass(frozen=True)
class TrialLink:
    link: Link
    person_name: str
    # The most the chain reaches down to this link; None is no maximum.
    maximum_cents: int | None


@dataclass(frozen=True)
class Trial:
    covers: bool
    # None is no maximum.
    maximum_cents: int | None
    article: str | None
    regulation_id: str
    valid_from: date
    sha256: str
    engine_version: str
    receipt: dict[str, Any]
    # The links of the chain that gave the answer; empty for a function.
    chain: tuple[TrialLink, ...] = ()
    joint_required: bool = False
    co_signers: int = 0
    co_signer_functions: tuple[str, ...] = ()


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
        raise ValueError(f"{name} is not a boolean")  # noqa: TRY004 - bad content, caught as ValueError
    return value


def article_of(
    receipt: Mapping[str, Any], output: str = "bedrag_binnen_mandaat"
) -> str | None:
    """The article the engine names for an output."""
    node: object = receipt
    for key in ("results", "output_provenance", output, "article"):
        if not isinstance(node, Mapping):
            return None
        node = node.get(key)
    return None if node is None else str(node)


async def _evaluation_day(
    session: AsyncSession, law: regulations.RegulationVersion
) -> date:
    """The day a version of the decree is asked about, by its adoptions: today
    while it is in force, its last day in force once a later adoption took
    over, its first day while its adoption is still to come. A version never
    adopted: its first day while that is to come, else today."""
    today = clock.today()
    history = sorted(
        (
            found
            for found in await service.adoptions(session)
            if found.regulation_id == law.regulation_id
        ),
        key=lambda found: (found.effective_from, found.adopted_at),
    )
    # Each adoption holds from its day until the next one with a later day;
    # of two on the same day the later adopted holds.
    spans: list[tuple[date, date | None]] = []
    for index, found in enumerate(history):
        nexts = [
            other.effective_from
            for other in history[index + 1 :]
            if other.effective_from > found.effective_from
        ]
        superseded = any(
            other.effective_from == found.effective_from
            for other in history[index + 1 :]
        )
        if found.version != law.valid_from or superseded:
            continue
        spans.append(
            (found.effective_from, min(nexts) - timedelta(days=1) if nexts else None)
        )
    if not spans:
        return law.valid_from if law.valid_from > today else today
    for start, end in spans:
        if start <= today and (end is None or today <= end):
            return today
    past = [end for _, end in spans if end is not None and end < today]
    if past:
        return max(past)
    return min(start for start, _ in spans)


async def _companions(session: AsyncSession, day: date) -> tuple[str, ...]:
    """The adopted versions of the other regulations that apply on the day."""
    laws = await service.laws_in_force(session, day)
    return laws.extra_laws if laws is not None else ()


async def _ask(
    law: regulations.RegulationVersion,
    extra_laws: tuple[str, ...],
    outputs: list[str],
    params: dict[str, object],
    day: date,
) -> regelrecht.Evaluation:
    return await service._evaluate(law.yaml, outputs, params, day, extra_laws)


def _annex_functions(outputs: Mapping[str, Any], part: str) -> dict[str, int | None]:
    """The functions the annex names for the part, in order, with their maximum."""
    rows = outputs.get("maximumbedragen_bijlage")
    if not isinstance(rows, list):
        raise ValueError("maximumbedragen_bijlage is not a list")  # noqa: TRY004 - bad content, caught as ValueError
    found: dict[str, int | None] = {}
    for row in rows:
        if not isinstance(row, Mapping):
            raise ValueError("a row of the annex is not a mapping")  # noqa: TRY004 - bad content, caught as ValueError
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
    part = normalised(await service.organisation_part(session))
    try:
        day = await _evaluation_day(session, law)
        extra = await _companions(session, day)
        common = {"handeling": service.ACCEPT_QUOTE, "organisatieonderdeel": part}
        annex = _annex_functions(
            (
                await _ask(
                    law,
                    extra,
                    ["maximumbedragen_bijlage"],
                    {**common, "functie": ""},
                    day,
                )
            ).outputs,
            part,
        )
        held = await FunctionTitleRepository(session).titles_held_on(day)
        functions = []
        for title in [*annex, *(t for t in held if t not in annex)]:
            evaluation = await _ask(
                law,
                extra,
                ["mandaat_uit_besluit", "maximum_uit_besluit"],
                {**common, "functie": title},
                day,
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


@dataclass(frozen=True)
class _Judged:
    covers: bool
    maximum_cents: int | None
    joint_required: bool
    co_signers: int
    co_signer_functions: tuple[str, ...]
    evaluation: regelrecht.Evaluation

    @property
    def rank(self) -> tuple[bool, bool, float]:
        maximum = self.maximum_cents
        alone = self.covers and not self.joint_required
        return alone, self.covers, float("inf") if maximum is None else maximum


async def _judge(
    law: regulations.RegulationVersion,
    extra: tuple[str, ...],
    links: tuple[Link, ...],
    amount_cents: int,
    kind: str,
    day: date,
) -> _Judged:
    """What the version of the decree says of the chain and the amount."""
    rows = engine_rows(links)
    evaluation = await _ask(
        law,
        extra,
        service.JUDGE_OUTPUTS,
        {
            "handeling": service.ACCEPT_QUOTE,
            "functie": rows[-1]["functie"],
            "organisatieonderdeel": rows[-1]["organisatieonderdeel"],
            "soort_verplichting": kind,
            "bedrag": amount_cents,
            "keten": rows,
        },
        day,
    )
    outputs = evaluation.outputs
    allowed = _boolean(outputs, "keten_toegestaan")
    functions = outputs.get("medeondertekenaar_functies")
    if not isinstance(functions, list) or not all(
        isinstance(f, str) for f in functions
    ):
        raise ValueError("medeondertekenaar_functies is not a list of functions")
    return _Judged(
        covers=allowed and _boolean(outputs, "bedrag_binnen_mandaat"),
        maximum_cents=(
            service._maximum(outputs.get("maximum_via_keten")) if allowed else 0
        ),
        joint_required=_boolean(outputs, "medeondertekening_vereist"),
        co_signers=service._whole_cents(outputs.get("aantal_medeondertekenaars")),
        co_signer_functions=tuple(functions),
        evaluation=evaluation,
    )


async def trial(
    session: AsyncSession,
    valid_from: date,
    *,
    amount_cents: int,
    title: str | None = None,
    person_id: UUID | None = None,
    kind: str = service.OTHER_KIND,
) -> Trial:
    """What a version of the decree answers for the amount: for a function
    alone at the top of a chain in the instance's part, or for the chains a
    person has on the day the version is asked about, the best of them.
    Decides nothing and writes nothing.

    Raises `DomainValidationError` for an empty title, KeyError without a
    chosen regulation or that version, `Unavailable` when the engine cannot
    answer.
    """
    key = function_titles.normalise(title) if person_id is None else ""
    law = await _chosen_version(session, valid_from)
    part = await service.organisation_part(session)
    try:
        day = await _evaluation_day(session, law)
        extra = await _companions(session, day)
        if person_id is None:
            chains = [
                (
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
                        since=day,
                    ),
                )
            ]
        else:
            chains = await chains_of(session, person_id, day)
        judged = [
            (links, await _judge(law, extra, links, amount_cents, kind, day))
            for links in chains
        ]
        if not judged:
            return Trial(
                covers=False,
                maximum_cents=0,
                article=None,
                regulation_id=law.regulation_id,
                valid_from=law.valid_from,
                sha256=law.sha256,
                engine_version="",
                receipt={},
            )
        links, best = max(judged, key=lambda item: item[1].rank)
        shown: tuple[TrialLink, ...] = ()
        if person_id is not None:
            shown = tuple(
                [
                    TrialLink(
                        link=link,
                        person_name=getattr(
                            await session.get(Person, link.person_id), "name", ""
                        ),
                        maximum_cents=(
                            await _judge(
                                law, extra, links[:end], amount_cents, kind, day
                            )
                        ).maximum_cents,
                    )
                    for end, link in enumerate(links, start=1)
                ]
            )
        return Trial(
            covers=best.covers,
            maximum_cents=best.maximum_cents,
            article=article_of(best.evaluation.receipt),
            regulation_id=law.regulation_id,
            valid_from=law.valid_from,
            sha256=law.sha256,
            engine_version=best.evaluation.engine_version,
            receipt=dict(best.evaluation.receipt),
            chain=shown,
            joint_required=best.joint_required,
            co_signers=best.co_signers,
            co_signer_functions=best.co_signer_functions,
        )
    except (*_CANNOT, service.RegulationChanged, KeyError) as exc:
        logger.warning("mandate trial failed", exc_info=True)
        raise Unavailable from exc
