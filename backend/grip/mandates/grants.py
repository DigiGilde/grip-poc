"""Giving and withdrawing a sub-mandate, and the chains of a person as a view.

`decide` says who may; this module checks what: the receiver holds the
function, the part is one the decree knows, and the engine allows the new
chain. Every engine failure here is `insight.Unavailable`, never a grant.
"""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass
from datetime import date
from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from grip.core import clock
from grip.mandates import chain, insight, service, sub_mandates
from grip.mandates.chain import Link, normalised
from grip.mandates.sub_mandates import Consent
from grip.models.person import Person
from grip.models.sub_mandate import SubMandate
from grip.repositories.sub_mandate import SubMandateRepository
from grip.services import function_titles
from grip.services.errors import DomainError, DomainValidationError, NotFoundError

NOT_IN_DECREE = "Dit ondermandaat past niet in het besluit."
CONSENT_NOW = (
    "Vul de datum en het kenmerk van de instemming in. Alleen bij een tijdelijk "
    "ondermandaat dat de leidinggevende van de gever goedkeurt, kan de "
    "instemming met die goedkeuring komen."
)
CONSENT_ELSEWHERE = (
    "Dit ondermandaat vraagt instemming van de {function}, en die functie heb "
    "jij vandaag niet. De gever legt de instemming zelf vast bij een nieuw "
    "ondermandaat, of trekt dit ondermandaat in."
)


class AlreadyWithdrawnError(DomainError):
    http_status = 409

    def __init__(self) -> None:
        super().__init__("Dit ondermandaat is al ingetrokken.")


class DuplicateGrantError(DomainError):
    http_status = 409

    def __init__(self) -> None:
        super().__init__("Dit ondermandaat bestaat al.")


async def chain_members(
    session: AsyncSession, person_id: UUID, day: date
) -> tuple[tuple[UUID, ...], ...]:
    """The persons in each chain of the person, from position 0 down; empty
    when the chains cannot be read."""
    try:
        found = await chain.chains_of(session, person_id, day)
    except service._UNAVAILABLE:
        return ()
    return tuple(tuple(link.person_id for link in links) for links in found)


async def passes_on(session: AsyncSession, person_id: UUID, day: date) -> bool | None:
    """Whether one of the person's chains, allowed by the regulation, lets him
    pass his mandate on. None when the engine cannot say."""
    try:
        for links in await chain.chains_of(session, person_id, day):
            if not links[-1].may_pass_on:
                continue
            judged = await service.judge(
                session, links, service.ACCEPT_QUOTE, 1, service.OTHER_KIND, day
            )
            if judged.chain_allowed:
                return True
    except service._UNAVAILABLE:
        return None
    return False


async def _in_the_decree(laws: service.LawsInForce, part: str, day: date) -> bool:
    """Whether the decree's annex names the part."""
    evaluation = await service._ask(
        laws,
        ["maximumbedragen_bijlage"],
        {
            "handeling": service.ACCEPT_QUOTE,
            "organisatieonderdeel": normalised(part),
            "functie": "",
        },
        day,
    )
    rows = evaluation.outputs["maximumbedragen_bijlage"]
    if not isinstance(rows, list):
        raise ValueError("maximumbedragen_bijlage is not a list")  # noqa: TRY004 - bad content, caught as ValueError
    return any(
        isinstance(row, Mapping)
        and normalised(str(row.get("organisatieonderdeel", ""))) == normalised(part)
        for row in rows
    )


