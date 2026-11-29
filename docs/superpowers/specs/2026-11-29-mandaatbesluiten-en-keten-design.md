# Mandaatbesluiten en de keten van ondermandaat: ontwerp

Stap 1 van vier. De richting voor alle vier staat in [ADR 0065](../../adr/0065-een-mandaat-volgt-uit-het-mandaatbesluit-en-de-keten.md); deze spec beschrijft wat stap 1 bouwt.

## Waarom

Grip rekent sinds ADR 0063 met een verzonnen mandaatregeling: per functie een bedrag, één artikel. Het Rijk werkt anders. Een minister geeft in een mandaatbesluit mandaat aan functies, met per organisatieonderdeel een maximum per verplichting, en wie mandaat heeft geeft een deel door aan wie onder hem werkt (ondermandaat). De opdrachtgever van grip wil dat grip het echte besluit uitvoert en die keten volgt, voor BZK en voor EZK, zodat de voorbeelden laten zien hoe het werkelijk gaat. Het onderzoek staat in `artifacts/mandaat-onderzoek/` (niet in git).

## Doelen

- Het **Mandaatbesluit BZK 2025** en het **Besluit mandaat, volmacht en machtiging EZ 2025** (sinds 2026 "EZK 2026") als regelingen in het formaat van RegelRecht, met de artikeltekst letterlijk en een verwijzing naar Staatscourant en BWB.
- Uitvoerbaar is het financiële deel: wie verplichtingen aangaat en uitgaven doet, tot welk bedrag, het ondermandaat en de gezamenlijke bevoegdheid. De rest van het besluit staat erin als tekst.
- Ondermandaat geven en intrekken in grip, als feit in de kroniek, met wie het gaf, aan wie, tot welk bedrag en of verder doorgeven mag.
- Een ontvangen offerte aanvaarden volgens de keten (de plek waar grip nu al een mandaat vraagt).
- De voorbeelden van BZK, ODI, DigiGilde, MOZa en GDI op het BZK-besluit; EZK en NLDD op het EZ-besluit, met personen die de echte functies nabootsen (verzonnen namen).
- Documentatie met bronverwijzingen en een uitleg van de begrippen.

## Geen doel (latere stappen, eigen spec)

- Stap 2: inkoopfacturen (opvoeren, prestatieverklaring, akkoord via de keten, afkeuren met vervolgactie, overrulen).
- Stap 3: gezamenlijke bevoegdheid in die stroom (twee akkoorden). Stap 1 rekent haar al uit; ze wordt nog nergens afgedwongen behalve bij een ontvangen offerte (zie Gezamenlijke bevoegdheid).
- Stap 4: een offerte uitgeven binnen het mandaat.
- De personele en overige bevoegdheden uit het besluit uitvoerbaar maken (optie A). Ze staan als tekst in de regeling en als kandidaat in `openstaand.md`.
- Een regeling vaststellen door een persoon met mandaat. Voorlopig doet het platform dat (zie Vaststellen).

## Anti-doelen

- Grip rekent geen regel na en kent geen bedrag uit eigen code: wat het besluit zegt, komt uit de engine.
- Geen persoon in een regeling of in de invoer van de engine: de engine krijgt functies en bedragen, nooit namen (het receipt bewaart de invoer letterlijk).
- Een keten die niet te controleren is, geeft geen mandaat (fail closed, zoals nu).
- Geen echte namen van personen in de voorbeelden.

## Aanpak

Gekozen: **optie B**, het financiële deel uitvoerbaar, de rest als tekst (opdrachtgever, 29 november 2026). Overwogen: A, het hele besluit uitvoerbaar (veel werk voor wat grip niet gebruikt); C, de voorbeeldregeling houden met echte bedragen (de opdrachtgever wil het echte besluit).

