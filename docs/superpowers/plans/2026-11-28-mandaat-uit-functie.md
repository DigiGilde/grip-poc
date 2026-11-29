# Mandaat uit regeling en functie: bouwplan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** een ontvangen offerte mag alleen worden aanvaard door wie volgens de vastgestelde mandaatregeling, met de eigen functie, het bedrag mag verplichten.

**Architecture:** drie PR's. A bouwt de engine van RegelRecht (`evaluate`) uit broncode en een adapter in grip, met een voorbeeldregeling. B voegt functies per persoon toe, vastgelegd door het nieuwe recht HR. C laat een instantie een regeling vaststellen en laat `decide` het akkoord op een offerte beslissen op het mandaat, met de grondslag in de verklaring.

**Tech Stack:** Python 3.13, FastAPI, SQLAlchemy, Alembic, uv, pytest; Rust 1.96.0 (alleen om `evaluate` te bouwen); React met `@nldd/design-system`.

**Spec:** [ADR 0063](../../adr/0063-een-mandaat-volgt-uit-regeling-en-functie.md). Achtergrond: het mandatenplan, stap 1.

## Global Constraints

- Lees `CLAUDE.md` in de root en volg het: lagen route -> service -> repository; elke toegangsbeslissing via `decide()`; elke route een autorisatie-afhankelijkheid; per nieuw veld een lektest; UI-teksten Nederlands met de vaste woorden uit `docs/ontwerp.md`; commits in het Nederlands; geen namen van echte personen; geen em dash of en dash.
- Geld is een geheel aantal centen. Nooit float. JSON van de engine lees je met `parse_float=Decimal`.
- RegelRecht op commit `d170300010705b2df255ea86f19ba541461e451b` van `https://github.com/NederlandseDigitaleDienst/regelrecht`, toolchain `1.96.0`, schema `v0.8.24`, crate `regelrecht-engine` 0.3.0, bin `evaluate`. Eén plek voor de commit: `backend/regels/engine.toml`; een test houdt de `ARG` in `backend/Dockerfile` en de CI-cache gelijk.
- Nieuwe migraties: `0052_function_titles`, `0053_mandate_adoption` (na `0051_verified_with_jwk`).
- Het recht heet in code `hr`, op het scherm "HR". De functie in de organisatie heet in code `function_title`, op het scherm "Functie". Grip gebruikt "function" al voor een recht.
- Een functietitel is een sleutel: kleine letters, spaties aan de randen weg, binnen in één spatie. "Afdelingshoofd " wordt "afdelingshoofd".
- De handeling in deze stap is alleen `offerte_aanvaarden`.
- Zonder vastgestelde regeling werkt het akkoord zoals nu (recht tekenbevoegde). De uitgenodigde ondertekenaar blijft ongewijzigd.
- Fail closed: kan de engine niet draaien, dan weigert `decide` met reden `mandate_unavailable`, nooit een 500 en nooit toestaan.

## Review Focus

1. **De regeling is na het vaststellen gewijzigd.** De hash van het bestand wijkt af van de vastgestelde hash: weigeren met `mandate_unavailable`, niet stilletjes de nieuwe regel gebruiken. Test in taak C2.
2. **Precies op de grens.** Een bedrag gelijk aan het maximum is gedekt, één cent erboven niet. Test in taak A3 en C3.
3. **Functie in de tijd.** Zonder functie, of met een functie die gisteren eindigde: geen mandaat. Een functie die vandaag eindigt, geldt vandaag nog (einde is inclusief). Test in taak B2 en C2.
4. **Engine ontbreekt of hangt.** Geen programma, of geen antwoord binnen de tijd: `RuleEngineUnavailable`, en `decide` weigert met `mandate_unavailable`. Test in taak A2 en C3.
5. **HR bij zichzelf.** HR legt geen eigen functie vast; de server weigert, ook als het scherm de knop niet toont. Test in taak B1.
6. **Beheerder via HR naar gezag.** De beheerder kent geen HR toe, en HR legt geen vaststellende functie vast. Test in taak C4.

---

## PR A: de engine

### Task A1: `evaluate` bouwen in image, CI en lokaal