async def _fits_the_decree(
    session: AsyncSession,
    *,
    giver: Person,
    giver_key: str,
    receiver: Person,
    receiver_key: str,
    part: str,
    maximum_cents: int | None,
    may_pass_on: bool,
    consent_recorded: bool,
    day: date,
) -> None:
    """Raise `DomainValidationError` unless one of the giver's chains on the
    day, with the new link under it, is allowed by the engine."""
    article = None
    for given in await chain.chains_of(session, giver.id, day):
        if given[-1].function_title != giver_key:
            continue
        links = (
            *given,
            Link(
                position=len(given),
                person_id=receiver.id,
                function_title=receiver_key,
                organisation_part=part,
                maximum_cents=maximum_cents,
                may_pass_on=may_pass_on,
                direct_report=receiver.manager_id == giver.id,
                consent_recorded=consent_recorded,
                sub_mandate_id=None,
                since=day,
            ),
        )
        judged = await service.judge(
            session, links, service.ACCEPT_QUOTE, 1, service.OTHER_KIND, day
        )
        if judged.chain_allowed:
            return
        article = article or insight.article_of(judged.receipt, "keten_toegestaan")
    raise DomainValidationError(
        f"{NOT_IN_DECREE} Zie artikel {article}." if article else NOT_IN_DECREE
    )


def _required(value: str, message: str) -> str:
    key = normalised(value)
    if not key:
        raise DomainValidationError(message)
    return key


async def grant(
    session: AsyncSession,
    *,
    giver_id: UUID,
    giver_function: str,
    receiver_id: UUID,
    receiver_function: str,
    organisation_part: str | None,
    maximum_cents: int | None,
    may_pass_on: bool,
    effective_from: date,
    decision_reference: str,
    consent: Consent | None,
    recorded_by: Person | None,
    effective_until: date | None = None,
) -> SubMandate:
    """Record a sub-mandate when the new chain fits the decree.

    The part is the instance's, unless another is named that the decree's
    annex knows; the engine then says whether the giver's chain reaches it.
    Raises `DomainValidationError` for what does not fit, `insight.Unavailable`
    when the engine cannot answer.
    """
    receiver = await session.get(Person, receiver_id)
    if receiver is None:
        raise NotFoundError("Persoon", receiver_id)
    giver = await session.get(Person, giver_id)
    if giver is None:
        raise DomainValidationError("Kies een gever die in deze organisatie werkt.")
    if giver.id == receiver.id:
        raise DomainValidationError("Een ondermandaat geef je aan een ander.")
    if not receiver.is_active:
        raise DomainValidationError("Deze persoon werkt hier niet meer.")
    giver_key = _required(giver_function, "Vul de functie van de gever in.")
    receiver_key = _required(receiver_function, "Vul de functie van de ontvanger in.")
    if effective_until is not None and effective_until < effective_from:
        raise DomainValidationError(
            "De einddatum van een ondermandaat mag niet vóór de ingangsdatum liggen."
        )
    reference = decision_reference.strip()
    if not reference:
        raise DomainValidationError("Vul het kenmerk van het besluit in.")
    if consent is not None:
        consent = Consent(
            function=_required(consent.function, "Vul de functie in die instemde."),
            on=consent.on,
            reference=(consent.reference or "").strip() or None,
        )
        if consent.on is None and consent.reference is None:
            # The giver names who must consent; the approval of his manager,
            # when that manager holds the function, records it.
            if not sub_mandates.needs_approval(giver, effective_until):
                raise DomainValidationError(CONSENT_NOW)
        elif consent.on is None:
            raise DomainValidationError("Vul de datum van de instemming in.")
        elif consent.reference is None:
            raise DomainValidationError("Vul het kenmerk van de instemming in.")
    held = await function_titles.held_on(session, receiver.id, effective_from)
    if held is None or normalised(held.title) != receiver_key:
        raise DomainValidationError(
            "De ontvanger heeft op de ingangsdatum niet de functie die het "
            "ondermandaat noemt."
        )
    own = await service.organisation_part(session)
    if not own:
        raise DomainValidationError(
            "Het platform heeft het organisatieonderdeel van deze organisatie nog "
            "niet ingericht."
        )
    named = " ".join((organisation_part or "").split())
    part = own if normalised(named) in ("", normalised(own)) else named
    for row in await SubMandateRepository(session).between(giver.id, receiver.id):
        if (
            row.refused_at is None
            and normalised(row.giver_function) == giver_key
            and normalised(row.receiver_function) == receiver_key
            and normalised(row.organisation_part) == normalised(part)
            and (row.withdrawn_on is None or row.withdrawn_on > effective_from)
            and (row.effective_until is None or row.effective_until >= effective_from)
        ):
            raise DuplicateGrantError
    try:
        laws = await service.laws_in_force(session, effective_from)
        if laws is None:
            raise DomainValidationError(
                "Op de ingangsdatum geldt geen vastgestelde mandaatregeling."
            )
        if part != own and not await _in_the_decree(laws, part, effective_from):
            raise DomainValidationError(
                "Dit organisatieonderdeel staat niet in het besluit."
            )
        await _fits_the_decree(
            session,
            giver=giver,
            giver_key=giver_key,
            receiver=receiver,
            receiver_key=receiver_key,
            part=part,
            maximum_cents=maximum_cents,
            may_pass_on=may_pass_on,
            consent_recorded=consent is not None,
            day=effective_from,
        )
    except service._UNAVAILABLE as exc:
        raise insight.Unavailable from exc
    return await sub_mandates.record_grant(
        session,
        giver=giver,
        giver_function=giver_key,
        receiver=receiver,
        receiver_function=receiver_key,
        organisation_part=part,
        maximum_cents=maximum_cents,
        may_pass_on=may_pass_on,
        effective_from=effective_from,
        decision_reference=reference,
        consent=consent,
        recorded_by=recorded_by,
        effective_until=effective_until,
    )


