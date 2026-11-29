# Eindrapport opstellen en versturen: bouwplan (PR 1 van 3)

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** De eigenaar van een afgeronde opdracht stelt vanuit het scherm het eindrapport op en verstuurt het; grip legt het vast als feit en stuurt het via FSC naar een opdrachtgever met grip.

**Architecture:** Een nieuwe servicemodule `grip/services/final_reports.py` normaliseert het rapport, vult een concept voor en controleert de maanden. `assignments.issue_final_report` krijgt de voorwaarden en schrijft het feit `final_report_issued` via `establish`; de tekst van het rapport blijft in de audit, zoals nu. Twee routes (concept ophalen, uitgeven) en een `FormSheet` op het onderdeel Rapport.

**Tech Stack:** FastAPI, SQLAlchemy async, pytest met pytest-xdist (`just test-backend`), React met `@nldd/design-system`, vitest.

**Spec:** [afronden met akkoord](../specs/2026-11-28-afronden-met-akkoord-design.md), sectie 5.1 en 7 (stap 1). PR 2 (contract en het oordeel bij de opdrachtgever) en PR 3 (het oordeel bij de opdrachtnemer, voorwaarden op verantwoorden en sluiten, de regel "geen nieuwe versie terwijl een oordeel uitstaat", takenplan 2026.6, een nieuwe ADR) krijgen een eigen plan zodra dit deel er staat.

## Global Constraints

- Regels uit `CLAUDE.md`: route roept service, service roept repository; elke toegangsbeslissing via `decide()` (`access.require`); geld in hele centen; een feit alleen via `grip.chronicle.writer.establish`; een feit bevat geen getypte tekst (die blijft in de audit-rij).
- UI-teksten Nederlands met de vaste woorden uit `docs/ontwerp.md`; code en commentaar Engels; geen em- of en-dash.
- Uitgeven kan alleen bij status `completed` (niet meer bij `accounted`: verantwoord volgt in PR 3 uit het akkoord).
- Uitgeven vraagt dat elke maand met inzet is afgesloten (een heropende maand telt als open).
- De interne vorm van het rapport: `agreed: list[str]`, `delivered: list[str]`, `not_delivered: list[{"description": str, "reason": str | None}]`, `summary: str | None`, `period: {"start_date", "end_date"} | None`, `total_cost: {"amount_cents": int, "currency": "EUR"} | None`, `issued_at: ISO-8601`. De outbox vertaalt naar contracttermen (`docs/termen.md` van het contract).
- Het id van een rapport: `uuid5(NAMESPACE_URL, f"{assignment.uri}#{payload_hash(report)}")`, met `payload_hash` uit `grip.federation.signing`, over het rapport inclusief `issued_at`.
- Schermtests neemt een persoon op; schrijf geen synthetische UI-interacties. Vitest alleen voor pure functies.
- Commit met `PRE_COMMIT_ALLOW_NO_CONFIG=1 git commit`, berichten in het Nederlands, zonder AI-vermelding.

## Review Focus

1. **Een regel onder "niet geleverd" zonder omschrijving, of alleen spaties.** Verwacht: geweigerd met een melding bij het veld, niets verstuurd. Test in Task 1 (`test_normalise_refuses_an_empty_description`).
2. **Een heropende maand.** `MonthClose.reopened_at` gezet telt als open; uitgeven wordt geweigerd en de melding noemt de maand. Test in Task 2.
3. **Een opdracht zonder inzet** (alleen kostenregels): geen open maanden, uitgeven mag. Test in Task 2.
4. **Twee tabbladen**: het tweede uitgeven op een oudere versie van de opdracht wordt geweigerd via `stale.check`. Test in Task 4.
5. **Een lange samenvatting met niet-ASCII-tekens en een reden met aanhalingstekens** komt ongewijzigd en contractgeldig in de outbox. Test in Task 3.

---

### Task 1: Het rapport normaliseren en een concept voorvullen

**Files:**
- Create: `backend/grip/services/final_reports.py`
- Test: `backend/tests/domain/test_final_reports.py`

