"""Who may see and change the tasks of a case.

A task is data class A of its case: a reader who may see the case sees its
tasks, and nobody else does. Every answer here comes from the access model;
this module only remembers the answers for the length of one request.

- Read: whoever may read the basics of the assignment, or the vacancy
  without names.
- Edit (add a task, hand one over, change any task): whoever may edit the
  basics or the staffing of the assignment, or edit the vacancy.
- The person a task is for may always change its status.
- A task that asks for internal approval of a quote is readable by whoever
  may approve quotes, as the quote itself is.
- A task that asks for the decision on a received quote is readable by
  whoever reads that quote: a tekenbevoegde, or a mandate that reaches some
  amount (ADR 0063).
- A task of the instance itself is for whoever keeps the instance: who may
  manage it reads and changes it (ADR 0061).
- A task of a temporary sub-mandate that waits on approval is read by
  whoever reads the receiver's chains of mandate.
- A task of a purchase invoice is read by whoever reads the invoice (class
  B). Its steps keep the separation of duties: whoever recorded or paid the
  invoice is not the one to declare or approve, whoever declared or
  approved is not the one to pay.
- A task of running the organisation (``catalogue.substitutable``) that is
  for an absent person is also for his substitute, while the absence lasts.
  An advice or approval on a vacancy for an absent person is also for his
  manager then. Seeing it still asks the right to read its case.
"""

from __future__ import annotations

from dataclasses import dataclass
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from grip.access import Action, DataClass, Resource, ResourceKind, Subject
from grip.access.decider import Decider, decide
from grip.access.quote_approval import quote_resource
from grip.access.vacancies import vacancy_resource
from grip.core import clock
from grip.models.assignment import AssignmentRole, BudgetLine
from grip.models.person import Person
from grip.models.purchase_invoice import PurchaseInvoice
from grip.models.task import Task
from grip.models.vacancy import Vacancy, VacancyText
from grip.services.assignment_parts import PART_NEEDS, PART_OF_DESTINATION
from grip.tasks import catalogue
from grip.tasks.plan import Template, current_plan, plan_for

# What the page of a destination asks for, where that is more than reading
# the case. Each entry lists classes of which one is enough. A destination not
# here asks no more than the case itself (class A), except that the
# fulfilment of a vacancy asks the right to edit it.
DESTINATION_NEEDS: dict[str, tuple[DataClass, ...]] = {
    destination: PART_NEEDS[part] for destination, part in PART_OF_DESTINATION.items()
} | {
    # Delivering a period and recording an invoice work on amounts, which
    # only class B shows; with class C alone the closing part is for reading.
    "assignment.period": (DataClass.ASSIGNMENT_FINANCIAL,),
    "assignment.invoice": (DataClass.ASSIGNMENT_FINANCIAL,),
}
EDIT_DESTINATIONS = frozenset({"vacancy.fulfilment"})
# Pages about one quote, decided as the routes behind them decide.
QUOTE_DESTINATIONS = frozenset({"quote.approval", "received.quote"})


@dataclass(frozen=True)
class CaseRights:
    read: bool
    edit: bool


_NONE = CaseRights(read=False, edit=False)


def _template_of(task: Task) -> Template | None:
    if not task.template_key:
        return None
    return plan_for(task.plan_version).template(task.template_key) or (
        current_plan().template(task.template_key)
    )


def _template_now(task: Task, name: str) -> bool:
    """A property of the template in the plan of today: a task from an older
    plan is held to what the plan says now about who may decide."""
    template = current_plan().template(task.template_key or "")
    return bool(template is not None and getattr(template, name))


def separated(task: Task) -> bool:
    """Whether the step is one where someone else must decide."""
    template = _template_of(task)
    return bool(template is not None and template.separation) or _template_now(
        task, "separation"
    )


def invoice_refusal(
    task: Task, invoice: PurchaseInvoice | None, person_id: UUID | None
) -> str | None:
    """Why this person may not take the step of an invoice task, or None.

    Whoever recorded or paid the invoice declares and approves nothing on it;
    whoever declared or approved does not pay it.
    """
    from grip.services.purchase_invoices import separation_refusal

    if task.case_kind != "purchase_invoice" or invoice is None or not task.is_open:
        return None
    if task.closing_fact == "paid":
        return separation_refusal(invoice, person_id, paying=True)
    if separated(task):
        return separation_refusal(invoice, person_id)
    return None


