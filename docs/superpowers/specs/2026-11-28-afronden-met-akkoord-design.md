# Afronden met akkoord: de opdrachtgever aanvaardt het eindrapport

Ontwerp. Datum: 28 november 2026. Status: voor de eigenaar van grip, na een controle door een bouwer.

## 1. Waarom

Bij NLDD voorbeeld stonden lopende opdrachten in de lijst als "Afgerond". Het traject van de opdrachtgever hield op bij het besluit over de offerte. PR #45 gaf de opdrachtgever een stap Uitvoering, maar die sluit alleen als de opdrachtgever de opdracht zelf op Afgerond zet. Wat de opdrachtnemer doet, hoort de opdrachtgever niet: de status van een opdracht gaat niet over de lijn.

De eigenaar van grip wil dat afronden een afspraak tussen beide partijen is (28 november 2026, keuze A):

- De opdrachtnemer stelt voor af te ronden, door het eindrapport te sturen.
- De opdrachtgever keurt het eindrapport goed, of wijst het af met een reden.
- Het akkoord gaat terug naar de opdrachtnemer. Pas daarna is de opdracht verantwoord en mag het dossier dicht.
- Heeft de opdrachtgever geen grip, dan legt de opdrachtnemer het akkoord van de opdrachtgever vast, zoals bij een getekende offerte.
- Het eindrapport opstellen en versturen bestaat nog niet in grip (zie 2). De eigenaar wil dat het erbij komt (28 november 2026).

Het doel in de woorden van de eigenaar, bij een verwante vraag over facturen: "je wilt niet dat iemand aan een vriendje iets uitkeurt". Niemand sluit een opdracht af die de opdrachtgever niet heeft afgenomen. En een afwijzing die pas komt als het dossier dicht is, kan grip niet meer ontvangen (ADR 0057).

## 2. Wat er nu is

Uit de code, 28 november 2026:

- **Eindrapport uitgeven kan alleen in code.** `issue_final_report` (`grip/services/assignments.py`) heeft geen route en geen scherm; alleen de voorbeelddata roepen het aan. De taak "Lever het eindrapport op" verwijst naar het rapport van de opdracht, maar daar staat geen knop.
- **Het rapport gaat wel over de lijn.** `sendFinalReport` (`PUT /opdrachten/{opdrachtId}/eindrapport`) staat in het contract en wordt verstuurd. Een herzien rapport heeft een nieuw id; het laatste telt.
- **Bij de opdrachtgever is het alleen een regel in de audit.** `receive_final_report` schrijft `final_report_received`, zonder feit in de kroniek en zonder taak. De pagina van de opdracht toont het onder "Eindrapport", zonder knop.
- **Verantwoorden kent geen voorwaarde.** Van `completed` naar `accounted` is een gewone overgang met de knop "Markeer als verantwoord". Een eindrapport of akkoord is niet nodig.
- **Een dossier sluit ook zonder verantwoording.** Sluiten vraagt alleen dat de opdracht geëindigd is: afgerond, verantwoord of geannuleerd.
- **Het eindrapport is geen feit.** Het staat in de audit (`final_report`); de kroniek en de takenmotor lezen het daar.
- **Het patroon voor "vastleggen dat een ander besliste" bestaat.** Bij een offerte: de vorm `geuploade_pdf`, met `recorded_by_id` en een feit van de soort executogram (`_acceptance_kind`, `_rejection_kind` in `grip/chronicle/facts.py`).

## 3. Doelen, niet-doelen, anti-doelen

**Doelen**

1. De opdrachtnemer geeft het eindrapport uit vanuit het scherm, en herziet het als dat nodig is.
2. De opdrachtgever beoordeelt het ontvangen eindrapport in de eigen grip: aanvaarden, of afwijzen met een reden.
3. Het oordeel gaat terug naar de opdrachtnemer. Een aanvaard rapport maakt de opdracht daar verantwoord; een afgewezen rapport geeft de eigenaar een taak om het te herzien.
4. Heeft de opdrachtgever geen grip, dan legt de opdrachtnemer het oordeel vast, met wie het gaf en wanneer.
5. De opdrachtnemer kan niet verantwoorden en het dossier niet sluiten zonder aanvaard eindrapport, bij een opdracht voor een externe opdrachtgever.
6. Beide trajecten tonen waar het staat: bij de opdrachtnemer "Verantwoorden", bij de opdrachtgever "Uitvoering" en daarna "Eindrapport".

**Niet-doelen**