**RFC-042 als basis, met een eigen versie.** RegelRecht heeft nog geen constructie voor mandaat. RFC-042 ("Bevoegdheid als resolvebare graaf", Proposed, niet gebouwd) stelt voor: een mandaatbesluit is zelf een regeling; mandaat gaat naar een functie, nooit naar een persoon; ondermandaat is een keten met een vlag `submandate_allowed`; de uitkomst is bevoegd, onbevoegd of onbepaald. Grip neemt die begrippen over en voegt toe wat RFC-042 mist en een echt besluit nodig heeft: een maximum per verplichting per organisatieonderdeel, de lengte van de keten, gezamenlijke bevoegdheid, en een grens die bij ondermandaat nooit boven die van de gever uitkomt. Omdat schema v0.8.24 geen `mandate`-blok kent, staat het uitvoerbare deel in gewone artikelen (zie Regelingen). Wat grip toevoegt, komt in `openstaand.md` als voorbeeld dat we aan RegelRecht kunnen teruggeven.

## Bronnen

| Bron | Vindplaats | Wat grip ervan gebruikt |
|---|---|---|
| Algemene wet bestuursrecht, afdeling 10.1.1 | BWBR0005537, art. 10:1 tot en met 10:12 | De grondslag: mandaat (10:1), ondermandaat (10:9), volmacht voor privaatrechtelijke handelingen (10:12) |
| Mandaatbesluit BZK 2025 | BWBR0051453; Stcrt. 2025, 29696 | Hoofdstukken 3 tot en met 7, Bijlage 1 |
| Wijziging Bijlage 1 | Stcrt. 2026, 8144 (terugwerkend tot 1 juli 2025) | Bijlage 1 |
| Wijziging | Stcrt. 2026, 24207 (terugwerkend tot 23 februari 2026, deels later) | Vernummering in hoofdstuk 5, Bijlage 1 |
| Besluit mandaat, volmacht en machtiging EZ 2025 | BWBR0052019; Stcrt. 2025, 40897 | Art. 1, 6, 13 tot en met 16 |
| Wijzigingen | Stcrt. 2026, 11188 (naam EZK 2026), 24094, 25183 | Idem |
| Ondermandaatbesluit DG Economie en Digitalisering 2026 | Stcrt. 2026, 35850 | De bedragen onder die DG (zie EZK) |
| Tijdelijk besluit mandaat, volmacht en machtiging digitale zaken EZK 2026 | Stcrt. 2026, 24099 | Het mandaat bij het DG DSO en NLDD tot er een eigen besluit is (zie EZK) |
| Regeling financieel beheer van het Rijk | Stcrt. 2018, 16621, art. 5 en 10 | Stap 2 (functiescheiding, prestatieverklaring) |
| RFC-042 van RegelRecht | `docs/src/content/rfcs/rfc-042.md` in de repo van RegelRecht | De begrippen |

Elke regeling noemt haar vindplaats in `url`, `bwb_id` of `stcrt_id`, en per artikel de url van het artikel. De BWB-nummers komen uit de zoekdienst van de BWB (`zoekservice.overheid.nl`); `wetten.overheid.nl` weert geautomatiseerde clients.

## Regelingen

### Indeling

Bestanden komen in `backend/regels/nl/<laag>/<regeling>/<geldig-vanaf>.yaml`, met scenario's in `<regeling>/scenarios/*.feature`. Dat is de indeling van RegelRecht: hun testloper en een traject in hun editor vinden de bestanden dan. `backend/grip/mandates/regulations.py` leest de nieuwe indeling; `mandaatregeling_voorbeeld` verdwijnt (zie Overgang).

| Regeling | Laag | Versies |
|---|---|---|
| `mandaatbesluit_bzk_2025` | `MINISTERIELE_REGELING`, `bwb_id: BWBR0051453` | `2025-07-01` (basis met Bijlage 1 uit 8144), `2026-02-23` (met 24207) |
| `besluit_mandaat_volmacht_machtiging_ezk` | `MINISTERIELE_REGELING`, `bwb_id: BWBR0052019` | `2025-08-01` (basis), `2026-02-23` (11188), en de latere wijzigingen als ze iets veranderen wat grip uitvoert |
| `ondermandaatbesluit_dg_economie_en_digitalisering_2026` | `BELEIDSREGEL`, `stcrt_id` | de datum uit het besluit |
| `tijdelijk_besluit_digitale_zaken_ezk_2026` | `BELEIDSREGEL`, `stcrt_id` | `2026-02-23` |

