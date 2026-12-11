"""The catalogue a plan may draw from: subjects, facts, roles and anchors.

A plan arranges tasks around what is listed here and cannot invent anything.
A fact is a named statement about a case or about one subject of a case,
derived from domain data by ``grip.tasks.cases``; nobody sets a fact by hand
and ticking a task never changes one. See docs/taken.md for the meaning of
each name in Dutch.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from grip.tasks.plan import Template

# "instance": the instance itself, one case without a page of its own, for
# the work of keeping it (ADR 0061). "purchase_invoice": one invoice on a cost
# item, on its way to approval and payment. "sub_mandate": one temporary
# sub-mandate that waits on the approval of the giver's manager.
CASE_KINDS = ("assignment", "vacancy", "instance", "purchase_invoice", "sub_mandate")

# The subjects a template can be "for", per kind of case. "case" is the case
# as a whole; the others repeat a task per month, role or quote.
SUBJECTS: dict[str, frozenset[str]] = {
    "assignment": frozenset(
        {
            "case",
            "quote_round",
            "rejected_quote",
            "received_quote",
            "quote_approval",
            "sent_back_quote",
            "correction_month",
            # A difference to deliver on a billing period delivered before.
            "period_correction",
            "open_role",
            "month_to_close",
            "closed_month",
            "billing_period",
        }
    ),
    # text: a text the vacancy needs (the motivation, the vacancy text).
    # text_review: one person asked to judge the latest version of a text.
    "vacancy": frozenset({"case", "text", "text_review"}),
    # peer: another instance to which messages do not arrive.
    "instance": frozenset({"peer"}),
    # overrule_notice: a rejection was overruled, to be read.
    # lapsed_notice: the mandate of the first approver no longer covers the
    # invoice, to be read by the approver after him.
    "purchase_invoice": frozenset({"case", "overrule_notice", "lapsed_notice"}),
    "sub_mandate": frozenset({"case"}),
}

# Facts about the case as a whole.
CASE_FACTS: dict[str, frozenset[str]] = {
    "assignment": frozenset(
        {
            "external",
            "contractor",
            "client",
            "potential",
            "agreed",
            "started",
            "completed",
            "closed",
            "budget_has_line",
            "budget_has_personnel_line",
            "staffing_in_view",
            "may_close_months",
            "may_bill",
            "final_report_issued",
            "dossier_closed",
            # Ended, its dossier still open, and quiet for long enough that
            # closing it is proposed (ADR 0057).
            "dossier_due_for_closing",
            # Nothing but its dossier asks for work: the dossier is closed, or
            # the case ended with no other task of the plan left open.
            "at_rest",
            # For the course of a case: where it stands and how it ended.
            "approval_needed",
            "approval_given",
            "approval_asked",
            "verbally_agreed",
            "quote_received",
            "quote_answered",
            "accounted",
            "rejected",
            "cancelled",
            "declined",
            "not_proceeded",
            "no_approver",
        }
    ),
    "vacancy": frozenset(
        {
            "draft",
            "requested",
            "in_procedure",
            "hr_advice_given",
            "control_advice_given",
            "advices_given",
            "approval_given",
            "approved",
            "needs_opening",
            "opened",
            "ready_to_fill",
            "hire_recorded",
            "colleague_known_in_wies",
            "colleague_has_email",
            "publication_recorded",
            "request_form_in_use",
            "request_form_current",
            "request_form_signed",
            # For the course of a case: where it stands and how it ended.
            "request_prepared",
            "approval_passed",
            "filled",
            "rejected",
            "withdrawn",
        }
    ),
    "instance": frozenset(),
    "sub_mandate": frozenset(
        {
            # The giver's manager approved or refused it.
            "sub_mandate_decided",
            # The giver has a manager in grip today.
            "approver_known",
        }
    ),
    "purchase_invoice": frozenset(
        {
            "performance_declared",
            # The approval is given; the invoice is approved once the
            # performance is declared too.
            "approved",
            "paid",
            # A rejection stands, or stood and was dealt with; taking it back
            # clears it.
            "rejected",
            # The rejection was dealt with: overruled, or the invoice was
            # replaced or withdrawn.
            "rejection_handled",
            # Withdrawn or replaced.
            "closed",
            "approval_requested",
            # The approver is asked: the performance is declared, or the
            # administratie asked early and the approver is not the colleague,
            # whose statement is the approval.
            "approval_due",
            "approver_known",
            # Why grip knows no approver.
            "colleague_missing",
            "beyond_organisation",
            "joint_required",
            "engine_unavailable",
        }
    ),
}

# Facts about one subject, per subject kind.
SUBJECT_FACTS: dict[str, frozenset[str]] = {
    "case": frozenset(),
    "quote_round": frozenset(
        {
            "quote_issued",
            "quote_offered",
            "quote_accepted",
            # What happened to the quote before this round, for the course.
            "quote_rejected_before",
            "quote_sent_back",
            "quote_expired",
            # The quote still matches the budget and has not expired.
            "quote_fresh",
            "quote_outdated",
            # Nothing stands between the quote and the client any more.
            "quote_may_offer",
        }
    ),
    "rejected_quote": frozenset({"quote_superseded"}),
    "received_quote": frozenset({"quote_decided"}),
    "quote_approval": frozenset({"approval_decided"}),
    "sent_back_quote": frozenset({"quote_superseded"}),
    "correction_month": frozenset({"correction_delivered"}),
    "period_correction": frozenset({"correction_delivered"}),
    "open_role": frozenset({"role_staffed"}),
    "month_to_close": frozenset({"month_closed"}),
    "closed_month": frozenset({"billing_delivered", "invoice_recorded"}),
    # A month or a calendar quarter, as the assignment is billed.
    "billing_period": frozenset(
        {
            "period_ready",
            "period_delivered",
            "period_invoiced",
            # Something changed after the delivery: a difference to deliver.
            "period_correction_open",
        }
    ),
    "text": frozenset(
        {
            "text_due",
            "text_in_review",
            "text_returned",
            "text_settled",
            "text_moved_on",
            # For the course of a text.
            "text_written",
            "text_judged",
            # For the sentence of the writer's task: what the next move is.
            "text_agreed",
            "text_ready",
        }
    ),
    "text_review": frozenset({"verdict_given"}),
    "peer": frozenset(
        {
            # Every message to the peer arrived, or was set aside.
            "messages_arrive",
            # A message to it was refused for good: sending it again does
            # not help until the receiver changes something.
            "message_refused",
            # A message to it was tried for the whole window. Only a person
            # sends it again.
            "message_given_up",
        }
    ),
    "overrule_notice": frozenset(),
    "lapsed_notice": frozenset(),
}

# Dates a deadline can count from, per subject kind.
ANCHORS: dict[str, frozenset[str]] = {
    "case": frozenset({"requested_on"}),
    "quote_round": frozenset(),
    "rejected_quote": frozenset(),
    "received_quote": frozenset(),
    "quote_approval": frozenset({"approval_requested_on"}),
    "sent_back_quote": frozenset(),
    "correction_month": frozenset({"correction_arose_on"}),
    "period_correction": frozenset({"correction_arose_on"}),
    "open_role": frozenset({"needed_from"}),
    "month_to_close": frozenset({"month_end"}),
    "closed_month": frozenset({"closed_on", "delivered_on"}),
    "billing_period": frozenset({"ready_on", "delivered_on"}),
    "text": frozenset(),
    "text_review": frozenset({"offered_on"}),
    "peer": frozenset(),
    "overrule_notice": frozenset(),
    "lapsed_notice": frozenset(),
}

# Who a task can be for. A role is resolved when the task is read, except
# "requester" and "decision:<kind>", which name a person on a vacancy.
ASSIGNMENT_ROLES = frozenset({"owner", "manager"})
FUNCTION_ROLES = frozenset(
    {
        "planner",
        "beheerder",
        "tekenbevoegde",
        "aanvrager",
        "offertegoedkeurder",
        "administratie",
    }
)
# The person a subject names: who asked for approval of a quote. Without such
# a person the task is for the owner of the assignment.
# "writer": who wrote or offered a text of a vacancy; "reviewer": who was
# asked to judge it.
SUBJECT_PERSON_ROLES = frozenset({"maker", "writer", "reviewer"})
VACANCY_PERSON_ROLES = frozenset(
    {
        "requester",
        "decision:hr_advice",
        "decision:control_advice",
        "decision:approval",
    }
)
# The persons of an invoice: the responsible colleague of the cost item, the
# approver derived today, who follows up a rejection, and who rejected it.
# Without such a person the task is for the administratie.
INVOICE_PERSON_ROLES = frozenset(
    {"invoice:colleague", "invoice:approver", "invoice:follow_up", "invoice:rejector"}
)
# The giver's manager, who approves a temporary sub-mandate.
SUB_MANDATE_PERSON_ROLES = frozenset({"sub_mandate:approver"})
# Roles that name a person of the case (``CaseSnapshot.people``).
CASE_PERSON_ROLES = (
    VACANCY_PERSON_ROLES | INVOICE_PERSON_ROLES | SUB_MANDATE_PERSON_ROLES
)
ASSIGNEES: dict[str, frozenset[str]] = {
    "assignment": ASSIGNMENT_ROLES | FUNCTION_ROLES | SUBJECT_PERSON_ROLES,
    "vacancy": ASSIGNMENT_ROLES
    | FUNCTION_ROLES
    | VACANCY_PERSON_ROLES
    | frozenset({"writer", "reviewer"}),
    "instance": frozenset({"beheerder"}),
    "purchase_invoice": INVOICE_PERSON_ROLES | frozenset({"administratie"}),
    "sub_mandate": SUB_MANDATE_PERSON_ROLES,
}

ROLE_LABELS: dict[str, str] = {
    "owner": "Eigenaar van de opdracht",
    "manager": "Eigenaar of manager van de opdracht",
    "planner": "Planner",
    "beheerder": "Beheerder",
    "tekenbevoegde": "Tekenbevoegde",
    "aanvrager": "Aanvrager",
    "offertegoedkeurder": "Interne goedkeurder van offertes",
    "administratie": "Administratie",
}

STATUS_LABELS: dict[str, str] = {
    "todo": "Te doen",
    "doing": "Bezig",
    "waiting": "Wacht op een ander",
    "done": "Klaar",
    "obsolete": "Vervallen",
}

FACT_LABELS: dict[str, str] = {
    "not_proceeded": "afgesloten zonder dat er een opdracht van kwam",
    "no_approver": "niemand heeft het recht om offertes intern goed te keuren",
    "declined": "de opdrachtgever heeft de offerte afgewezen",
    "budget_has_line": "de begroting heeft een regel",
    "quote_issued": "de offerte is uitgegeven",
    "quote_offered": "de offerte is aangeboden",
    "quote_accepted": "de opdrachtgever heeft akkoord gegeven",
    "quote_superseded": "er is een nieuwe offerte uitgegeven",
    "quote_decided": "er is akkoord gegeven of afgewezen",
    "approval_decided": "de offerte is goedgekeurd of teruggestuurd",
    "quote_fresh": "er is een offerte die geldt en bij de begroting past",
    "approval_asked": "interne goedkeuring is gevraagd",
    "approval_passed": "het akkoord is gegeven",
    "filled": "de vacature is vervuld",
    "correction_delivered": "de naverrekening is aangeleverd",
    "period_correction_open": "er is een naverrekening aan te leveren",
    "role_staffed": "de rol is ingevuld",
    "started": "de opdracht is in uitvoering",
    "month_closed": "de maand is afgesloten",
    "final_report_issued": "het eindrapport is uitgegeven",
    "dossier_closed": "het dossier is gesloten",
    "billing_delivered": "de factuurgegevens zijn aangeleverd",
    "invoice_recorded": "de factuur is vastgelegd",
    "period_delivered": "de periode is aangeleverd",
    "period_invoiced": "de factuur over de periode is vastgelegd",
    "requested": "de aanvraag is ingediend",
    "hr_advice_given": "het advies van HR is vastgelegd",
    "control_advice_given": "het advies van concern control is vastgelegd",
    "approval_given": "het akkoord is vastgelegd",
    "opened": "de vacature is opengesteld",
    "hire_recorded": "de aanname is vastgelegd",
    "colleague_known_in_wies": "de collega is bekend in Wies",
    "colleague_has_email": "de collega heeft een e-mailadres",
    "text_settled": "de tekst is vastgesteld",
    "verdict_given": "het oordeel is gegeven",
    "text_moved_on": "er is een nieuwe versie of de tekst is vastgesteld",
    "publication_recorded": "de link naar de gepubliceerde vacature is vastgelegd",
    "request_form_current": "het aanvraagformulier is gemaakt en klopt met de vacature",
    "request_form_signed": "het getekende formulier is vastgelegd",
    "messages_arrive": "de berichten aan de koppeling komen aan",
    "performance_declared": "de prestatie is verklaard",
    "approved": "er is akkoord gegeven",
    "paid": "de factuur is betaald",
    "rejection_handled": "de afkeuring is afgehandeld",
    "approver_known": "er is een goedkeurder",
    "sub_mandate_decided": "het ondermandaat is goedgekeurd of geweigerd",
}


# The work of running the organisation that goes to the substitute of an
# absent person: every step of a purchase invoice, these subjects of an
# assignment, and an advice or approval on a vacancy. Anything else, such as
# reviewing a text or staffing a role, stays with the absent.
SUBSTITUTE_SUBJECTS = frozenset(
    {
        "received_quote",
        "month_to_close",
        "closed_month",
        "billing_period",
        "period_correction",
    }
)


def substitutable(case_kind: str, template: Template | None) -> bool:
    """Whether a task of this template goes to the substitute of the absent
    person it is for."""
    if template is None:
        return False
    if case_kind == "purchase_invoice":
        return True
    if case_kind == "assignment":
        return template.subject in SUBSTITUTE_SUBJECTS
    if case_kind == "vacancy":
        return decides_vacancy(case_kind, template)
    return False


def decides_vacancy(case_kind: str, template: Template | None) -> bool:
    """Whether a task of this template asks an advice or approval on a vacancy:
    during an absence it also goes to the manager of the absent."""
    return (
        case_kind == "vacancy"
        and template is not None
        and template.assignee.startswith("decision:")
    )


def facts_for(case_kind: str, subject: str) -> frozenset[str]:
    """Every fact a template for this subject may name."""
    return CASE_FACTS[case_kind] | SUBJECT_FACTS[subject]
