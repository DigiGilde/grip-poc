# Een moeder leest mee: de opdrachten van haar dochters onder Geld

Ontwerp. Datum: 29 november 2026. Status: gebouwd op keuzes van de ontwerper; de eigenaar van grip valideert ze (hij gaf daarvoor vooraf akkoord: "je mag zelf nu keuzes maken ... je mag dus ook gaan bouwen").

## 1. Waarom

Een moederinstantie haalt op wat haar dochters doen (ADR 0016). De dochter levert dat al: de operatie `getHandoverAssignments` (`GET /doorgifte/opdrachten`) geeft alle opdrachten met status, periode en bedragen, zonder namen van mensen, en alleen aan een peer met de rol moeder. Maar geen grip haalt het op en geen scherm toont het. Het Ministerie van BZK voorbeeld ziet daardoor niet hoe MOZa voorbeeld ervoor staat, ODI voorbeeld niet wat DigiGilde voorbeeld doet, en het Ministerie van EZK voorbeeld niet wat NLDD voorbeeld doet.

Het scenario "GDI, BZK en MOZa" (`docs/scenarios/gdi-bzk-moza.md`) beschrijft dit als het hart van de volgende stap. Dit ontwerp bouwt het eerste stuk: een moeder leest mee. GDI via BZK, volgen door NLDD en EZK, en de route van ODI en DigiGilde zijn latere stappen.

## 2. Doelen, niet-doelen, anti-doelen

**Doelen**

1. Onder Geld staat bij een instantie met dochters een onderdeel "Onderdelen": per dochter de opdrachten met status, periode, begroot en uitgeput.
2. De moeder haalt het op als iemand de pagina opent, bij elke dochter tegelijk, en bewaart niets (ADR 0053).
3. Is een dochter niet te bereiken, dan zegt de pagina dat bij die dochter ("Niet op te halen bij ..."), en tonen de andere dochters gewoon hun opdrachten.
4. Wie onder Geld de cijfers over alle opdrachten mag lezen, ziet het onderdeel: de beheerder en de lezer. De server beslist; de balk volgt.

**Niet-doelen**

- GDI leest via BZK mee (een doorgifte van de moeder naar haar opdrachtgever bestaat niet).
- Volgen door een andere partij dan de moeder.
- Bemensing, capaciteit, factuurgegevens en kosten van de dochter (de andere doorgifte-operaties).
- Een totaal over de eigen opdrachten en die van de dochters samen.

**Anti-doelen**

- Een oude stand die zich voordoet als de huidige: wat niet op te halen is, staat er niet.
- Namen van mensen bij de moeder.
- Een pagina die blijft hangen omdat één dochter niet antwoordt.

## 3. Wat er nu is

- De dochter: `grip/federation/routes.py:531` en `grip/federation/bridge/providers.py:359-388`. Alle opdrachten van de dochter, elke status, ook intern; per opdracht klasse A en B; een opdracht die niet te prijzen is, slaat de dochter over zonder melding. Alleen een peer met rol `parent` mag het vragen (`peers.py`, `require_caller`).
- De aanroep naar een andere grip: `OutwayClient.request` (`grip/federation/outway.py`), met de grant hash uit het register en een timeout van 20 seconden. Het patroon voor een fout staat in `api/routes/inspection.py` (`_pull`: niet gekoppeld, onbereikbaar, onbekend daar, slecht antwoord) en in `bridge/cost_items.py` (elk probleem wordt "niet op te halen").
- Het register: `Peer` met `role` (`child` is een dochter), `is_active`, `is_example`, `grant_hashes`; `usable_peers()` in `federation/peers.py` filtert actief en dezelfde kant van de grens tussen voorbeeld en echt werk.
- Geld: `frontend/src/features/money/MoneyPage.tsx` met rijen uit `moneyRows.ts`; wie alle cijfers leest, bepaalt `_sees_all_financial` in `api/routes/reports.py` (`READ` op alle opdrachten, klasse B).
- Op de demo-omgeving heeft BZK de dochter MOZa, ODI de dochter DigiGilde en EZK de dochter NLDD (`deploy/zad/fsc/bootstrap.sh`).