Het ondermandaatbesluit van de DG heeft geen BWB-nummer en het schema vraagt dat wel bij `MINISTERIELE_REGELING`; `BELEIDSREGEL` is de laag zonder die eis. Dat RegelRecht geen laag voor een mandaatbesluit heeft, is een punt voor `openstaand.md` (RFC-042 stelt `MANDAATBESLUIT` voor).

### Wat uitvoerbaar is

Per besluit, naar het advies uit het onderzoek naar RegelRecht:

- **De bijlage als tabel.** Een artikel `B1` met de rijen van Bijlage 1 in `definitions` (organisatieonderdeel, functie, maximum in eurocent), als uitvoer van type `array`. Een rij in het besluit die meer functies noemt ("Middenmanager, programmamanager, afdelingshoofd en bureauhoofd") wordt een rij per functie, met hetzelfde bedrag en een opmerking die de rij noemt. Opzoeken gaat met `FOREACH` en `filter`.
- **Drie soorten maximum.** Een functie met mandaat uit het besluit en een rij in de bijlage heeft dat bedrag. Een functie met mandaat uit het besluit zonder rij (de SG bij BZK; de SG en de hoofden van dienst bij EZ) heeft **geen maximum uit het besluit**: alleen het budget begrenst haar, en dat kent grip niet. De uitvoer is dan leeg (`null`), het scherm zegt "Geen maximum in het besluit", en `maximum_via_keten` neemt het laagste over de schakels die wel een bedrag hebben. Een functie zonder mandaat heeft maximum 0.
- **Mandaat uit het besluit zelf.** Per laag het artikel dat financieel mandaat geeft (BZK: 4.4 pSG, 5.7 DG, 6.4 algemeen directeur, 7.6 directeur; EZ: 6 hoofden van dienst). Uitvoer: of een functie in een organisatieonderdeel rechtstreeks uit het besluit mandaat heeft.
- **De keten.** Het artikel over ondermandaat (BZK 7.7 en zijn tegenhangers 4.5, 5.8, 6.5; EZ 14) krijgt de keten als parameter `keten`: een tabel met per schakel `positie`, `functie`, `organisatieonderdeel`, `maximum_in_besluit` (het lagere bedrag dat het ondermandaat zelf noemt, of leeg), `mag_verder_ondermandateren` en `rechtstreeks_ondergeschikt`. Het artikel geeft `keten_toegestaan`, `maximum_via_keten` (het laagste over alle schakels: nooit boven de gever) en `bedrag_binnen_mandaat`. Bij BZK is de keten hooguit drie schakels: het besluit, één ondermandaat, en één verder als het eerste ondermandaat dat toestond, aan een rechtstreeks ondergeschikte (7.7 lid 3). Financieel ondermandaat gaat alleen naar een functie uit Bijlage 1 (7.7 lid 5). Of de vrijstelling voor de directeur van een agentschap in 7.7 lid 5 die eis opheft, is onduidelijk; grip leest haar niet als vrijstelling en zet het punt in `openstaand.md`.
- **Gezamenlijke bevoegdheid.** BZK 3.3 lid 2: voor ICT boven € 10 miljoen heeft de SG volmacht samen met de pSG of de betreffende DG. Uitvoer: `medeondertekening_vereist`, `aantal_medeondertekenaars`, `medeondertekenaar_functies`. Daarvoor krijgt de engine ook `soort_verplichting` (`ict` of `overig`). EZ kent geen gezamenlijke bevoegdheid; daar is de uitvoer altijd nee.
- **De handeling.** De parameter `handeling` blijft (`offerte_aanvaarden` in stap 1; `uitgave_doen` en `offerte_uitgeven` in latere stappen). Het besluit kent alleen "het aangaan van financiële verplichtingen en het doen van uitgaven"; elke handeling van grip valt daaronder, en het artikel noemt dat in een `legal_basis` per actie.
- **Grondslag en RFC-042.** Bovenaan `legal_basis` naar Awb 10:3, 10:9 en 10:12 (geen `implements`: de Awb heeft geen open term om in te vullen). Daarnaast een blok `grip_mandaat` met de begrippen van RFC-042 (`mandans`, `mandataris.function`, `submandate_allowed`) plus wat grip toevoegt (`maximum`, `max_schakels`, `samen_met`). Het schema laat extra velden op het hoogste niveau toe en de engine leest ze niet; het blok is de leesbare vorm van onze versie en wordt door een test naast de uitvoerbare artikelen gelegd, zodat ze niet uiteenlopen.