- Een tweede beoordelaar boven een bedrag. Dat volgt de mandaatregels uit het ontwerp voor de administratie bij ODI (RegelRecht). Dit ontwerp laat er ruimte voor: het oordeel heeft een beoordelaar, en een tweede kan later een eigen stap worden.
- De status van een opdracht in het algemeen over de lijn sturen. Alleen het oordeel over het rapport gaat terug.
- Facturen en betaalbaarstelling. Die horen bij het ontwerp voor ODI.

**Anti-doelen**

- Een opdracht die in de lijst "Afgerond" of "Verantwoord" heet terwijl de opdrachtgever nog niets heeft gezegd.
- Een afwijzing die verloren gaat omdat het dossier al dicht is.
- Een opdrachtnemer die het akkoord van de opdrachtgever zelf "geeft" zonder dat de kroniek zegt dat hij het vastlegde en wie het gaf.

## 4. Het verloop

Met de voorbeeldopdracht Fundament 2026-2027 (NLDD voorbeeld en DigiGilde voorbeeld). Het scenario komt als `docs/scenarios/fundament-afronden.md`.

| Stap | Wie | Waar | Wat | Over de lijn |
|---|---|---|---|---|
| 1 | Priya ([GLD-EIG](../../personas/GLD-EIG.md)) | DigiGilde, de opdracht | Zet de opdracht op Afgerond. Taak "Lever het eindrapport op" | niets |
| 2 | Priya | DigiGilde, Eindrapport | Vult aan wat grip voorinvult (afgesproken, geleverd, niet geleverd met reden, samenvatting, periode, totale kosten) en kiest "Verstuur het eindrapport". Het traject staat op Verantwoorden: "Je wacht op het oordeel van NLDD voorbeeld" | `sendFinalReport` |
| 3 | grip NLDD | automatisch | Het rapport komt binnen als feit. Het traject van de opdrachtgever gaat van Uitvoering naar Eindrapport | antwoord 201 |
| 4 | Floor ([NLDD-TRJ](../../personas/NLDD-TRJ.md)) | NLDD, Taken; de opdracht, Eindrapport | Taak "Beoordeel het eindrapport". Kiest "Aanvaard" of "Wijs af" met een reden | `sendFinalReportApproval` of `sendFinalReportRejection` |
| 5a | grip DigiGilde | automatisch, bij aanvaarden | Het akkoord komt binnen als feit; de opdracht wordt verantwoord. Bij NLDD staat de opdracht op Afgerond | antwoord 201 |
| 5b | Priya | DigiGilde, bij afwijzen | Taak "Herzie het eindrapport", met de reden. Een herzien rapport heeft een nieuw id en begint bij stap 2 | niets |
| 6 | Priya | DigiGilde | Later, na de bewaartermijn, de bestaande taak "Sluit het dossier" (ADR 0057) | niets |

**Zonder grip bij de opdrachtgever.** Bij stap 2 gaat het rapport als document naar de opdrachtgever, buiten grip. Priya kiest daarna "Leg het oordeel van de opdrachtgever vast": aanvaard of afgewezen, door wie (naam, functie), op welke dag, en zo mogelijk het document of de mail als bijlage. De kroniek zegt dat Priya vastlegde wat de opdrachtgever besliste.

## 5. Wat er gebouwd wordt

### 5.1 Eindrapport uitgeven (opdrachtnemer)

- Een route om het eindrapport uit te geven, met `decide()` op `Action.DELIVER_REPORT` en de controle op een verouderde stand (`stale.check`), zoals bij andere schrijfroutes.
- Een scherm in een `FormSheet` op de pagina van het rapport, met de velden voorgevuld uit wat grip weet. Eén primaire knop.
- Het uitgeven wordt een feit in de kroniek (`final_report_issued`), met het id en de hash van het rapport. De rij in de audit blijft voor wat er nu op leunt.
- Uitgeven vraagt dat alle maanden tot en met de einddatum zijn afgesloten. Dan is het rapport compleet, en hoeft er na verantwoorden niets meer afgesloten te worden (een verantwoorde opdracht sluit geen maand af).
- Een nieuwe versie mag alleen na een afwijzing. Wacht een rapport op een oordeel, dan kan de eigenaar het niet vervangen en de opdracht niet terugzetten naar In uitvoering. Zo kruisen een oordeel en een nieuwe versie elkaar niet.

### 5.2 Het contract (versie 1.3.0)

Een wijziging begint in het contract (ADR 0060). Twee nieuwe operaties, aanroeper de opdrachtgever, gegevensklasse A:

- `POST /opdrachten/{opdrachtId}/eindrapport/akkoorden` (`sendFinalReportApproval`), schema `eindrapport-akkoord`: `id`, `opdracht_uri`, `eindrapport_id`, `eindrapport_hash`, `beoordelaar` (naam, functie), `organisatie`, `aanvaard_op`.
- `POST /opdrachten/{opdrachtId}/eindrapport/afwijzingen` (`sendFinalReportRejection`), schema `eindrapport-afwijzing`: dezelfde velden met `afgewezen_op` en een verplichte `reden`.
- Antwoorden zoals bij `sendAcceptance`: 201, 200 bij een herhaling, 404 als de opdracht niet gedeeld is, 409 als het rapport niet het laatste is of al beoordeeld.
- De hash is sha256 over de canonieke JSON (RFC 8785) van het bericht zonder zijn `id`: in contracttermen, met `opdracht_uri` en `uitgegeven_op`, zonder lege optionele velden. De opdrachtgever rekent hem na uit het bericht zoals het binnenkwam. Het id is een uuid5 over de URI van de opdracht en die hash. Zo hoort een oordeel bij precies één versie.
- Met voorbeelden, een regel in de CHANGELOG en de termen in `docs/termen.md`. `just contract-check` moet slagen.

### 5.3 De opdrachtgever

- Het binnenkomen van een rapport wordt een feit (`final_report_received`, executogram, met het id en de hash).
- Een taak "Beoordeel het eindrapport" voor de eigenaar van de opdracht: wie aanvroeg, verklaart of geleverd is. Heeft de opdracht geen eigenaar (een offerte die op eigen initiatief binnenkwam), dan gaat de taak naar de tekenbevoegden, zoals bij een ontvangen offerte. Beoordelen mogen de eigenaar en de tekenbevoegden, met een eigen actie in `decide()`; een manager niet. De taak kan niemand overnemen (`separation`).
- Op de pagina van de opdracht, bij "Eindrapport": de knoppen "Aanvaard" en "Wijs af", afwijzen met een verplichte reden.
- Aanvaarden is één feit (`final_report_approved`) dat ook de opdracht bij de opdrachtgever op Afgerond zet. Afwijzen is `final_report_rejected`; de opdracht blijft lopen.
- Bij een opdracht die van een opdrachtnemer met grip komt, vervalt de knop om de opdracht zelf op Afgerond te zetten: afgerond volgt uit het aanvaarden. Zo kan de opdrachtgever zijn dossier niet sluiten voordat het rapport beoordeeld is. Een opdracht zonder opdrachtnemer in grip houdt de knop.
- **Een uitweg: afronden zonder eindrapport, met een reden.** Komt het rapport niet (de opdrachtnemer stopt, of stuurt het buiten grip), dan kan de eigenaar of een tekenbevoegde de opdracht toch afronden. De reden is verplicht. Het is één feit (`completed_without_report`, met de reden in de rij en niet in het feit) dat de opdracht op Afgerond zet; daarna mag het dossier dicht, zoals elk geëindigd dossier. Er gaat niets over de lijn. Komt het rapport daarna toch, dan weigert grip het zoals nu bij een gesloten dossier, of, met een open dossier, neemt het het op zonder taak, zodat het in de geschiedenis staat (eigenaar van grip, 28 november 2026).
- Het traject `ontvangen` krijgt in takenplan 2026.6: Uitvoering (klaar als het rapport binnen is) en Eindrapport (klaar als het aanvaard is), dan Dossier sluiten.

### 5.4 De opdrachtnemer

- Een binnengekomen akkoord is één feit (`final_report_approved`, executogram) dat de opdracht op verantwoord zet. Een afwijzing is `final_report_rejected` en geeft de taak "Herzie het eindrapport".
- "Leg het oordeel van de opdrachtgever vast": hetzelfde feit, met `recorded_by` en de beoordelaar zoals getypt. Recht: `EDIT` op klasse A, zoals bij de getekende pdf. Het kan ook als de opdrachtgever grip heeft, bijvoorbeeld als het akkoord per mail kwam of het oordeel uitblijft. Er gaat dan niets over de lijn. Komt het oordeel van de opdrachtgever later toch, voor dezelfde versie en met hetzelfde oordeel, dan antwoordt de opdrachtnemer 200; met een ander oordeel 409, en dan ziet de beheerder bij de opdrachtgever het als bericht dat niet aankomt (ADR 0061).
- Voorwaarde op de overgang naar `accounted` (`check_transition`): bij een externe opdracht alleen met een aanvaard laatste eindrapport. De knop "Markeer als verantwoord" vervalt voor een externe opdracht; verantwoord volgt uit het akkoord.
- Voorwaarde op het sluiten van het dossier (`_check_ended` en het automatisch sluiten): een externe opdracht die afgerond is, moet eerst verantwoord zijn. Een geannuleerde opdracht en een interne opdracht houden de regels van nu.
- Het traject `uitvoering`: de stap Verantwoorden is klaar als de opdracht verantwoord is, niet meer bij het uitgeven van het rapport. Wacht hij op het oordeel, dan zegt de zin dat.