**Interfaces:**
- Produces: `normalise(body: Mapping[str, Any]) -> dict[str, Any]` (de interne vorm uit Global Constraints, zonder `issued_at`); `async def draft(session: AsyncSession, assignment_id: UUID) -> dict[str, Any]`; `not_delivered_items(value: Any) -> tuple[NotDelivered, ...]` met `@dataclass(frozen=True) class NotDelivered: description: str; reason: str | None`, dat ook de oude vorm (een lijst strings) leest.

- [ ] **Step 1: Write the failing tests**

```python
def test_normalise_strips_and_drops_empty_lines():
    out = normalise({"agreed": [" A ", ""], "delivered": ["B"], "not_delivered": [], "summary": "  "})
    assert out["agreed"] == ["A"] and out["delivered"] == ["B"] and out["summary"] is None

def test_normalise_refuses_an_empty_description():
    with pytest.raises(DomainValidationError, match="omschrijving"):
        normalise({"not_delivered": [{"description": "  ", "reason": "x"}]})

def test_normalise_keeps_reason_optional():
    out = normalise({"not_delivered": [{"description": "Koppeling", "reason": ""}]})
    assert out["not_delivered"] == [{"description": "Koppeling", "reason": None}]

def test_old_reports_with_strings_still_read():
    assert not_delivered_items(["Koppeling"]) == (NotDelivered("Koppeling", None),)

async def test_draft_fills_agreed_period_and_cost(db_session, completed_assignment):
    d = await draft(db_session, completed_assignment.id)
    assert d["agreed"]  # descriptions of the agreed lines, in order
    assert d["period"] == {"start_date": "2026-01-01", "end_date": "2026-06-30"}
    assert d["total_cost"]["currency"] == "EUR" and isinstance(d["total_cost"]["amount_cents"], int)
    assert d["delivered"] == [] and d["not_delivered"] == []
```

`completed_assignment` is een fixture in het testbestand: een externe opdracht met een geaccepteerde offerte van één regel, inzet januari tot en met juni 2026, alle maanden afgesloten, status `completed` (bouw haar met de bestaande helpers zoals `tests/api/reports/test_assignment_report.py` dat doet).

- [ ] **Step 2: Run the tests and see them fail**

Run: `just test-backend tests/domain/test_final_reports.py -q`
Expected: FAIL (`ModuleNotFoundError: grip.services.final_reports`)

- [ ] **Step 3: Implement `normalise`, `not_delivered_items` and `draft` in `backend/grip/services/final_reports.py`**

`draft` neemt `agreed` uit de omschrijvingen van de afgesproken regels die `services/reports/assignment_report.py` al bepaalt, `period` uit de begin- en einddatum van de opdracht, en `total_cost` uit het werkelijke totaal dat het rapport onder Kosten toont. De melding bij een lege omschrijving: "Een regel onder Niet geleverd heeft een omschrijving nodig."

- [ ] **Step 4: Run the tests and see them pass**

Run: `just test-backend tests/domain/test_final_reports.py -q`
Expected: PASS

- [ ] **Step 5: Commit**

`git add backend/grip/services/final_reports.py backend/tests/domain/test_final_reports.py` en commit "Eindrapport: vorm vastgelegd en een concept uit de opdracht".

### Task 2: Open maanden

**Files:**
- Modify: `backend/grip/services/assignment_finance.py` (rond `overdue_months`, regel ~486)
- Modify: `backend/grip/services/final_reports.py`
- Test: `backend/tests/domain/test_final_reports.py`

**Interfaces:**
- Produces: `months_with_inzet(allocations: Iterable[calc.Allocation]) -> set[date]` in `assignment_finance` (`overdue_months` gebruikt hem); `async def open_months(session: AsyncSession, assignment_id: UUID) -> tuple[date, ...]` in `final_reports`: maanden met inzet die niet zijn afgesloten of zijn heropend, zonder grens op vandaag, oplopend.

- [ ] **Step 1: Write the failing tests**

```python
async def test_open_months_counts_a_reopened_month(db_session, completed_assignment, reopen):
    await reopen(completed_assignment, date(2026, 3, 1))
    assert await open_months(db_session, completed_assignment.id) == (date(2026, 3, 1),)

async def test_open_months_includes_the_current_month(db_session, assignment_until_this_month):
    assert await open_months(db_session, assignment_until_this_month.id)  # not only months before today

async def test_no_inzet_no_open_months(db_session, assignment_with_only_costs):
    assert await open_months(db_session, assignment_with_only_costs.id) == ()
```

