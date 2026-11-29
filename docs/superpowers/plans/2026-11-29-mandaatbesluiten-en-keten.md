# Mandaatbesluiten en de keten van ondermandaat (stap 1) Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Grip voert het financiële deel van het Mandaatbesluit BZK 2025 en het EZ-besluit uit met de engine van RegelRecht, volgt de keten van ondermandaat, en laat dat zien in de voorbeelden.

**Architecture:** De besluiten zijn RegelRecht-YAML onder `regels/nl/<laag>/<regeling>/<datum>.yaml` in de root, met de bijlage als tabel en de keten als tabelparameter. Grip legt ondermandaten vast (tabel `sub_mandate` plus een feit in de kroniek zonder leesmodel, zoals het tarievenboek), stelt per persoon de ketens samen en vraagt de engine per keten. `decide` aanvaardt een ontvangen offerte op de keten.

**Tech Stack:** Python 3 / FastAPI / SQLAlchemy / Alembic (backend), React + `@nldd/design-system` (frontend), RegelRecht `evaluate` CLI en BDD-testloper op de commit uit `backend/regelrecht.toml`, schema v0.8.24.

**Spec:** `docs/superpowers/specs/2026-11-29-mandaatbesluiten-en-keten-design.md` (richting: `docs/adr/0065-een-mandaat-volgt-uit-het-mandaatbesluit-en-de-keten.md`). Onderzoek en brontekst: `artifacts/mandaat-onderzoek/` (git-ignored, in deze worktree), met de Staatscourant als tekst in `artifacts/mandaat-onderzoek/bronnen/stcrt-*.txt`.

## Global Constraints

- Volg `CLAUDE.md` in de root: lagen (route, service, repository), `decide` voor elke toegang, elk veld één gegevensklasse, lektest per nieuw veld, geld in centen, UI en commits in het Nederlands, code in het Engels.
- Geen em dash of en dash, nergens. `trash`, nooit `rm`. Geen namen van echte personen, geen lokale paden. Geen regels met AI-vermelding in commits.
- Schema: `https://raw.githubusercontent.com/NederlandseDigitaleDienst/regelrecht/refs/tags/schema-v0.8.24/schema/v0.8.24/schema.json`. Geen velden of operaties die v0.8.24 niet kent, behalve het blok `grip_mandaat` op het hoogste niveau (de engine negeert het).
- Bedragen in de regelingen in eurocent (`type_spec: {unit: eurocent}`); in de bijlage de bedragen uit de Staatscourant, inclusief btw.
- Functienamen en organisatieonderdelen gaan de engine in als kleine letters zonder spaties aan de randen (`" Afdelingshoofd "` wordt `"afdelingshoofd"`); de tabellen in de YAML staan zo.
- De engine krijgt nooit een persoon, naam of e-mailadres: alleen functies, onderdelen, bedragen en booleans.
- Fail closed: engine weg, bestand gewijzigd na vaststelling, onleesbaar antwoord of een keten met een gat geeft geen mandaat (reden `mandate_unavailable` of geen keten).
- Uitvoernamen en parameters van de regelingen (contract tussen YAML en grip, letterlijk):
  - parameters: `handeling` (string), `organisatieonderdeel` (string), `functie` (string), `soort_verplichting` (string: `ict` of `overig`), `bedrag` (amount, eurocent), `keten` (array, kolommen: `positie` number, `functie` string, `organisatieonderdeel` string, `maximum_in_besluit` amount of leeg, `mag_verder_ondermandateren` boolean, `rechtstreeks_ondergeschikt` boolean, `instemming_vastgelegd` boolean);
  - uitvoer: `mandaat_uit_besluit` (boolean), `maximum_uit_besluit` (amount, leeg = geen maximum uit het besluit), `keten_toegestaan` (boolean), `maximum_via_keten` (amount, leeg = geen maximum), `bedrag_binnen_mandaat` (boolean), `medeondertekening_vereist` (boolean), `aantal_medeondertekenaars` (number), `medeondertekenaar_functies` (array van string), `maximumbedragen_bijlage` (array, kolommen `organisatieonderdeel`, `functie`, `maximum`).