async def rows_of(
    session: AsyncSession, sub_mandate_ids: set[UUID]
) -> list[SubMandate]:
    repo = SubMandateRepository(session)
    return [
        row
        for row in [
            await repo.get(row_id) for row_id in sorted(sub_mandate_ids, key=str)
        ]
        if row is not None
    ]


async def get(session: AsyncSession, sub_mandate_id: UUID) -> SubMandate:
    row = await SubMandateRepository(session).get(sub_mandate_id)
    if row is None:
        raise NotFoundError("Ondermandaat", sub_mandate_id)
    return row


async def withdraw(
    session: AsyncSession, row: SubMandate, *, on: date, by: Person | None
) -> SubMandate:
    """The sub-mandate no longer counts from ``on``; once only."""
    if row.withdrawn_on is not None:
        raise AlreadyWithdrawnError
    if on < clock.today():
        raise DomainValidationError("Een ondermandaat trek je in per vandaag of later.")
    if on < row.effective_from:
        raise DomainValidationError(
            "Een ondermandaat kan niet worden ingetrokken vóór de ingangsdatum."
        )
    return await sub_mandates.record_withdrawal(session, row, on=on, by=by)


class NotAwaitingApprovalError(DomainError):
    http_status = 409

    def __init__(self) -> None:
        super().__init__("Dit ondermandaat wacht niet op goedkeuring.")