**Files:**
- Create: `backend/regels/engine.toml` (`commit`, `toolchain`, `schema`)
- Modify: `backend/Dockerfile` (nieuwe trap `regelrecht`, kopie naar `/usr/local/bin/regelrecht-evaluate`, `ENV REGELRECHT_EVALUATE`)
- Modify: `.github/workflows/ci.yml` (job `backend-test`: cache per commit, bouwen bij een miss, `REGELRECHT_EVALUATE` en `REGELRECHT_REQUIRED=1`)
- Modify: `justfile` (recept `regelrecht`: bouwt lokaal met cargo naar `backend/.regelrecht/<commit>/evaluate` en zegt welke `REGELRECHT_EVALUATE` je zet)
- Modify: `backend/grip/core/config.py` (`REGELRECHT_EVALUATE: str = ""`, `REGELRECHT_REQUIRED: bool = False`)
- Modify: `.gitignore` (`backend/.regelrecht/`)
- Test: `backend/tests/regels/test_engine_pin.py`

**Interfaces:**
- Produces: `settings.REGELRECHT_EVALUATE` (pad of leeg), `settings.REGELRECHT_REQUIRED`.

- [ ] **Step 1:** test `test_engine_pin_is_one_commit`: leest `commit` uit `backend/regels/engine.toml` en eist dat `backend/Dockerfile` precies `ARG REGELRECHT_COMMIT=<commit>` bevat en `.github/workflows/ci.yml` dezelfde commit gebruikt (via het bestand, of letterlijk). Draai: faalt.
- [ ] **Step 2:** schrijf `engine.toml` en de Dockerfile-trap. Haal de broncode op met `git fetch --depth 1 <repo> $REGELRECHT_COMMIT` en `git checkout FETCH_HEAD`: de commit pint de inhoud, er is geen tarball-checksum nodig. Bouw in `packages` met `cargo build --release --locked -p regelrecht-engine --bin evaluate`. Staat er in de repo een cargo-config met een linker die er in het image niet is, zet die dan in de trap uit. Gebruik een cache-mount voor `~/.cargo/registry` en `target`.
- [ ] **Step 3:** CI en het recept in de justfile. Zet in `.github/workflows/ci.yml` een stap die de commit leest, `actions/cache` op het programma met sleutel `regelrecht-<commit>-<os>`, en alleen bij een miss Rust `1.96.0` installeert en bouwt.
- [ ] **Step 4:** draai `just test-backend tests/regels -n 0`: slaagt. Bouw het image (`podman build -f backend/Dockerfile backend`) en draai `podman run --rm --entrypoint /usr/local/bin/regelrecht-evaluate <image> < /dev/null`: het programma start en meldt een fout over lege invoer (exit 1), niet "not found".
- [ ] **Step 5:** commit.

### Task A2: adapter `grip.integrations.regelrecht`

**Files:**
- Create: `backend/grip/integrations/regelrecht.py`
- Test: `backend/tests/integrations/test_regelrecht.py`

**Interfaces:**
- Produces:
  - `class RuleEngineError(Exception)`, `class RuleEngineUnavailable(RuleEngineError)`
  - `@dataclass(frozen=True) class Evaluation: outputs: Mapping[str, Any]; law_id: str; article: str | None; engine_version: str; regulation_hash: str | None; receipt: Mapping[str, Any]`
  - `def evaluate(law_yaml: str, outputs: Sequence[str], params: Mapping[str, Any], on: date, *, binary: str | None = None, timeout: float = 5.0) -> Evaluation`
  - `def engine_available(binary: str | None = None) -> bool`
  - pytest-marker in `backend/tests/conftest.py`: `needs_regelrecht` slaat over als het programma ontbreekt, behalve als `REGELRECHT_REQUIRED` aan staat (dan faalt de test).