- Organisatieonderdelen (letterlijk, kleine letters in de engine): `bzk kerndepartement en abd`, `odi`, `dg economie en digitalisering`, `dg digitale samenleving en overheid`.
- Instellingen: `mandate.regulations` (lijst van regeling-id's; de eerste is het besluit, de rest regelingen waarnaar het verwijst), `mandate.organisation_part`, `mandate.head_function`. `mandate.regulation` verdwijnt.

## Review Focus

1. Een functienaam met hoofdletters of spaties uit de seed of een formulier vindt toch zijn rij in de bijlage (Task 5, test `test_chain_rows_are_normalised`).
2. Een keten waarvan een schakel vandaag niet geldt (ingetrokken, functie van de gever beëindigd, ingangsdatum morgen) telt niet, ook niet als de rest klopt (Task 5, test `test_chain_with_a_broken_link_is_not_returned`).
3. Een beslissing op een dag vóór 23 februari 2026 rekent met de vastgestelde versie van 1 juli 2025, en de engine krijgt geen andere versie mee (Task 5, test `test_engine_gets_only_the_adopted_version`).
4. Een SG zonder maximum (`null`) is gedekt voor elk bedrag; `acceptance_refusal` en het scherm vallen niet om over `None` (Task 5, test `test_no_maximum_covers_any_amount`; Task 7, test van "Geen maximum in het besluit").
5. Een ondermandaat precies op € 50.000 vraagt geen instemming, een cent erboven wel (Task 2, scenario; Task 6, test `test_grant_above_50000_without_consent_is_refused`).

---

### Task 1: De regelingen in de indeling van RegelRecht

**Files:**
- Modify: `backend/grip/mandates/regulations.py`
- Move: `backend/regels/mandaatregeling_voorbeeld/2026-01-01.yaml` naar `backend/regels/nl/beleidsregel/mandaatregeling_voorbeeld/2026-01-01.yaml` (tijdelijk; Task 8 haalt haar weg)
- Test: `backend/tests/mandates/test_regulations.py`

**Interfaces:**
- Produces: `RegulationVersion(regulation_id: str, layer: str, valid_from: date, yaml: str, sha256: str)`; `available() -> list[str]`, `versions(regulation_id) -> list[RegulationVersion]`, `version(regulation_id, valid_from) -> RegulationVersion` met ongewijzigde betekenis; `directory_of(regulation_id: str) -> Path | None` (de map `nl/<laag>/<id>`). `REGULATIONS_DIR` blijft `backend/regels`. Bestanden in `scenarios/` en `engine.toml` zijn geen versies.

- [ ] **Step 1: Write the failing tests** `test_finds_a_regulation_under_its_layer` (een tijdelijke map met `nl/ministeriele_regeling/x/2025-07-01.yaml` via monkeypatch op `REGULATIONS_DIR` geeft `available() == ["x"]` en `versions("x")[0].layer == "ministeriele_regeling"`), `test_scenarios_are_not_versions` (een `x/scenarios/a.feature` en een `x/scenarios/2025-01-01.yaml` tellen niet), `test_two_layers_with_the_same_id_is_an_error` (`ValueError`).
- [ ] **Step 2: Run** `just test-backend tests/mandates/test_regulations.py -n 0`; expected FAIL.
- [ ] **Step 3: Implement** in `regulations.py`; verplaats het voorbeeldbestand met `git mv`.
- [ ] **Step 4: Run** `just test-backend tests/mandates -n 4`; expected PASS (de bestaande mandaattests blijven groen).
- [ ] **Step 5: Commit** `Regelingen in de indeling van RegelRecht: nl/<laag>/<regeling>/<datum>.yaml`

### Task 1b: De regelingen naar `regels/` in de root

Besluit van de opdrachtgever (29 november 2026): een regeling is geen backendcode; juristen, collega's en een traject in de editor van RegelRecht werken erop. De map gaat naar de root.

**Files:**
- Move (met `git mv`): `backend/regels/nl/` naar `regels/nl/`; `backend/regels/engine.toml` naar `backend/regelrecht.toml` (de commit van de engine hoort bij het bouwen van het image)
- Modify: `backend/grip/mandates/regulations.py` (`REGULATIONS_DIR` uit een instelling), `backend/grip/core/config.py` (instelling `REGULATIONS_DIR`), `backend/Dockerfile` (kopieer de tweede bouwbron `regels` naar `/app/regels`, zet `REGULATIONS_DIR=/app/regels`), `.github/workflows/docker.yml` (tweede bouwbron `regels=./regels` bij de backend), `.github/workflows/ci.yml` en `justfile` (pad van `regelrecht.toml`), het recept dat het image lokaal bouwt (zoek `podman build` of `docker build` in `justfile` en `deploy/`), de test die `engine.toml` met de Dockerfile vergelijkt
- Test: `backend/tests/mandates/test_regulations.py`

**Interfaces:**
- Produces: `REGULATIONS_DIR` volgt de instelling `REGULATIONS_DIR` (standaard `<repo>/regels`, berekend vanaf het pakket); alle functies van Task 1 ongewijzigd.

- [ ] **Step 1: Write the failing test** `test_regulations_dir_follows_the_setting` (met de instelling op een tijdelijke map vindt `available()` daar een regeling) en `test_default_is_regels_in_the_repo_root` (`REGULATIONS_DIR.name == "regels"` en `REGULATIONS_DIR.parent` bevat `backend`).
- [ ] **Step 2: Run**; expected FAIL.
- [ ] **Step 3: Implement**; bouw het image lokaal met podman en de tweede bouwbron (`podman build --build-context regels=./regels -f backend/Dockerfile backend`) en controleer dat `/app/regels/nl/beleidsregel/mandaatregeling_voorbeeld/2026-01-01.yaml` erin staat.
- [ ] **Step 4: Run** `just test-backend tests/mandates -n 4` met de engine; expected PASS.
- [ ] **Step 5: Commit** `Regelingen naar regels/ in de root; de commit van de engine naar backend/regelrecht.toml`

### Task 2: Het Mandaatbesluit BZK 2025 als regeling, met scenario's

**Files:**
- Create: `regels/nl/ministeriele_regeling/mandaatbesluit_bzk_2025/2025-07-01.yaml`, `.../2026-02-23.yaml`, `.../scenarios/{maximum_per_functie,ondermandaat_keten,samen_met}.feature`
- Create: recipe `regels-scenarios` in `justfile`; CI-stap in de workflow die de engine al bouwt (`.github/workflows/`, zoek de job die `just regelrecht` of de engine bouwt)
- Test: `backend/tests/mandates/test_mandaatbesluit_bzk.py`

**Interfaces:**
- Produces: regeling-id `mandaatbesluit_bzk_2025` met de parameters en uitvoer uit Global Constraints.

Inhoud (bron: `artifacts/mandaat-onderzoek/mandaatbesluit-bzk-2025.md` en `bronnen/stcrt-2025-29696.txt`, `stcrt-2026-8144.txt`, `stcrt-2026-24207.txt`; vorm: `artifacts/mandaat-onderzoek/regelrecht-modelling.md` paragraaf 7 en `skelet-mandaatbesluit.yaml`):
- Hoofdniveau: `$id`, `regulatory_layer: MINISTERIELE_REGELING`, `bwb_id: BWBR0051453`, `stcrt_id`, `url` naar `https://zoek.officielebekendmakingen.nl/stcrt-2025-29696.html`, `valid_from`, `legal_basis` naar `algemene_wet_bestuursrecht` art. `10:3`, `10:9`, `10:12`, blok `grip_mandaat` (zie spec, "Grondslag en RFC-042").
- Artikelen met letterlijke tekst: 1.1, 1.2, 3.3, 3.4, 4.4, 4.5, 4.6, 5.7 (in de versie van 2026-02-23; 5.6 in die van 2025-07-01), 5.8/5.9, 6.4, 6.5, 6.6, 7.6, 7.7, 7.8, 9.4; de overige artikelen mogen weg (optie B: alleen het financiële deel en wat het uitlegt). `B1` met de volledige Bijlage 1, een rij per functie.
- Uitvoerbaar: `maximumbedragen_bijlage` (B1), `mandaat_uit_besluit` en `maximum_uit_besluit` (wie rechtstreeks uit het besluit mandaat heeft: `secretaris-generaal` zonder maximum, en per onderdeel de functie die het hoofdstuk over pSG, DG, algemeen directeur of directeur noemt met zijn rij in B1), `keten_toegestaan`, `maximum_via_keten`, `bedrag_binnen_mandaat` (7.7, 7.8: hooguit 3 schakels; schakel 2 alleen als schakel 1 `mag_verder_ondermandateren` en `rechtstreeks_ondergeschikt`; elke schakel vanaf 1 heeft een rij in B1; `instemming_vastgelegd` vereist als het bedrag van de schakel, eigen of uit B1, boven 5000000 ligt; maximum = laagste niet-lege over de schakels), en de drie uitvoer van 3.3 lid 2 (`secretaris-generaal`, `ict`, boven 1000000000: 1 medeondertekenaar uit `plaatsvervangend secretaris-generaal` of `directeur-generaal`).
- `handeling` wordt niet gefilterd: elke waarde valt onder "aangaan van verplichtingen en doen van uitgaven"; de actie noemt dat in haar `legal_basis`.

- [ ] **Step 1: Write the failing test** `test_bzk_decree_validates_and_answers`: laadt beide versies via `regulations.versions("mandaatbesluit_bzk_2025")`, valideert ze tegen het schema (download in de test is niet toegestaan: gebruik de kopie die de engine-build ophaalt, of sla de schemavalidatie over als die niet lokaal is en laat de engine het doen), en vraagt met de engine (`needs_regelrecht`): ODI-teamleider via keten `[directeur odi, manager organisatie-eenheid, teamleider]` met `mag_verder_ondermandateren` en `rechtstreeks_ondergeschikt` waar, instemming waar, bedrag 1500000 geeft `bedrag_binnen_mandaat` waar en `maximum_via_keten == 1500000`; bedrag 1500001 onwaar; SG met `ict` en 1000000001 geeft `medeondertekening_vereist` waar en `aantal_medeondertekenaars == 1`; SG met 1000000000 onwaar; `maximum_uit_besluit` van de SG is leeg.
- [ ] **Step 2: Run** `REGELRECHT_REQUIRED=1 REGELRECHT_EVALUATE=<engine> just test-backend tests/mandates/test_mandaatbesluit_bzk.py -n 0`; expected FAIL.
- [ ] **Step 3: Write the YAML** (beide versies; ze verschillen in de vernummering van hoofdstuk 5 en in B1: COO SSC-ICT, RvIG afdelingsmanager, Dienst van de Huurcommissie).
- [ ] **Step 4: Write the scenarios** in de grammatica van `bdd/grammar.yaml` van RegelRecht: maximum per functie (ODI directeur 500000000, BZK kerndepartement directeur 200000000), keten die mag, te lange keten, verder zonder toestemming, functie buiten B1, ondermandaat boven het bedrag van de gever (het laagste wint), € 50.000 precies zonder instemming (mag) en 5000001 zonder instemming (mag niet), 3.3 lid 2 op en boven de grens.
- [ ] **Step 5: Add** `just regels-scenarios`: draait in de bron van de engine (`backend/.regelrecht/<commit>/src/packages/engine`) `REGULATION_PATH=<repo>/regels BDD_BUCKET=corpus cargo test --test bdd`; en een CI-stap die dat recept draait.
- [ ] **Step 6: Run** de test en `just regels-scenarios`; expected PASS.
- [ ] **Step 7: Commit** `Het Mandaatbesluit BZK 2025 als regeling: bijlage, ondermandaat en samen met`

### Task 3: Het EZ-besluit, het tijdelijke besluit digitale zaken en het ondermandaatbesluit van de DG ED

**Files:**
- Create: `regels/nl/ministeriele_regeling/besluit_mandaat_volmacht_machtiging_ezk/2025-08-01.yaml`, `.../2026-02-23.yaml`, scenarios
- Create: `regels/nl/beleidsregel/ondermandaatbesluit_dg_economie_en_digitalisering_2026/<datum uit het besluit>.yaml`, scenarios
- Create: `regels/nl/beleidsregel/tijdelijk_besluit_digitale_zaken_ezk_2026/2026-02-23.yaml`, scenarios
- Test: `backend/tests/mandates/test_besluiten_ezk.py`

**Interfaces:**
- Consumes: `mandaatbesluit_bzk_2025` (Task 2) via `source.regulation` in het tijdelijke besluit.
- Produces: dezelfde parameters en uitvoer als Task 2, voor drie regeling-id's.

Inhoud (bron: `artifacts/mandaat-onderzoek/mandaatbesluit-ezk.md`, `bronnen/stcrt-2025-40897.txt`, `stcrt-2026-11188.txt`, `stcrt-2026-35850.txt`, `stcrt-2026-24099.txt`): EZ-besluit `bwb_id: BWBR0052019`; `mandaat_uit_besluit` waar voor `secretaris-generaal`, `plaatsvervangend secretaris-generaal` en het hoofd van dienst van een onderdeel uit art. 1 onderdeel d, zonder maximum; geen gezamenlijke bevoegdheid (uitvoer altijd onwaar, 0, leeg). Ondermandaatbesluit DG ED: onderdeel `dg economie en digitalisering`, `directeur` 200000000, `mt-lid van een directie` 10000000, `hoofd stafbureau` 3000000; een schakel daaruit is positie 1 met `mag_verder_ondermandateren` onwaar, en een keten langer dan 2 mag niet. Tijdelijk besluit: onderdeel `dg digitale samenleving en overheid` neemt de rijen van `bzk kerndepartement en abd` uit `maximumbedragen_bijlage` van `mandaatbesluit_bzk_2025` over (art. 1, letterlijke tekst), en de ketenregels van BZK.

- [ ] **Step 1: Write the failing test** `test_ezk_decrees_answer`: SG EZ heeft `maximum_uit_besluit` leeg; directeur onder DG ED via keten `[directeur-generaal, directeur]` gedekt tot 200000000; een derde schakel geeft `keten_toegestaan` onwaar; directeur onder DG DSO (tijdelijk besluit, met `mandaatbesluit_bzk_2025` in `extra_laws`) heeft maximum 200000000.
- [ ] **Step 2: Run**; expected FAIL.
- [ ] **Step 3: Write the YAML and scenarios.**
- [ ] **Step 4: Run** de test en `just regels-scenarios`; expected PASS.
- [ ] **Step 5: Commit** `Het EZ-besluit, het tijdelijke besluit digitale zaken en het ondermandaatbesluit van de DG ED als regelingen`

### Task 4: Ondermandaat vastleggen

**Files:**
- Create: `backend/grip/models/sub_mandate.py`, migratie `backend/grip/migrations/versions/0054_sub_mandate.py` (neem het volgende vrije nummer op main), `backend/grip/repositories/sub_mandate.py`, `backend/grip/mandates/sub_mandates.py`
- Modify: `backend/grip/chronicle/facts.py` (twee feiten zonder leesmodel), `backend/grip/chronicle/words.py` (woorden voor de tijdlijn), auditregels zoals bij `person_function_title`
- Test: `backend/tests/mandates/test_sub_mandates.py`

**Interfaces:**
- Produces: model `SubMandate` (tabel `sub_mandate`): `id`, `giver_id`, `giver_function`, `receiver_id`, `receiver_function`, `organisation_part`, `maximum_cents: int | None`, `may_pass_on: bool`, `effective_from: date`, `decision_reference: str` (alleen in de rij), `consent_function: str | None`, `consent_on: date | None`, `consent_reference: str | None` (alleen in de rij), `recorded_by_id`, `recorded_at`, `withdrawn_on: date | None`, `withdrawn_by_id`, `withdrawn_at`.
- Produces: `SubMandateRepository.active_for_receiver(receiver_id: UUID, day: date) -> list[SubMandate]`, `.get(id) -> SubMandate | None`, `.given_by(giver_id, day) -> list[SubMandate]`.
- Produces: `sub_mandates.record_grant(session, *, giver: Person, giver_function: str, receiver: Person, receiver_function: str, organisation_part: str, maximum_cents: int | None, may_pass_on: bool, effective_from: date, decision_reference: str, consent: Consent | None, recorded_by: Person | None) -> SubMandate` en `sub_mandates.record_withdrawal(session, sub_mandate: SubMandate, *, on: date, by: Person | None) -> SubMandate`; `Consent(function: str, on: date, reference: str)`. Deze functies schrijven de rij en het feit; ze beslissen niet wie het mag (Task 6) en vragen de engine niet.
- Feiten: `ondermandaat_verleend`, `ondermandaat_ingetrokken`, via `grip.chronicle.writer.record_without_rows` met `subject_id` = het id van het ondermandaat en `assignment_id=None`, zoals `grip/chronicle/rates.py` het tarievenboek vastlegt. Velden van het feit: alles uit de rij behalve `decision_reference` en `consent_reference` (getypte tekst, CLAUDE.md). Het feit noemt de gever en de vastlegger apart.

- [ ] **Step 1: Write the failing tests** `test_grant_writes_row_and_fact` (feit met `giver_id`, `recorded_by_id`, zonder `decision_reference`), `test_withdrawal_ends_the_sub_mandate` (`active_for_receiver` op de dag van intrekken leeg), `test_future_grant_is_not_active_today`, `test_owner_records_for_a_giver` (vastlegger is niet de gever).
- [ ] **Step 2: Run**; expected FAIL.
- [ ] **Step 3: Implement** model, migratie, repository, service, feiten en woorden.
- [ ] **Step 4: Run** `just test-backend tests/mandates tests/chronicle -n 4` en `just kroniek-check` op een geseede testdatabase als dat recept die feiten raakt; expected PASS.
- [ ] **Step 5: Commit** `Ondermandaat vastleggen: tabel, feit in de kroniek, intrekken`

### Task 5: De keten, de engine en het mandaat van een persoon

**Files:**
- Create: `backend/grip/mandates/chain.py`
- Modify: `backend/grip/mandates/service.py` (instellingen, vaststellen per regeling, `covers`, `reach`, `quote_deciders`, `acceptance_refusal`, eigenaar), `backend/grip/mandates/owner.py`, `backend/grip/mandates/insight.py`, `backend/grip/access/sql.py` en `relations.py` waar ze het mandaat of de eigenaar lezen
- Create: `backend/grip/mandates/adopt_cli.py` en recipe `vaststellen REGELING GELDIG_VANAF INGANGSDATUM` in `justfile`
- Test: `backend/tests/mandates/test_chain.py`, aanpassen: bestaande tests in `backend/tests/mandates/`

**Interfaces:**
- Consumes: Task 1 (`regulations`), Task 4 (`SubMandateRepository`), `function_titles.held_on`, `Person.manager_id`.
- Produces in `chain.py`:
  - `@dataclass(frozen=True) class Link: position: int; person_id: UUID; function_title: str; organisation_part: str; maximum_cents: int | None; may_pass_on: bool; direct_report: bool; consent_recorded: bool; sub_mandate_id: UUID | None; since: date`
  - `async def chains_of(session: AsyncSession, person_id: UUID, day: date) -> list[tuple[Link, ...]]`: van de persoon omhoog via ondermandaten die op `day` gelden (ingang op of voor `day`, niet ingetrokken, gever en ontvanger hebben op `day` de genoemde functie), tot een schakel op positie 0: een persoon wiens functie in het eigen onderdeel `mandaat_uit_besluit` heeft. Een persoon met mandaat uit het besluit heeft ook een keten van één schakel. Hooguit 4 schakels zoeken, bescherming tegen een kring. `direct_report` is `receiver.manager_id == giver_id`.
  - `def engine_rows(chain: tuple[Link, ...]) -> list[dict[str, Any]]`: de parameter `keten`, genormaliseerd.
- Produces in `service.py`:
  - `MANDATE_REGULATIONS` (`mandate.regulations`, lijst), `ORGANISATION_PART` (`mandate.organisation_part`), `HEAD_FUNCTION` (`mandate.head_function`); `MANDATE_REGULATION` verdwijnt, met alles wat erop leunde.
  - `async def laws_in_force(session, day) -> LawsInForce | None` met `LawsInForce(main: InForce, others: tuple[InForce, ...])`; elke regeling uit de lijst heeft een eigen vaststelling, alle met geldige hash, anders `RegulationChanged`.
  - `async def judge(session, chain: tuple[Link, ...], act: str, amount_cents: int, kind: str, day: date) -> Judgement` met `Judgement(chain_allowed: bool, maximum_cents: int | None, covered: bool, joint_required: bool, co_signers: int, co_signer_functions: tuple[str, ...], regulation_id: str, version: date, regulation_sha256: str, engine_version: str, receipt: Mapping[str, Any])`. Eén `evaluate`-aanroep: `law_yaml` = de vastgestelde versie van het besluit, `extra_laws` = de vastgestelde versies van de andere regelingen, nooit een andere versie. De breaker en de cache uit `service.py` blijven (sleutel met de hash van alle regelingen en de rijen van de keten).
  - `MandateOutcome` krijgt `chain: tuple[Link, ...]` en `joint_required: bool`; `maximum_cents: int | None` (None = geen maximum). `covers` neemt de keten met `covered` waar en het hoogste maximum (None wint). Zonder keten: reden `insufficient`, maximum 0.
  - Eigenaar van de organisatie: wie op de dag `mandate.head_function` heeft. `may_adopt` en de regels rond `mag_vaststellen` verdwijnen; `ADOPT_MANDATE_REGULATION` laat niemand toe (het platform stelt vast via `just vaststellen`, met bron "platform" en `adopted_by_id` leeg).
  - Een functie die in het eigen onderdeel `mandaat_uit_besluit` heeft, of de functie van het hoofd is, legt alleen de eigenaar vast (zoals nu bij een vaststellende functie). `just eigenaar <e-mail> <functie>` blijft de eerste eigenaar zetten en weigert een functie die niet `mandate.head_function` is.
- [ ] **Step 1: Write the failing tests** `test_chains_of_follows_sub_mandates_to_the_decree`, `test_chain_with_a_broken_link_is_not_returned` (drie varianten: ingetrokken, functie van gever beëindigd, ingang morgen), `test_chain_rows_are_normalised`, `test_engine_gets_only_the_adopted_version` (nep-`evaluate` vangt de aanvraag: één `law_yaml` met `valid_from` van de vaststelling, `extra_laws` zonder andere versie van hetzelfde besluit), `test_no_maximum_covers_any_amount`, `test_owner_is_the_head_function_holder`, `test_nobody_adopts_through_decide`, en met de echte engine (`needs_regelrecht`): ODI-teamleider via twee ondermandaten aanvaardt een offerte van € 15.000 en niet van € 15.000,01.
- [ ] **Step 2: Run**; expected FAIL.
- [ ] **Step 3: Implement**; pas de bestaande tests aan op de nieuwe instellingen (geen `mag_vaststellen`, geen `mandate.regulation`).
- [ ] **Step 4: Run** `REGELRECHT_REQUIRED=1 just test-backend -n auto` (hele backend); expected PASS.
- [ ] **Step 5: Commit** `Mandaat volgt de keten: engine per keten, vastgestelde versies, eigenaar uit het hoofd van het onderdeel`

### Task 6: Toegang en API voor ondermandaat en het mandaat van een persoon

**Files:**
- Modify: `backend/grip/access/types.py`, `decider.py`, `sql.py`, `relations.py`; `backend/grip/api/routes/` (nieuw bestand `sub_mandates.py`, aanpassen `mandate_regulation.py`); `backend/grip/schema/mandates.py`; inventaristest van de routes
- Test: `backend/tests/mandates/test_sub_mandate_api.py`, `backend/tests/mandates/test_mandate_screen_api.py`

**Interfaces:**
- Consumes: Task 4, Task 5.
- Produces acties: `GRANT_SUB_MANDATE = "grant_sub_mandate"` (de gever voor zichzelf als een van zijn ketens vandaag `mag_verder_ondermandateren` toelaat of hij mandaat uit het besluit heeft, en de eigenaar voor elke gever; reden `mandate:giver` of `organisation:owner`), `WITHDRAW_SUB_MANDATE = "withdraw_sub_mandate"` (de gever, wie boven hem in een van zijn ketens staat, de eigenaar), `READ_PERSON_MANDATE = "read_person_mandate"` (de persoon zelf, wie in zijn keten staat, de eigenaar, de beheerder). Gegevensklasse: dezelfde als de functie van een persoon.
- Produces routes:
  - `GET /api/people/{person_id}/mandate` -> `{chains: [{links: [{position, person_id, person_name, function_title, organisation_part, maximum_cents|null, may_pass_on, since, sub_mandate_id|null}], maximum_cents|null}], may_grant: bool}`.
  - `POST /api/people/{person_id}/sub-mandates` (ontvanger = `person_id`) met `{giver_id, giver_function, receiver_function, maximum_cents|null, may_pass_on, effective_from, decision_reference, consent: {function, on, reference}|null}`; 201. De service vraagt de engine of de nieuwe keten mag (`keten_toegestaan`); zo niet 422 "Dit ondermandaat past niet in het besluit." met de reden van de engine in `detail` als die er is.
  - `POST /api/sub-mandates/{id}/withdrawal` met `{on}`; 200.
  - `POST .../mandate-regulation/trials` neemt `function_title` of `person_id`, plus `kind` (`ict` of `overig`, standaard `overig`); het antwoord krijgt `chain` (de schakels van de keten die rekende, bij een persoon), `joint_required`, `co_signers`, `co_signer_functions`; `maximum_cents` mag `null` zijn.
  - `GET .../mandate-regulation` krijgt `organisation_part`, `head_function`, `sources` (lijst `{title, url}` uit de regelingen) en `regulations` (de lijst); `may_choose` en vaststellen via de API verdwijnen.
- [ ] **Step 1: Write the failing tests** voor elke route: toegestaan, 403 voor een lezer met lektest (geen `chains`, geen `maximum_cents` in een 403), `test_grant_above_50000_without_consent_is_refused` (BZK-onderdeel, 5000001 zonder instemming: 422), `test_grant_exactly_50000_without_consent_is_allowed`, `test_receiver_must_hold_the_function_today`, `test_withdraw_by_someone_above_in_the_chain`.
- [ ] **Step 2: Run**; expected FAIL.
- [ ] **Step 3: Implement.**
- [ ] **Step 4: Run** de hele backend met de engine verplicht; expected PASS.
- [ ] **Step 5: Commit** `Ondermandaat geven en intrekken via de API, het mandaat van een persoon`

### Task 7: De schermen

**Files:**
- Modify: `frontend/src/features/mandates/` (api.ts, MandateRegulationPage.tsx, TrialSection.tsx, tests)
- Create: `frontend/src/features/mandates/PersonMandateSection.tsx` (+ test), ingehangen op de pagina van een persoon (zoek waar de functie van een persoon wordt getoond: `frontend/src/features/people/`)
- Test: de bestaande vitest-bestanden van `features/mandates` en de persoon

**Interfaces:**
- Consumes: de routes en velden van Task 6.

Wat het scherm doet (spec, Schermen; regels in `docs/ontwerp.md`):
- Mandaatregeling: onderdeel en hoofd in de omschrijving onder de titel; een sectie "Bronnen" met de links; de tabel per functie toont "Geen maximum in het besluit" bij `null`; geen knop Stel vast en geen Kies regeling meer; "Vastgesteld door het platform" waar geen persoon vaststelde.
- Proberen: keuze tussen functie en persoon (persoon via de bestaande persoonskiezer), en een keuze soort verplichting (Overig, ICT). De uitkomst toont de schakels als lijst (functie, van wie, tot welk bedrag) en, als `joint_required`, "Samen met: <functies>".
- Persoon, onderdeel Mandaat: de ketens met hun schakels; knop "Ondermandaat geven" (FormSheet: gever, functie van de ontvanger, bedrag optioneel, mag verder doorgeven, ingangsdatum, kenmerk van het besluit, instemming met functie, datum en kenmerk) en per ondermandaat "Intrekken" (bevestiging, datum). Alleen wat het antwoord toestaat (`may_grant`, en per schakel of intrekken mag).
- [ ] **Step 1: Write the failing tests** (render en tekst, zoals de bestaande tests): "Geen maximum in het besluit", de bronnenlinks, geen "Stel vast", de schakels in de proef, "Samen met", de sectie Mandaat met en zonder `may_grant`.
- [ ] **Step 2: Run** `cd frontend && npx vitest run src/features/mandates src/features/people`; expected FAIL.
- [ ] **Step 3: Implement.**
- [ ] **Step 4: Run** vitest, `just lint`, `just typecheck`; expected PASS. Meet het scherm in een zichtbaar browservenster (CLAUDE.md, Schermen).
- [ ] **Step 5: Commit** `Schermen: bronnen en keten bij de mandaatregeling, het mandaat van een persoon`

### Task 8: De voorbeelden (zonder BZK)

**Files:**
- Modify: `backend/grip/dev/seed.py`, `backend/grip/dev/datasets/{odi,gdi,programma,ezk,nldd}.py`
- Delete (met `git rm`): `regels/nl/beleidsregel/mandaatregeling_voorbeeld/`; tests die haar gebruiken krijgen een eigen kleine regeling in `backend/tests/mandates/regels/` via monkeypatch op `REGULATIONS_DIR`
- Test: `backend/tests/dev/` (de seedtests)

**Interfaces:**
- Consumes: Tasks 4 en 5 (`record_grant`, instellingen, vaststellen met bron platform).

Per instantie (spec, De voorbeelden), namen verzonnen, functies zoals het besluit ze noemt, leidinggevenden gezet zodat `direct_report` klopt:
- `voorbeeld` (DigiGilde): onderdeel `odi`, hoofd `directeur`; de directeur van ODI als persoon; merkmanager als `manager organisatie-eenheid` met ondermandaat (boven € 50.000, met instemming van functie `directeur-generaal`), een collega zonder financieel mandaat; Gwen Generaal verdwijnt als eigenaar of krijgt een functie die bij ODI past.
- `odi`: onderdeel `odi`, hoofd `directeur`; één directeur, twee managers organisatie-eenheid (een onder en een boven € 50.000), een afdelingshoofd en een teamleider een schakel verder.
- `programma` (MOZa) en `gdi`: onderdeel `bzk kerndepartement en abd`, hoofd `secretaris-generaal`; programmadirecteur als `directeur` met ondermandaat aan een `programmamanager`.
- `ezk`: regelingen `[besluit_mandaat_volmacht_machtiging_ezk, tijdelijk_besluit_digitale_zaken_ezk_2026, mandaatbesluit_bzk_2025]`, onderdeel `dg digitale samenleving en overheid`, hoofd `directeur-generaal`; een SG als persoon, de DG DSO, een directeur met ondermandaat.
- `nldd`: als `ezk`; de directeur van NLDD met ondermandaat aan een afdelingshoofd; de DG DSO als persoon.
- Elke instantie: de regelingen vastgesteld door het platform, beide versies van het BZK-besluit met hun eigen ingangsdatum.
- [ ] **Step 1: Write the failing tests** `test_each_example_has_an_owner_and_a_chain` (per dataset: eigenaar bestaat; minstens één persoon met een keten van 2 schakels of meer; met de engine: die persoon aanvaardt tot zijn maximum).
- [ ] **Step 2: Run**; expected FAIL.
- [ ] **Step 3: Implement.**
- [ ] **Step 4: Run** de hele backend met de engine verplicht, en `just seed --reset` per dataset op een wegwerpdatabase; expected PASS.
- [ ] **Step 5: Commit** `Voorbeelden op de echte besluiten: ODI, DigiGilde, MOZa, GDI, EZK en NLDD`

### Task 9: BZK voorbeeld (na de merge van PR #56)

**Files:**
- Modify: `backend/grip/dev/datasets/bzk.py`

Wacht tot PR #56 op main staat (`gh pr view 56 --json state`), rebase dan op main. Onderdeel `bzk kerndepartement en abd`, hoofd `secretaris-generaal`; een SG en een pSG (nieuw), de DG Digitalisering en Overheidsorganisatie, een directeur, een afdelingshoofd met ondermandaat. Raak de lijnregel van #56 in `backend/grip/access/` niet aan.

- [ ] **Step 1: Extend** `test_each_example_has_an_owner_and_a_chain` met `bzk`; expected FAIL.
- [ ] **Step 2: Implement**; **Step 3: Run** als Task 8; **Step 4: Commit** `BZK voorbeeld: SG, pSG en een keten van ondermandaat`

### Task 10: Documentatie

**Files:**
- Modify: `docs/mandaten.md` (opnieuw), `docs/domein.md` (Begrippen), `docs/openstaand.md`, `docs/toegang.md`, `docs/adr/README.md`, `docs/uitrol-zad.md` en `docs/lokaal.md` waar ze `just eigenaar` of Stel vast noemen, `ontwikkelportaal/src/lib/chapters.mjs` als een pagina verschuift

Inhoud: spec, Documentatie. Elke Staatscourant-bron als link `https://zoek.officielebekendmakingen.nl/stcrt-<jaar>-<nummer>.html`, elk BWB-nummer als link `https://wetten.overheid.nl/<BWBR>`. In `openstaand.md` de punten voor RegelRecht als "Niet gemeld", met RFC-042 en ons model als voorbeeld om terug te geven; optie A; vaststellen door een persoon met mandaat; de vrijstelling in 7.7 lid 5; de eigen besluiten van het DG DSO vanaf 1 januari 2027.

- [ ] **Step 1: Write.**
- [ ] **Step 2: Run** `just ontwikkelportaal`; expected "geen problemen".
- [ ] **Step 3: Commit** `Documentatie: mandaatbesluiten, de keten, begrippen en bronnen`