def _asks_for_approval(task: Task) -> bool:
    return (
        task.subject_kind == "quote_approval"
        and task.is_open
        and task.subject_id is not None
        and task.assignment_id is not None
    )


def _asks_for_decision(task: Task) -> bool:
    return (
        task.subject_kind == "received_quote"
        and task.is_open
        and task.subject_id is not None
        and task.assignment_id is not None
    )


class TaskAccess:
    """The rights of one reader on the cases of the tasks at hand."""

    def __init__(self, db: AsyncSession, decider: Decider, subject: Subject) -> None:
        self._db = db
        self._decider = decider
        self.subject = subject
        self._assignments: dict[UUID, CaseRights] = {}
        self._vacancies: dict[UUID, CaseRights] = {}
        self._roles: dict[UUID, str] | None = None
        self._runs_vacancy: dict[UUID, bool] = {}
        self._instance: CaseRights | None = None
        self._invoices: dict[str, PurchaseInvoice | None] = {}
        self._invoice_rights: dict[str, CaseRights] = {}
        self._sub_mandate_rights: dict[str, CaseRights] = {}
        self._deciders: dict[str, frozenset[UUID] | None] = {}
        self._decides_received: bool | None = None
        self._substituted: dict[UUID, str] | None = None
        self._absent_reports: dict[UUID, str] | None = None
        self._roles_of: dict[UUID, dict[UUID, str]] = {}
        self._stands_in: dict[UUID, UUID | None] = {}

    async def _may(
        self, action: Action, resource: Resource, data_class: DataClass | None = None
    ) -> bool:
        decision = await decide(
            self._decider, self.subject, action, resource, data_class
        )
        return decision.allowed

    async def assignment(self, assignment_id: UUID) -> CaseRights:
        rights = self._assignments.get(assignment_id)
        if rights is None:
            resource = Resource.assignment(assignment_id)
            read = await self._may(Action.READ, resource, DataClass.ASSIGNMENT_BASIC)
            edit = read and (
                await self._may(Action.EDIT, resource, DataClass.ASSIGNMENT_BASIC)
                or await self._may(Action.EDIT, resource, DataClass.STAFFING)
            )
            rights = CaseRights(read=read, edit=edit)
            self._assignments[assignment_id] = rights
        return rights

    async def may_open(self, task: Task, destination: str | None) -> bool:
        """Whether the reader may open the page where the work of this task is
        done. Without a destination the task leads to its case."""
        rights = await self.of_task(task)
        if not rights.read:
            return False
        if destination in EDIT_DESTINATIONS:
            return rights.edit
        if destination in QUOTE_DESTINATIONS:
            return await self._may_open_quote(task, destination)
        needs = DESTINATION_NEEDS.get(destination or "")
        if needs is None or task.assignment_id is None:
            return True
        resource = Resource.assignment(task.assignment_id)
        for data_class in needs:
            if await self._may(Action.READ, resource, data_class):
                return True
        return False

    async def _may_open_quote(self, task: Task, destination: str | None) -> bool:
        from grip.models.quote import Quote
        from grip.services import quote_approval

        try:
            quote = await self._db.get(Quote, UUID(task.subject_id or ""))
        except ValueError:
            return False
        if quote is None:
            return False
        if destination == "received.quote":
            resource = Resource.quote(quote.id, quote.assignment_id)
            return await self._may(Action.READ, resource, DataClass.ASSIGNMENT_BASIC)
        # The page of an approval: the right to decide, and the reading of the
        # quote in full that the right brings once approval was asked.
        if not await self._may(
            Action.DECIDE_QUOTE_APPROVAL, Resource(ResourceKind.QUOTE)
        ):
            return False
        resource = quote_resource(
            quote.id,
            quote.assignment_id,
            approval_requested=await quote_approval.has_request(self._db, quote.id),
        )
        return await self._may(
            Action.READ, resource, DataClass.ASSIGNMENT_BASIC
        ) and await self._may(Action.READ, resource, DataClass.ASSIGNMENT_FINANCIAL)

    async def prime_vacancies(self, vacancy_ids: set[UUID]) -> None:
        """Decide for several vacancies with one query for their facts."""
        missing = vacancy_ids - self._vacancies.keys()
        if not missing:
            return
        vacancies = (
            await self._db.scalars(
                select(Vacancy)
                .where(Vacancy.id.in_(missing))
                .options(selectinload(Vacancy.decisions))
            )
        ).all()
        line_ids = {v.budget_line_id for v in vacancies} - {None}
        assignment_of: dict[UUID, UUID] = {}
        if line_ids:
            rows = await self._db.execute(
                select(BudgetLine.id, BudgetLine.assignment_id).where(
                    BudgetLine.id.in_(line_ids)
                )
            )
            assignment_of = {row[0]: row[1] for row in rows}
        from grip.services.vacancies import service as vacancy_service

        reviewers = await vacancy_service.text_reviewers(
            self._db, [v.id for v in vacancies]
        )
        for vacancy in vacancies:
            resource = vacancy_resource(
                vacancy.id,
                assignment_id=assignment_of.get(vacancy.budget_line_id)
                if vacancy.budget_line_id
                else None,
                named={d.kind: d.person_id for d in vacancy.decisions},
                text_reviewers=reviewers.get(vacancy.id, ()),
            )
            read = await self._may(Action.READ, resource, DataClass.STAFFING_COUNTS)
            edit = read and await self._may(Action.EDIT, resource)
            self._vacancies[vacancy.id] = CaseRights(read=read, edit=edit)
        for vacancy_id in missing - {v.id for v in vacancies}:
            self._vacancies[vacancy_id] = _NONE

    async def vacancy(self, vacancy_id: UUID) -> CaseRights:
        if vacancy_id not in self._vacancies:
            await self.prime_vacancies({vacancy_id})
        return self._vacancies[vacancy_id]

    async def instance(self) -> CaseRights:
        if self._instance is None:
            # Who keeps the instance: the same right as Beheer > Koppelingen.
            keeps = await self._may(Action.MANAGE_USERS, Resource.instance())
            self._instance = CaseRights(read=keeps, edit=keeps)
        return self._instance

    async def _invoice(self, task: Task) -> PurchaseInvoice | None:
        key = task.subject_id or ""
        if key not in self._invoices:
            try:
                invoice_id = UUID(key)
            except ValueError:
                self._invoices[key] = None
            else:
                self._invoices[key] = await self._db.get(PurchaseInvoice, invoice_id)
        return self._invoices[key]

    async def purchase_invoice(self, task: Task) -> CaseRights:
        """Whoever reads the invoice reads its tasks; nobody runs them as a
        case, so nobody changes another's."""
        from grip.access.purchase_invoices import invoice_resource
        from grip.services.purchase_invoice_overview import colleague_and_line

        key = task.subject_id or ""
        if key not in self._invoice_rights:
            invoice = await self._invoice(task)
            read = False
            if invoice is not None:
                colleague_id, line = await colleague_and_line(self._db, invoice)
                resource = invoice_resource(
                    invoice.id,
                    invoice.cost_item_id,
                    colleague_id=colleague_id,
                    line=line,
                    recorded_by_id=invoice.recorded_by_id,
                    paid_by_id=invoice.paid_by_id,
                    follow_up_person_id=invoice.follow_up_person_id,
                    status=invoice.status,
                )
                read = await self._may(
                    Action.READ, resource, DataClass.ASSIGNMENT_FINANCIAL
                )
            self._invoice_rights[key] = CaseRights(read=read, edit=False)
        return self._invoice_rights[key]

    async def case(
        self, case_kind: str, assignment_id: UUID | None, vacancy_id: UUID | None
    ) -> CaseRights:
        if case_kind == "instance":
            return await self.instance()
        if case_kind == "vacancy" and vacancy_id is not None:
            return await self.vacancy(vacancy_id)
        if assignment_id is not None:
            return await self.assignment(assignment_id)
        return _NONE

    async def sub_mandate(self, task: Task) -> CaseRights:
        """Whoever reads the receiver's chains reads the task; nobody changes
        it, it closes by the approval or the refusal."""
        key = task.subject_id or ""
        if key not in self._sub_mandate_rights:
            from grip.models.sub_mandate import SubMandate

            read = False
            try:
                row = await self._db.get(SubMandate, UUID(key))
            except ValueError:
                row = None
            if row is not None:
                read = await self._may(
                    Action.READ_PERSON_MANDATE,
                    Resource.person(row.receiver_id),
                    DataClass.STAFFING_ROSTER,
                )
            self._sub_mandate_rights[key] = CaseRights(read=read, edit=False)
        return self._sub_mandate_rights[key]

    async def of_task(self, task: Task) -> CaseRights:
        if task.case_kind == "purchase_invoice":
            return await self.purchase_invoice(task)
        if task.case_kind == "sub_mandate":
            return await self.sub_mandate(task)
        rights = await self.case(task.case_kind, task.assignment_id, task.vacancy_id)
        if rights.read:
            return rights
        if _asks_for_decision(task):
            # Whoever reads a received quote, to decide on it or to see why
            # not, sees the task that asks for that decision; nothing else of
            # the case.
            assert task.assignment_id is not None
            assert task.subject_id is not None
            try:
                resource = Resource.quote(UUID(task.subject_id), task.assignment_id)
            except ValueError:
                return rights
            read = await self._may(Action.READ, resource, DataClass.ASSIGNMENT_BASIC)
            return CaseRights(read=read, edit=False)
        if not _asks_for_approval(task):
            return rights
        # Whoever may approve quotes reads a quote for which approval was
        # asked, without any other relation to the assignment. The task that
        # asks for that approval is theirs to see; nothing else of the case is.
        assert task.assignment_id is not None
        assert task.subject_id is not None
        resource = quote_resource(
            UUID(task.subject_id), task.assignment_id, approval_requested=True
        )
        read = await self._may(Action.READ, resource, DataClass.ASSIGNMENT_BASIC)
        return CaseRights(read=read, edit=False)

    async def may_record_decision(
        self, vacancy: Vacancy, assignment_id: UUID | None, kind: str
    ) -> bool:
        """Whether the reader may record this advice or approval on the vacancy."""
        resource = vacancy_resource(
            vacancy.id,
            assignment_id=assignment_id,
            named={d.kind: d.person_id for d in vacancy.decisions},
            decision_kind=kind,
        )
        return await self._may(Action.RECORD_DECISION, resource)

    async def assignment_roles(self) -> dict[UUID, str]:
        """The assignments this person owns or manages, with the role."""
        if self._roles is None:
            self._roles = {}
            if self.subject.person_id is not None:
                self._roles = await self.assignment_roles_of(self.subject.person_id)
        return self._roles

    async def assignment_roles_of(self, person_id: UUID) -> dict[UUID, str]:
        """The assignments a person owns or manages, with the role."""
        if person_id not in self._roles_of:
            rows = await self._db.execute(
                select(AssignmentRole.assignment_id, AssignmentRole.role).where(
                    AssignmentRole.person_id == person_id
                )
            )
            self._roles_of[person_id] = {row[0]: row[1] for row in rows}
        return self._roles_of[person_id]

    async def substituted(self) -> dict[UUID, str]:
        """Whom the reader replaces today, by id, with their names."""
        if self._substituted is None:
            self._substituted = {}
            person_id = self.subject.person_id
            if person_id is not None:
                from grip.services import absences

                ids = await absences.substituted_by(self._db, person_id, clock.today())
                if ids:
                    rows = await self._db.execute(
                        select(Person.id, Person.name).where(Person.id.in_(ids))
                    )
                    self._substituted = {row[0]: row[1] for row in rows}
        return self._substituted

    async def absent_reports(self) -> dict[UUID, str]:
        """Who reports to the reader and is away today, by id, with names."""
        if self._absent_reports is None:
            self._absent_reports = {}
            person_id = self.subject.person_id
            if person_id is not None:
                from grip.services import absences

                away = await absences.away_on(self._db, clock.today())
                if away:
                    rows = await self._db.execute(
                        select(Person.id, Person.name).where(
                            Person.id.in_(away), Person.manager_id == person_id
                        )
                    )
                    self._absent_reports = {row[0]: row[1] for row in rows}
        return self._absent_reports

    async def absent_name(self, absent_id: UUID) -> str | None:
        """The name of someone away whose work the reader does today."""
        return (await self.substituted()).get(absent_id) or (
            await self.absent_reports()
        ).get(absent_id)

    async def may_take_over(self, task: Task) -> bool:
        """Whether the reader may do this step for the one whose move it is.

        Taking over never grants a right: the reader must already hold what
        the step itself asks for. And never a step whose point is that
        someone else decides (``separation`` in the plan): an approval, an
        advice, a review, the client's decision.
        """
        if self.subject.person_id is None or not task.is_open:
            return False
        if task.assignee_person_id == self.subject.person_id:
            return False
        if task.status == "waiting" or task.waiting_on:
            return False
        template = _template_of(task)
        if template is None:
            # A task someone made by hand: whoever runs the case.
            return (await self.of_task(task)).edit
        if template.separation or _template_now(task, "separation"):
            return False
        role = template.assignee
        if role in catalogue.FUNCTION_ROLES:
            return role in self.subject.functions
        if task.case_kind == "vacancy":
            # The work of the requester or a writer: who may edit the vacancy.
            return task.vacancy_id is not None and (
                (await self.vacancy(task.vacancy_id)).edit
            )
        if task.assignment_id is None:
            return False
        # The work of the owner, a manager or the maker of a quote: the same
        # right those actions ask for, editing the assignment itself. Being
        # allowed to staff it is not enough.
        resource = Resource.assignment(task.assignment_id)
        return await self._may(
            Action.READ, resource, DataClass.ASSIGNMENT_BASIC
        ) and await self._may(Action.EDIT, resource, DataClass.ASSIGNMENT_BASIC)

    async def prime_parts(self, vacancy_ids: set[UUID]) -> None:
        """Decide ``has_part_in`` for several vacancies with two queries."""
        person_id = self.subject.person_id
        missing = vacancy_ids - self._runs_vacancy.keys()
        if person_id is None or not missing:
            return
        requested = set(
            await self._db.scalars(
                select(Vacancy.id).where(
                    Vacancy.id.in_(missing), Vacancy.requester_id == person_id
                )
            )
        )
        wrote = set(
            await self._db.scalars(
                select(VacancyText.vacancy_id)
                .where(
                    VacancyText.vacancy_id.in_(missing),
                    VacancyText.created_by_id == person_id,
                )
                .distinct()
            )
        )
        for vacancy_id in missing:
            self._runs_vacancy[vacancy_id] = (
                vacancy_id in requested or vacancy_id in wrote
            )

    async def has_part_in(self, task: Task) -> bool:
        """Whether the reader runs the case of this task with others.

        Being allowed to change a vacancy is not the same as having a part
        in it: a beheerder may change every vacancy, and someone asked to
        review a text may read it. Its requester and whoever wrote one of
        its texts run it; anyone else looks on.
        """
        if task.case_kind != "vacancy":
            return (await self.of_task(task)).edit
        person_id = self.subject.person_id
        if person_id is None or task.vacancy_id is None:
            return False
        if task.vacancy_id not in self._runs_vacancy:
            requester = await self._db.scalar(
                select(Vacancy.requester_id).where(Vacancy.id == task.vacancy_id)
            )
            wrote = await self._db.scalar(
                select(VacancyText.id)
                .where(
                    VacancyText.vacancy_id == task.vacancy_id,
                    VacancyText.created_by_id == person_id,
                )
                .limit(1)
            )
            self._runs_vacancy[task.vacancy_id] = (
                requester == person_id or wrote is not None
            )
        return self._runs_vacancy[task.vacancy_id]

    async def decides_received_quotes(self) -> bool:
        """Whether the reader decides on received quotes at all."""
        if self._decides_received is None:
            self._decides_received = await self._may(
                Action.DECIDE_RECEIVED_QUOTES, Resource.instance()
            )
        return self._decides_received

    async def _received_quote_deciders(self, task: Task) -> frozenset[UUID] | None:
        """Who may accept the received quote of the task on a mandate today.

        None while no regulation decides: then the right tekenbevoegde does.
        """
        from grip.mandates import service as mandates
        from grip.models.quote import Quote

        key = task.subject_id or ""
        if key not in self._deciders:
            try:
                quote = await self._db.get(Quote, UUID(key))
            except ValueError:
                quote = None
            self._deciders[key] = (
                await mandates.quote_deciders(
                    self._db, quote.total_cents, clock.today()
                )
                if quote is not None
                else None
            )
        return self._deciders[key]

    async def is_for_reader(self, task: Task) -> bool:
        """Whether this task is the reader's to do: his own, or for someone
        he replaces today."""
        person_id = self.subject.person_id
        if person_id is None:
            return False
        if task.case_kind == "purchase_invoice" and invoice_refusal(
            task, await self._invoice(task), person_id
        ):
            return False
        if await self._is_own(task, person_id):
            return True
        return await self.stands_in_for(task) is not None

    async def stands_in_for(self, task: Task) -> UUID | None:
        """The absent person this task is for whom the reader replaces today,
        when the task is not the reader's own."""
        if task.id not in self._stands_in:
            found = None
            person_id = self.subject.person_id
            if (
                person_id is not None
                and catalogue.substitutable(task.case_kind, _template_of(task))
                and not await self._is_own(task, person_id)
            ):
                for absent_id in sorted(await self.substituted(), key=str):
                    if await self._is_for_absent(task, absent_id):
                        found = absent_id
                        break
            if (
                found is None
                and person_id is not None
                and catalogue.decides_vacancy(task.case_kind, _template_of(task))
                and task.assignee_person_id in await self.absent_reports()
            ):
                found = task.assignee_person_id
            self._stands_in[task.id] = found
        return self._stands_in[task.id]

    async def _is_for_absent(self, task: Task, absent_id: UUID) -> bool:
        """Whether the task is for this person by name, by a role he holds on
        the assignment, or by the mandate that decides a received quote."""
        if task.assignee_person_id is not None:
            return task.assignee_person_id == absent_id
        role = task.assignee_role
        if role == "tekenbevoegde" and task.subject_kind == "received_quote":
            deciders = await self._received_quote_deciders(task)
            return deciders is not None and absent_id in deciders
        if role in catalogue.ASSIGNMENT_ROLES and task.assignment_id is not None:
            held = (await self.assignment_roles_of(absent_id)).get(task.assignment_id)
            return held == "owner" if role == "owner" else held is not None
        return False

    async def _is_own(self, task: Task, person_id: UUID) -> bool:
        if task.assignee_person_id is not None:
            return task.assignee_person_id == person_id
        role = task.assignee_role
        if role == "tekenbevoegde" and task.subject_kind == "received_quote":
            # With a regulation in force the mandate decides (ADR 0063).
            deciders = await self._received_quote_deciders(task)
            if deciders is not None:
                return person_id in deciders
        if role == "planner" and task.assignment_id is not None:
            # Staffing is the planner's work, and also that of whoever may
            # staff this assignment: its owner or a manager does not wait
            # for a planner to do what she may do herself.
            if role in self.subject.functions:
                return True
            resource = Resource.assignment(task.assignment_id)
            return await self._may(
                Action.READ, resource, DataClass.ASSIGNMENT_BASIC
            ) and await self._may(Action.EDIT, resource, DataClass.STAFFING)
        if role in catalogue.FUNCTION_ROLES:
            if role not in self.subject.functions:
                return False
            # Internal approval is a second person's: not hers who made the
            # quote or asked for the approval, whatever right she holds.
            return not (
                task.subject_kind == "quote_approval"
                and person_id in await self._not_to_decide(task)
            )
        if role in catalogue.ASSIGNMENT_ROLES and task.assignment_id is not None:
            held = (await self.assignment_roles()).get(task.assignment_id)
            return held == "owner" if role == "owner" else held is not None
        return False

    async def _not_to_decide(self, task: Task) -> frozenset[UUID]:
        """Who may not decide on the approval this task asks for."""
        from grip.models.quote import Quote, QuoteApproval
        from grip.services import quote_approval

        try:
            approval_id = UUID(task.repeat_key)
        except ValueError:
            return frozenset()
        approval = await self._db.get(QuoteApproval, approval_id)
        quote = await self._db.get(Quote, approval.quote_id) if approval else None
        if approval is None or quote is None:
            return frozenset()
        return await quote_approval.second_person_excluded(self._db, approval, quote)