- [ ] **Step 1:** tests: `test_missing_binary_is_unavailable` (pad bestaat niet -> `RuleEngineUnavailable`); `test_timeout_is_unavailable` (een nep-programma dat slaapt, via `tmp_path`, `timeout=0.2` -> `RuleEngineUnavailable`); `test_engine_error_is_rule_engine_error` (nep-programma dat `{"error":"x"}` geeft met exit 1 -> `RuleEngineError` met "x"); `test_amounts_are_decimal` (nep-programma met een receipt-envelope waarin een uitkomst `1.5` staat -> `Decimal("1.5")`). Draai: faalt.
- [ ] **Step 2:** implementeer met `subprocess.run([binary, "--receipt"], input=json, capture_output=True, timeout=timeout)`. Lees de envelope met `json.loads(..., parse_float=Decimal)`: uitkomsten uit `results.outputs`, versie en hash uit `provenance`. Controleer de precieze vorm aan `packages/engine/src/receipt.rs` op de vaste commit. `binary` valt terug op `settings.REGELRECHT_EVALUATE`.
- [ ] **Step 3:** draai de tests: slagen. Commit.

### Task A3: de voorbeeldregeling

**Files:**
- Create: `backend/regels/mandaatregeling_voorbeeld/2026-01-01.yaml`
- Create: `backend/grip/mandates/__init__.py`, `backend/grip/mandates/regulations.py`
- Test: `backend/tests/regels/test_mandaatregeling_voorbeeld.py`, `backend/tests/mandates/test_regulations.py`

**Interfaces:**
- Produces (`grip.mandates.regulations`):
  - `@dataclass(frozen=True) class RegulationVersion: regulation_id: str; valid_from: date; yaml: str; sha256: str`
  - `def available() -> list[str]` (namen van de mappen in `backend/regels/` met een regeling)
  - `def versions(regulation_id: str) -> list[RegulationVersion]` (oplopend op `valid_from`)
  - `def version(regulation_id: str, valid_from: date) -> RegulationVersion`
- De regeling: parameters `functie` (string), `handeling` (string), `bedrag` (amount, eurocent). Uitkomsten `maximum` (amount, eurocent), `mandaat_dekt` (boolean: `bedrag <= maximum`), `mag_vaststellen` (boolean). Fictief, "naar het voorbeeld van het Mandaatbesluit BZK 2020". Maxima voor `offerte_aanvaarden`, in centen:

| functie | maximum |
|---|---|
| directeur-generaal | 1 000 000 000 |
| directeur agentschap | 500 000 000 |
| directeur | 200 000 000 |
| manager organisatie-eenheid | 50 000 000 |
| productmanager | 14 500 000 |
| programmadirecteur | 5 000 000 |
| afdelingshoofd | 3 000 000 |
| teamleider | 1 500 000 |

  Elke andere functie of handeling: maximum 0. `mag_vaststellen` is waar voor `directeur-generaal` en `directeur agentschap`.

- [ ] **Step 1:** tabeltest met `@needs_regelrecht`, via `regelrecht.evaluate`: (`afdelingshoofd`, `offerte_aanvaarden`, 3 000 000) -> `mandaat_dekt` waar; 3 000 001 -> onwaar; (`teamleider`, 1 500 000) -> waar; (`onbekend`, 1) -> onwaar en `maximum` 0; (`directeur`, `iets_anders`, 1) -> onwaar; `mag_vaststellen` waar voor `directeur agentschap`, onwaar voor `directeur`. Test voor `regulations`: `available()` bevat `mandaatregeling_voorbeeld`; `sha256` is de SHA-256 van de bytes van het bestand. Draai: faalt.
- [ ] **Step 2:** schrijf de YAML naar het voorbeeld van de fixtures in de RegelRecht-repo (SWITCH op `functie`, en een vergelijking voor `mandaat_dekt`), met `$schema` op `schema-v0.8.24`. Controleer operatornamen en `regulatory_layer` in `schema/v0.8.24/schema.json` op de vaste commit. Schrijf `regulations.py`.
- [ ] **Step 3:** draai de tests met het programma: slagen. Commit.
- [ ] **Step 4:** zet in `docs/bouwstenen.md` RegelRecht op "Deels" (engine gebouwd, regeling, nog niet in `decide`). Open PR A. Merge na groene CI.

## PR B: functies en het recht HR

### Task B1: het recht HR en de regel in `decide`

