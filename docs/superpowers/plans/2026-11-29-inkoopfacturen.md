# Inkoopfacturen langs de keten (stap 2) Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** De administratie voert een inkoopfactuur op een kostenpost op; de verantwoordelijke collega verklaart de prestatie, de laagste in zijn lijn met dekkend mandaat geeft akkoord, en een goedgekeurde factuur wordt het werkelijke bedrag. Bij afwezigheid nemen een vervanger, een tijdelijk ondermandaat en de vervanging uit het besluit het over.

**Architecture:** Een factuur is een gewone tabel `purchase_invoice` met een feit in de kroniek per handeling, zonder leesmodel in de zin van `establish` (het patroon van `sub_mandate`: `record_without_rows`, onderwerp de factuur, geen opdracht). De goedkeurder wordt bij het lezen afgeleid in `grip.mandates.approval` met `mandates.service.covers(act="uitgave_doen")`. Taken komen uit een nieuwe soort zaak `purchase_invoice` in `grip.tasks`. Afwezigheid is een tabel `absence` met feiten; de vervanging uit het besluit is een nieuwe uitvoer `vervangende_functies` van de regelingen.

**Tech Stack:** Python 3 / FastAPI / SQLAlchemy / Alembic, React + `@nldd/design-system`, RegelRecht `evaluate` en BDD-scenario's (`just regels-scenarios`).

**Spec:** `docs/superpowers/specs/2026-11-29-inkoopfacturen-design.md` (richting: ADR 0065, punt 6).

## Global Constraints

- Volg `AGENTS.md`: route, service, repository; elke toegang via `decide`; elk veld één gegevensklasse met een lektest op API-niveau; elke route een autorisatie-afhankelijkheid; geld in hele centen; rekenregels alleen in `grip.calc`.
- Code en commentaar in het Engels, UI-teksten en commits in het Nederlands. Geen em dash of en dash, nergens. `trash`, nooit `rm`. Geen namen van echte personen, geen lokale paden, geen AI-vermelding in commits.
- Grip keurt nooit automatisch goed. Fail closed: kan de engine niet antwoorden, dan geen akkoord en de taak zegt waarom.
- Handeling voor het mandaat: `uitgave_doen`. Soort verplichting: `ict` of `overig` (`OTHER_KIND = "overig"`).
- Feitnamen (letterlijk, nooit hernoemen zodra ze bestaan): `inkoopfactuur_opgevoerd`, `prestatie_verklaard`, `inkoopfactuur_goedgekeurd`, `inkoopfactuur_afgekeurd`, `afkeuring_overruled`, `akkoord_gevraagd`, `inkoopfactuur_vervangen`, `inkoopfactuur_betaald`, `inkoopfactuur_ingetrokken`, `afkeuring_teruggenomen`, `afwezigheid_vastgelegd`, `afwezigheid_gewijzigd`. Een feit bevat geen leverancier, factuurnummer, reden of argumentatie: die staan alleen in de rij.
- Functiescheiding: wie een factuur opvoert of betaald zet, verklaart geen prestatie en geeft geen akkoord op dezelfde factuur; wie prestatie verklaarde of akkoord gaf, zet haar niet betaald.
- Nieuwe functie: id `administratie`, label `Administratie`, toegekend door de beheerder (zoals elke functie behalve HR).
- Migraties vanaf `0057`, eerste `down_revision = "0055_peer_owner_agency"` (de huidige kop). ADR 0067.
- Bedragen van facturen zijn gegevensklasse B (`DataClass.ASSIGNMENT_FINANCIAL`), zoals de rest van de kostenpost.
- Taken die naar een vervanger gaan (en alleen die): alle taken van soort zaak `purchase_invoice`; onderwerp `received_quote`, `month_to_close`, `closed_month`, `billing_period`, `period_correction`; en vacaturetaken met een toegewezene `decision:<soort>`.
- Schermen volgens `docs/ontwerp.md`; meet een scherm in een zichtbaar browservenster voor het af is.

## Review Focus

1. Een bedrag van nul, negatief, of met een komma in euro's (`1.234,56`) wordt geweigerd of goed omgezet naar centen (Task 5 `test_record_refuses_non_positive_amount`, Task 13 met `eurosToCents`).
2. De verantwoordelijke collega heeft zelf de functie administratie en voerde de factuur op: hij mag de prestatie niet verklaren, de goedkeurder wel, en de taak zegt dat (Task 6 `test_recorder_cannot_declare_but_approver_can`).
3. Een afwezigheid met eind voor begin, de persoon als eigen vervanger, of een vervanger die in dezelfde periode zelf afwezig is: geweigerd, behalve het laatste, dat mag maar de taak gaat dan door naar de volgende (Task 9 `test_absence_validations`, Task 11 `test_absent_substitute_is_skipped`).
4. Twee mensen handelen tegelijk op dezelfde factuur (akkoord na intrekken): de tweede krijgt 409 via de versie (Task 7 `test_stale_version_conflicts`).
5. Een tijdelijk ondermandaat dat afloopt terwijl een factuur wacht: de dag na `effective_until` telt het niet meer, de taak gaat terug naar de afwezige of de volgende (Task 10 `test_temporary_sub_mandate_ends_after_until`).

---

### Task 1: Gegevensmodel en migratie

**Files:**
- Create: `backend/grip/models/purchase_invoice.py`, `backend/grip/models/absence.py`, `backend/grip/migrations/versions/0057_purchase_invoice.py`
- Modify: `backend/grip/models/cost.py` (CostItem, InvoiceLine), `backend/grip/models/sub_mandate.py`, `backend/grip/models/role.py`, `backend/grip/models/task.py` (CASE_KINDS en de CHECK), `backend/grip/models/__init__.py`
- Test: `backend/tests/models/test_purchase_invoice_model.py`

