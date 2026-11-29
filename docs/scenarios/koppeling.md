# Twee instanties raken gekoppeld

## Het verhaal

MOZa voorbeeld wil een kostenpost laten uitvoeren door DigiGilde voorbeeld. Beide kanten draaien een eigen grip. Ze praten pas met elkaar als beide beheerders de ander kennen: Bram Beheer ([PRG-BEH](../personas/PRG-BEH.md)) bij het programma en Bente Beheer ([GLD-BEH](../personas/GLD-BEH.md)) bij het gilde.

Dat gaat in twee lagen. De eerste laag is FSC, het verkeersnet tussen organisaties: certificaten, de directory (het telefoonboek van de groep) en een contract waarin staat welke dienst de ander mag aanroepen. Die laag staat buiten grip. De tweede laag is het peerregister van grip zelf: onder Beheer, Koppelingen staat per andere partij wie het is, welke rol die heeft en met welk contract. Zonder rij daar accepteert grip niets van die partij en stuurt het niets naar die partij.

Op de voorbeeldomgeving zet de bootstrap beide lagen. Voor echt werk doen Bram en Bente het met de hand, en ze doen het niet op hetzelfde moment. Daarom gaat een bericht soms eerder de deur uit dan de ander de afzender kent. Grip geeft dan niet op: het blijft het proberen, tot zeven dagen lang, en zegt het de beheerder.

## Wie doet mee

**Personas:**

- Bente Beheer: beheerder van de grip van het gilde ([GLD-BEH](../personas/GLD-BEH.md))
- Bram Beheer: beheerder van de grip van het programma ([PRG-BEH](../personas/PRG-BEH.md))

**Instanties:**

- [DigiGilde voorbeeld](../instanties/digigilde.md)
- [MOZa voorbeeld](../instanties/moza.md)

## Stap voor stap

De dagen zijn voorbeeld. Wat over de lijn gaat, is bericht uit het contract `grip-opdrachtverkeer`.

| Stap | Dag | Wie | Waar | Wat gebeurt er | Over de lijn |
|---|---|---|---|---|---|
| 1 | Dag 1 | Beide beheerders | Buiten grip (FSC) | Elke kant heeft een certificaat en staat in de directory met de dienst `grip-opdrachtverkeer`. Er komt een verbindingscontract met een grant (de toestemming) in beide richtingen. Op de voorbeeldomgeving doet de bootstrap dit; zie [uitrollen op ZAD](../uitrol-zad.md). | Niets uit grip |
| 2 | Dag 1 | Bram | MOZa voorbeeld, Beheer, Koppelingen | Hij kiest Nieuwe koppeling en vult in: het kenmerk in FSC (het peer-id uit het certificaat van het gilde), de naam, de basis-URI, de grant hash voor `grip-opdrachtverkeer` en de soort. Het gilde is hier "Opdrachtgever of opdrachtnemer". Een moederinstantie of dochterinstantie kiest hij alleen als dat de verhouding is. Bewaar met "Voeg toe". | Niets |
| 3 | Dag 1 | Bram | Zelfde pagina, de koppeling geopend | Hij kiest "Test de verbinding". Grip meldt "Verbinding in orde" of "Geen verbinding", met de reden. Zo ziet hij dat zijn kant klopt. | Een testverzoek aan het gilde |
| 4 | Dag 2 | Het programma | MOZa voorbeeld, een kostenpost | Een medewerker vraagt de kostenpost aan het gilde aan. De kostenpost krijgt "Wacht op" het gilde. | Het verzoek gaat naar DigiGilde voorbeeld |
| 5 | Dag 2 | DigiGilde voorbeeld | Automatisch | Het gilde kent MOZa voorbeeld nog niet en antwoordt 403: "Deze peer is niet bekend bij deze instantie." | Een weigering terug |
| 6 | Dag 2 | MOZa voorbeeld | Automatisch | Grip ziet 403 als tijdelijk. Het probeert opnieuw, met een pauze die verdubbelt van 30 seconden tot hooguit vier uur. De kostenpost blijft "Wacht op" staan. | Het verzoek, steeds opnieuw |
| 7 | Dag 2 | Bram | Taken en Beheer, Koppelingen | Na de derde mislukte poging krijgt hij de taak "Kijk waarom berichten aan DigiGilde voorbeeld niet aankomen", met de knop "Test de verbinding". Bij de koppeling staat "Berichten komen niet aan", en in de koppeling "Berichten die niet aankomen": het soort bericht, de reden ("de ontvanger kent deze instantie niet"), sinds wanneer en tot wanneer grip het probeert. | Niets |
| 8 | Dag 2 | Bram | Buiten grip | Hij belt Bente: de ontvanger kent MOZa voorbeeld niet. Bij hem is niets stuk. | Niets |
| 9 | Dag 3 | Bente | DigiGilde voorbeeld, Beheer, Koppelingen | Zij voegt MOZa voorbeeld toe, met het peer-id, de basis-URI en de grant hash van het contract. De soort is "Opdrachtgever of opdrachtnemer". Zij test de verbinding. Wil zij dat MOZa voorbeeld uitputting en factuurgegevens mag opvragen, dan zet zij dat aan bij die koppeling. | Een testverzoek terug |
| 10 | Dag 3 | MOZa voorbeeld | Automatisch | De eerstvolgende poging komt aan. De kostenpost wordt aangemaakt bij het gilde. De taak van Bram is klaar zodra alles aankomt. | Het verzoek komt aan |