**Files:**
- Modify: `backend/grip/models/role.py` (`HR = "hr"` in `FUNCTIONS`)
- Create: `backend/grip/migrations/versions/0052_function_titles.py` (rol `hr`, label "HR", omschrijving "Legt vast welke functie iemand in de organisatie heeft."; tabel `person_function_title`)
- Create: `backend/grip/models/function_title.py`
- Modify: `backend/grip/access/types.py` (`Action.RECORD_FUNCTION_TITLE = "record_function_title"`), `backend/grip/access/decider.py`
- Test: `backend/tests/access/test_rules.py`, `backend/tests/access/test_matrix.py`, `backend/tests/access/conftest.py`

**Interfaces:**
- Produces: `PersonFunctionTitle(id, person_id, title: str, start_date: date, end_date: date | None, recorded_by_id: UUID | None, created_at)`, met check `end_date IS NULL OR end_date >= start_date`.
- Regel: `RECORD_FUNCTION_TITLE` op `Resource.person(pid)` is `allow("function:hr")` als `HR in subject.functions` en `pid != subject.person_id`; bij de eigen persoon `deny("own_person")`; anders `deny(_NO_GRANT)`.

- [ ] **Step 1:** tests: een persoon met `hr` mag het bij een ander, niet bij zichzelf; een beheerder zonder `hr` mag het niet. Voeg een `hr`-persoon toe aan `world.subjects` en een rij aan de MATRIX. Draai: faalt.
- [ ] **Step 2:** implementeer model, migratie, actie en regel. Draai: slaagt. Commit.

### Task B2: service, routes en lektest

**Files:**
- Create: `backend/grip/repositories/function_title.py`, `backend/grip/services/function_titles.py`, `backend/grip/schema/function_titles.py`
- Modify: `backend/grip/api/routes/people.py`
- Test: `backend/tests/services/test_function_titles.py`, `backend/tests/api/reference/test_function_titles_api.py`

**Interfaces:**
- Produces (`grip.services.function_titles`):
  - `def normalise(title: str) -> str`
  - `async def record(session, person_id: UUID, title: str, start_date: date, end_date: date | None, *, actor: Person) -> PersonFunctionTitle`
  - `async def end(session, title_id: UUID, end_date: date, *, actor: Person) -> PersonFunctionTitle`
  - `async def held_on(session, person_id: UUID, day: date) -> PersonFunctionTitle | None` (`start_date <= day` en `end_date` leeg of `>= day`)
  - `async def history(session, person_id: UUID) -> list[PersonFunctionTitle]`
- Routes: `GET /people/{person_id}/function-titles` (wie de persoon mag lezen), `POST /people/{person_id}/function-titles` en `POST /people/{person_id}/function-titles/{title_id}/end` (`RECORD_FUNCTION_TITLE`). Het antwoord geeft `may_record: bool` mee.

- [ ] **Step 1:** tests: `normalise("  Afdelings  Hoofd ")` geeft `"afdelings hoofd"`; een lege titel of langer dan 100 tekens weigert; een overlappende periode weigert met "Deze persoon heeft in die periode al een functie."; `held_on` op de einddatum geeft de functie, een dag later niet; vastleggen en beëindigen schrijven een auditregel (`entity="person_function_title"`). API: HR bij een ander 201, HR bij zichzelf 403, een gewone medewerker 403; een lezer zonder toegang tot de persoon ziet de functies niet (lektest, de klasse van het veld volgt die van de naam op het personenschema). Draai: faalt.
- [ ] **Step 2:** implementeer. Draai `just test-backend tests/services tests/api/reference tests/access tests/test_route_authorization_inventory.py`: slaagt. Commit.

### Task B3: scherm, voorbeelddata en docs

