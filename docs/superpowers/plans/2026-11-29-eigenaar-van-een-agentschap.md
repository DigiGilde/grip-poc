# De eigenaar van een agentschap leest mee: bouwplan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** BZK leest als eigenaar van het agentschap ODI de eigen opdrachten per stuk en de andere opdrachten van ODI als totalen, en alleen de continuïteitsverantwoordelijke ziet dat.

**Architecture:** Twee nieuwe peerrollen, `owner` (bij het agentschap) en `agency` (bij de eigenaar), die ook als tegenpartij gelden. Het agentschap geeft een nieuwe operatie `getOwnerOverview` met de eigen opdrachten en onderdrukte totalen. De eigenaar leest die live onder Geld, Onderdelen, beslist via `decide()` met de functie die bij de peer als `continuity_function` staat.

**Tech Stack:** FastAPI, SQLAlchemy en Alembic, Pydantic, het contract `grip-opdrachtverkeer` (OpenAPI en JSON Schema), React met `@nldd/design-system`, pytest en vitest.

**Spec:** `docs/superpowers/specs/2026-11-29-eigenaar-van-een-agentschap-design.md`

## Global Constraints

- Volg CLAUDE.md: code en commentaar in het Engels, UI-teksten en commits in het Nederlands, geen em- of en-dash.
- Elke toegangsbeslissing loopt via `decide()`; antwoordschema's per gegevensklasse; een lektest op API-niveau bij elk nieuw veld; elke route in `backend/tests/test_route_authorization_inventory.py`.
- Geld in centen, rekenregels uit `grip.calc`; niets opslaan wat afgeleid is (de totalen worden live berekend).
- Peerrollen: `owner` en `agency`. UI: "Eigenaar" en "Agentschap".
- Peerveld: `continuity_function` (vrije tekst, mag leeg). Vergelijken als bij `DIRECTOR_TITLE`: hoofdletters en witruimte genegeerd (`function_titles.normalise`).
- Operatie `getOwnerOverview`, `GET /doorgifte/eigenaar`, `x-grip-caller: owner`, `x-grip-data-class: [A, B]`, schema `doorgifte-eigenaar`. Het contract gaat naar 1.3.0, of naar het eerstvolgende vrije nummer als 1.3.0 op main al bestaat.
- Groepen per opdrachtgever: `overheid` (de organisatie heeft een TOOI-URI) en `derden`. Groepen per merk: het agentschap zelf of een eenheid met `parent_id` naar het agentschap en zonder `instance_uri`.
- Kleine groep: minder dan **3** lopende opdrachten (aanvaard, in uitvoering). Die toont geen bedragen. Is in een indeling precies één groep klein, dan verliest ook de kleinste andere groep haar bedragen.
- Lopend = `accepted`, `in_progress`. Potentieel = `requested`, `quoted`. Afgerond = `completed`, `accounted`. Dat zijn de groepen van `services/children.py`.
- De reden in de beslissing bij de eigenaar is `relation:continuity`.
- De ADR krijgt nummer 0066; 0065 is in gebruik bij de sessie van de mandaatbesluiten.
- Schermtests neemt een persoon op; schrijf geen synthetische UI-interacties. Unittests van helpers en types mogen.
- Geen namen van echte personen en geen lokale paden.

## Review Focus

1. **Een agentschap zonder andere opdrachten:** de delen zijn leeg, en er komt geen fout. Het scherm toont geen lege kop (Toon niet wat er niet is). De test zit in Task 4 en Task 6.
2. **Een peer die van `counterpart` naar `agency` of `owner` gaat terwijl er nog een offerte loopt:** aanvraag, offerte, akkoord en opvragen van de uitputting werken zoals bij een tegenpartij. De test zit in Task 1.
3. **Een continuïteitsfunctie die gisteren eindigde:** die persoon leest vandaag niets meer, en Geld verdwijnt uit de balk. De test zit in Task 5.
4. **Een `owner` die `getHandoverAssignments` aanroept, of een `parent` die `getOwnerOverview` aanroept:** dat geeft 403. De test zit in Task 4.
5. **Een opdracht die niet te prijzen is** (`CalcError`): ze telt mee in `zonder_bedrag` en in het aantal, niet in de bedragen, en er komt geen 500. De test zit in Task 4.

