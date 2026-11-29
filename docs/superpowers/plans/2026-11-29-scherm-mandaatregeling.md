# Scherm Mandaatregeling: bouwplan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** een scherm onder Beheer dat laat zien welke mandaatregeling geldt, wat ze per functie toestaat en hoe de engine van RegelRecht tot een uitkomst komt, waar de eigenaar een versie vaststelt.

**Architecture:** een leesmodule `grip/mandates/insight.py` rekent met de engine in het image (via de bestaande stroomonderbreker in `service.py`) en voedt twee nieuwe leesroutes; het bestaande antwoord over de regeling krijgt een paar velden. De frontend krijgt een feature `mandates` met één pagina. De documentatie krijgt een eigen pagina in het hoofdstuk Techniek van het ontwikkelportaal.

**Tech Stack:** Python 3.13, FastAPI, pytest, uv; React met `@nldd/design-system`, vitest; Astro-ontwikkelportaal.

**Spec:** [docs/superpowers/specs/2026-11-29-scherm-mandaatregeling-design.md](../specs/2026-11-29-scherm-mandaatregeling-design.md). Achtergrond: [ADR 0063](../../adr/0063-een-mandaat-volgt-uit-regeling-en-functie.md), [toegang.md](../../toegang.md).

## Global Constraints

- Volg `CLAUDE.md` in de root: route -> service -> repository; elke toegangsbeslissing via `decide()`; elke route een autorisatie-afhankelijkheid (de inventaristest); per nieuw veld een lektest op API-niveau; geen salarisschaal.
- Code en commentaar Engels; UI-teksten, foutmeldingen voor gebruikers en commits Nederlands, met "je", met de vaste woorden uit `docs/ontwerp.md`.
- Geen em dash of en dash, nergens. Geen namen van echte personen, geen lokale paden.
- Verwijderen met `trash`, nooit `rm`. Podman, niet Docker.
- Commitregels zonder AI-attributie. `PRE_COMMIT_ALLOW_NO_CONFIG=1` bij `git commit`.
- Een proef laat geen feit, geen auditregel en geen toestemming na; `decide` leest nooit een proef.
- Geen uitkomst zonder engine: faalt de engine, dan 503 met "De regeling kan nu niet worden uitgerekend." en geen bedragen.
- Lezen en proberen: `Action.READ_MANDATE_REGULATION`. Vaststellen: `Action.ADOPT_MANDATE_REGULATION`. Kiezen: `Action.CHOOSE_MANDATE_REGULATION`.
- Alle nieuwe velden in `DataClass.MASTER_DATA` (`M` in `grip/schema/mandates.py`).
- Bedragen zijn hele centen (int).

## Review Focus

1. De engine draait niet: `GET /api/instance-settings/mandate-regulation` blijft 200, de twee nieuwe routes geven 503, het scherm toont de rest en een waarschuwing.
2. Een functie met hoofdletters of spaties ("  Teamleider ") rekent als `teamleider`, zoals `decide` (via `function_titles.normalise`).
3. Het bestand van een vastgestelde versie is na de vaststelling gewijzigd: het scherm zegt dat het bestand afwijkt van wat is vastgesteld (vergelijk `versions[].sha256` met `adoptions[].regulation_sha256`).
4. Geen regeling gekozen: de routes per versie geven 404; het scherm toont alleen de keuze.
5. Een eigenaar die geen beheerder is, vindt Beheer met alleen Mandaatregeling; een beheerder die geen eigenaar is, krijgt geen knop Stel vast (en de server weigert met 403).

---

### Task 1: Backend: inzicht in de regeling, proef, velden

**Files:**
- Create: `backend/grip/mandates/insight.py`
- Modify: `backend/grip/schema/mandates.py`, `backend/grip/api/routes/mandate_regulation.py`, `backend/grip/repositories/function_title.py`, `backend/grip/schema/auth.py`, de route van `/api/auth/status` (`decides_received_quotes` staat daar; voeg ernaast toe)
- Test: `backend/tests/mandates/test_insight.py`, `backend/tests/mandates/test_mandate_screen_api.py`

