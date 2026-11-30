"""Purchase invoices: recorded by the administration, then declared, approved
and paid by others (spec 2026-11-29-inkoopfacturen).

Each step writes the row, one fact in the chronicle, an audit row and a domain
event. Who may take a step is decided elsewhere; this module holds the domain
rules and the separation of duties. Supplier, number and reasons stay in the
row: a fact holds none of them.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date
from typing import Any
from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from grip.chronicle.effects import plain
from grip.chronicle.writer import record_without_rows
from grip.core import clock
from grip.core.audit import CREATE, UPDATE, record_audit
from grip.mandates import approval, substitution
from grip.mandates.approval import Authority
from grip.mandates.chain import named_link
from grip.models.person import Person
from grip.models.purchase_invoice import FOLLOW_UPS, OBLIGATION_KINDS, PurchaseInvoice
from grip.repositories.purchase_invoice import PurchaseInvoiceRepository
from grip.services import absences, costs, events, internal_judges
from grip.services.errors import DomainValidationError, NotFoundError
from grip.services.stored_documents import PURCHASE_INVOICE, store_document

NO_RESPONSIBLE = "Deze kostenpost heeft geen verantwoordelijke collega."
NOT_OWN_ITEM = "Een factuur kan alleen op een eigen kostenpost."
RECORDER_ON_APPROVAL_SIDE = (
    "Wie de factuur heeft opgevoerd of betaald zet, geeft er geen "
    "prestatieverklaring of akkoord op."
)
APPROVER_PAYS = (
    "Wie de prestatie verklaarde of akkoord gaf, zet de factuur niet op betaald."
)
NOT_AWAITING = "Deze factuur wacht niet meer op een besluit."
NOT_THE_COLLEAGUE = (
    "Alleen de verantwoordelijke collega of iemand met mandaat voor dit bedrag "
    "kan dit doen."
)
OVERRULE_HIGHER = (
    "Een afkeuring overrult alleen iemand die in de lijn hoger staat dan wie afkeurde."
)
INSUFFICIENT = "Je mandaat dekt dit bedrag niet."
JOINT_REQUIRED = "Dit bedrag vraagt een tweede handtekening; dat kan grip nog niet."
UNAVAILABLE = "Grip kan het mandaat nu niet vaststellen, dus er is geen akkoord."
FOLLOW_UP_INACTIVE = "De collega die de factuur oppakt is niet (meer) actief."
FOLLOW_UP_NO_ACCOUNT = (
    "{name} kan zonder account in grip de factuur niet oppakken. "
    "Kies een collega met een account."
)
FOLLOW_UP_CLIENT_SIDE = (
    "{name} heeft in grip alleen een recht namens een opdrachtgever en kan "
    "de factuur niet oppakken. Kies een collega."
)


@dataclass(frozen=True)
class UploadedDocument:
    content: bytes
    filename: str
    content_type: str


def separation_refusal(
    invoice: PurchaseInvoice, person_id: UUID | None, *, paying: bool = False
) -> str | None:
    """Why this person may not take the next step, or None.

    Whoever records or pays does not declare performance or approve; whoever
    declared performance or approved does not pay.
    """
    if person_id is None:
        return None
    if paying:
        if person_id in (invoice.performance_by_id, invoice.approved_by_id):
            return APPROVER_PAYS
        return None
    if person_id in (invoice.recorded_by_id, invoice.paid_by_id):
        return RECORDER_ON_APPROVAL_SIDE
    return None


def separated(invoice: PurchaseInvoice) -> tuple[UUID, ...]:
    """Who recorded or paid the invoice: nobody the line chooses to approve."""
    return tuple(
        person_id
        for person_id in (invoice.recorded_by_id, invoice.paid_by_id)
        if person_id is not None
    )


def _values(invoice: PurchaseInvoice) -> dict[str, Any]:
    """What a fact and an audit row say of the invoice: no typed text."""
    return {
        "cost_item_id": invoice.cost_item_id,
        "invoice_date": invoice.invoice_date,
        "amount_cents": invoice.amount_cents,
        "obligation_kind": invoice.obligation_kind,
        "status": invoice.status,
    }


def _fact(
    session: AsyncSession,
    name: str,
    invoice: PurchaseInvoice,
    actor: Person | None,
    extra: dict[str, Any] | None = None,
) -> None:
    record_without_rows(
        session,
        name,
        subject_id=invoice.id,
        assignment_id=None,
        fields={"id": invoice.id, **_values(invoice), **(extra or {})},
        actor=actor,
    )


def _audit(
    session: AsyncSession,
    invoice: PurchaseInvoice,
    actor: Person | None,
    *,
    action: str,
    old: dict[str, Any] | None = None,
) -> None:
    record_audit(
        session,
        actor=actor,
        action=action,
        entity="purchase_invoice",
        entity_id=invoice.id,
        old_value=plain(old) if old is not None else None,
        new_value=plain(_values(invoice)),
    )


def _payload(
    invoice: PurchaseInvoice, actor: Person | None, **extra: Any
) -> dict[str, Any]:
    return {
        "purchase_invoice_id": str(invoice.id),
        "cost_item_id": str(invoice.cost_item_id),
        "amount_cents": invoice.amount_cents,
        "actor_id": str(actor.id) if actor else None,
        **extra,
    }


def _required(value: str | None, message: str) -> str:
    text = (value or "").strip()
    if not text:
        raise DomainValidationError(message)
    return text


async def record(
    session: AsyncSession,
    *,
    cost_item_id: UUID,
    supplier: str,
    invoice_number: str,
    invoice_date: date,
    amount_cents: int,
    obligation_kind: str,
    document: UploadedDocument,
    actor: Person,
    replaces_id: UUID | None = None,
) -> PurchaseInvoice:
    item = await costs.get_cost_item(session, cost_item_id)
    if item.executor_organisation_id is not None:
        raise DomainValidationError(NOT_OWN_ITEM)
    if item.responsible_id is None:
        raise DomainValidationError(NO_RESPONSIBLE)
    if amount_cents <= 0:
        raise DomainValidationError("Het bedrag moet groter zijn dan nul.")
    supplier = _required(supplier, "Vul de leverancier in.")
    invoice_number = _required(invoice_number, "Vul het factuurnummer in.")
    if obligation_kind not in OBLIGATION_KINDS:
        raise DomainValidationError(f"Onbekende soort verplichting: {obligation_kind}")
    repository = PurchaseInvoiceRepository(session)
    old: PurchaseInvoice | None = None
    if replaces_id is not None:
        old = await repository.get(replaces_id)
        if old is None:
            raise NotFoundError("Factuur", replaces_id)
        if old.status != "rejected" or old.cost_item_id != cost_item_id:
            raise DomainValidationError(
                "Alleen een afgekeurde factuur op dezelfde kostenpost "
                "kan worden vervangen."
            )
    stored = await store_document(
        session,
        use=PURCHASE_INVOICE,
        content=document.content,
        filename=document.filename,
        content_type=document.content_type,
        actor=actor,
    )
    invoice = await repository.add(
        PurchaseInvoice(
            cost_item_id=cost_item_id,
            supplier=supplier,
            invoice_number=invoice_number,
            invoice_date=invoice_date,
            amount_cents=amount_cents,
            obligation_kind=obligation_kind,
            status="awaiting",
            recorded_by_id=actor.id,
            replaces_id=replaces_id,
        )
    )
    stored.owner_kind = PURCHASE_INVOICE.owner_kind
    stored.owner_id = invoice.id
    if old is not None:
        before = _values(old)
        old.status = "replaced"
        await session.flush()
        _fact(session, "inkoopfactuur_vervangen", old, actor)
        _audit(session, old, actor, action=UPDATE, old=before)
        await events.emit(
            session,
            events.PURCHASE_INVOICE_REPLACED,
            _payload(old, actor, replaced_by_id=str(invoice.id)),
        )
    _fact(
        session,
        "inkoopfactuur_opgevoerd",
        invoice,
        actor,
        {"recorded_by_id": actor.id, "replaces_id": replaces_id},
    )
    _audit(session, invoice, actor, action=CREATE)
    await events.emit(
        session,
        events.PURCHASE_INVOICE_RECORDED,
        _payload(
            invoice,
            actor,
            supplier=supplier,
            invoice_number=invoice_number,
            replaces_id=str(replaces_id) if replaces_id else None,
        ),
    )
    return invoice


async def request_approval(
    session: AsyncSession, invoice: PurchaseInvoice, *, actor: Person
) -> None:
    if invoice.status != "awaiting" or invoice.approved_by_id is not None:
        raise DomainValidationError("Voor deze factuur is geen akkoord meer nodig.")
    before = _values(invoice)
    invoice.approval_requested_at = clock.now()
    await session.flush()
    _fact(session, "akkoord_gevraagd", invoice, actor)
    _audit(session, invoice, actor, action=UPDATE, old=before)
    await events.emit(
        session, events.PURCHASE_INVOICE_APPROVAL_REQUESTED, _payload(invoice, actor)
    )


async def withdraw(
    session: AsyncSession, invoice: PurchaseInvoice, *, reason: str, actor: Person
) -> None:
    if invoice.status in ("paid", "withdrawn", "replaced"):
        raise DomainValidationError("Deze factuur kan niet meer worden ingetrokken.")
    reason = _required(reason, "Geef een reden voor het intrekken.")
    before = _values(invoice)
    was_approved = invoice.status == "approved"
    invoice.status = "withdrawn"
    invoice.withdrawn_by_id = actor.id
    invoice.withdrawn_at = clock.now()
    invoice.withdrawal_reason = reason
    await session.flush()
    if was_approved:
        await costs.drop_invoice_line_of(session, invoice.id, actor=actor)
    _fact(
        session,
        "inkoopfactuur_ingetrokken",
        invoice,
        actor,
        {"was_approved": was_approved, "withdrawn_by_id": actor.id},
    )
    _audit(session, invoice, actor, action=UPDATE, old=before)
    await events.emit(
        session,
        events.PURCHASE_INVOICE_WITHDRAWN,
        _payload(invoice, actor, reason=reason),
    )


async def mark_paid(
    session: AsyncSession, invoice: PurchaseInvoice, *, paid_on: date, actor: Person
) -> None:
    if invoice.status != "approved":
        raise DomainValidationError("Alleen een goedgekeurde factuur kan betaald zijn.")
    refusal = separation_refusal(invoice, actor.id, paying=True)
    if refusal:
        raise DomainValidationError(refusal)
    before = _values(invoice)
    invoice.status = "paid"
    invoice.paid_on = paid_on
    invoice.paid_by_id = actor.id
    await session.flush()
    _fact(
        session,
        "inkoopfactuur_betaald",
        invoice,
        actor,
        {"paid_on": paid_on, "paid_by_id": actor.id},
    )
    _audit(session, invoice, actor, action=UPDATE, old=before)
    await events.emit(
        session,
        events.PURCHASE_INVOICE_PAID,
        _payload(invoice, actor, paid_on=paid_on.isoformat()),
    )


async def _responsible_id(session: AsyncSession, invoice: PurchaseInvoice) -> UUID:
    item = await costs.get_cost_item(session, invoice.cost_item_id)
    if item.responsible_id is None:
        raise DomainValidationError(NO_RESPONSIBLE)
    return item.responsible_id


async def authority(
    session: AsyncSession, invoice: PurchaseInvoice, person_id: UUID, day: date
) -> Authority | None:
    """Whether this person may approve the invoice, and on what ground."""
    colleague_id = await responsible_id(session, invoice)
    if colleague_id is None:
        return None
    return await substitution.authority_for(
        session,
        person_id,
        approval.SPEND,
        invoice.amount_cents,
        invoice.obligation_kind,
        day,
        within=await approval.line_of(session, colleague_id),
        excluded=separated(invoice),
    )


async def _for_colleague(
    session: AsyncSession, invoice: PurchaseInvoice, person_id: UUID, day: date
) -> UUID | None:
    """For a step of the colleague without authority: None for the colleague
    himself, the absent colleague for his substitute, a refusal for anyone else."""
    colleague = await _responsible_id(session, invoice)
    if colleague == person_id:
        return None
    if colleague in await absences.substituted_by(session, person_id, day):
        return colleague
    raise DomainValidationError(NOT_THE_COLLEAGUE)


async def responsible_id(
    session: AsyncSession, invoice: PurchaseInvoice
) -> UUID | None:
    """The responsible colleague of the cost item, or None when it has none."""
    item = await costs.get_cost_item(session, invoice.cost_item_id)
    return item.responsible_id


async def derived_approver(
    session: AsyncSession, invoice: PurchaseInvoice, day: date
) -> approval.Approver:
    return await _derived_approver(session, invoice, day)


async def _derived_approver(
    session: AsyncSession, invoice: PurchaseInvoice, day: date
) -> approval.Approver:
    return await approval.approver_for(
        session,
        await _responsible_id(session, invoice),
        invoice.amount_cents,
        invoice.obligation_kind,
        day,
        excluded=separated(invoice),
    )


async def _refusal_reason(
    session: AsyncSession, invoice: PurchaseInvoice, day: date
) -> str:
    found = await _derived_approver(session, invoice, day)
    if found.reason == "unavailable":
        return UNAVAILABLE
    if found.reason == "joint_required":
        return JOINT_REQUIRED
    return INSUFFICIENT


async def _first_approver(
    session: AsyncSession, invoice: PurchaseInvoice, day: date
) -> None:
    if invoice.first_approver_id is None:
        invoice.first_approver_id = (
            await _derived_approver(session, invoice, day)
        ).person_id


def _proof(found: Authority) -> dict[str, Any]:
    outcome = found.outcome
    return {
        "chain": [named_link(link) for link in outcome.chain],
        "regulation": outcome.regulation_id,
        "regulation_version": outcome.version.isoformat() if outcome.version else None,
        "regulation_sha256": outcome.regulation_sha256,
        "engine_version": outcome.engine_version,
        "substitutes_for": found.substitutes_for,
        "basis": found.basis,
        "article": found.article,
    }


async def _complete(
    session: AsyncSession, invoice: PurchaseInvoice, actor: Person
) -> None:
    """With statement and approval both there, the invoice is approved."""
    if invoice.performance_by_id is None or invoice.approved_by_id is None:
        return
    invoice.status = "approved"
    await session.flush()
    await costs.add_invoice_line_from_invoice(
        session,
        invoice.cost_item_id,
        purchase_invoice_id=invoice.id,
        amount_cents=invoice.amount_cents,
        period=invoice.invoice_date,
        reference=invoice.invoice_number,
        actor=actor,
    )


def _set_approval(invoice: PurchaseInvoice, found: Authority, actor: Person) -> None:
    invoice.approved_by_id = actor.id
    invoice.approved_at = clock.now()
    invoice.approval_proof = plain(_proof(found))


def _substituting(absent_id: UUID | None) -> dict[str, Any]:
    return {"substitutes_for": absent_id} if absent_id is not None else {}


def _stood_in_for(found: Authority | None, stands_in: UUID | None) -> UUID | None:
    """The absent person this step was taken for, or None."""
    return found.substitutes_for if found is not None else stands_in


def rejected_in_place_of(invoice: PurchaseInvoice) -> UUID | None:
    """Whose place in the line the standing rejection took."""
    return invoice.rejected_for_id or invoice.rejected_by_id


def _set_performance(invoice: PurchaseInvoice, actor: Person) -> None:
    invoice.performance_by_id = actor.id
    invoice.performance_at = clock.now()


def _check_awaiting(invoice: PurchaseInvoice) -> None:
    if invoice.status != "awaiting":
        raise DomainValidationError(NOT_AWAITING)


def _check_separation(invoice: PurchaseInvoice, actor: Person) -> None:
    refusal = separation_refusal(invoice, actor.id)
    if refusal:
        raise DomainValidationError(refusal)


async def declare_performance(
    session: AsyncSession, invoice: PurchaseInvoice, *, actor: Person
) -> None:
    _check_awaiting(invoice)
    if invoice.performance_by_id is not None:
        raise DomainValidationError("De prestatie is al verklaard.")
    _check_separation(invoice, actor)
    day = clock.today()
    found = await authority(session, invoice, actor.id, day)
    stands_in = (
        await _for_colleague(session, invoice, actor.id, day) if found is None else None
    )
    before = _values(invoice)
    await _first_approver(session, invoice, day)
    _set_performance(invoice, actor)
    one_act = found is not None and invoice.approved_by_id is None
    if found is not None and one_act:
        _set_approval(invoice, found, actor)
    await _complete(session, invoice, actor)
    await session.flush()
    if found is not None and one_act:
        _fact(
            session,
            "inkoopfactuur_goedgekeurd",
            invoice,
            actor,
            {**_proof(found), "performance": True, "approved_by_id": actor.id},
        )
        event = events.PURCHASE_INVOICE_APPROVED
    else:
        _fact(
            session,
            "prestatie_verklaard",
            invoice,
            actor,
            {
                "performance_by_id": actor.id,
                **_substituting(_stood_in_for(found, stands_in)),
            },
        )
        event = events.PURCHASE_INVOICE_PERFORMANCE_DECLARED
    _audit(session, invoice, actor, action=UPDATE, old=before)
    await events.emit(session, event, _payload(invoice, actor, performance=True))


async def approve(
    session: AsyncSession, invoice: PurchaseInvoice, *, actor: Person
) -> None:
    _check_awaiting(invoice)
    if invoice.approved_by_id is not None:
        raise DomainValidationError("Deze factuur heeft al een akkoord.")
    _check_separation(invoice, actor)
    day = clock.today()
    found = await authority(session, invoice, actor.id, day)
    if found is None:
        raise DomainValidationError(await _refusal_reason(session, invoice, day))
    before = _values(invoice)
    await _first_approver(session, invoice, day)
    _set_approval(invoice, found, actor)
    await _complete(session, invoice, actor)
    await session.flush()
    _fact(
        session,
        "inkoopfactuur_goedgekeurd",
        invoice,
        actor,
        {**_proof(found), "performance": False, "approved_by_id": actor.id},
    )
    _audit(session, invoice, actor, action=UPDATE, old=before)
    await events.emit(
        session, events.PURCHASE_INVOICE_APPROVED, _payload(invoice, actor)
    )


async def follow_up_options(session: AsyncSession) -> list[tuple[UUID, str]]:
    """Who can pick up a rejected invoice: an active colleague with an account
    who is not in grip for a client-side right only."""
    return await internal_judges.judge_options(session)


async def _check_follow_up_person(session: AsyncSession, person_id: UUID) -> None:
    person = await session.get(Person, person_id)
    if person is None or not person.is_active:
        raise DomainValidationError(FOLLOW_UP_INACTIVE)
    if not person.email:
        raise DomainValidationError(FOLLOW_UP_NO_ACCOUNT.format(name=person.name))
    if person_id in await internal_judges.client_side_only(session, [person_id]):
        raise DomainValidationError(FOLLOW_UP_CLIENT_SIDE.format(name=person.name))


async def reject(
    session: AsyncSession,
    invoice: PurchaseInvoice,
    *,
    reason: str,
    follow_up: str,
    follow_up_person_id: UUID | None,
    actor: Person,
) -> None:
    _check_awaiting(invoice)
    _check_separation(invoice, actor)
    day = clock.today()
    found = await authority(session, invoice, actor.id, day)
    stands_in = (
        await _for_colleague(session, invoice, actor.id, day) if found is None else None
    )
    reason = _required(reason, "Geef een reden voor het afkeuren.")
    if follow_up not in FOLLOW_UPS:
        raise DomainValidationError("Kies hoe het verder gaat met de factuur.")
    if follow_up == "colleague":
        if follow_up_person_id is None:
            raise DomainValidationError("Kies de collega die het oppakt.")
        await _check_follow_up_person(session, follow_up_person_id)
    else:
        follow_up_person_id = None
    stood_in_for = _stood_in_for(found, stands_in)
    before = _values(invoice)
    invoice.status = "rejected"
    invoice.rejected_by_id = actor.id
    invoice.rejected_for_id = stood_in_for or actor.id
    invoice.rejected_at = clock.now()
    invoice.rejection_reason = reason
    invoice.follow_up = follow_up
    invoice.follow_up_person_id = follow_up_person_id
    await session.flush()
    _fact(
        session,
        "inkoopfactuur_afgekeurd",
        invoice,
        actor,
        {
            "rejected_by_id": actor.id,
            "follow_up": follow_up,
            "follow_up_person_id": follow_up_person_id,
            **_substituting(stood_in_for),
        },
    )
    _audit(session, invoice, actor, action=UPDATE, old=before)
    await events.emit(
        session,
        events.PURCHASE_INVOICE_REJECTED,
        _payload(invoice, actor, reason=reason, follow_up=follow_up),
    )


async def overrule(
    session: AsyncSession, invoice: PurchaseInvoice, *, argument: str, actor: Person
) -> None:
    if invoice.status != "rejected":
        raise DomainValidationError(
            "Alleen een afgekeurde factuur kan worden overruled."
        )
    day = clock.today()
    line = await approval.line_of(session, await _responsible_id(session, invoice))
    rejector = rejected_in_place_of(invoice)
    if rejector not in line or actor.id not in line[line.index(rejector) + 1 :]:
        raise DomainValidationError(OVERRULE_HIGHER)
    found = await authority(session, invoice, actor.id, day)
    if found is None:
        raise DomainValidationError(await _refusal_reason(session, invoice, day))
    _check_separation(invoice, actor)
    argument = _required(argument, "Geef een argumentatie voor het overrulen.")
    before = _values(invoice)
    await _first_approver(session, invoice, day)
    invoice.overruled_by_id = actor.id
    invoice.overruled_at = clock.now()
    invoice.overrule_reason = argument
    counted_performance = invoice.performance_by_id is None
    counted_approval = invoice.approved_by_id is None
    if counted_performance:
        _set_performance(invoice, actor)
    if counted_approval:
        _set_approval(invoice, found, actor)
    await _complete(session, invoice, actor)
    await session.flush()
    _fact(
        session,
        "afkeuring_overruled",
        invoice,
        actor,
        {
            **_proof(found),
            "overruled_by_id": actor.id,
            "performance": counted_performance,
            "approval": counted_approval,
        },
    )
    _audit(session, invoice, actor, action=UPDATE, old=before)
    await events.emit(
        session,
        events.PURCHASE_INVOICE_OVERRULED,
        _payload(invoice, actor, argument=argument),
    )


async def retract_rejection(
    session: AsyncSession, invoice: PurchaseInvoice, *, actor: Person
) -> None:
    if invoice.status != "rejected":
        raise DomainValidationError("Er is geen afkeuring om terug te nemen.")
    if actor.id not in (invoice.rejected_by_id, invoice.rejected_for_id):
        raise DomainValidationError(
            "Alleen wie afkeurde of voor wie werd afgekeurd, neemt de afkeuring terug."
        )
    _check_separation(invoice, actor)
    before = _values(invoice)
    invoice.status = "awaiting"
    invoice.rejected_by_id = None
    invoice.rejected_for_id = None
    invoice.rejected_at = None
    invoice.rejection_reason = None
    invoice.follow_up = None
    invoice.follow_up_person_id = None
    await session.flush()
    _fact(session, "afkeuring_teruggenomen", invoice, actor)
    _audit(session, invoice, actor, action=UPDATE, old=before)
    await events.emit(
        session, events.PURCHASE_INVOICE_REJECTION_RETRACTED, _payload(invoice, actor)
    )