---

### Task 1: De rollen eigenaar en agentschap, en het veld continuity_function

**Files:**
- Modify: `backend/grip/federation/models.py` (`PEER_ROLE_OWNER = "owner"`, `PEER_ROLE_AGENCY = "agency"` in `PEER_ROLES`; kolom `continuity_function: Mapped[str] = mapped_column(String(300), default="", server_default="")`)
- Create: `backend/grip/migrations/versions/0055_peer_owner_agency.py` (CHECK `role_valid` opnieuw met de nieuwe rollen; de kolom)
- Modify: `backend/grip/access/types.py` (`PeerRole.OWNER`, `PeerRole.AGENCY`)
- Modify: `backend/grip/federation/peers.py` (`_INSTANCE_ROLES` met beide rollen; `_ROLES_FOR_CALLER["owner"] = frozenset({PEER_ROLE_OWNER})`)
- Modify: `backend/grip/services/client_side.py` (`_CONTRACTOR_ROLES` met beide)
- Modify: `backend/grip/access/decider.py`: elke test op `PeerRole.COUNTERPART in roles` geldt ook voor `OWNER` en `AGENCY`; zoek ook naar `PEER_ROLE_COUNTERPART` en `"counterpart"` in `backend/grip` en beslis per plek
- Modify: `backend/grip/services/peer_registry.py`, `backend/grip/api/routes/peers.py` en het schema van de peer: `continuity_function` lezen en tonen, maar **niet** wijzigen via `PATCH`/`PUT register` door de beheerder (dat komt in Task 2); de rol is wel te kiezen
- Modify: `frontend/src/features/peers/` (de rolnamen "Eigenaar" en "Agentschap" in de labels en de keuzelijst)
- Test: `backend/tests/api/peers/test_peer_roles_owner_agency.py`, `backend/tests/access/test_owner_agency_counterpart.py`

**Interfaces:**
- Produces: `PEER_ROLE_OWNER`, `PEER_ROLE_AGENCY`, `PeerRole.OWNER`, `PeerRole.AGENCY`, `Peer.continuity_function: str`.

- [ ] **Stap 1:** schrijf de tests die falen.
  - `test_a_peer_can_be_owner_or_agency`: aanmaken met elke rol geeft 201; een onbekende rol geeft 422.
  - `test_owner_and_agency_act_as_counterpart`: voor elk van de twee rollen geeft de peer-tak van `decide()` hetzelfde als `counterpart` op `peer_is_client_of` en `peer_is_contractor_of`. Dat geldt voor het lezen van klasse A, en voor klasse B met `financial_inspection` aan.
  - `test_continuity_function_is_not_set_by_patch`: een `PATCH` met `continuity_function` als beheerder verandert het veld niet (422 of genegeerd, kies één en test het).
- [ ] **Stap 2:** draai `just test-backend tests/api/peers tests/access -q` en zie ze falen.
- [ ] **Stap 3:** bouw de rollen, de migratie, het model, de rolsets en de labels in de frontend.
- [ ] **Stap 4:** draai `just test-backend -q` (heel) en `cd frontend && npx vitest run`. Alles slaagt.
- [ ] **Stap 5:** commit "Koppelingen: de rollen eigenaar en agentschap".

### Task 2: Wie de continuïteitsfunctie vastlegt

**Files:**
- Modify: `backend/grip/access/types.py` (`Action.SET_CONTINUITY_FUNCTION = "set_continuity_function"`)
- Modify: `backend/grip/access/decider.py`:
  - `SET_CONTINUITY_FUNCTION` op `Resource.instance()` alleen voor `is_organisation_owner`, met reden `organisation:owner`.
  - Bij `RECORD_FUNCTION_TITLE` telt een titel die genormaliseerd gelijk is aan de `continuity_function` van een peer met rol `agency` als een titel die alleen de eigenaar van de organisatie vastlegt, net als `is_adopting_title`.