**Interfaces:**
- Consumes: `regulations.versions/version/available`, `service.chosen`, `service.in_force`, `service.adoptions`, `service._evaluate` (de stroomonderbreker; maakt de lint bezwaar tegen de import, geef hem dan een publieke naam `evaluate_law` in `service.py` zonder ander gedrag), `service._whole_cents`, `function_titles.normalise`, `service.ADOPT_HANDLING`.
- Produces (Task 2 leest deze JSON):
  - `GET /api/instance-settings/mandate-regulation` krijgt erbij: `name: str` (het veld `name` uit de YAML van de nieuwste versie, leeg zonder regeling), `available: list[str]`, `may_choose: bool` (`CHOOSE_MANDATE_REGULATION`), `in_force: date | None` (de `version` van de vaststelling die vandaag geldt, `None` ook bij `RegulationChanged`).
  - `GET /api/instance-settings/mandate-regulation/versions/{valid_from}` -> `MandateVersionDetailOut { valid_from: date, sha256: str, articles: [{number: str, text: str}], functions: [{function_title: str, maximum_cents: int, may_adopt: bool, in_regulation: bool}] }`.
  - `POST /api/instance-settings/mandate-regulation/trials` met `MandateTrialIn { version: date, function_title: str, amount_cents: int }` -> `MandateTrialOut { covers: bool, maximum_cents: int, may_adopt: bool, article: str | None, regulation_id: str, valid_from: date, sha256: str, engine_version: str, receipt: dict }`. Status 200, geen 201: er ontstaat niets.
  - `/api/auth/status` krijgt `reads_mandate_regulation: bool` (`READ_MANDATE_REGULATION`).
  - `FunctionTitleRepository.titles_held_on(day: date) -> list[str]`: de functies van actieve personen op die dag, uniek.

- [ ] **Step 1: Tests voor de pure delen** in `test_insight.py`, op het voorbeeldbestand `mandaatregeling_voorbeeld/2026-01-01`:
  - `named_functions(version)` geeft precies `["directeur-generaal", "directeur agentschap", "directeur", "manager organisatie-eenheid", "productmanager", "programmadirecteur", "afdelingshoofd", "teamleider"]`, in die volgorde (de waarden waarmee een voorwaarde met `operation: EQUALS` en `subject: $functie` vergelijkt, op volgorde van voorkomen, uniek).
  - `articles(version)` geeft één artikel met `number == "1"` en een tekst die begint met "Fictieve voorbeeldregeling".
  - `regulation_name(version) == "Mandaatregeling (voorbeeld)"`.
- [ ] **Step 2: Draai ze, ze falen** (`just test-backend tests/mandates/test_insight.py`).
- [ ] **Step 3: Schrijf `named_functions`, `articles`, `regulation_name`** in `insight.py`, met `yaml.safe_load` en een recursieve wandeling voor de functies.
- [ ] **Step 4: API-tests** in `test_mandate_screen_api.py`, met de echte engine waar die er is (zie `backend/tests/conftest.py`; een test die een ander antwoord nodig heeft, patcht `regelrecht.evaluate`), regeling gekozen en versie vastgesteld zoals `test_adoption.py` dat doet:
  - versie-detail als beheerder: `teamleider` heeft `maximum_cents == 1_500_000`, `may_adopt is False`, `in_regulation is True`; `directeur-generaal` heeft `maximum_cents == 1_000_000_000`, `may_adopt is True`; een persoon die vandaag de functie `projectleider` heeft, levert een rij `{"function_title": "projectleider", "maximum_cents": 0, "may_adopt": False, "in_regulation": False}` achteraan.
  - proef `teamleider` 1 400 000 -> `covers is True`, `maximum_cents == 1_500_000`, `article == "1"`, `sha256` gelijk aan de SHA-256 van het bestand, `receipt["provenance"]["regulation_id"] == "mandaatregeling_voorbeeld"`; 1 600 000 -> `covers is False`; `"  Teamleider "` rekent als `teamleider`.
  - proef met `amount_cents` 0 of negatief -> 422; lege functie -> 422.
  - een proef laat het aantal auditregels en kroniekfeiten gelijk.
  - engine valt uit (`regelrecht.evaluate` gooit `RuleEngineUnavailable`; roep `service.reset_engine_breaker()` in de teardown aan): versie-detail en proef geven 503 met detail "De regeling kan nu niet worden uitgerekend."; `GET` op de regeling blijft 200.
  - onbekende versie -> 404; geen regeling gekozen -> 404 op beide.
  - lektests: een `lezer` zonder eigenaarschap krijgt 403 op beide nieuwe routes; de nieuwe velden van `GET` (`name`, `available`, `may_choose`, `in_force`) zitten niet in een antwoord voor wie niets mag zien (403, zoals nu).
  - `GET` geeft `in_force` gelijk aan de vastgestelde versie en `may_choose` true voor de beheerder voor een vaststelling, false erna; `/api/auth/status` geeft `reads_mandate_regulation` true voor de beheerder en false voor een `lezer`.