Grip doet één aanroep van `evaluate` per beslissing, met alle uitvoer tegelijk. Grip geeft alleen de versie mee die volgens de vaststelling op die dag geldt, en in `extra_laws` de vastgestelde versie van elke andere regeling waarnaar zij verwijst; zo kiest de engine nooit een andere versie dan grip. Een instantie heeft daarom een lijst van regelingen (`mandate.regulations`, bij EZK het besluit en het ondermandaatbesluit van de DG), elk met een eigen vaststelling en hash.

### EZK

Het EZ-besluit heeft geen bijlage met bedragen: elk hoofd van dienst legt de grenzen vast in een eigen ondermandaatbesluit, gepubliceerd in de Staatscourant. Grip modelleert dat als twee regelingen: het besluit (wie hoofd van dienst is, ondermandaat volgens art. 14 en 15) en het ondermandaatbesluit van de DG Economie en Digitalisering (Stcrt. 2026, 35850: directeuren € 2.000.000, MT-leden van een directie € 100.000, hoofd stafbureau € 30.000 per verplichting). Het besluit leest de bedragen van het ondermandaatbesluit met een verwijzing tussen regelingen (`source.regulation`).

- **Een gepubliceerd ondermandaat is geen feit in grip.** Wie zijn bedrag uit 35850 haalt, heeft dat rechtstreeks van de DG, als schakel uit een gepubliceerd besluit; grip legt het niet nog eens vast. Een feit `ondermandaat_verleend` is alleen voor wat niet gepubliceerd is.
- **Niet verder doorgeven.** Art. 14 laat alleen het hoofd van dienst ondermandaat geven, en Awb 10:9 vraagt dat de mandaatgever het toestaat. Het EZ-besluit staat het niet toe, dus wie ondermandaat uit 35850 heeft, geeft het niet door. De keten bij EZ is hoogstens: hoofd van dienst, gepubliceerd ondermandaat.
- **Organisatieonderdeel** bij EZ is de dienst, bijvoorbeeld `DG Economie en Digitalisering`; het hoofd is de DG.

**NLDD en het DG DSO.** NLDD valt onder het nieuwe DG Digitale Samenleving en Overheid (DSO) van EZK (opdrachtgever, 29 november 2026). Dat DG is er nu als kwartiermaker en wordt op 1 januari 2027 een volwaardig DG. Het staat nog niet als hoofd van dienst in het EZ-besluit en heeft nog geen gepubliceerd ondermandaatbesluit. Tot die er zijn, geldt het **Tijdelijk besluit mandaat, volmacht en machtiging digitale zaken EZK 2026** (Stcrt. 2026, 24099): wie op 22 februari 2026 voor digitale zaken mandaat had van BZK, houdt dat als mandaat van de Minister van EZK (art. 1). De bedragen komen dan uit Bijlage 1 van het Mandaatbesluit BZK 2025, rij `BZK Kerndepartement en ABD`. Grip modelleert het tijdelijke besluit als derde regeling die naar het BZK-besluit verwijst. Komt er een wijziging van het EZ-besluit en een ondermandaatbesluit van de DG DSO, dan worden dat nieuwe versies en een nieuwe vaststelling; `openstaand.md` houdt dat bij. Het ondermandaatbesluit van de DG Economie en Digitalisering (35850) blijft het voorbeeld van hoe een gepubliceerd ondermandaat bij EZ werkt, en is de regeling voor die DG.

### Scenario's