- Modify: `backend/grip/access/relations.py`, `backend/grip/access/sql.py`: `is_continuity_title(title: str) -> bool` op het protocol, in SQL en in het geheugen.
- Modify: `backend/grip/api/routes/peers.py`: `PUT /api/peers/{peer_row_id}/continuity-function`, body `{"continuity_function": str}`. Alleen voor een peer met rol `agency`, anders 422. Het auditlog krijgt de oude en de nieuwe waarde, met de actor.
- Modify: `backend/tests/test_route_authorization_inventory.py`
- Test: `backend/tests/api/peers/test_continuity_function.py`

**Interfaces:**
- Consumes: Task 1.
- Produces: `Action.SET_CONTINUITY_FUNCTION`; `RelationSource.is_continuity_title(title) -> bool`; de route.

- [ ] **Stap 1:** schrijf de tests die falen.
  - `test_the_organisation_owner_sets_the_continuity_function`: dat geeft 200, en het auditlog bevat de oude en de nieuwe waarde.
  - `test_a_beheerder_may_not_set_it`: 403.
  - `test_only_an_agency_peer_has_one`: een peer met rol `counterpart` geeft 422.
  - `test_hr_may_not_record_the_continuity_title`: HR legt de titel "Plaatsvervangend  directeur-generaal Vastgoed en Bedrijfsvoering Rijk" vast bij iemand; die titel staat genormaliseerd als `continuity_function`. Dat geeft 403. De eigenaar van de organisatie mag het wel, maar niet voor zichzelf.
- [ ] **Stap 2:** draai die tests en zie ze falen.
- [ ] **Stap 3:** bouw de actie, de relatie, de route en de inventaris.
- [ ] **Stap 4:** draai `just test-backend -q`. Alles slaagt.
- [ ] **Stap 5:** commit "Koppelingen: de continuïteitsfunctie legt de eigenaar van de organisatie vast".

### Task 3: Het contract, versie 1.3.0

**Files:**
- Modify: `backend/grip/federation/contract/opdrachtverkeer/v1/openapi.yaml`, met de operatie uit de Global Constraints en `info.version`
- Create: `backend/grip/federation/contract/schemas/doorgifte-eigenaar.schema.json`
- Create: een voorbeeld in `backend/grip/federation/contract/examples/` (domeinen `.example`, geen echte namen of bedragen)
- Modify: `contract/CHANGELOG.md` (onder 1.3.0), `contract/package.json` (versie), `backend/grip/services/terms.py` (`"owner-overview": "doorgifte-eigenaar"`), `docs/termen.md`
- Regenereer wat `just build` in de contractmap maakt (`vocabulaire/`, `context.jsonld`)

**Vorm van `doorgifte-eigenaar`** (velden in het Nederlands, zoals de rest van het contract):

```
{
  peilmoment: date-time,
  eigen: [ resultaat zoals in doorgifte-opdrachten ],
  per_opdrachtgever: [ groep ],   // soort: "overheid" | "derden"
  per_merk: [ groep ]             // merk: organisatie-ref (naam, unit_key)
}
groep = {
  soort | merk,
  lopend: integer, potentieel: integer, afgerond: integer,
  zonder_bedrag: integer,
  begroot?: bedrag, uitputting?: bedrag   // weg bij een kleine of onderdrukte groep
}
```

- [ ] **Stap 1:** schrijf het schema, de operatie en het voorbeeld.
- [ ] **Stap 2:** draai `just contract-check`. Het slaagt, en het voorbeeld valideert tegen het schema.
- [ ] **Stap 3:** commit "Contract 1.3.0: de doorgifte aan de eigenaar van een agentschap".

### Task 4: Het agentschap geeft het overzicht

**Files:**
- Create: `backend/grip/services/agency_overview.py`
  - Een pure functie `group_totals(rows: Sequence[OverviewRow], key: Callable[[OverviewRow], str]) -> list[GroupTotals]`.
  - Een pure functie `suppress(groups: list[GroupTotals], minimum: int = 3) -> list[GroupTotals]`.
  - Een functie `async def owner_overview(db, owner_peer: Peer) -> dict[str, Any]`.
  - `OverviewRow` draagt status, soort opdrachtgever, merk-ref, begroot en gebruikt in centen of `None`.