**Interfaces:**
- Produces:
  - `PurchaseInvoice` (`purchase_invoice`, `Versioned`): `id`, `cost_item_id` (FK cost_item, CASCADE), `supplier` str(200), `invoice_number` str(100), `invoice_date` date, `amount_cents` BigInteger (CHECK > 0), `obligation_kind` str(10) (CHECK IN `ict`,`overig`), `status` str(20) (CHECK IN `awaiting`, `approved`, `rejected`, `paid`, `withdrawn`, `replaced`), `recorded_by_id`, `recorded_at`, `performance_by_id`, `performance_at`, `approved_by_id`, `approved_at`, `approval_proof` JSONB null, `approval_requested_at`, `first_approver_id` (FK person, null), `rejected_by_id`, `rejected_at`, `rejection_reason` str(1000) null, `follow_up` str(20) null (CHECK IN `administratie`,`colleague`,`self`), `follow_up_person_id`, `overruled_by_id`, `overruled_at`, `overrule_reason` str(2000) null, `replaces_id` (FK purchase_invoice, null, unique), `withdrawn_by_id`, `withdrawn_at`, `withdrawal_reason` str(1000) null, `paid_on` date null, `paid_by_id`. Alle persoon-FK's `SET NULL`.
  - `Absence` (`absence`, `Versioned`): `id`, `person_id` (FK person CASCADE), `starts_on`, `ends_on` (date, inclusief; CHECK ends_on >= starts_on), `substitute_id` (FK person), `cancelled` bool default false, `recorded_by_id`, `recorded_at`.
  - `CostItem.responsible_id` (FK person SET NULL, null). `InvoiceLine.purchase_invoice_id` (FK purchase_invoice CASCADE, null, unique).
  - `SubMandate.effective_until: date | None` (laatste dag dat het telt).
  - `ADMINISTRATIE = "administratie"` in `models/role.py`, in `FUNCTIONS`; de migratie zet de rij in `role` met label `Administratie` en een beschrijving ("Voert inkoopfacturen op en zet ze betaald.").
  - `CASE_KINDS` in `models/task.py` krijgt `purchase_invoice`; de CHECK `case_matches_kind` eist voor `purchase_invoice` dat `assignment_id` en `vacancy_id` leeg zijn (zoals `instance`). De migratie vervangt `ck_task_case_kind_valid`, `ck_task_case_matches_kind` en `ck_task_case_case_kind_valid` zoals `0050_instance_tasks.py`.

- [ ] **Step 1:** Test `test_purchase_invoice_round_trip` (insert, lees terug, CHECK op `amount_cents = 0` geeft IntegrityError) en `test_absence_end_before_start_refused`.
- [ ] **Step 2:** Draai `just test-backend backend/tests/models/test_purchase_invoice_model.py -n 0`: FAIL (tabel bestaat niet).
- [ ] **Step 3:** Schrijf modellen en migratie `0057_purchase_invoice` (één bestand; downgrade verwijdert taakrijen van soort `purchase_invoice`, de kolommen, tabellen en de rolrij).
- [ ] **Step 4:** `just test-backend backend/tests/models -n 0` en `just migrate` heen en terug (`alembic downgrade -1 && alembic upgrade head`): PASS.
- [ ] **Step 5:** Commit `Inkoopfacturen: tabellen, afwezigheid en de functie administratie`.

### Task 2: Rekenregel R15, past bij de begroting

**Files:**
- Modify: `backend/grip/calc/rules.py`, `backend/grip/calc/__init__.py`, `docs/domein.md` (regeltabel en Rekenvoorbeelden)
- Test: `backend/tests/calc/test_calc_rules.py`

**Interfaces:**
- Produces: `fits_budget(cost_item: CostItem, invoice_lines: Iterable[InvoiceLine], amount_cents: int) -> bool` (R15): som van de werkelijke regels (`InvoiceLineKind.ACTUAL`) van de kostenpost plus `amount_cents` is niet meer dan `cost_item.budgeted_cents`, over alle perioden. `amount_cents <= 0` geeft `InvalidInputError`.

- [ ] **Step 1:** Test `TestR15FitsBudget.test_worked_example`: kostenpost begroot € 15.000, werkelijk € 3.000 en € 4.500, verwacht € 6.000; factuur € 7.500 past (`True`), € 7.501 niet. Plus `test_estimates_do_not_count` en `test_non_positive_amount_refused`.
- [ ] **Step 2:** Draai de test: FAIL (`fits_budget` bestaat niet).
- [ ] **Step 3:** Implementeer, exporteer in `calc/__init__.py`, zet R15 en het rekenvoorbeeld in `docs/domein.md`.
- [ ] **Step 4:** `just test-backend backend/tests/calc -n 0`: PASS.
- [ ] **Step 5:** Commit `Rekenregel R15: past een factuur bij de begroting`.

### Task 3: De verantwoordelijke collega en geen werkelijk bedrag met de hand

**Files:**
- Modify: `backend/grip/services/costs.py` (`create_cost_item`, `update_cost_item`, `add_invoice_line`, `delete_invoice_line`), `backend/grip/services/invoice_lines.py` (`update_invoice_line`, `delete_invoice_line_with_attachments`), `backend/grip/schema/costs.py`, `backend/grip/api/routes/costs.py`, `backend/grip/services/cost_overview.py`
- Test: `backend/tests/api/costs/test_responsible_colleague.py`

**Interfaces:**
- Produces: `CostItemOut.responsible_id: UUID | None`, `CostItemOut.responsible_name: str | None`, `InvoiceLineOut.purchase_invoice_id: UUID | None` (alle `_FIN`); `CostItemUpdate.responsible_id` (optioneel). Audit op `cost_item` met het veld `responsible_id`. Foutmelding (letterlijk): `"Deze kostenpost krijgt facturen. Het werkelijke bedrag komt uit goedgekeurde facturen."`
- Regels: een werkelijke regel toevoegen of een regel naar `actual` wijzigen op een kostenpost met `responsible_id`: `DomainValidationError` met die melding. Een regel met `purchase_invoice_id` wijzigen of verwijderen: altijd geweigerd (`"Deze regel komt uit een factuur."`). Een verwachte regel blijft vrij. De verantwoordelijke moet een actieve persoon zijn.

- [ ] **Step 1:** Tests `test_set_responsible_writes_audit`, `test_manual_actual_refused_with_responsible`, `test_estimate_allowed_with_responsible`, `test_line_from_invoice_is_locked`, `test_responsible_does_not_leak` (lezer zonder klasse B ziet `responsible_*` niet).
- [ ] **Step 2:** Draai: FAIL.
- [ ] **Step 3:** Implementeer in service, schema en route. Seeds en importer blijven werken: zij zetten geen verantwoordelijke.
- [ ] **Step 4:** `just test-backend backend/tests/api/costs backend/tests/api/assignments/test_schemas.py -n 0`: PASS.
- [ ] **Step 5:** Commit `Kostenpost: verantwoordelijke collega, werkelijk bedrag alleen uit facturen`.