- [ ] **Step 5: Draai ze, ze falen.**
- [ ] **Step 6: Schrijf `async def version_detail(session, valid_from: date) -> VersionDetail` en `async def trial(session, valid_from: date, title: str, amount_cents: int) -> Trial`** in `insight.py`. Beide gebruiken de gekozen regeling (`KeyError` als die of de versie er niet is -> 404 in de route). Per functie één vraag aan de engine met outputs `["maximum", "mag_vaststellen"]`, `handeling` = `offerte_aanvaarden`, `bedrag` 0 voor het overzicht; de proef vraagt ook `mandaat_dekt`. Rekendatum: `clock.today()`. Het artikel komt uit `receipt["results"]["output_provenance"]["mandaat_dekt"]["article"]`, `None` als het er niet is. Voeg de schema's, de routes (dun, met `require(... READ_MANDATE_REGULATION ...)`), de velden van `GET`, `titles_held_on` en het veld in de auth-status toe.
- [ ] **Step 7: Draai de tests en de hele backend** (`just test-backend`, `just lint`), alles groen, ook `test_route_authorization_inventory.py`.
- [ ] **Step 8: Commit** `Mandaatregeling: regeling, functies en een proef uit de engine`.

### Task 2: Frontend: het scherm Mandaatregeling

**Files:**
- Create: `frontend/src/features/mandates/api.ts`, `frontend/src/features/mandates/MandateRegulationPage.tsx` (deel het op in bestanden in dezelfde map als het groot wordt), `frontend/src/features/mandates/MandateRegulationPage.test.tsx`
- Modify: `frontend/src/paths.ts` (`mandateRegulation: '/beheer/mandaatregeling'`), `frontend/src/AppRoutes.tsx`, `frontend/src/pages/AdminPage.tsx`, `frontend/src/routes.ts`, `frontend/src/auth/authState.ts`, `frontend/src/api/auth.ts`

**Interfaces:**
- Consumes: de JSON van Task 1; `saveInstanceSettings` uit `features/quotes/approval.ts` met sleutel `mandate.regulation` om te kiezen; `POST /api/instance-settings/mandate-regulation/adoptions` met `{version, effective_from}` om vast te stellen.
- Produces: `MANDATE_REGULATION_READER` (een relatienaam zoals `RECEIVED_QUOTE_DECIDER` in `routes.ts`, gezet in `authState.ts` als `reads_mandate_regulation` waar is).