- Modify: `backend/grip/federation/bridge/providers.py` (`get_owner_overview` en registratie in `PROVIDERS`)
- Modify: `backend/grip/federation/routes.py` (`GET /doorgifte/eigenaar`, `require_caller("getOwnerOverview")`)
- Modify: `backend/grip/access/types.py` (`ResourceKind.AGENCY_TOTALS`, `Resource.agency_totals()`)
- Modify: `backend/grip/access/decider.py`:
  - Een peer met rol `OWNER` leest klasse A en B van een opdracht alleen als `peer_is_client_of`, zonder `financial_inspection`, met reden `relation:owner`.
  - `AGENCY_TOTALS` klasse B leest alleen een `OWNER`.
  - `_parent_reads` blijft ongewijzigd.
- Test: `backend/tests/services/test_agency_overview.py` (puur, zonder database), `backend/tests/federation/test_owner_overview.py`

**Interfaces:**
- Consumes: Task 1 en 3.
- Produces: het antwoord van `getOwnerOverview` volgens `doorgifte-eigenaar`.

**Welke opdrachten:**
- Alleen opdrachten waarvan de opdrachtnemer het agentschap zelf is (`instance_uri` is de eigen basis-URI), of een eenheid met `parent_id` naar die organisatie en zonder `instance_uri`.
- Opdrachten waarvan de eigenaar de opdrachtgever is, gaan naar `eigen` en niet in de groepen.
- Bedragen komen uit `pricing.assignment_overview`, zoals `_totals` in `providers.py`. Een `CalcError` of `DomainError` geeft `None`; die opdracht telt dan in `zonder_bedrag`.

- [ ] **Stap 1:** schrijf de pure tests die falen.
  - `test_a_group_below_three_shows_no_amounts`: groepen van 1 en 4 lopend. De groep van 1 heeft geen bedragen. De groep van 4 verliest ze ook, als enige andere groep.
  - `test_secondary_suppression_takes_the_smallest_other_group`: groepen van 2, 3 en 5. Die van 2 en 3 zijn zonder bedragen, die van 5 heeft ze.
  - `test_no_small_group_keeps_all_amounts`: 3 en 4 hebben allebei bedragen.
  - `test_unpriced_counts_without_amount`: 4 lopend, waarvan 1 met `None`. Dan `lopend == 4`, `zonder_bedrag == 1`, en de bedragen zijn de som van 3.
  - `test_potential_and_done_are_counted_without_amounts`.
- [ ] **Stap 2:** schrijf de federatietests die falen, met twee instanties volgens `tests/federation/test_two_instances.py`.
  - `test_owner_gets_own_assignments_and_totals`: `eigen` bevat alleen de opdracht met de eigenaar als opdrachtgever. `per_opdrachtgever` en `per_merk` bevatten die opdracht niet.
  - `test_a_contractor_unit_with_its_own_grip_does_not_count`.
  - `test_an_assignment_the_agency_gives_does_not_count`.
  - `test_an_agency_without_other_assignments_answers_empty_groups`.
  - `test_parent_may_not_call_owner_overview` en `test_owner_may_not_call_handover_assignments`: allebei 403.
  - `test_unpriceable_assignment_does_not_fail`: met een opdracht die `CalcError` geeft, komt er 200.
- [ ] **Stap 3:** draai ze en zie ze falen.
- [ ] **Stap 4:** bouw de service, de provider, de route en de decider-takken.
- [ ] **Stap 5:** draai `just test-backend -q` en `just contract-check`. Alles slaagt.
- [ ] **Stap 6:** commit "Agentschap: het overzicht voor de eigenaar, met onderdrukte kleine groepen".

### Task 5: De eigenaar leest het agentschap

**Files:**
- Modify: `backend/grip/federation/bridge/handover.py`:
  - `agency_peers(db) -> list[Peer]` (rol `agency`, bruikbaar, met grant `grip-opdrachtverkeer`).
  - Een lezing van `getOwnerOverview` met dezelfde tijdslimiet, validatie en problemen als `read_children`.