Per regeling een paar `.feature`-bestanden in de grammatica van RegelRecht: maximum per functie, een keten die mag en een die niet mag (te lang, verder doorgegeven zonder toestemming, functie buiten de bijlage, ondermandaat boven het bedrag van de gever), gezamenlijke bevoegdheid net onder en boven € 10 miljoen. CI draait ze met de testloper van RegelRecht op de vastgelegde commit (`REGULATION_PATH=backend/regels`), in de stap die de engine al bouwt.

## Grip

### Organisatieonderdeel en hoofd

Een instantie krijgt twee instellingen naast `mandate.regulation`:

- `mandate.organisation_part`: de naam van het organisatieonderdeel zoals het besluit hem noemt, bijvoorbeeld `ODI` of `BZK Kerndepartement en ABD`. Hij kiest de rijen van de bijlage.
- `mandate.head_function`: de functie van het hoofd van dat onderdeel, bijvoorbeeld `directeur` bij ODI, `secretaris-generaal` bij een ministerie.

Wie vandaag de functie van het hoofd heeft, is de **eigenaar van de organisatie** (geeft HR, legt functies vast die mandaat uit het besluit geven). Dat vervangt de afleiding uit `mag_vaststellen` in ADR 0063; het echte besluit zegt niets over wie het in grip vaststelt.

### Vaststellen

Een versie van een machine-uitvoerbare regeling vaststellen blijft een handeling met een datum en de hash van het bestand (ADR 0063, punt 3). Voorlopig doet het **platform** dat, niet een persoon in de instantie: een opdracht buiten de applicatie (`just vaststellen <regeling> <geldig-vanaf> <ingangsdatum>`), en in de voorbeelden de seed. De vaststelling noemt het platform als bron, zoals de bootstrap van de eerste beheerder. Het scherm toont "Vastgesteld door het platform" en biedt geen knop Stel vast meer aan. Later stelt een persoon met het juiste mandaat vast; dat staat in `openstaand.md`.

### Ondermandaat als feit

Nieuwe feiten in de kroniek, geschreven met `grip.chronicle.writer.establish`, met een leesmodel `sub_mandate`:

- `ondermandaat_verleend`: gever (persoon en de functie waarop hij geeft), ontvanger (persoon en functie), organisatieonderdeel, `maximum_cents` (optioneel lager dan de bijlage), `mag_verder_ondermandateren`, `ingangsdatum`, het kenmerk van het schriftelijke besluit (vrije tekst, in de rij, niet in het feit), en bij BZK of er is ingestemd (7.8 lid 1 en 3): de functie die instemde, de datum en het kenmerk. De instemmer is vaak geen persoon in de instantie (bij ODI de DG), dus grip legt de instemming vast zoals de gever haar meldt; het feit zegt wie dat vastlegde.
- `ondermandaat_ingetrokken`: welk ondermandaat, per wanneer, door wie.

**Gever en vastlegger zijn twee dingen** (zoals "wie vastlegt dat een ander tekende"). Het feit noemt de gever als schakel in de keten en de vastlegger apart. De gever legt zelf vast, of de eigenaar van de organisatie legt een ondermandaat vast dat een ander gaf (bijvoorbeeld een besluit op papier). De eigenaar wordt daarmee geen schakel.

**Rechtstreeks ondergeschikt** volgt uit de leidinggevende die grip al kent (`person.manager_id`): de ontvanger is rechtstreeks ondergeschikt als zijn leidinggevende de gever is. Zonder leidinggevende is het nee. De seed zet de leidinggevenden.

**De instemming boven € 50.000 is een regel van het besluit**, dus de engine controleert haar: de keten krijgt per schakel een kolom `instemming_vastgelegd`, en het artikel eist die zodra het bedrag van de schakel (het eigen bedrag, of anders de rij in de bijlage) boven € 50.000 ligt.

Wie mag: de gever, als zijn eigen keten vandaag toestaat dat hij doorgeeft (de engine beslist), en de eigenaar van de organisatie. De ontvanger moet vandaag de functie hebben die het ondermandaat noemt. Intrekken mag de gever, wie boven hem in de keten staat, en de eigenaar.

`decide` krijgt `grant_sub_mandate` en `withdraw_sub_mandate`.

### De keten van een persoon