### Als het bericht niet binnen zeven dagen aankomt

| Stap | Wie | Waar | Wat gebeurt er |
|---|---|---|---|
| A | Bram | MOZa voorbeeld, Beheer, Koppelingen, de koppeling | Na zeven dagen is het bericht definitief niet afgeleverd. De taak heet nu "Verstuur berichten aan DigiGilde voorbeeld opnieuw", met de knop "Opnieuw versturen". |
| B | Bram | Zelfde plek | Hij kiest bij het bericht "Opnieuw versturen". Het is hetzelfde bericht met hetzelfde id en de zeven dagen beginnen opnieuw. De kostenpost staat weer op "Wacht op". Is de kostenpost ondertussen weg of vervangen, dan gaat het bericht niet opnieuw. |
| C | Bram | Zelfde plek | Is het bericht niet meer nodig, of weigert het gilde het voorgoed, dan kiest hij "Niet meer versturen" en bevestigt dat. Het blijft definitief, telt niet meer als bericht dat niet aankomt, en de taak sluit. |

Beide keuzes staan bij Beheer, Activiteit, met wie het deed. Een bericht dat het gilde zelf weigerde (het klopt niet, het botst of waar het over gaat bestaat niet meer: 400, 409, 410, 422) is meteen definitief. De taak heet dan "Kijk welk bericht DigiGilde voorbeeld weigert", met de knop "Niet meer versturen". Opnieuw versturen helpt pas als het gilde iets verandert.

## Hoe de voorbeeldomgeving het doet

Op de voorbeeldomgeving legt niemand de koppelingen met de hand. Elke instantie heeft een bootstrap die de dienst registreert, een verbinding vraagt met de instanties waarmee ze verwant is, en dan het peerregister van grip vult met de rol en de grant hash (stap 2 en 3 hierboven). Dat gaat via `PUT /api/peers/registry` met een sleutel, en daarna wordt de verbinding getest. Het besluit staat in [ADR 0062](../adr/0062-de-bootstrap-zet-de-koppelingen-van-de-voorbeeldgroep.md).

- De bootstrap raakt niet aan of een koppeling actief is, en niet aan de financiële inzage. Dat blijft aan de beheerder, ook als de bootstrap elk uur opnieuw kijkt.
- Een instantie voor echt werk weigert deze route, ook met de sleutel. Daar vult de beheerder het register zoals in stap 2 en 9.
- De volgorde maakt niet uit. Legt de bootstrap van het gilde de koppeling later dan die van het programma, dan lost [ADR 0061](../adr/0061-een-bericht-dat-niet-aankomt-blijft-proberen-en-valt-op.md) het op met de pogingen uit stap 6.
- Een voorbeeldinstantie leegt elke nacht de outbox en de taken. De zeven dagen spelen daar niet; het register blijft staan.

## Werkt het al?

Deels.

- **Werkt:** de koppeling in grip.
- **Buiten grip:** het FSC-deel; voor echt werk is dat handwerk.

## Wat grip nog niet kan

- **Certificaten, directory en contract.** Die staan buiten grip, in de FSC-onderdelen. Grip toont niet of het contract getekend is en vraagt het niet aan. De beheerder krijgt het peer-id en de grant hash van de andere kant en tikt ze over.
- **Een tijdelijke sleutel voor de eerste inrichting van echt werk.** [ADR 0062](../adr/0062-de-bootstrap-zet-de-koppelingen-van-de-voorbeeldgroep.md) noemt het als mogelijkheid; er is geen route voor een instantie voor echt werk.
- **De andere kant op een bericht wijzen.** Grip zegt Bram dat de ontvanger zijn instantie niet kent, maar waarschuwt Bente niet. Zij hoort het alleen als Bram belt.
- **Een uitgeschakelde koppeling.** Berichten aan zo'n koppeling worden ook zeven dagen geprobeerd. Of de outbox ze moet overslaan, is niet uitgezocht ([ADR 0061](../adr/0061-een-bericht-dat-niet-aankomt-blijft-proberen-en-valt-op.md)).
- **Verwijderen van een koppeling.** Het scherm kent Uitgeschakeld, maar geen verwijderen.

## Zie ook

- [ADR 0061](../adr/0061-een-bericht-dat-niet-aankomt-blijft-proberen-en-valt-op.md): proberen, opvallen, opnieuw of niet meer versturen.
- [ADR 0062](../adr/0062-de-bootstrap-zet-de-koppelingen-van-de-voorbeeldgroep.md): de bootstrap en het register.
- [architectuur](../architectuur.md): het koppelvlak `grip-opdrachtverkeer` en de outbox.
- [uitrollen op ZAD](../uitrol-zad.md): certificaten, directory en bootstrap op de voorbeeldomgeving; de relaties tussen de zeven instanties.
- [PRG-BEH](../personas/PRG-BEH.md), [GLD-BEH](../personas/GLD-BEH.md).