- Modify: `backend/grip/services/children.py`: een `AgencyOverview` naast `ChildOverview`. `eigen` gaat door dezelfde groepering Lopend, Potentieel en Afgerond, met dezelfde terugval op het offertebedrag. De groepen gaan ongewijzigd door.
- Modify: `backend/grip/schema/children.py`:
  - `AgencyGroupOut`: soort of merknaam, de aantallen en optioneel begroot en uitgeput. Begroot en uitgeput zijn klasse B.
  - `AgencyOut`: naam, as_of, problem, de eigen opdrachten in de vorm van `ChildOut`, `by_client` en `by_unit`.
  - Op het antwoord van `GET /api/reports/children` komt een lijst `agencies`.
- Modify: `backend/grip/api/routes/reports.py`: de route en `/count` tellen agentschappen mee die de lezer mag lezen.
- Modify: `backend/grip/access/relations.py`, `backend/grip/access/sql.py`: `holds_continuity_function(person_id: UUID, peer_id: str, day: date) -> bool`, in het protocol, in SQL en in het geheugen.
- Modify: `backend/grip/access/decider.py`, in `_person_reads_child`:
  - Is de peer een `agency`, dan leest alleen wie `holds_continuity_function`, met reden `relation:continuity`.
  - De lezers van alle cijfers en `relation:client_line` gelden niet voor een agentschap.
- Modify: `backend/grip/api/routes/auth.py`: `reads_children` is ook waar voor wie een agentschap leest.
- Modify: `docs/toegang.md` (een rij Eigenaar van een agentschap, en de resources)
- Test: `backend/tests/access/test_continuity_reader.py`, `backend/tests/api/reports/test_agencies.py`

**Interfaces:**
- Consumes: Task 1, 2 en 4.
- Produces: `agencies` in `GET /api/reports/children`; `RelationSource.holds_continuity_function`.

- [ ] **Stap 1:** schrijf de tests die falen.
  - `test_the_continuity_function_holder_reads_the_agency`.
  - `test_a_lezer_and_the_client_line_do_not_read_the_agency`: dezelfde lezer leest een dochter wel.
  - `test_a_function_that_ended_yesterday_reads_nothing`: `/count` geeft 0, `reads_children` onwaar, en de route geeft 403.
  - `test_the_title_matches_ignoring_case_and_spaces`.
  - `test_amounts_leave_the_answer_without_class_b`: een lektest. Zonder klasse B staan er geen `budgeted` of `used` in de groepen en de opdrachten.
  - `test_an_unreachable_agency_shows_its_problem`.
- [ ] **Stap 2:** draai ze en zie ze falen.
- [ ] **Stap 3:** bouw het.
- [ ] **Stap 4:** draai `just test-backend -q`. Alles slaagt.
- [ ] **Stap 5:** commit "Onderdelen: de continuïteitsverantwoordelijke leest het agentschap".

### Task 6: Het scherm

**Files:**
- Modify: `frontend/src/features/money/children.ts` (de types `Agency` en `AgencyGroup`; `fetchChildren` geeft `agencies`; helpers voor de rijen van een groep)
- Modify: `frontend/src/features/money/ChildrenPage.tsx`, met per agentschap een `Section`:
  - als titel de naam, met "Stand van {datum}";
  - **Van ons**: Lopend, Potentieel en Afgerond, zoals bij een dochter;
  - **Andere opdrachtgevers** en **Per merk**: per groep een rij met het aantal, plus `KeyFigures` met Begroot en Uitgeput als die er zijn.
- De woorden voor de soorten: "Overheid", "Derden". Een kop zonder groepen staat er niet. Een probleem toont `StateNotice state="unreachable"`, zoals bij een dochter.
- Test: `frontend/src/features/money/children.test.ts` (de helpers: aantallen, bedragen weg, lege delen)

**Interfaces:**
- Consumes: de vorm van `AgencyOut` uit Task 5.

- [ ] **Stap 1:** schrijf de unittests van de helpers die falen: `agencyGroupRows`, en een groep zonder bedragen geeft geen bedragtekst.
- [ ] **Stap 2:** draai `cd frontend && npx vitest run src/features/money` en zie ze falen.
- [ ] **Stap 3:** bouw de types, de helpers en de pagina met `Page` en `Section`, zonder pixels. Lees `docs/ontwerp.md`.
- [ ] **Stap 4:** draai `npx vitest run`, `npx tsc --noEmit -p .` en `npm run lint`. Alles slaagt.
- [ ] **Stap 5:** commit "Onderdelen: het blok van een agentschap".

