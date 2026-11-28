# Een moeder leest mee: bouwplan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Een instantie met dochters toont onder Geld, op de pagina Onderdelen, per dochter haar opdrachten met status, periode en bedragen, live opgehaald via `getHandoverAssignments`.

**Architecture:** Een bridge-functie in `grip/federation/bridge/handover.py` haalt bij alle dochters tegelijk de doorgifte op (elk met een eigen grens) en vertaalt het antwoord. Een service in `grip/services/children.py` groepeert per dochter (lopend, potentieel, afgerond) en telt de lopende op. Een route in `api/routes/reports.py` geeft het, per klasse opgebouwd, aan wie alle cijfers mag lezen. De frontend krijgt een rij op Geld en een pagina.

**Tech Stack:** FastAPI, SQLAlchemy async, httpx via `OutwayClient`, pytest (`just test-backend`), React met `@nldd/design-system`, vitest.

**Spec:** `docs/superpowers/specs/2026-11-29-moeder-leest-mee-design.md`

## Global Constraints

- Regels uit `CLAUDE.md`: route roept service; toegang via `decide()` (`access.require`/`access.may`); elk veld in één gegevensklasse en antwoorden per klasse opgebouwd; lektest per nieuw veld; geld in hele centen; geen salarisschaal.
- Niets van de dochter wordt bewaard (ADR 0053); geen cache.
- Alleen wie `_sees_all_financial` heeft (`READ` op alle opdrachten, klasse B; nu beheerder en lezer) ziet het; de route geeft anders 403.
- Dochters: `usable_peers()` met `role == "child"` en een grant voor `grip-opdrachtverkeer`, op naam gesorteerd; alle dochters tegelijk opgehaald, elk met een grens van 8 seconden.
- Groepen per status (contracttermen na `from_contract` zijn de code-statussen van `counterparty_status`): lopend = `accepted`, `in_progress`; potentieel = `requested`, `quoted`; afgerond = `completed`, `accounted`; weggelaten = `draft`, `rejected`, `cancelled`. Totalen (begroot, uitgeput) alleen over lopend.
- Een probleem per dochter: `unreachable`, `refused` (403), `bad_answer`. De pagina toont dan "Niet op te halen bij {naam}" zonder cijfers.
- UI-teksten Nederlands met de vaste woorden uit `docs/ontwerp.md`; de rij en de pagina heten "Onderdelen"; code Engels; geen em- of en-dash.
- Schermtests neemt een persoon op; vitest alleen voor pure functies.
- Commit met `PRE_COMMIT_ALLOW_NO_CONFIG=1 git commit`, Nederlandse berichten, zonder AI-vermelding.

## Review Focus

1. **Eén dochter antwoordt niet**: de andere dochters staan er gewoon, de trage geeft na 8 seconden `unreachable`. Test in Task 1 met een outway die voor één dochter blijft hangen.
2. **De dochter kent ons niet als moeder** (403): `refused`, geen uitzondering. Test in Task 1.
3. **Een antwoord dat niet aan het schema voldoet**: `bad_answer`. Test in Task 1.
4. **Een lezer zonder alle cijfers** (eigenaar van één opdracht): 403 op de route, en de rij op Geld ontbreekt. Test in Task 2.
5. **Een instantie zonder dochters**: de route geeft een lege lijst, de rij ontbreekt. Test in Task 2.

---

### Task 1: De doorgifte ophalen bij alle dochters

**Files:**
- Create: `backend/grip/federation/bridge/handover.py`
- Test: `backend/tests/federation/test_handover_read.py`

**Interfaces:**
- Produces: `@dataclass(frozen=True) class ChildReading: peer_id: str; name: str; as_of: date | None; assignments: tuple[dict[str, Any], ...]; problem: str | None` (problem is `None`, `"unreachable"`, `"refused"` of `"bad_answer"`); `async def read_children(db: AsyncSession, client: OutwayClient, *, timeout: float = 8.0) -> list[ChildReading]`. Elke opdracht is het resultaat in code-termen (`terms.from_contract`): `assignment` (met `name`, `status`, `period`, `client`, `contractor`), `quoted_amount`, `budgeted`, `used`, `available`.

- [ ] **Step 1: Write the failing tests**, met twee instanties (moeder en dochter) zoals `tests/federation/test_two_instances.py` en de stand-in outway uit `test_cost_item_two_instances.py`:

```python
async def test_the_parent_reads_the_assignments_of_its_child(...):  # one child, two assignments, amounts in cents
async def test_children_are_read_at_the_same_time_and_a_slow_one_does_not_hold_the_rest(...):  # one hangs: problem "unreachable" after the timeout (use timeout=0.2), the other has its assignments
async def test_a_child_that_does_not_know_us_as_parent_is_refused(...):  # 403 -> "refused"
async def test_an_answer_outside_the_contract_is_a_bad_answer(...):
async def test_a_counterpart_or_inactive_peer_is_not_a_child(...):  # only role child, active, same side of the example boundary, with a grant
```

- [ ] **Step 2: Run** `just test-backend tests/federation/test_handover_read.py -q`; Expected: FAIL (module bestaat niet)
- [ ] **Step 3: Implement** `read_children`: peers via `usable_peers()` plus rol en grant; `asyncio.gather` over `asyncio.wait_for(client.request(...), timeout)`; status 200 plus `validation_errors(...) == []` plus `terms.from_contract`; 403 is `refused`; elke andere fout of time-out `unreachable`. Volg de foutafhandeling van `api/routes/inspection.py` `_pull`.
- [ ] **Step 4: Run** de tests; Expected: PASS
- [ ] **Step 5: Commit** "Moeder: de doorgifte van alle dochters ophalen"

### Task 2: Groeperen, de route en de toegang