Bestaande tests van `overdue_months` blijven groen.

- [ ] **Step 2: Run and see them fail**: `just test-backend tests/domain/test_final_reports.py -q`, Expected: FAIL (`open_months` bestaat niet)
- [ ] **Step 3: Implement** `months_with_inzet` (uit de lus in `overdue_months`) en `open_months` (allocaties van de opdracht via `AssignmentRepository`, `MonthClose` met `reopened_at IS NULL`, zoals `services/start.py:months_to_close`)
- [ ] **Step 4: Run** `just test-backend tests/domain/test_final_reports.py tests/domain -q -k "month or final_report"`, Expected: PASS
- [ ] **Step 5: Commit** "Eindrapport: welke maanden nog open staan"

### Task 3: Uitgeven als feit, met voorwaarden, en een contractgeldig bericht

**Files:**
- Modify: `backend/grip/services/assignments.py:780-818` (`issue_final_report`)
- Modify: `backend/grip/chronicle/facts.py` (`FACTS`, bij de feiten van het dossier, regel ~447-460)
- Modify: `backend/grip/federation/bridge/builders.py:251-277` (`final_report`)
- Modify: `backend/grip/dev/seed.py:625`, `backend/grip/dev/seed_scale.py:538` (vorm van `not_delivered`; de maanden van die voorbeeldopdrachten moeten dicht zijn of de seed sluit ze eerst)
- Test: `backend/tests/domain/test_lifecycle.py` (bij regel 137), `backend/tests/federation/test_events.py`, `backend/tests/chronicle/` (een test naast de bestaande feiten-tests)

**Interfaces:**
- Consumes: `normalise`, `open_months` (Task 1 en 2).
- Produces: `issue_final_report(session, assignment_id, report: Mapping[str, Any], *, actor: Person | None) -> IssuedReport` met `@dataclass(frozen=True) class IssuedReport: assignment: Assignment; report_id: UUID; report_hash: str` (in `final_reports`). Feit `final_report_issued`, soort `DECRETOGRAM`, titel "Eindrapport uitgebracht", effect `_nothing`, velden `{"assignment_id", "report_id", "report_hash"}`. De audit-rij `final_report` krijgt ook `report_id`. Het event `FINAL_REPORT_ISSUED` krijgt `report_id`; de builder gebruikt `payload["report_id"]` als bericht-id.

- [ ] **Step 1: Write the failing tests**

```python
async def test_issuing_needs_status_completed(...):          # accounted -> DomainValidationError
async def test_issuing_refuses_open_months(...):             # message names "maart 2026"
async def test_issuing_records_the_fact(...):
    issued = await assignments.issue_final_report(db, a.id, body, actor=priya)
    fact = await last_fact(db, a.id)
    assert fact.name == "final_report_issued"
    assert fact.fields == {"assignment_id": str(a.id), "report_id": str(issued.report_id), "report_hash": issued.report_hash}
    assert "summary" not in json.dumps(fact.fields)          # no typed text in the fact
async def test_the_same_report_twice_is_one_message(...):    # same id, outbox deduplicates
async def test_a_not_delivered_item_queues_a_valid_message(db_session, make_peer, ...):
    # shared assignment with a client peer; not_delivered [{"description": "Koppeling met register Beta", "reason": "Register was niet op tijd \"beschikbaar\"."}]
    # summary 2000 chars with "é, ü, €"; the outbox row exists, its payload has niet_geleverd[0].omschrijving and validation_errors() is empty
```

`last_fact` en de fixtures volgen de bestaande tests in `tests/chronicle/` en `tests/federation/test_events.py`.

- [ ] **Step 2: Run and see them fail**: `just test-backend tests/domain/test_lifecycle.py tests/federation/test_events.py tests/chronicle -q -k final_report`, Expected: FAIL
- [ ] **Step 3: Implement** de voorwaarden (status, `open_months`, dossier open), `issued_at = clock.now()` in het rapport, id en hash, `establish(...)`, de audit-rij en het event, de builder en het feit. Melding bij open maanden: "Sluit eerst de maanden af: {maanden}." met maandnamen zoals elders in grip.
- [ ] **Step 4: Run** dezelfde tests plus `just kroniek-check` op de testdatabase; Expected: PASS, geen verschil
- [ ] **Step 5: Run the whole backend suite**: `just test-backend -q`, Expected: PASS (de seeds laden nog)
- [ ] **Step 6: Commit** "Eindrapport: uitgeven is een feit, met afgesloten maanden"