### Task 4: De goedkeurder langs de lijn

**Files:**
- Create: `backend/grip/mandates/approval.py`
- Test: `backend/tests/mandates/test_invoice_approver.py` (met `tests/mandates/stub_engine.py`)

**Interfaces:**
- Consumes: `mandates.service.covers(session, person_id, act, amount_cents, day, kind) -> MandateOutcome | None`, `Person.manager_id`.
- Produces:
  - `SPEND = "uitgave_doen"`.
  - `@dataclass(frozen=True) class Approver: person_id: UUID | None; outcome: MandateOutcome | None; reason: str` met `reason` in `"covered"`, `"beyond_organisation"`, `"joint_required"`, `"unavailable"`.
  - `async def line_of(session, person_id: UUID) -> list[UUID]`: de persoon, zijn leidinggevende, enzovoort; stopt bij een lus of na 20 stappen.
  - `async def approver_for(session, colleague_id: UUID, amount_cents: int, kind: str, day: date) -> Approver`: de eerste in `line_of` wiens `covers(..., SPEND, ...)` `covered` geeft. `joint_required` bij de eerste die het bedrag dekt maar samen moet tekenen; `unavailable` zodra een antwoord `unavailable` is (niet verder zoeken: fail closed); niemand: `beyond_organisation`. `covers` geeft `None` (geen regeling vastgesteld): `unavailable`.
  - `async def may_approve_in_line(session, person_id: UUID, colleague_id: UUID, amount_cents: int, kind: str, day: date) -> MandateOutcome | None`: de outcome als `person_id` in de lijn van de collega staat (op of boven de goedkeurder) en zijn keten het bedrag dekt, anders `None`.
  - `@dataclass(frozen=True) class Authority: outcome: MandateOutcome; substitutes_for: UUID | None = None; basis: str = "line"; article: str | None = None` met `basis` in `"line"`, `"temporary_sub_mandate"`, `"decree"`, `"absence"`. Hier, en niet in de service, zodat `mandates` geen service hoeft te importeren.

- [ ] **Step 1:** Tests: `test_lowest_covering_in_line_is_approver` (medewerker zonder mandaat, teamleider tot € 10.000, directeur tot € 50.000; € 12.000 gaat naar de directeur), `test_colleague_covers_himself`, `test_beyond_organisation`, `test_engine_down_is_unavailable`, `test_joint_required_stops`, `test_higher_in_line_may_approve`, `test_outside_line_may_not`.
- [ ] **Step 2:** Draai: FAIL.
- [ ] **Step 3:** Implementeer. Geen eigen mandaatlogica: alleen `covers`.
- [ ] **Step 4:** `just test-backend backend/tests/mandates -n 0`: PASS.
- [ ] **Step 5:** Commit `Mandaat: de goedkeurder van een factuur langs de lijn`.

### Task 5: De factuur opvoeren, vervangen, intrekken, akkoord vragen, betaald zetten

**Files:**
- Create: `backend/grip/services/purchase_invoices.py`, `backend/grip/repositories/purchase_invoice.py`
- Modify: `backend/grip/chronicle/facts.py` (twaalf feiten), `backend/grip/chronicle/words.py`, `backend/tests/chronicle/test_core.py` (`FACT_NAMES`), `backend/grip/services/stored_documents.py` (`PURCHASE_INVOICE` DocumentUse: pdf, png, jpeg, xml), `backend/grip/services/events.py` (`EVENT_TYPES`), `backend/grip/events/news.py` (`NEWS`/`OFF_TYPES`)
- Test: `backend/tests/services/test_purchase_invoices_admin.py`

**Interfaces:**
- Feiten: alle twaalf met `moment=False`, effecten `_nothing`, zoals `ondermandaat_verleend`. Soort: besluiten (`prestatie_verklaard`, `inkoopfactuur_goedgekeurd`, `inkoopfactuur_afgekeurd`, `afkeuring_overruled`, `afkeuring_teruggenomen`) DECRETOGRAM, de rest EXECUTOGRAM; afwezigheid GENERAL. Controleer die indeling tegen de uitleg in `facts.py` en volg die als ze iets anders zegt.
- Domeingebeurtenissen: `purchase_invoice.recorded`, `.performance_declared`, `.approved`, `.rejected`, `.overruled`, `.approval_requested`, `.replaced`, `.paid`, `.withdrawn`, `.rejection_retracted`; `absence.recorded`, `absence.changed`. In `_NOT_STORED` gaan leverancier, nummer, reden en argumentatie. Classificeer in `news.py`.
- Produces (elke functie: controles, rij, `record_without_rows(subject_id=invoice.id, assignment_id=None)`, `record_audit(entity="purchase_invoice")`, `events.emit`):
  - `record(session, *, cost_item_id, supplier, invoice_number, invoice_date, amount_cents, obligation_kind, document: UploadedDocument, actor: Person, replaces_id: UUID | None = None) -> PurchaseInvoice`. Weigert: kostenpost zonder verantwoordelijke (`"Deze kostenpost heeft geen verantwoordelijke collega."`), kostenpost van een andere organisatie (`executor_organisation_id`), bedrag <= 0, lege leverancier of nummer, soort onbekend. Met `replaces_id`: de oude moet `rejected` zijn; zij wordt `replaced`, feit `inkoopfactuur_vervangen` op de oude, `inkoopfactuur_opgevoerd` op de nieuwe met `replaces_id`.
  - `request_approval(session, invoice, *, actor) -> None`: alleen bij `awaiting` zonder akkoord; zet `approval_requested_at`.
  - `withdraw(session, invoice, *, reason, actor) -> None`: niet bij `paid`, `withdrawn`, `replaced`; reden verplicht. Was ze `approved`, dan verdwijnt haar `invoice_line` (Task 6 schrijft hem).
  - `mark_paid(session, invoice, *, paid_on, actor) -> None`: alleen `approved`; weigert als `actor` prestatie verklaarde of akkoord gaf.
  - `UploadedDocument` = `(content: bytes, filename: str, content_type: str)`; opgeslagen met `store_document(use=PURCHASE_INVOICE, owner_id=invoice.id)`.