async def approve_temporary(
    session: AsyncSession, row: SubMandate, *, by: Person | None
) -> SubMandate:
    """The giver's manager approves a temporary sub-mandate that waits on it.

    When the giver named a consenting function without a consent, the
    approval is that consent if the approver holds the function today;
    otherwise it is refused, unless the engine needs no consent. The chain is
    judged again first, on the day it goes in or today if that is later.
    Raises `DomainValidationError` when it no longer fits the decree,
    `insight.Unavailable` when the engine cannot answer.
    """
    if not sub_mandates.is_pending(row):
        raise NotAwaitingApprovalError
    giver = await session.get(Person, row.giver_id)
    receiver = await session.get(Person, row.receiver_id)
    if giver is None or receiver is None:
        raise NotFoundError("Ondermandaat", row.id)
    today = clock.today()
    awaited = sub_mandates.consent_awaited(row)
    fills = False
    if awaited:
        held = await function_titles.held_on(session, by.id, today) if by else None
        fills = held is not None and normalised(held.title) == normalised(
            row.consent_function or ""
        )

    async def fits(consent_recorded: bool) -> None:
        await _fits_the_decree(
            session,
            giver=giver,
            giver_key=normalised(row.giver_function),
            receiver=receiver,
            receiver_key=normalised(row.receiver_function),
            part=row.organisation_part,
            maximum_cents=row.maximum_cents,
            may_pass_on=row.may_pass_on,
            consent_recorded=consent_recorded,
            day=max(row.effective_from, today),
        )

    try:
        if awaited and not fills:
            # The approver cannot give the consent: approve only when the
            # engine does not ask for it; say whose it is when it does.
            try:
                await fits(False)
            except DomainValidationError:
                await fits(True)
                raise DomainValidationError(
                    CONSENT_ELSEWHERE.format(function=row.consent_function)
                ) from None
        else:
            await fits(row.consent_function is not None)
    except service._UNAVAILABLE as exc:
        raise insight.Unavailable from exc
    return await sub_mandates.record_approval(
        session, row, by=by, consent_on=today if fills else None
    )


async def refuse_temporary(
    session: AsyncSession, row: SubMandate, *, reason: str, by: Person | None
) -> SubMandate:
    """The giver's manager refuses a temporary sub-mandate that waits on it."""
    if not sub_mandates.is_pending(row):
        raise NotAwaitingApprovalError
    text = reason.strip()
    if not text:
        raise DomainValidationError("Vul in waarom je het ondermandaat weigert.")
    return await sub_mandates.record_refusal(session, row, reason=text, by=by)


@dataclass(frozen=True)
class LinkView:
    link: Link
    person_name: str
    # The most the chain reaches down to this link; None is no maximum.
    maximum_cents: int | None


@dataclass(frozen=True)
class ChainView:
    links: tuple[LinkView, ...]
    # None is no maximum.
    maximum_cents: int | None


async def person_mandate(
    session: AsyncSession, person_id: UUID, day: date
) -> list[ChainView]:
    """The person's chains on the day with what each link reaches.

    Raises `insight.Unavailable` when the engine cannot answer.
    """
    views = []
    try:
        for links in await chain.chains_of(session, person_id, day):
            shown = []
            for end, link in enumerate(links, start=1):
                judged = await service.judge(
                    session,
                    links[:end],
                    service.ACCEPT_QUOTE,
                    1,
                    service.OTHER_KIND,
                    day,
                )
                person = await session.get(Person, link.person_id)
                shown.append(
                    LinkView(
                        link=link,
                        person_name=person.name if person is not None else "",
                        maximum_cents=judged.maximum_cents,
                    )
                )
            views.append(ChainView(tuple(shown), shown[-1].maximum_cents))
    except service._UNAVAILABLE as exc:
        raise insight.Unavailable from exc
    return views


@dataclass(frozen=True)
class OutsideChain:
    row: SubMandate
    giver_name: str
    # True when it goes in after the day; else no chain runs through it.
    upcoming: bool


async def outside_chains(
    session: AsyncSession, person_id: UUID, day: date, views: list[ChainView]
) -> list[OutsideChain]:
    """The person's sub-mandates, not withdrawn, that none of the chains on
    the day runs through: one that goes in later, or one whose chain broke."""
    in_chain = {shown.link.sub_mandate_id for view in views for shown in view.links}
    found = []
    repo = SubMandateRepository(session)
    for row in await repo.not_withdrawn_for_receiver(person_id):
        if row.id in in_chain or (
            row.effective_until is not None and row.effective_until < day
        ):
            continue
        giver = await session.get(Person, row.giver_id)
        found.append(
            OutsideChain(
                row=row,
                giver_name=giver.name if giver is not None else "",
                upcoming=row.effective_from > day,
            )
        )
    return found