Grip stelt de keten samen uit de feiten: vanaf de persoon omhoog via de ondermandaten die vandaag gelden, tot een functie die rechtstreeks uit het besluit mandaat heeft. Een persoon kan meer ketens hebben (twee ondermandaten); grip vraagt de engine per keten en neemt de hoogste die het bedrag dekt. De keten gaat naar de engine als functies, onderdelen en bedragen; personen blijven in grip. Een keten met een gat (een gever heeft zijn functie niet meer, een ondermandaat is ingetrokken) telt niet.

Alle schakels liggen in één instantie. Wie hoger in de keten staat maar in een andere instantie werkt, staat in deze instantie ook als persoon (in de voorbeelden: de directeur van ODI staat ook in DigiGilde voorbeeld).

### Een ontvangen offerte aanvaarden

Zoals nu (ADR 0063, punt 5), maar met de keten: een persoon aanvaardt als een van zijn ketens `bedrag_binnen_mandaat` geeft voor het totaal van de offerte, handeling `offerte_aanvaarden`, soort `overig`. Een offerte kent nog geen soort verplichting, dus gezamenlijke bevoegdheid speelt in stap 1 niet bij het aanvaarden; ze is te zien in het proefveld (met een keuze voor de soort) en in de scenario's. Stap 3 geeft de verplichting een soort en dwingt het tweede akkoord af. De reden van een toestemming wordt `mandate:<regeling>@<geldig-vanaf>`, het bewijs onder `bevoegdheid` noemt de keten (functies, data, kenmerk van elk ondermandaat).

### Schermen

- **Beheer, Mandaatregeling** blijft, en toont het organisatieonderdeel, het hoofd, de bronnen (Staatscourant en BWB als links) en per functie uit de bijlage het maximum. Het proefveld krijgt een keuze "persoon" naast "functie": dan rekent het met de keten van die persoon en toont het de schakels.
- **Persoon, onderdeel Mandaat** (nieuw): de ketens van die persoon met per schakel wie gaf, tot welk bedrag en sinds wanneer; met de knoppen Ondermandaat geven en Intrekken voor wie dat mag (FormSheet, met controle bij opslaan).
- Geen apart overzicht van alle ondermandaten in stap 1.

## De voorbeelden

Personen nabootsen de echte functies; namen blijven verzonnen.

| Instantie | Besluit, onderdeel | Hoofd | Keten in de voorbeelddata |
|---|---|---|---|
| BZK voorbeeld | BZK, `BZK Kerndepartement en ABD` | secretaris-generaal (nieuw) | SG, pSG (nieuw), DG Digitalisering en Overheidsorganisatie, directeur, afdelingshoofd met ondermandaat; gezamenlijke bevoegdheid via het proefveld (SG, ICT, boven € 10 miljoen) |
| ODI voorbeeld | BZK, `ODI` | directeur | directeur, twee managers organisatie-eenheid met ondermandaat (een boven € 50.000, met instemming van de DG), een afdelingshoofd en een teamleider een schakel verder |
| DigiGilde voorbeeld | BZK, `ODI` (DigiGilde is een merk van ODI) | directeur | de directeur van ODI, de merkmanager als manager organisatie-eenheid, een collega zonder financieel mandaat |
| MOZa voorbeeld | BZK, `BZK Kerndepartement en ABD` | secretaris-generaal | programmadirecteur als directeur, met ondermandaat aan een programmamanager |
| GDI voorbeeld | BZK, `BZK Kerndepartement en ABD` | secretaris-generaal | GDI valt onder DG Digitalisering en Overheidsorganisatie (opdrachtgever, 29 november 2026) |
| EZK voorbeeld | EZ en het tijdelijke besluit, `DG Digitale Samenleving en Overheid` | DG DSO (kwartiermaker); de SG (nieuw) staat er als persoon | SG uit het EZ-besluit (geen maximum); DG DSO met het mandaat dat het tijdelijke besluit van BZK overneemt (rij DG, € 10.000.000); een directeur met ondermandaat |
| NLDD voorbeeld | idem | idem | de directeur van NLDD (rij directeur, € 2.000.000) met ondermandaat aan een afdelingshoofd; de DG DSO staat er als persoon |