- [ ] **Step 1: Tests** (vitest, op de manier van de bestaande paginatests, met een gemockte API; geen Playwright) die vastleggen:
  - met een vastgestelde regeling: de kop toont de naam en "geldt sinds 1 jan 2026"; de tabel Versies; de sectie "Wat de regeling zegt" met de tekst van artikel 1; de tabel "Mandaat per functie" met "Teamleider" en "€ 15.000", en "geen mandaat" bij een functie met `in_regulation: false`.
  - de knop "Stel vast" staat er alleen als `may_adopt`; "Kies regeling" alleen als `may_choose`.
  - wijkt `sha256` van een vastgestelde versie af van de `regulation_sha256` van haar vaststelling, dan staat er een waarschuwing dat het bestand afwijkt van wat is vastgesteld.
  - de proef toont na een antwoord "Het mandaat dekt dit bedrag" of "Het mandaat dekt dit bedrag niet", het maximum, het artikel, de versie, de eerste 8 tekens van de vingerafdruk en de versie van de engine; "Technische details" opent een paneel met de receipt.
  - een 503 op het versie-detail toont de waarschuwing "De regeling kan nu niet worden uitgerekend." en geen tabel met bedragen.
  - zonder gekozen regeling: alleen de keuze.
  - Beheer: een gebruiker met alleen `MANDATE_REGULATION_READER` (geen beheerder) ziet de tab Beheer en op de pagina alleen het onderdeel Mandaatregeling; een beheerder ziet het onderdeel onder "Mensen en rollen".
- [ ] **Step 2: Draai ze, ze falen** (`just test-frontend`).
- [ ] **Step 3: Bouw de pagina** met `Page` en `Section` uit `ui/layout`, de hoofdactie "Stel vast" op de titelregel, toevoegen en wijzigen in een `FormSheet` (vaststellen: versie en "Gaat in op"; bij de eerste vaststelling zegt het formulier dat het recht tekenbevoegde daarna niet meer beslist), de receipt in een paneel met `nldd-code-viewer` of de bouwsteen die `docs/ontwerp.md` daarvoor noemt. Bedragen via de bestaande euro-opmaak. Het proefveld: functie (combobox met de functies uit het versie-detail, vrije tekst mag), bedrag in euro, versie; "Reken uit".
- [ ] **Step 4: Draai de tests, `just lint` en `just typecheck`**, alles groen.
- [ ] **Step 5: Commit** `Mandaatregeling: het scherm onder Beheer`.

### Task 3: Documentatie en ontwikkelportaal

**Files:**
- Create: `docs/mandaten.md`
- Modify: `ontwikkelportaal/src/lib/chapters.mjs` (in Techniek, direct na `bewijs`: `'mandaten'`), `docs/README.md` (tabel Alle pagina's en de route "Je gaat over beveiliging of privacy" niet; wel een regel in "Je bouwt eraan" of "Het geheel" waar het past), `docs/toegang.md` (de routes, de velden, Beheer voor de eigenaar, en de zin "voorlopig alleen via de API ... een scherm daarvoor is er nog niet"), `docs/openstaand.md` (de rij "Een scherm om een mandaatregeling vast te stellen" vervalt; in "De makers van RegelRecht en van wallets" een rij voor een traject op de repo van grip in de editor van RegelRecht: account en schrijfrecht nodig, "Niet gevraagd"), `docs/uitrol-zad.md` stap 6 als die het scherm moet noemen.

- [ ] **Step 1: Schrijf `docs/mandaten.md`**: wat een mandaat in grip is (regeling, functie, vaststellen, `decide`, de grondslag in het bewijs), hoe de engine in het image komt (`backend/regels/engine.toml`, `backend/Dockerfile`), het scherm, de proef en de receipt, en RegelRecht in de keten: de editor (`https://editor.regelrecht.rijks.app`), de documentatie (`https://docs.regelrecht.rijks.app`), het plan om de regeling in een traject op de repo van grip te bewerken (keuze A, wacht op contact; wat de proef met hun editor liet zien, krijg je van de controller). Verwijs naar ADR 0063 en de spec; herhaal ze niet.
- [ ] **Step 2: Werk de overige bestanden bij** zoals hierboven.
- [ ] **Step 3: Controleer** met `just ontwikkelportaal` (bouwt en controleert links, hoofdstukken en ADR-statusregels), groen.
- [ ] **Step 4: Commit** `Docs: mandaten en RegelRecht, het scherm Mandaatregeling`.