### Task 7: Voorbeelddata van ODI, uitrol en documentatie

**Files:**
- Modify: `backend/grip/dev/datasets/odi.py` en `chain.py`:
  - twee merken zonder eigen grip onder ODI, "Rijksconsultants voorbeeld" en "Intercoach voorbeeld" (`parent` odi, eigen `unit_key`, geen `instance_uri`);
  - een stichting zonder TOOI-URI;
  - opdrachten van EZK voorbeeld en van die stichting, met een merk of ODI als opdrachtnemer.
  - Samen moet in één indeling een groep onder 3 vallen en één erboven liggen. Dan zijn de onderdrukking en de tweede onderdrukking te zien.
  - Raak `datasets/bzk.py` niet aan.
- Modify: `deploy/local/fsc-bootstrap.sh` (`b o agency`, `o b owner`) en `deploy/zad/fsc/bootstrap.sh` (`relations_of`: `b) ... o:agency`, `o) b:owner ...`). De `continuity_function` van BZK voor ODI zet de bootstrap op "plaatsvervangend directeur-generaal Vastgoed en Bedrijfsvoering Rijk". Kijk hoe de bootstrap de peer registreert, en voeg het veld toe aan die stap van de bootstrap (`_require_bootstrap`). Dat is een eigen pad voor de bootstrap, niet de route van de beheerder.
- Create: `docs/adr/0066-de-eigenaar-van-een-agentschap-leest-eigen-opdrachten-en-totalen.md` (status voorgesteld, met context, besluit en gevolgen uit de spec)
- Modify:
  - ADR 0064: de zin dat ODI bij BZK geen dochter is, krijgt een verwijzing naar 0066.
  - `docs/instanties.md`, `docs/instanties/bzk.md`, `docs/instanties/odi.md`: de koppeling, wat de demo nu volgt en de merken.
  - `docs/uitrol-zad.md`.
  - `docs/personas/ODI-*.md` waar de koppeling met BZK staat.
  - `ontwikkelportaal/src/lib/chapters.mjs`: het plan en de ADR, als het portaal ADR's zo opneemt.
- Test: `backend/tests/dev/test_odi_dataset.py`: de seed van `odi` geeft opdrachten met minstens één kleine groep en één grote groep in `per_opdrachtgever` of `per_merk`.

- [ ] **Stap 1:** schrijf de datasettest die faalt.
- [ ] **Stap 2:** bouw de data, de bootstrap en de documentatie.
- [ ] **Stap 3:** draai `just test-backend -q`. Bouw het portaal met `cd ontwikkelportaal && npm run build && npm run check`. Draai `bash -n` op beide bootstrapscripts. Alles slaagt.
- [ ] **Stap 4:** commit "Voorbeelddata en uitrol: BZK is eigenaar van ODI".

### Task 8 (na de PR van de mandaatbesluiten): BZK en de echte proef

Begint pas als de PR van de sessie van de mandaatbesluiten op main staat, met Vera Vastgoed (`vera.vastgoed`), de functie "plaatsvervangend directeur-generaal Vastgoed en Bedrijfsvoering Rijk" en de SG als leidinggevende.

- [ ] Rebase op main. Controleer dat de functie van Vera genormaliseerd gelijk is aan de `continuity_function` uit de bootstrap.
- [ ] Persona `docs/personas/MIN-PDG-VBR.md` (of de code die de sessie van de mandaatbesluiten koos) met "In Grip": zij leest ODI onder Geld, Onderdelen.
- [ ] Proef met lokale FSC-instanties (`deploy/local`): log in als Vera bij BZK en open Geld, Onderdelen. Het blok van ODI toont Van ons, Andere opdrachtgevers en Per merk, met een groep zonder bedragen. Log in als Coen (lezer). Die ziet ODI niet.
- [ ] Meet het scherm in een zichtbaar browservenster, zoals `docs/ontwerp.md` vraagt.
- [ ] Commit "BZK: de continuïteitsverantwoordelijke van ODI in de voorbeelddata".