**Files:**
- Create: `backend/grip/services/children.py`
- Create: `backend/grip/schema/children.py`
- Modify: `backend/grip/api/routes/reports.py` (naast `get_steering`, regel ~683)
- Test: `backend/tests/api/reports/test_children_api.py`, `backend/tests/domain/test_children.py`

**Interfaces:**
- Consumes: `read_children`, `ChildReading` (Task 1).
- Produces: `async def children_overview(db: AsyncSession, client: OutwayClient) -> list[ChildOverview]` met `ChildOverview(name: str, as_of: date | None, problem: str | None, running: tuple[ChildAssignment, ...], potential: tuple[...], done: tuple[...], budgeted_cents: int | None, used_cents: int | None)` en `ChildAssignment(name: str, status: str, start_date: date | None, end_date: date | None, client_name: str | None, budgeted_cents: int, used_cents: int, quoted_cents: int | None)`; route `GET /api/reports/children` (de router heeft prefix `/reports`), antwoord `{"children": [...]}`, per klasse opgebouwd (naam, status, periode, organisatie: klasse A; bedragen: klasse B).

- [ ] **Step 1: Write the failing tests**

```python
def test_grouping_by_status_and_totals_over_running_only(): ...   # pure, in tests/domain/test_children.py
def test_a_child_with_a_problem_has_no_figures(): ...
async def test_a_reader_with_all_figures_sees_the_children(client, act_as, ...):  # lezer, stub outway
async def test_an_owner_of_one_assignment_may_not(...):           # 403
async def test_no_children_is_an_empty_list(...):
async def test_without_class_b_there_are_no_amounts(...):          # build_response leak test
```

- [ ] **Step 2: Run** `just test-backend tests/domain/test_children.py tests/api/reports/test_children_api.py -q`; Expected: FAIL
- [ ] **Step 3: Implement** de groepering (puur, zonder database) en `children_overview`; de route met `access.require` op dezelfde toets als `_sees_all_financial`, de client via `get_outway_client()` (`federation/routes.py:75`, in tests te vervangen).
- [ ] **Step 4: Run** de tests en `just test-backend tests/test_route_authorization_inventory.py -q`; Expected: PASS
- [ ] **Step 5: Commit** "Moeder: de opdrachten van de dochters onder Geld, voor wie alle cijfers leest"

### Task 3: Het scherm

**Files:**
- Create: `frontend/src/features/money/ChildrenPage.tsx`, `frontend/src/features/money/children.ts` (pure functies: rij-teksten, bedragen), `frontend/src/features/money/children.test.ts`
- Modify: `frontend/src/features/money/api.ts` (of waar de queries van Geld staan), `frontend/src/features/money/moneyRows.ts` en `MoneyPage.tsx` (de rij "Onderdelen" alleen als er dochters zijn, met het aantal als korte waarde), `frontend/src/paths.ts` (`moneyChildren: '/geld/onderdelen'`), `frontend/src/AppRoutes.tsx` (lazy page en route), `frontend/src/pageChunks.test.tsx` indien nodig

**Interfaces:**
- Consumes: `GET /api/reports/children` (Task 2).

- [ ] **Step 1: Write the failing vitest** voor de pure functies: de tekst "uitgeput € 1.200 van € 10.000", de periode, het label per status, en de tekst "Niet op te halen bij MOZa voorbeeld" met de reden per probleem.
- [ ] **Step 2: Run** `cd frontend && npx vitest run src/features/money`; Expected: FAIL
- [ ] **Step 3: Implement** de pagina (`Page kind="list"`, terug naar Geld, per dochter een `Section` met de naam als kop, de totalen met `Facts` of `KeyFigures`, en de opdrachten als `LinkRows` zonder link, met de status als `tag` en de bedragen als `end`); bij een probleem een melding in de sectie; een lege staat als er geen dochters zijn. De rij op Geld volgt de regel van `moneyRows.ts` dat een rij ontbreekt als er niets is.
- [ ] **Step 4: Run** `npx vitest run` (de hele suite), `npm run lint`, `npm run build`; Expected: PASS
- [ ] **Step 5: Meet** de pagina in Chrome op 1280 en 390 breed met `just check-spacing` (of Playwright), met de backend op een eigen database op de testcontainer (poort 5435, nooit 5434) en een dochter waarvan de outway niet bestaat, zodat de toestand "Niet op te halen" te zien is; rapporteer de getallen
- [ ] **Step 6: Commit** "Moeder: de pagina Onderdelen onder Geld"

### Task 4: Documentatie

**Files:**
- Create: een ADR in `docs/adr/` met het volgende vrije nummer op main ("Een moeder leest de opdrachten van haar dochters live onder Geld"; context, besluit met de keuzes uit sectie 6 van het ontwerp, gevolgen; status voorgesteld)
- Modify: `docs/scenarios/gdi-bzk-moza.md` (Werkt het al? wordt "deels": BZK leest mee op MOZa; de stap van Coen beschrijft wat werkt), `docs/scenarios.md` (de kolom), `docs/instanties/bzk.md`, `odi.md`, `ezk.md` (wat de moeder nu ziet; het punt over een scherm voor een moeder), de personas die Geld lezen bij BZK, ODI en EZK (In Grip en Scenario's), `docs/toegang.md` (de rij Moeder: A en B, aantallen, geen namen), `docs/architectuur.md` (de doorgifte wordt gebruikt), `docs/plan.md` (spoor B stap 7)

- [ ] **Step 1: Write** de documenten; elke schermtekst bestaat in de code
- [ ] **Step 2: Run** `cd ontwikkelportaal && npm run build && npm run check`; Expected: "geen problemen"
- [ ] **Step 3: Commit** "Moeder: ADR, scenario, instanties en personas bijgewerkt"