### 5.5 Wat er al staat

Opdrachten die nu al verantwoord zijn of een dicht dossier hebben, blijven zoals ze zijn. De voorwaarden gelden voor een overgang vanaf nu. Takenplan 2026.6 neemt de lopende zaken over (`replaces`), want het oude traject liet de opdrachtnemer verantwoorden zonder de opdrachtgever.

## 6. Documentatie en besluiten

- **Een nieuwe ADR** (het nummer bij het bouwen van deel 3), "Een opdracht is verantwoord als de opdrachtgever het eindrapport aanvaardt": context, keuze A, gevolgen. Vult ADR 0057 aan (sluiten vraagt bij een externe opdracht verantwoording).
- `docs/werkstromen.md`: de praktijkgevallen "Een opdracht uitvoeren en factureren" en de tabellen van beide trajecten.
- `docs/taken.md`: takenplan 2026.6 en waarom het de zaken overneemt.
- `docs/kroniek.md` en `docs/domein.md`: de nieuwe feiten en het begrip "aanvaard eindrapport".
- Personas: NLDD-TRJ (het punt Prestatieverklaring onder Wat Grip nog niet kan vervalt), NLDD-DIR, GLD-EIG, GLD-MGR waar nodig.
- Scenario `docs/scenarios/fundament-afronden.md`, eerst met stand ontwerp, na de bouw werkt.
- Voorbeelddata: de datasets die een eindrapport uitgeven, krijgen ook het oordeel, zodat een voorbeeldopdracht niet blijft hangen.

## 7. Volgorde van bouwen

Elk deel is een eigen PR met tests en de documentatie die erbij hoort.

1. Eindrapport uitgeven: route, scherm, feit (5.1). Werkt los van de rest.
2. Contract 1.3.0 en het oordeel bij de opdrachtgever: ontvangen als feit, taak, knoppen, versturen (5.2, 5.3).
3. Het oordeel bij de opdrachtnemer: ontvangen, vastleggen zonder grip, de voorwaarden op verantwoorden en sluiten, takenplan 2026.6, de nieuwe ADR (5.4, 5.5).
4. Het scenario op werkt, de rondgang op twee gekoppelde instanties.

## 8. Keuzes van de ontwerper

- **De eigenaar van de opdracht beoordeelt bij de opdrachtgever**, niet de tekenbevoegde. Dat volgt de lijn van de eigenaar van grip bij facturen: wie aanvroeg verklaart dat geleverd is. Een tweede blik boven een bedrag komt met de mandaatregels.
- **Verantwoord volgt uit het akkoord**, zonder extra klik bij de opdrachtnemer. Het akkoord is precies wat "verantwoord" betekent; een knop erna zou niets toevoegen.
- **Geen handtekening (JWS) op het oordeel.** Een akkoord op een offerte verplicht geld en draagt het bewijs van ADR 0029. Een oordeel over een rapport doet dat niet; FSC zegt van welke instantie het komt en de kroniek zegt wie het gaf. Wil de eigenaar hetzelfde bewijs, dan is dat een uitbreiding van 5.3 en het schema.
- **Het oordeel hoort bij één versie van het rapport**, via id en hash. Een herzien rapport vraagt een nieuw oordeel.
- **Een interne opdracht houdt de regels van nu**: er is geen opdrachtgever die kan aanvaarden.
- **Geen termijn op het oordeel.** Blijft het uit, dan legt de opdrachtnemer het oordeel vast zoals het buiten grip kwam. Een herinnering of termijn kan later, als het in de praktijk blijft hangen.
- **Eerst alle maanden afsluiten, dan het rapport.** Het rapport noemt de totale kosten; die zijn pas definitief als de laatste maand dicht is.
- **Geen nieuwe versie en niet terug naar In uitvoering terwijl een oordeel uitstaat.** Een afwijzing opent beide weer.
- **Bij de opdrachtgever volgt Afgerond uit het aanvaarden** als de opdrachtnemer grip heeft. De handmatige knop blijft voor een opdracht zonder opdrachtnemer in grip. Blijft het rapport uit, dan rondt de opdrachtgever af met een reden (5.3); dat vroeg de eigenaar van grip, zodat geen opdracht en geen dossier blijft hangen.
- **Beoordelen: de eigenaar, en zonder eigenaar de tekenbevoegden.** Niet de manager, en niemand kan het overnemen.

## 9. Wat aan de bouwer is

De naam en plek van de knoppen binnen de regels van `docs/ontwerp.md`, de precieze teksten van taken en zinnen in `guidance.json`, de vorm van de feiten binnen de regels van de kroniek, en hoe het scherm voor het uitgeven de velden voorvult.