- Functiescheiding als functie die Task 6 ook gebruikt: `def separation_refusal(invoice, person_id) -> str | None`.

- [ ] **Step 1:** Tests: `test_record_writes_row_fact_and_document` (feit bevat geen `supplier`, `invoice_number`), `test_record_needs_responsible`, `test_record_refuses_non_positive_amount`, `test_record_refuses_reference_item`, `test_replace_only_rejected`, `test_withdraw_needs_reason`, `test_paid_only_when_approved`, `test_payer_must_not_have_approved`.
- [ ] **Step 2:** Draai: FAIL.
- [ ] **Step 3:** Implementeer; feitnamen in `FACT_NAMES`; zinnen in `words.py` met `day_words`.
- [ ] **Step 4:** `just test-backend backend/tests/services/test_purchase_invoices_admin.py backend/tests/chronicle backend/tests/events -n 0`: PASS.
- [ ] **Step 5:** Commit `Inkoopfactuur: opvoeren, vervangen, intrekken en betaald zetten`.

### Task 6: Prestatie, akkoord, afkeuren, overrulen, terugnemen

**Files:**
- Modify: `backend/grip/services/purchase_invoices.py`
- Test: `backend/tests/services/test_purchase_invoices_decisions.py`

**Interfaces:**
- Consumes: Task 4 (`approver_for`, `may_approve_in_line`), Task 5 (`separation_refusal`), `costs` voor de werkelijke regel.
- Produces:
  - `async def authority(session, invoice, person_id, day) -> Authority | None` (`Authority` uit Task 4): of deze persoon akkoord mag geven en op welke grond. In deze taak alleen `may_approve_in_line`; Task 11 breidt dit uit.
  - `declare_performance(session, invoice, *, actor) -> None`: de collega, of iemand met `authority`. Heeft de declarant zelf `authority` (de collega dekt het bedrag, of de goedkeurder verklaart), dan is het één handeling: feit `inkoopfactuur_goedgekeurd` met `performance: true` in de velden, geen apart `prestatie_verklaard`. Zet bij de eerste keer `first_approver_id` op de dan afgeleide goedkeurder.
  - `approve(session, invoice, *, actor) -> None`: vraagt `authority`; geen: weigeren met de reden (`insufficient`, `joint_required`, `unavailable` als Nederlandse zin). Zonder prestatieverklaring blijft de factuur `awaiting` met akkoord erop (eerder akkoord). Met beide: `approved`, en een `invoice_line` (soort `actual`, bedrag, `period = invoice_date`, `reference = invoice_number`, `purchase_invoice_id`). Het feit bevat de keten zoals `proof/flow.py:_link` (positie, functie, organisatieonderdeel, sinds, ondermandaat), `regulation`, `regulation_version`, `regulation_sha256`, `engine_version`, `substitutes_for`, `basis`, `article`; dezelfde waarden in `approval_proof`.
  - `reject(session, invoice, *, reason, follow_up, follow_up_person_id, actor) -> None`: de collega of iemand met `authority`; reden en vervolgactie verplicht; `follow_up="colleague"` vraagt een persoon.
  - `overrule(session, invoice, *, argument, actor) -> None`: alleen op een afkeuring door de collega (zonder `authority`); actor heeft `authority`; argumentatie verplicht; geldt als akkoord en, als die ontbrak, prestatieverklaring: `approved` met de werkelijke regel.
  - `retract_rejection(session, invoice, *, actor) -> None`: alleen wie afkeurde, niet na `replaced` of `withdrawn`; de stand voor de afkeuring komt terug.

- [ ] **Step 1:** Tests uit "Te toetsen" van de spec: `test_statement_then_approval_writes_actual_line` (€ 12.000 bij ODI, regel in de maand van de factuurdatum), `test_colleague_who_covers_approves_in_one_act`, `test_early_approval_waits_for_statement`, `test_reject_needs_reason_and_follow_up`, `test_overrule_needs_argument`, `test_overrule_approves_and_writes_line`, `test_retract_restores`, `test_recorder_cannot_declare_but_approver_can`, `test_withdraw_after_approval_drops_line`, `test_two_invoices_sum_in_month` (€ 3.000 + € 4.500 = € 7.500 werkelijk in maart), `test_unavailable_engine_refuses_approval`.
- [ ] **Step 2:** Draai: FAIL.
- [ ] **Step 3:** Implementeer.
- [ ] **Step 4:** `just test-backend backend/tests/services -n 0`: PASS.
- [ ] **Step 5:** Commit `Inkoopfactuur: prestatieverklaring, akkoord, afkeuren en overrulen`.

### Task 7: Toegang en API

**Files:**
- Create: `backend/grip/access/purchase_invoices.py`, `backend/grip/api/routes/purchase_invoices.py`, `backend/grip/schema/purchase_invoices.py`
- Modify: `backend/grip/access/types.py` (ResourceKind `PURCHASE_INVOICE`, Actions), `backend/grip/access/decider.py` (doorsturen naar de module, zoals `vacancies.KINDS`), `backend/grip/access/relations.py` + `sql.py` + in-memory, `backend/grip/access/__init__.py`, `backend/grip/api/routes/people.py` (`administratie` toekenbaar door de beheerder), `backend/tests/api/assignments/test_schemas.py` (`_SCHEMAS`)
- Test: `backend/tests/api/purchase_invoices/test_purchase_invoice_api.py`, `backend/tests/access/test_purchase_invoice_rules.py`