**Files:**
- Modify: `frontend/src/features/team/api.ts` (`FUNCTIONS`: `{id: 'hr', label: 'HR', description: 'Legt vast welke functie iemand in de organisatie heeft', farReaching: false}`), `frontend/src/layout/useViewer.ts` (`RIGHT_WORDS`), `frontend/src/features/team/PersonPage.tsx` (onderdeel "Functie")
- Modify: `backend/grip/dev/seed.py` (`ExamplePerson.function_title: str | None = None`; vastleggen vanaf 2025-01-01) en `backend/grip/dev/datasets/*.py` (functies naar de persona's; per voorbeeldinstantie een persoon met `hr`)
- Modify: `docs/toegang.md` (recht HR, de regel), `docs/domein.md` (tabel `person_function_title`)
- Test: `frontend/src/features/team/PersonPage.test.tsx`

**Interfaces:**
- Op de pagina van een persoon: een `Section` "Functie" met de huidige functie en de periode, en eerdere functies. Met `may_record` een knop "Functie vastleggen" die een `FormSheet` opent met de velden Functie, Vanaf en Tot (optioneel), en bij een huidige functie "Beëindigen". Zonder functie en zonder `may_record` staat het onderdeel er niet.
- Functies in de voorbeelddata, uit de persona's: ODI-AD, ODI-DIG en ODI-BV `directeur agentschap`; GLD-MGR `manager organisatie-eenheid`; GLD-VAK `afdelingshoofd`; GLD-PLAN `teamleider`; MIN-DG en EZK-DG `directeur-generaal`; MIN-DIR en NLDD-DIR `directeur`; PRG-DIR `programmadirecteur`; BHO-PM `productmanager`.

- [ ] **Step 1:** componenttest: met `may_record` staat de knop er, zonder niet; opslaan stuurt een POST met de genormaliseerde invoer. Draai: faalt.
- [ ] **Step 2:** implementeer volgens `docs/ontwerp.md` (`Page`, `Section`, `FormSheet`, `FormFields`, controleren pas bij opslaan). Draai `just test-frontend`, `just lint`, `just typecheck`: slaagt.
- [ ] **Step 3:** voorbeelddata en docs. Draai `just reset-db` en open de pagina van een persoon lokaal; meet in een zichtbaar browservenster: één linkerrand, afstanden uit de schaal, gelijke hoogte van bedieningselementen.
- [ ] **Step 4:** commit, open PR B, merge na groene CI.

## PR C: het mandaat in `decide`

### Task C1: een regeling kiezen en vaststellen

**Files:**
- Create: `backend/grip/migrations/versions/0053_mandate_adoption.py`, `backend/grip/models/mandate_adoption.py`, `backend/grip/repositories/mandate_adoption.py`
- Create: `backend/grip/mandates/service.py`
- Modify: `backend/grip/access/types.py` (`Action.ADOPT_MANDATE_REGULATION`), `backend/grip/access/relations.py`, `backend/grip/access/sql.py`, `backend/grip/access/decider.py`
- Create/Modify: routes en schema onder Instellingen (`backend/grip/api/routes/` bij de bestaande instellingen van de instantie)
- Test: `backend/tests/mandates/test_adoption.py`, `backend/tests/access/test_rules.py`

**Interfaces:**
- Instelling: `MANDATE_REGULATION = instance_settings.declare("mandate.regulation", "", one_of("", *regulations.available()), "Mandaatregeling")`; de beheerder kiest.
- `MandateAdoption(id, regulation_id: str, version: date, regulation_sha256: str, effective_from: date, function_title: str, adopted_by_id: UUID, adopted_at)`
- `async def adopt(session, version: date, effective_from: date, *, actor: Person) -> MandateAdoption` (de regeling uit de instelling; `function_title` is de functie van de actor op die dag; audit)
- `@dataclass(frozen=True) class InForce: regulation: RegulationVersion; adoption: MandateAdoption`
- `async def in_force(session, day: date) -> InForce | None` (laatste vaststelling met `effective_from <= day` voor de ingestelde regeling)
- Relatie: `async def may_adopt_mandate_regulation(self, person_id: UUID) -> bool` (de engine zegt `mag_vaststellen` voor de functie van vandaag). Regel: `ADOPT_MANDATE_REGULATION` is `allow("mandate:adopter")` of `deny(_NO_GRANT)`.

- [ ] **Step 1:** tests: iemand met `directeur agentschap` stelt vast en de vaststelling noemt versie, hash en functie; een `directeur` krijgt 403; `in_force` kiest de laatste vaststelling op of voor de dag en geeft `None` zonder vaststelling. Draai: faalt.
- [ ] **Step 2:** implementeer. Draai: slaagt. Commit.

### Task C2: dekt het mandaat dit bedrag

**Files:**
- Modify: `backend/grip/mandates/service.py`
- Test: `backend/tests/mandates/test_covers.py`

**Interfaces:**
- `@dataclass(frozen=True) class MandateOutcome: covered: bool; reason: str; maximum_cents: int; function_title: str | None; title_since: date | None; title_recorded_by_id: UUID | None; regulation_id: str; version: date; regulation_sha256: str; engine_version: str`
- `async def covers(session, person_id: UUID, act: str, amount_cents: int, day: date) -> MandateOutcome | None` (`None` zonder regeling in werking). `reason` is `covered`, `no_function_title`, `insufficient` of `unavailable`. De engine draait via `asyncio.to_thread`; uitkomsten worden onthouden per (hash, functie, handeling, bedrag).

- [ ] **Step 1:** tests (`@needs_regelrecht` waar de engine draait): `afdelingshoofd` en 3 000 000 gedekt, 3 000 001 niet; zonder functie `no_function_title`; een functie die gisteren eindigde `no_function_title`; het bestand na vaststellen gewijzigd (hash anders, via een kopie van `backend/regels` in `tmp_path`) `unavailable`; engine weg (`REGELRECHT_EVALUATE` naar een niet-bestaand pad) `unavailable`. Draai: faalt.
- [ ] **Step 2:** implementeer. Draai: slaagt. Commit.

### Task C3: `decide`, het scherm en de verklaring

**Files:**
- Modify: `backend/grip/access/relations.py` (`async def quote_mandate(self, person_id: UUID, quote_id: UUID) -> MandateOutcome | None`), `backend/grip/access/sql.py` (laadt `Quote.total_cents`, roept `covers(..., "offerte_aanvaarden", total, clock.today())`), `InMemoryRelationSource`
- Modify: `backend/grip/access/decider.py` (`_person_accepts_quote`)
- Modify: `backend/grip/proof/statement.py` (`Authority`: `regulation`, `regulation_version`, `regulation_sha256`, `engine_version`, alle optioneel), `backend/grip/proof/flow.py` (`_authority`), `backend/grip/proof/verify.py` (nieuwe velden accepteren)
- Modify: het scherm waar een ontvangen offerte wordt aanvaard, en het API-antwoord met de toestemmingen van die offerte
- Modify: `backend/grip/dev/datasets/*.py` (de voorbeeldinstanties stellen `mandaatregeling_voorbeeld` vast vanaf 2026-01-01)
- Modify: `docs/toegang.md`, `docs/bewijs.md`, `docs/bouwstenen.md` (RegelRecht "In gebruik")
- Test: `backend/tests/access/test_rules.py`, `backend/tests/proof/`, de API-test van het aanvaarden

**Interfaces:**
- Regel in `_person_accepts_quote`, na de controle op het soort resource en `instance_is_client`: `outcome = await self._relations.quote_mandate(...)`. `None`: de huidige regel met tekenbevoegde. `covered`: `allow(f"mandate:{outcome.regulation_id}@{outcome.version.isoformat()}")`. Anders: eerst de uitgenodigde ondertekenaar, dan `deny("mandate_insufficient")` of `deny("mandate_unavailable")`.
- Het API-antwoord geeft bij een geweigerd akkoord `accept_denied: "mandate_insufficient" | "mandate_unavailable" | None` en `mandate_maximum_cents: int | None`. Het scherm zegt bij `mandate_insufficient`: "Uw mandaat dekt dit bedrag niet. U mag offertes aanvaarden tot {bedrag}." en bij `mandate_unavailable`: "Het mandaat is nu niet te controleren. Probeer het later opnieuw."
- In de verklaring: `bevoegdheid.grondslag` is `"mandaat"`, `recht` is de functie, `sinds` het begin van de functie, `toegekend_door` wie haar vastlegde, met `regeling`, `regeling_versie`, `regeling_sha256` en `engine`. `MANDATE_NOTE` zegt bij deze grondslag dat het mandaat volgt uit de vastgestelde regeling en de functie, beide vastgelegd door de instantie zelf.

- [ ] **Step 1:** tests: een `afdelingshoofd` aanvaardt een offerte van 3 000 000 (reden `mandate:mandaatregeling_voorbeeld@2026-01-01`), niet een van 3 000 001 (`mandate_insufficient`); zonder vaststelling beslist het recht tekenbevoegde; met de engine weg `mandate_unavailable`; een uitgenodigde ondertekenaar tekent nog steeds. De verklaring van een akkoord op een mandaat heeft grondslag `mandaat` met de vier velden, en `python -m grip.proof.verify` keurt de bundel goed. Draai: faalt.
- [ ] **Step 2:** implementeer backend, scherm en voorbeelddata. Draai `just test`, `just lint`, `just typecheck`, `just contract-check`, `just datamodel-check`: slaagt.
- [ ] **Step 3:** speel het lokaal na met het programma en `just reset-db`: een programmadirecteur aanvaardt een offerte onder € 50.000 en ziet bij een grotere de melding; meet het scherm in een zichtbaar browservenster.
- [ ] **Step 4:** commit, open PR C, merge na groene CI.

### Task C4: de eigenaar van de organisatie geeft HR

**Files:**
- Modify: `backend/grip/access/types.py` (`Action.GRANT_HR = "grant_hr"`), `backend/grip/access/relations.py`, `backend/grip/access/sql.py`, `InMemoryRelationSource`, `backend/grip/access/decider.py`
- Modify: `backend/grip/api/routes/people.py` (toekennen en intrekken van het recht `hr` via `GRANT_HR` in plaats van `MANAGE_USERS`), `backend/grip/services/function_titles.py` (een vaststellende functie alleen door de eigenaar)
- Create: `backend/grip/mandates/owner.py` met de opdracht `python -m grip.mandates.owner <e-mailadres> <functie>`; recept `just eigenaar` in de `justfile`
- Modify: de voorbeelddata (de eerste eigenaar per voorbeeldinstantie via dezelfde functie als de opdracht), `docs/toegang.md`, `docs/lokaal.md` en `docs/uitrol-zad.md` (de eerste eigenaar zetten)
- Test: `backend/tests/access/test_rules.py`, `backend/tests/mandates/test_owner.py`, `backend/tests/api/reference/test_people_api.py`

**Interfaces:**
- Relatie: `async def is_organisation_owner(self, person_id: UUID) -> bool`: waar als de functie van de persoon vandaag volgens de ingestelde regeling (de versie in werking, of zonder vaststelling de nieuwste versie van de gekozen regeling) `mag_vaststellen` geeft. Zonder gekozen regeling of zonder engine: onwaar.
- Regel: `GRANT_HR` op `Resource.person(pid)` is `allow("organisation:owner")` als de actor eigenaar is, ook als `pid` de eigenaar zelf is; anders `deny(_NO_GRANT)`. De beheerder heeft geen uitzondering.
- `function_titles.record` en `end` weigeren met "Alleen de eigenaar van de organisatie legt deze functie vast." als de titel volgens de regeling `mag_vaststellen` geeft en de actor geen eigenaar is.
- Zodra er een vaststelling is, kiest alleen de eigenaar een andere regeling: het wijzigen van de instelling `mandate.regulation` weigert dan voor ieder ander, ook de beheerder, met "Alleen de eigenaar van de organisatie kiest een andere mandaatregeling." Zonder vaststelling kiest de beheerder de eerste regeling.
- `async def set_first_owner(session, email: str, title: str) -> PersonFunctionTitle`: legt de functie vast met `recorded_by_id` leeg en een auditregel met bron `bootstrap`; weigert als er al een eigenaar is.

- [ ] **Step 1:** tests: een eigenaar kent HR toe en trekt het in; een beheerder krijgt 403; HR legt `directeur-generaal` niet vast bij een ander; de eigenaar wel; `set_first_owner` werkt één keer en weigert daarna; na een vaststelling weigert het wijzigen van `mandate.regulation` door de beheerder en lukt het de eigenaar. Draai: faalt.
- [ ] **Step 2:** implementeer. Draai `just test`, `just lint`: slaagt. Commit.

## Bekende tussenstand

Tot taak C4 kent de beheerder het recht HR toe.

Tot stap 3 van het mandatenplan (de keten) kan de grip van de opdrachtnemer het mandaat niet zelf narekenen. Nodigt een tekenlink later een hele organisatie uit (stap 2), dan kan in de demo tot stap 3 iedereen van die organisatie tekenen. Dat is bewust.
