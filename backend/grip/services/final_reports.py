"""The final report of an assignment: its internal shape and a draft to start from."""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass
from datetime import date, datetime
from typing import Any
from uuid import NAMESPACE_URL, UUID, uuid5

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from grip.models.assignment import Assignment
from grip.models.month_close import MonthClose
from grip.repositories.domain import AssignmentRepository
from grip.services import terms
from grip.services.assignment_finance import months_with_inzet
from grip.services.canonical import canonical_json, hash_of
from grip.services.errors import DomainValidationError
from grip.services.pricing import to_calc_allocation
from grip.services.reports.assignment_report import assignment_report
from grip.services.reports.labels import MONTH_NAMES


@dataclass(frozen=True)
class NotDelivered:
    description: str
    reason: str | None


@dataclass(frozen=True)
class IssuedReport:
    assignment: Assignment
    report_id: UUID
    report_hash: str
    issued_at: datetime


def _clean(value: Any) -> str | None:
    if not isinstance(value, str):
        return None
    return value.strip() or None


def _lines(value: Any) -> list[str]:
    if not isinstance(value, list):
        return []
    return [text for item in value if (text := _clean(item)) is not None]


def not_delivered_items(value: Any) -> tuple[NotDelivered, ...]:
    """Read ``not_delivered`` in both forms: older reports hold plain strings."""
    if not isinstance(value, list):
        return ()
    items: list[NotDelivered] = []
    for entry in value:
        if isinstance(entry, str):
            description, reason = _clean(entry), None
        elif isinstance(entry, Mapping):
            description = _clean(entry.get("description"))
            reason = _clean(entry.get("reason"))
        else:
            continue
        if description is not None:
            items.append(NotDelivered(description, reason))
    return tuple(items)


def normalise(body: Mapping[str, Any]) -> dict[str, Any]:
    """The internal shape of a final report, without ``issued_at``."""
    not_delivered: list[dict[str, str | None]] = []
    raw = body.get("not_delivered")
    for entry in raw if isinstance(raw, list) else []:
        if isinstance(entry, str):
            entry = {"description": entry}  # noqa: PLW2901 - normalised in place
        if not isinstance(entry, Mapping):
            continue
        description = _clean(entry.get("description"))
        reason = _clean(entry.get("reason"))
        if description is None:
            if reason is None:
                continue
            raise DomainValidationError(
                "Een regel onder Niet geleverd heeft een omschrijving nodig."
            )
        not_delivered.append({"description": description, "reason": reason})
    period = body.get("period")
    total_cost = body.get("total_cost")
    return {
        "agreed": _lines(body.get("agreed")),
        "delivered": _lines(body.get("delivered")),
        "not_delivered": not_delivered,
        "summary": _clean(body.get("summary")),
        "period": dict(period) if isinstance(period, Mapping) else None,
        "total_cost": dict(total_cost) if isinstance(total_cost, Mapping) else None,
    }


async def draft(session: AsyncSession, assignment_id: UUID) -> dict[str, Any]:
    """A report to start from, with the months that still have to be closed.

    The first report is prefilled with what was agreed; a revision starts
    from the last issued report. Period and total cost are always the
    server's own figures.
    """
    report = await assignment_report(session, assignment_id)
    assignment = report.view.row.assignment
    period = None
    if assignment.start_date is not None and assignment.end_date is not None:
        period = {
            "start_date": assignment.start_date.isoformat(),
            "end_date": assignment.end_date.isoformat(),
        }
    totals = report.view.totals
    total_cost = (
        {"amount_cents": totals.used_cents, "currency": "EUR"}
        if totals is not None
        else None
    )
    last = report.final_report
    if last is not None:
        text: dict[str, Any] = {
            "agreed": list(last.agreed),
            "delivered": list(last.delivered),
            "not_delivered": [
                {"description": item.description, "reason": item.reason}
                for item in last.not_delivered
            ],
            "summary": last.summary,
        }
    else:
        agreed = report.agreed
        text = {"agreed": [line.description for line in agreed.lines] if agreed else []}
    months = await open_months(session, assignment_id)
    return {
        **normalise({**text, "period": period, "total_cost": total_cost}),
        "open_months": [month.isoformat() for month in months],
    }


async def open_months(session: AsyncSession, assignment_id: UUID) -> tuple[date, ...]:
    """Months with inzet that are not closed or were reopened, today or not."""
    repo = AssignmentRepository(session)
    lines = await repo.budget_lines({assignment_id})
    allocations = await repo.allocations_on_lines([line.id for line in lines])
    closed = set(
        await session.scalars(
            select(MonthClose.month).where(
                MonthClose.assignment_id == assignment_id,
                MonthClose.reopened_at.is_(None),
            )
        )
    )
    with_inzet = months_with_inzet(to_calc_allocation(a) for a in allocations)
    return tuple(sorted(with_inzet - closed))


def message(assignment_uri: str, report: Mapping[str, Any]) -> dict[str, Any]:
    """The contract message of an issued report, in code names, without its ``id``."""
    body: dict[str, Any] = {
        "assignment_uri": assignment_uri,
        "agreed": list(report.get("agreed") or []),
        "delivered": list(report.get("delivered") or []),
        # The contract has no null for a reason: one without is left out.
        "not_delivered": [
            {"description": item.description}
            | ({"reason": item.reason} if item.reason else {})
            for item in not_delivered_items(report.get("not_delivered"))
        ],
        "issued_at": report["issued_at"],
    }
    for optional in ("period", "total_cost", "summary"):
        if report.get(optional) is not None:
            body[optional] = report[optional]
    return body


def identity(assignment_uri: str, report: Mapping[str, Any]) -> tuple[UUID, str]:
    """The id and hash of one issuing of a report.

    The hash covers the message as the client receives it, in contract terms
    and without its ``id``, so the client can compute it again from what came
    in. The id names this issuing; a later issuing is a new id.
    """
    digest = hash_of(canonical_json(terms.to_contract(message(assignment_uri, report))))
    return uuid5(NAMESPACE_URL, f"{assignment_uri}#{digest}"), digest


def months_text(months: tuple[date, ...]) -> str:
    """The months in words: ``februari 2026 en maart 2026``."""
    words = [f"{MONTH_NAMES[month.month - 1]} {month.year}" for month in months]
    return f"{', '.join(words[:-1])} en {words[-1]}" if words[1:] else words[0]