**Interfaces:**
- Actions: `RECORD_PURCHASE_INVOICE` (opvoeren, vervangen, akkoord vragen, intrekken, betaald zetten: functie `administratie`), `DECLARE_PERFORMANCE`, `APPROVE_PURCHASE_INVOICE` (ook afkeuren en overrulen), `READ` met klasse B.
- Resource: `Resource.purchase_invoice(id, cost_item_id, properties)` met eigenschappen `colleague_id`, `line` (komma-gescheiden ids van de lijn tot en met de goedkeurder), `recorded_by_id`, `paid_by_id`. De mandaatvraag zelf gaat via een nieuwe relatie `async def invoice_authority(person_id, invoice_id) -> str | None` (de `grant`-reden of `None`), die `services.purchase_invoices.authority` aanroept, per verzoek gecachet zoals `quote_mandate`.
- Lezen: administratie, de collega, iedereen in de lijn tot en met de goedkeurder, de eigenaar van de organisatie, de beheerder (spec, tabel Toegang).
- Routes (prefix `/api/costs/{cost_item_id}/purchase-invoices`): `GET ""`, `POST ""` (multipart: velden + bestand), `GET /{id}`, `GET /{id}/document`, `POST /{id}/performance`, `/approval`, `/rejection`, `/overrule`, `/retraction`, `/approval-request`, `/withdrawal`, `/payment`, `POST /{id}/replacement` (multipart). Elke schrijvende route met `If-Match` (versie) zoals de factuurregels; stale geeft 409.
- Schema `PurchaseInvoiceOut` (alle velden `_FIN`): id, version, supplier, invoice_number, invoice_date, amount_cents, obligation_kind, status, fits_budget (R15), approver_name, approver_reason, course: lijst `{fact, on, by_name, reason?, argument?, substitutes_for_name?}`, document `{filename, size_bytes}`, en `may_*` booleans per handeling.

- [ ] **Step 1:** Tests: per actie een toegestaan en een geweigerd geval (matrix in `test_purchase_invoice_rules.py`); API: `test_full_course_over_http`, `test_stale_version_conflicts`, `test_lezer_without_b_sees_nothing` (lektest), `test_outsider_gets_404`, routes in de inventaristest.
- [ ] **Step 2:** Draai: FAIL.
- [ ] **Step 3:** Implementeer; routes dun, alles via de service.
- [ ] **Step 4:** `just test-backend backend/tests/api backend/tests/access backend/tests/test_route_authorization_inventory.py -n 0`: PASS.
- [ ] **Step 5:** Commit `Inkoopfactuur: toegang en API`.

### Task 8: Taken voor een factuur

**Files:**
- Modify: `backend/grip/tasks/catalogue.py`, `cases.py`, `engine.py`, `access.py`, `service.py`, `telling.py`, `backend/grip/api/routes/tasks.py`, `backend/data/tasks/plan.json`, `backend/data/tasks/guidance.json`, `frontend/src/features/tasks/api.ts`, `course.ts`, `telling.ts`
- Test: `backend/tests/tasks/test_purchase_invoice_tasks.py`, `backend/tests/tasks/test_plan.py` (grens), `frontend/src/features/tasks/tasks.test.tsx`

**Interfaces:**
- Soort zaak `purchase_invoice`, `case_id = invoice.id`, geen opdracht of vacature. Volg commit `b244cc2` (soort `instance`) voor de plekken.
- Onderwerpen: `case`, `overrule_notice`, `lapsed_notice`. Feiten op `case`: `performance_declared`, `approved`, `paid`, `rejected`, `closed` (ingetrokken of vervangen), `approval_requested`, `approver_known`, `beyond_organisation`, `joint_required`, `engine_unavailable`.
- Rollen in `CaseSnapshot.people`: `invoice:colleague`, `invoice:approver`, `invoice:follow_up`. Generaliseer de vacatureresolutie in `engine._assignee` naar elke rol uit `case.people`. `administratie` wordt een `FUNCTION_ROLES`-rol met label in `ROLE_LABELS`.
- Sjablonen (plan.json, Dutch titels in guidance.json, bestemming de kostenpost: `"purchase_invoice": "/kosten/{cost_item_id}?factuur={subject_id}"`, controleer het echte pad van de kostenpost):
  - `factuur.prestatie_verklaren`: voor `invoice:colleague`, sluit door `performance_declared`, niet bij `rejected` of `closed`; `separation: true`.
  - `factuur.akkoord_geven`: voor `invoice:approver`, als `approver_known` en (`performance_declared` of `approval_requested`); sluit door `approved`; `separation: true`.
  - `factuur.boven_mandaat`: voor `administratie`, als niet `approver_known`; de tekst noemt de reden (boven het mandaat van de organisatie, tweede handtekening nodig, engine niet bereikbaar).
  - `factuur.vervolg`: voor `invoice:follow_up` (of `administratie`), als `rejected`; sluit als de afkeuring afgehandeld is.
  - `factuur.betalen`: voor `administratie`, als `approved`; sluit door `paid`.
  - `factuur.overrule_lezen` (onderwerp `overrule_notice`, persoon de collega) en `factuur.mandaat_vervallen_lezen` (onderwerp `lapsed_notice`, persoon de nieuwe goedkeurder): `done_when: null`, met de hand af te vinken. Een vervallen mandaat: `first_approver_id` is gezet, de afgeleide goedkeurder is een ander, en `first_approver_id` dekt het bedrag niet meer.
- De goedkeurder komt bij het opbouwen van de snapshot uit `approver_for` (Task 4; vanaf Task 11 met afwezigheid).
- Functiescheiding in `tasks/access.py`: naast `quote_approval` sluit `separation_refusal` (Task 5) de opvoerder en betaler uit; `telling` toont dan dat niemand anders kan, of noemt de goedkeurder.
- Verhoog de grens in `test_plan.py` met het aantal nieuwe sjablonen. `docs/taken.md` volgt in Task 16.

- [ ] **Step 1:** Tests: `test_statement_task_for_colleague`, `test_approval_task_after_statement_or_request`, `test_beyond_organisation_task_for_administratie`, `test_follow_up_task_after_rejection`, `test_pay_task_after_approval`, `test_overrule_notice_for_colleague`, `test_lapsed_notice_when_sub_mandate_withdrawn` (ondermandaat van de goedkeurder ingetrokken: de volgende in de lijn heeft de akkoordtaak en de leestaak), `test_templates_have_guidance`.
- [ ] **Step 2:** Draai: FAIL.
- [ ] **Step 3:** Implementeer backend en de frontendtypen (`CaseKind`, `aboutLinks` naar de kostenpost).
- [ ] **Step 4:** `just test-backend backend/tests/tasks -n 0` en `cd frontend && npm test -- tasks`: PASS.
- [ ] **Step 5:** Commit `Taken: de stroom van een inkoopfactuur`.

### Task 9: Afwezigheid vastleggen

**Files:**
- Create: `backend/grip/services/absences.py`, `backend/grip/repositories/absence.py`, `backend/grip/api/routes/absences.py`, `backend/grip/schema/absences.py`
- Modify: `backend/grip/access/types.py` (`RECORD_ABSENCE`, `READ_ABSENCE`), `decider.py`, `relations.py` + `sql.py` + in-memory
- Test: `backend/tests/services/test_absences.py`, `backend/tests/api/test_absence_api.py`