## 4. Het ontwerp

### 4.1 Ophalen (federatie, spoor B)

- Een bridge-functie `read_children(db, client) -> list[ChildReading]` in `grip/federation/bridge/handover.py`: de bruikbare peers met rol `child` en een grant voor `grip-opdrachtverkeer`, op naam gesorteerd; per dochter `getHandoverAssignments`, alle dochters tegelijk (`asyncio.gather`), elk met een eigen grens van 8 seconden. Een antwoord wordt tegen het schema gecontroleerd en uit contracttermen vertaald.
- `ChildReading`: de naam van de dochter, haar peer-id, `as_of`, de opdrachten (of niets), en een probleem: geen (gelukt), `unreachable` (geen antwoord, time-out, outway), `refused` (403: de dochter kent ons niet als moeder), `bad_answer` (geen geldig antwoord).
- Niets wordt bewaard; geen cache.

### 4.2 Wat de moeder toont (spoor A en de route)

- Een route `GET /api/reports/children`, alleen voor wie `_sees_all_financial` heeft (anders 403; een instantie zonder dochters geeft een lege lijst). Het antwoord is per klasse opgebouwd: opdrachtnaam, status, periode en organisaties zijn klasse A; begroot, uitgeput en het offertebedrag klasse B.
- Per dochter: de opdrachten, en twee totalen over de lopende opdrachten (status akkoord of in uitvoering): begroot en uitgeput. Concept, afgewezen en geannuleerd laat de moeder weg; aangevraagd en offerte uitgegeven staan als potentieel; afgerond en verantwoord als afgerond.
- Op Geld een rij "Onderdelen", alleen als er dochters zijn, met als korte waarde het aantal dochters. De pagina `/geld/onderdelen`: per dochter een sectie met de naam als kop, de totalen, en de opdrachten als rijen (naam, status als label, periode, "uitgeput € x van € y"). Bij een probleem: "Niet op te halen bij {naam}" met een korte reden, zonder cijfers.
- Geen link naar de opdracht bij de dochter: de moeder heeft daar geen account.

### 4.3 Wat de dochter weglaat

Een opdracht die de dochter niet kan prijzen, slaat ze over zonder melding. De moeder kan dat niet zien. Dit ontwerp verandert dat niet (het vraagt een wijziging van het contract); de pagina zegt onder de opdrachten van elke dochter dat de stand komt van het moment van ophalen, en de beperking staat in de documentatie.

## 5. Documentatie

- Een ADR: "Een moeder leest de opdrachten van haar dochters live onder Geld", met deze keuzes. Het nummer bij het schrijven (het volgende vrije op main).
- `docs/scenarios/gdi-bzk-moza.md`: Werkt het al? wordt "deels"; de stap van Coen wordt werkend beschreven.
- `docs/instanties/bzk.md`, `odi.md`, `ezk.md`: het punt "Een scherm voor een moeder" onder Wat grip hier nog niet kan vervalt of verandert.
- Personas die het onderdeel zien: de lezers en beheerders van BZK, ODI en EZK (onder meer MIN-FEZ, ODI-BC, EZK-FEZ): In Grip en Scenario's.
- `docs/toegang.md`: de rij Moeder zegt dat de moeder A en B leest en aantallen, geen namen (de code doet dat al; de tekst noemt C).

## 6. Keuzes van de ontwerper (akkoord van de eigenaar, 29 november 2026)

- Het onderdeel staat onder Geld, niet als eigen plek: het gaat om cijfers en de lezers van Geld zijn de mensen die het moeten zien.
- Alleen wie alle cijfers mag lezen, ziet het, niet iedereen bij de moeder.
- Lopend telt mee in de totalen; potentieel en afgerond staan erbij zonder totaal.
- 8 seconden per dochter, tegelijk opgehaald.
- Geen cache.
- De naam "Onderdelen" voor de dochters, omdat het woord dochter op het scherm vreemd is.

## 7. Wat aan de bouwer is

De vorm van de rijen binnen `docs/ontwerp.md`, de tekst van de redenen bij een probleem, en de tests met twee instanties (moeder en dochter) volgens `tests/federation/test_two_instances.py`.