De functietitels in de voorbeelddata worden de titels uit het besluit (bijvoorbeeld "manager organisatie-eenheid" in plaats van "directeur agentschap" voor drie mensen bij ODI). De nachtelijke herstart laadt de nieuwe data.

## Overgang

- `mandaatregeling_voorbeeld` verdwijnt uit `backend/regels`; tests die haar gebruiken krijgen een kleine regeling in hun eigen testmap.
- Een instantie met een vastgestelde `mandaatregeling_voorbeeld` (alleen de voorbeelden, die elke nacht opnieuw beginnen) krijgt het echte besluit via de seed.
- De knop Stel vast verdwijnt; de route blijft voor het platform.

## Documentatie

- `docs/mandaten.md` opnieuw: wat een mandaat is in grip, de keten, de bronnen (tabel als hierboven, met links naar Staatscourant en BWB), hoe de regeling is opgebouwd naar RFC-042 en wat grip toevoegt, de voorbeelden, wat nog niet kan.
- `docs/domein.md`, Begrippen: nieuwe regels voor mandaat, ondermandaat, volmacht, machtiging, mandaatgever, gemandateerde, hoofd van dienst, organisatieonderdeel, maximum per verplichting, keten, gezamenlijke bevoegdheid, prestatieverklaring, vaststellen (in grip), Staatscourant, BWB-nummer, machine-uitvoerbare regeling, receipt. Elk begrip met de vindplaats waar die er is (bijvoorbeeld "Awb art. 10:9").
- `docs/openstaand.md`, De makers van RegelRecht: ons model als voorbeeld voor RFC-042 (bedragen, lengte van de keten, gezamenlijke bevoegdheid); geen laag voor een mandaatbesluit; geen trace uit `evaluate`; de harvester slaat een bijlage zonder artikelen over (Bijlage 1 ontbreekt in hun corpus); het Mandaatbesluit BZK 2025 en het EZ-besluit ontbreken in hun corpus. Allemaal "Niet gemeld".
- `docs/openstaand.md`, verder: optie A (personele bevoegdheden zoals mensen aannemen, en de rest van het besluit); vaststellen door een persoon met mandaat; de vrijstelling in 7.7 lid 5; de eigen besluiten van het DG DSO zodra ze er zijn.
- `docs/toegang.md`: de nieuwe acties en redenen.
- ADR 0065 en de regel in de tabel van `docs/adr/README.md`.

## Keuzes van de ontwerper (na te lopen door de opdrachtgever)

- Een functie met mandaat uit het besluit maar zonder rij in de bijlage heeft geen maximum uit het besluit (alleen het budget).
- Bij EZ geeft wie ondermandaat uit een gepubliceerd besluit heeft het niet verder door (Awb 10:9, het besluit staat het niet toe).
- De engine krijgt alleen de vastgestelde versie; een instantie kan meer regelingen hebben.
- Gezamenlijke bevoegdheid is in stap 1 alleen te zien in het proefveld en de scenario's.
- Rechtstreeks ondergeschikt volgt uit de leidinggevende in grip.
- De instemming boven € 50.000 legt de gever vast; de engine eist haar.

## Wat de bouwer zelf beslist

- De namen van de uitvoer en de precieze vorm van de YAML, binnen het bovenstaande en het schema v0.8.24.
- Hoe het scherm de keten tekent, binnen `docs/ontwerp.md`.
- De volgorde van de PR's binnen stap 1, zolang elke PR op de voorbeelden te zien is.

## Te toetsen

- Functienamen met hoofdletters, spaties of een rij met meer functies: "Afdelingshoofd " moet "afdelingshoofd" vinden.
- Een keten waarvan een schakel vandaag niet geldt (ingetrokken, functie beëindigd, ingangsdatum in de toekomst).
- Een ondermandaat met een bedrag boven dat van de gever: de engine geeft het laagste, grip toont dat.
- De wisseling van versie op 23 februari 2026: een beslissing van 1 februari rekent met de versie van 1 juli 2025.
- Bedragen precies op het maximum en een cent erboven, en € 50.000 precies voor de instemming.