### Task 4: De routes en wat het scherm mag

**Files:**
- Modify: `backend/grip/api/routes/assignments.py` (naast `transition_assignment`, regel ~332)
- Modify: `backend/grip/schema/assignments.py` (`AssignmentPermissionsOut`, een veld `deliver_report`)
- Create of Modify: `backend/grip/schema/final_reports.py` (in- en uitvoer)
- Modify: `backend/grip/api/routes/reports.py` en `backend/grip/api/routes/inspection.py` (`FinalReportOut`: `not_delivered` als lijst `{description, reason}`)
- Test: `backend/tests/api/assignments/test_final_report_api.py`

**Interfaces:**
- Consumes: `issue_final_report`, `draft` (Task 1 en 3).
- Produces: `GET /api/assignments/{id}/final-report/draft` (200, het concept) en `POST /api/assignments/{id}/final-report` (201, `{report_id, issued_at}`); beide `access.require(Action.READ, resource, A, hide_existence=True)` en `access.require(Action.DELIVER_REPORT, resource)`; de POST roept `stale.check(db, assignment, "deze opdracht")`. `permissions.deliver_report: bool` op de opdracht.

- [ ] **Step 1: Write the failing tests**

```python
async def test_owner_issues_the_report(client, act_as, ...):        # 201, then GET report shows it
async def test_a_team_member_may_not(client, act_as, ...):           # 403, nothing in the audit
async def test_a_stranger_does_not_learn_it_exists(...):             # 404
async def test_open_months_answer_422_with_the_months(...):
async def test_a_second_tab_on_an_older_version_is_refused(...):     # header with the old version -> 409 stale
async def test_permission_flag_follows_decide(...):                  # deliver_report true for owner, false for lezer
async def test_not_delivered_reason_reaches_the_client_view(...):    # inspection FinalReportOut has reason
```

- [ ] **Step 2: Run and see them fail**: `just test-backend tests/api/assignments/test_final_report_api.py -q`
- [ ] **Step 3: Implement** de schema's (velden in klasse A en B zoals `classification.py` voor `final_report` zegt), de routes, het veld `deliver_report`
- [ ] **Step 4: Run** de nieuwe tests en de inventaris- en lektests: `just test-backend tests/api -q`, Expected: PASS
- [ ] **Step 5: Commit** "Eindrapport: opstellen en uitgeven via de API"

### Task 5: Het scherm

**Files:**
- Create: `frontend/src/features/reports/FinalReportSheet.tsx`
- Create: `frontend/src/features/reports/finalReportForm.ts` (pure functies: concept naar formulier, formulier naar invoer)
- Modify: `frontend/src/features/reports/api.ts` (`fetchFinalReportDraft`, `issueFinalReport`, type `NotDelivered`)
- Modify: `frontend/src/features/reports/AssignmentReportPage.tsx` (`DeliveredBlock`: reden als `supporting-text`)
- Modify: `frontend/src/features/assignments/parts/ReportPart.tsx` (de hoofdactie via `action` op `AssignmentPartPage`)
- Modify: `frontend/src/features/assignments/api.ts` (`AssignmentPermissions.deliver_report?: boolean`)
- Modify: `frontend/src/features/client/ClientAssignmentPage.tsx` (`FinalReportView`: reden tonen)
- Test: `frontend/src/features/reports/finalReportForm.test.ts`

**Interfaces:**
- Consumes: de routes uit Task 4.
- Produces: `FinalReportSheet({ open, session, assignmentId, version, onClose, onIssued })`.

- [ ] **Step 1: Write the failing vitest**

```ts
it('turns the form into the input, dropping empty lines', () => {
  expect(toInput({ agreed: 'A\n\nB', delivered: 'A', notDelivered: [{ description: ' ', reason: '' }], summary: '' }))
    .toEqual({ agreed: ['A', 'B'], delivered: ['A'], not_delivered: [], summary: null });
});
it('starts from the draft', () => { /* draft.agreed joined by newlines; period and cost shown, not editable */ });
```