**Interfaces:**
- Produces:
  - `record(session, *, person_id, starts_on, ends_on, substitute_id, actor) -> Absence` (feit `afwezigheid_vastgelegd`), `change(session, absence, *, starts_on=None, ends_on=None, substitute_id=None, cancelled=None, actor) -> None` (feit `afwezigheid_gewijzigd`). Weigert: eind voor begin, vervanger is de persoon zelf, vervanger niet actief, een periode die overlapt met een andere niet-geannuleerde afwezigheid van dezelfde persoon, een begin in het verleden (wijzigen van een lopende mag alleen het eind).
  - `async def absent_on(session, person_id, day) -> Absence | None`; `async def substituted_by(session, substitute_id, day) -> list[UUID]` (wie deze persoon vandaag vervangt).
  - Relatie `async def substitutes(person_id: UUID) -> frozenset[UUID]` (vandaag), in Protocol, SQL en in-memory.
  - Toegang: vastleggen en wijzigen door de persoon zelf of zijn leidinggevende (`is_line_manager`); lezen ook door de vervanger en de beheerder.
  - Routes: `GET /api/people/{person_id}/absences`, `POST /api/people/{person_id}/absences`, `PATCH /api/absences/{id}` (If-Match).
  - Schema `AbsenceOut`: id, version, starts_on, ends_on, substitute_id, substitute_name, cancelled, may_change. Klasse: kies de klasse die de persoonsgegevens van de inzet (bezetting) hebben en leg die keuze vast in het schema-commentaar; lektest erbij.

- [ ] **Step 1:** Tests: `test_absence_validations` (vijf weigeringen), `test_manager_records_for_report`, `test_stranger_cannot_record`, `test_substituted_by_today`, `test_absence_fact_has_no_names`, lektest.
- [ ] **Step 2:** Draai: FAIL.
- [ ] **Step 3:** Implementeer.
- [ ] **Step 4:** `just test-backend backend/tests/services/test_absences.py backend/tests/api/test_absence_api.py backend/tests/test_route_authorization_inventory.py -n 0`: PASS.
- [ ] **Step 5:** Commit `Afwezigheid met een vervanger`.

### Task 10: Het tijdelijke ondermandaat

**Files:**
- Modify: `backend/grip/repositories/sub_mandate.py` (`_active_on`), `backend/grip/mandates/grants.py`, `backend/grip/mandates/sub_mandates.py` (veld in het feit), `backend/grip/api/routes/sub_mandates.py`, `backend/grip/schema/` van het ondermandaat, `backend/grip/mandates/chain.py` (alleen als het filter daar staat)
- Test: `backend/tests/mandates/test_sub_mandates.py`, `test_sub_mandate_api.py`

**Interfaces:**
- `SubMandateIn.effective_until: date | None`; weigert `effective_until < effective_from`. Actief op `day`: `effective_from <= day <= effective_until` (of geen eind) en niet ingetrokken. Het feit `ondermandaat_verleend` krijgt `effective_until` (lezers gebruiken `.get`). Het ondermandaat in het antwoord van `GET /people/{id}/mandate` toont het eind.
- `def is_temporary(row: SubMandate) -> bool`: `effective_until is not None`.

- [ ] **Step 1:** Tests: `test_temporary_sub_mandate_ends_after_until`, `test_until_before_from_refused`, `test_until_in_fact`, API-test met `effective_until`.
- [ ] **Step 2:** Draai: FAIL.
- [ ] **Step 3:** Implementeer; `clear_covers_cache` sleutel bevat de rijen al, controleer dat `effective_until` erin zit.
- [ ] **Step 4:** `just test-backend backend/tests/mandates -n 0`: PASS.
- [ ] **Step 5:** Commit `Ondermandaat met een einddatum`.

### Task 11: Vervanging uit het besluit en de goedkeurder bij afwezigheid

**Files:**
- Modify: `regels/nl/ministeriele_regeling/mandaatbesluit_bzk_2025/2026-02-23.yaml` (artikelen 3.6, 4.7, 5.9, 6.7, 7.10 met tekst uit BWBR0051453 en `machine_readable`), `regels/nl/ministeriele_regeling/besluit_mandaat_volmacht_machtiging_ezk/2026-07-08.yaml` (artikel 16 krijgt `machine_readable`), scenario's `regels/.../scenarios/vervanging.feature` in beide, `backend/grip/mandates/service.py`
- Create: `backend/grip/mandates/substitution.py`
- Modify: `backend/grip/mandates/approval.py`, `backend/grip/services/purchase_invoices.py` (`authority`), `backend/grip/access/sql.py` (`quote_mandate`), `backend/grip/proof/flow.py` (`_mandate`), `backend/grip/proof/statement.py` (vervanging in het bewijs)
- Test: `backend/tests/mandates/test_substitution.py`, `backend/tests/mandates/test_mandaatbesluit_bzk.py`, `test_besluiten_ezk.py`

**Interfaces:**
- Uitvoer `vervangende_functies` (array van string, op volgorde) met parameters `functie` en `organisatieonderdeel`; een element is een functienaam (klein, genormaliseerd) of het woord `leidinggevende` (de relatie). Plus `vervangingsartikel` (string). EZK art. 16 lid 3: ook uitvoer `vervanger_mag_ondermandaat_verlenen` (boolean, `false` voor hoofden van dienst). Neem de artikeltekst letterlijk over van wetten.overheid.nl (BWBR0051453, BWBR0052019) en controleer elke regel tegen de tekst; schrijf per artikel een scenario.
- De bestanden zijn al vastgesteld: een gewijzigd bestand geeft `RegulationChanged` tot een nieuwe vaststelling. De seed stelt zelf vast; noteer `just vaststellen` in de PR voor de omgevingen.
- `substitution.py`:
  - `async def decree_substitute(session, absent_id: UUID, day: date) -> tuple[UUID, str] | None`: vraagt de engine voor de functie en het onderdeel van de afwezige, loopt de volgorde af, zoekt per functie de houder (`function_titles`) of de leidinggevende (`manager_id`), slaat afwezigen over; geeft persoon en artikel.
  - `async def temporary_receivers(session, absent_id: UUID, day: date) -> list[SubMandate]`: actieve tijdelijke ondermandaten van de afwezige.
  - `async def authority_for(session, person_id, act, amount_cents, kind, day) -> Authority | None`: eigen `covers`; anders als ontvanger van een dekkend tijdelijk ondermandaat (`basis="temporary_sub_mandate"`, valt al onder de eigen keten: markeer het alleen); anders als vervanger volgens het besluit van een afwezige (`covers` van de afwezige, `basis="decree"`, `article`); anders `None`.