- [ ] **Step 2: Run** `cd frontend && npx vitest run src/features/reports/finalReportForm.test.ts`, Expected: FAIL
- [ ] **Step 3: Implement** het blad: `FormSheet` met `FormFields`; velden Afgesproken, Geleverd (tekstvak, een regel per punt), Niet geleverd (regels met Omschrijving en Reden, "Voeg regel toe"), Samenvatting; periode en totale kosten als tekst. Opslaan heet "Verstuur het eindrapport" bij een opdrachtgever met grip en "Geef het eindrapport uit" zonder; de controle pas bij opslaan; een 409 toont `ConflictPanel` zoals `AssignmentFormSheet`. Hoofdactie op het onderdeel Rapport: "Stel het eindrapport op", alleen bij `permissions.deliver_report` en status `completed`.
- [ ] **Step 4: Run** `npx vitest run src/features/reports` en `npm run lint` en `npm run build` in `frontend/`, Expected: PASS
- [ ] **Step 5: Meet het scherm** in een zichtbaar browservenster (één linkerrand, afstanden uit de schaal, gelijke hoogte van bedieningselementen) met de voorbeelddata, als Priya Product (`grip_dev_person`), lokaal met `just dev`
- [ ] **Step 6: Commit** "Eindrapport: opstellen en versturen vanaf het rapport"

### Task 6: Documentatie en scenario

De eigenaar van grip vraagt (28 november 2026) dat dit goed beschreven staat in documentatie en personas, met verhalen vanuit de gebruiker: hoe het werkt voor wie achter het scherm zit.

**Files:**
- Modify: `docs/werkstromen.md` (praktijkgeval "Een opdracht uitvoeren en factureren": het eindrapport heeft een knop; de voorwaarde van afgesloten maanden; een variant "Er staat nog een maand open")
- Modify: `docs/kroniek.md` (het feit `final_report_issued`)
- Create: `docs/scenarios/fundament-afronden.md`, volgens de opbouw in `docs/scenarios.md`. Stand: deels (opstellen en versturen werken na deze PR; het oordeel van de opdrachtgever en verantwoorden zijn ontwerp, met een verwijzing naar het ontwerpdocument). Het verhaal vanuit twee mensen: Priya Product ([GLD-EIG](../personas/GLD-EIG.md)) rondt Fundament af in juli 2027, sluit de laatste maand, stelt het eindrapport op (wat grip voorinvult, wat zij aanvult, een punt dat niet is geleverd met de reden) en verstuurt het; Floor Fundament ([NLDD-TRJ](../personas/NLDD-TRJ.md)) ziet het binnenkomen bij NLDD en beoordeelt het (ontwerp). Daarbij een korte variant: de opdrachtgever zonder grip (het rapport gaat als document, de opdrachtnemer legt het oordeel vast), en de variant waarin Floor afwijst met een reden. Plus de regel in de tabel van `docs/scenarios.md` en het pad in `ontwikkelportaal/src/lib/chapters.mjs`
- Modify: personas, onder In Grip, Wat Grip nog niet kan en de regel Scenario's: `GLD-EIG` (zij stelt het eindrapport op en verstuurt het, pas als de maanden dicht zijn), `NLDD-TRJ` (het rapport komt binnen; beoordelen is ontwerp; het punt Prestatieverklaring verwijst naar het ontwerp), `NLDD-DIR` (zij ziet het rapport; beoordelen is aan de eigenaar, zonder eigenaar aan de tekenbevoegde), `GLD-MGR` alleen als de persona over afronden of verantwoorden spreekt
- Modify: `backend/grip/data/tasks/guidance.json` alleen als de taak "Lever het eindrapport op" een andere `action`-tekst moet krijgen dan "Stel het eindrapport op"

- [ ] **Step 1: Write** de documenten. Elke schermtekst in het scenario bestaat in de code (zoek hem op); wat nog ontwerp is, heet zo.
- [ ] **Step 2: Run** `cd ontwikkelportaal && npm ci --ignore-scripts && npm run build && npm run check`, Expected: "geen problemen"
- [ ] **Step 3: Commit** "Eindrapport: werkstromen, kroniek, persona en scenario bijgewerkt"