- `approver_for` (Task 4) bij een afwezige goedkeurder, in deze volgorde: tijdelijk ondermandaat dat dekt (het laagste dekkende maximum krijgt de taak), dan de vervanger volgens het besluit, dan de volgende in de lijn (en dezelfde regel voor die persoon). Een afwezige collega: zijn vervanger uit de afwezigheid krijgt de prestatietaak (Task 12).
- `purchase_invoices.authority` en `access/sql.quote_mandate`/`proof/flow._mandate` gebruiken `authority_for`, zodat een ontvangen offerte dezelfde vervanging kent. Het bewijs en het feit noemen `substitutes_for` en `article`.
- Een vervanger geeft geen ondermandaat: `_person_grants_sub_mandate` weigert als de giver alleen via `basis="decree"` mandaat heeft.

- [ ] **Step 1:** Scenario's eerst (`just regels-scenarios`): directeur afwezig, plaatsvervangend directeur vervangt; beide afwezig, de leidinggevende (BZK 7.10 lid 3); EZK SG en pSG over en weer; hoofd van dienst zonder ondermandaat. Python-tests: `test_decree_substitute_order`, `test_absent_substitute_is_skipped`, `test_temporary_receiver_with_lowest_covering_maximum_gets_task` (A tot € 25.000, B volledig; € 12.000 naar A, € 60.000 naar B), `test_after_absence_back_to_director`, `test_substitute_without_mandate_task_goes_on_in_line`, `test_quote_accepted_by_decree_substitute`, `test_substitute_cannot_grant_sub_mandate`.
- [ ] **Step 2:** Draai: FAIL.
- [ ] **Step 3:** Implementeer YAML en Python.
- [ ] **Step 4:** `just regels-scenarios` en `just test-backend backend/tests/mandates backend/tests/proof backend/tests/services -n 0`: PASS.
- [ ] **Step 5:** Commit `Mandaat: vervanging uit het besluit en tijdelijk ondermandaat bij afwezigheid`.

### Task 12: Taken en rechten voor de vervanger

**Files:**
- Modify: `backend/grip/tasks/catalogue.py` (`def substitutable(case_kind: str, template) -> bool`), `backend/grip/tasks/access.py` (`is_for_reader`), `backend/grip/tasks/service.py` (`_mine_condition`), `backend/grip/tasks/telling.py` (de taak noemt dat hij vervangt), `backend/grip/access/vacancies.py` (`_records_decision`), `backend/grip/access/decider.py` (`_as_manager` voor `CLOSE_MONTH`, `RECORD_INVOICE`), `backend/grip/access/purchase_invoices.py` (prestatie door de vervanger van de collega)
- Test: `backend/tests/tasks/test_substitute_tasks.py`, `backend/tests/access/test_substitute_rules.py`

**Interfaces:**
- Een taak is voor de lezer als ze voor hem is, of als ze `substitutable` is en voor een persoon die hij vandaag vervangt (relatie `substitutes`). Rolgebonden taken (`manager`, `owner`) gelden als voor de afwezige als die de rol heeft.
- Rechten: `allow("relation:substitute")` voor een vacaturebeslissing waar de afwezige voor genoemd staat; voor `CLOSE_MONTH` en `RECORD_INVOICE` als de afwezige eigenaar of manager van de opdracht is; voor `DECLARE_PERFORMANCE` als de afwezige de collega is. Zoek uit met welke actie een periodecorrectie wordt opgeleverd; is dat `EDIT`, dan verruim je die niet (de taak verschijnt, de vervanger handelt alleen met eigen recht) en noteer je dat in het rapport.
- Een beslissing van een vervanger noemt dat: vacature (`VacancyDecision.note` of een nieuw veld `substitutes_for_id`; kies het veld en leg het vast), maandafsluiting via de audit.
- Inhoudelijke taken (tekst nakijken, rol bezetten) gaan niet mee.

- [ ] **Step 1:** Tests: `test_vacancy_approval_task_and_right_for_substitute`, `test_text_review_stays_with_absent`, `test_month_close_by_substitute_of_manager`, `test_invoice_statement_by_substitute`, `test_substitute_after_period_sees_nothing`.
- [ ] **Step 2:** Draai: FAIL.
- [ ] **Step 3:** Implementeer.
- [ ] **Step 4:** `just test-backend backend/tests/tasks backend/tests/access backend/tests/api -n 0`: PASS.
- [ ] **Step 5:** Commit `Afwezigheid: taken van bedrijfsvoering naar de vervanger`.

### Task 13: Scherm kostenpost: verantwoordelijke en inkoopfacturen

**Files:**
- Modify: `frontend/src/features/costs/CostItemPage.tsx`, `CostSheets.tsx`, `api.ts`, `costText.ts`, `frontend/src/features/team/api.ts` (`FUNCTIONS` + `administratie`), `frontend/src/layout/useViewer.ts` (`RIGHT_WORDS`), `frontend/src/features/team/PersonPage.test.tsx`
- Create: `frontend/src/features/costs/PurchaseInvoices.tsx`, `PurchaseInvoiceSheets.tsx`
- Test: `frontend/src/features/costs/CostItemPage.test.tsx`

**Interfaces:**
- Kostenpost zonder verantwoordelijke: alles zoals nu, plus het veld "Verantwoordelijke collega" in het wijzigpaneel.
- Met verantwoordelijke: onderdeel "Facturen" toont de inkoopfacturen (leverancier, nummer, datum, bedrag, past bij de begroting, stand); een onderdeel "Verwachte kosten" toont de verwachte regels (de bestaande regels van soort `estimate`, met de bestaande sheet). Werkelijke regels uit facturen staan niet nog eens apart.
- "Factuur opvoeren" is een `FormSheet` (leverancier, factuurnummer, factuurdatum, bedrag in euro's, soort ICT of overig, bestand), alleen als `may_record`. Hoofdactie op de titelregel; één primaire knop.
- Een factuur opent in een paneel met het verloop (wie, wat, wanneer, reden, argumentatie, vervangt) en de handelingen die de server toestaat: prestatie verklaren, akkoord geven, afkeuren (reden + vervolgactie, met persoonkeuze bij "een collega"), overrulen (argumentatie), afkeuring terugnemen, akkoord vragen, vervangen (nieuwe factuur), intrekken (reden), betaald zetten (datum).
- `?factuur=<id>` opent het paneel (bestemming van de taken).
- Vaste woorden uit `docs/ontwerp.md`; foutmeldingen van de server tonen zoals de bestaande sheets.

- [ ] **Step 1:** Unittests voor `costText` (standwoorden) en de tests in `CostItemPage.test.tsx` voor het splitsen in facturen en verwachte kosten; geen synthetische klikscenario's.
- [ ] **Step 2:** Draai `cd frontend && npm test -- costs`: FAIL.
- [ ] **Step 3:** Bouw met de skill `nldd-design-build`.
- [ ] **Step 4:** `npm test`, `npm run lint`, `just check-spacing` met draaiende servers, en meet het scherm in een zichtbaar browservenster (één linkerrand, afstanden uit de schaal).
- [ ] **Step 5:** Commit `Scherm kostenpost: inkoopfacturen met verloop`.

### Task 14: Scherm persoon: afwezigheid en tijdelijk ondermandaat

**Files:**
- Create: `frontend/src/features/absence/AbsenceSection.tsx`, `api.ts`
- Modify: `frontend/src/features/team/PersonPage.tsx` (na `PersonMandateSection`), `frontend/src/features/mandates/PersonMandateSection.tsx` (veld "Tot en met" in het paneel voor ondermandaat; het eind in de tabel)
- Test: `frontend/src/features/absence/AbsenceSection.test.tsx`

**Interfaces:**
- Onderdeel "Afwezigheid": periodes (van, tot en met, vervanger), alleen getekend als de server zegt dat de lezer het ziet. "Afwezigheid vastleggen" en wijzigen in een `FormSheet`. Na opslaan, als de persoon ondermandaat mag geven: een link "Mandaat verdelen voor deze periode" die het paneel voor ondermandaat opent met begin en eind al ingevuld.
- Niets tonen wat er niet is.

- [ ] **Step 1:** Tests voor de weergave van periodes en het vooraf invullen van de data.
- [ ] **Step 2:** Draai: FAIL.
- [ ] **Step 3:** Bouw met `nldd-design-build`.
- [ ] **Step 4:** `npm test`, lint, meten in een zichtbaar browservenster.
- [ ] **Step 5:** Commit `Scherm persoon: afwezigheid en tijdelijk ondermandaat`.

### Task 15: De voorbeelden

**Files:**
- Modify: `backend/grip/dev/seed.py` (`_seed_voorbeeld`, na de kostenposten), `backend/grip/dev/datasets/odi.py`, `backend/tests/dev/test_seed*.py`
- Test: `backend/tests/dev/test_seed_invoices.py`

**Interfaces:**
- Elke kostenpost krijgt een verantwoordelijke collega; een persoon met functie `administratie` per dataset.
- Via de services (niet via eigen inserts), met fictieve personen uit de datasets: een factuur die wacht op de prestatieverklaring; een die wacht op het akkoord van een DT-lid; een onder het mandaat van de collega zelf met één akkoord; een afgekeurde met een vervolgtaak; een overrule met argumentatie; een vervangen factuur; een betaalde; een afwezigheid met het mandaat verdeeld over twee collega's met een tijdelijk ondermandaat; een vacature die wacht op het akkoord van een afwezige.
- Akkoorden vragen de engine. Kijk hoe de seedtests de engine vervangen (`stub_engine`) en hoe de voorbeeldreset in de container de engine heeft; kan de seed de engine niet bereiken, dan faalt de seed luid (geen akkoord zonder engine).
- Bestaande handmatige werkelijke regels op kostenposten die nu een verantwoordelijke krijgen: zet de verantwoordelijke na die regels, zodat ze blijven staan.

- [ ] **Step 1:** Test `test_example_invoices_cover_every_state` (elke stand komt voor) en `just kroniek-check` blijft schoon.
- [ ] **Step 2:** Draai: FAIL.
- [ ] **Step 3:** Implementeer.
- [ ] **Step 4:** `just test-backend backend/tests/dev -n 0`; `just seed` op een lege database; bekijk de kostenpost en Taken als de collega, de goedkeurder en de vervanger ("Bekijk als").
- [ ] **Step 5:** Commit `Voorbeelden: inkoopfacturen en afwezigheid`.

### Task 16: Documentatie

**Files:**
- Create: `docs/adr/0067-een-inkoopfactuur-volgt-de-lijn-en-het-mandaat.md` (met de skill `/adr`)
- Modify: `docs/adr/README.md`, `docs/mandaten.md` (stap 2, vervanging, tijdelijk ondermandaat; "Wat nog niet kan"), `docs/taken.md` (soort zaak, sjablonen, aantal, vervanger), `docs/toegang.md` (acties, functie administratie, `relation:substitute`), `docs/kroniek.md` (de twaalf feiten zonder leesmodel), `docs/domein.md` (Begrippen: inkoopfactuur, prestatieverklaring, goedkeurder, overrulen, afwezigheid, vervanger, tijdelijk ondermandaat), `ontwikkelportaal/src/lib/chapters.mjs` (spec en dit plan in "Ontwerpen en bouwplannen")
- Test: `just ontwikkelportaal`

- [ ] **Step 1:** Schrijf de ADR: context (RFB 2026 art. 5 en 10, ADR 0065 punt 6), besluit (de stroom, de lijn, de factuur als werkelijk bedrag, afwezigheid), gevolgen.
- [ ] **Step 2:** Werk de pagina's bij met bronverwijzingen naar BWB en Staatscourant zoals in stap 1; links met paginatitel als tekst.
- [ ] **Step 3:** `just ontwikkelportaal`: PASS (geen dode link, geen dash, geen lokaal pad).
- [ ] **Step 4:** Commit `Documentatie: inkoopfacturen en afwezigheid (ADR 0067)`.
