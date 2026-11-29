# NLDD geeft DigiGilde de opdracht Fundament

## Het verhaal

Floor Fundament leidt het traject Fundament van NLDD voorbeeld. Het traject heeft voor het komende jaar een productmanager, twee platformengineers en een testomgeving nodig. NLDD wil dat werk bij DigiGilde voorbeeld beleggen. Floor mag aanvragen, maar niet verplichten: de directeur, Daphne Dienst, tekent.

Bij DigiGilde komt de vraag binnen als potentiële opdracht. Priya Product wordt eigenaar, begroot de rollen en maakt de offerte. DigiGilde heeft ingesteld dat een offerte eerst intern wordt nagekeken, dus Sem Senior kijkt mee voor ze de deur uit gaat. Lars Lezer volgt de aanvraag als accountmanager.

De offerte gaat via de koppeling naar de grip van NLDD. Daphne leest haar, meldt zich opnieuw aan en geeft akkoord. Het akkoord gaat terug en Priya zet de opdracht in uitvoering. Daar eindigt het scenario. Daarna sluit Priya elke maand af en levert ze per factuurperiode aan ([werkstromen](../werkstromen.md#een-opdracht-uitvoeren-en-factureren)).

Bedragen en data komen uit de voorbeeldgegevens van beide instanties. De opdracht heet Fundament 2026-2027 en loopt van 1 augustus 2026 tot en met 31 juli 2027. De offerte is van 6 juli 2026, geldig tot en met 31 juli 2026, en telt € 426.960: € 173.000 in 2026 en € 253.960 in 2027. De voorbeeldgegevens zetten beide kanten klaar op de dag van het akkoord (20 juli 2026); hieronder staat wat er tussen de twee gebeurt als het werkelijk loopt.

## Wie doet mee

**Personas:**

- Floor Fundament: trajectleider, opdrachtgever namens NLDD ([NLDD-TRJ](../personas/NLDD-TRJ.md))
- Daphne Dienst: directeur NLDD ([NLDD-DIR](../personas/NLDD-DIR.md))
- Priya Product: opdrachteigenaar en opdrachtmanager ([GLD-EIG](../personas/GLD-EIG.md))
- Sem Senior: senior adviseur, interne goedkeurder van offertes ([GLD-GOED](../personas/GLD-GOED.md))
- Lars Lezer: accountmanager ([GLD-ACC](../personas/GLD-ACC.md))
- Bente Beheer: beheerder van de grip van het gilde ([GLD-BEH](../personas/GLD-BEH.md))

**Instanties:**

- [NLDD voorbeeld](../instanties/nldd.md) (opdrachtgever)
- [DigiGilde voorbeeld](../instanties/digigilde.md) (opdrachtnemer)

## Stap voor stap

| Dag | Wie | Waar | Wat gebeurt er | Over de lijn |
|---|---|---|---|---|
| Voor 6 juli 2026 | Floor ([NLDD-TRJ](../personas/NLDD-TRJ.md)) | NLDD, Aanvragen, Mijn aanvragen | Kiest "Offerte aanvragen" en DigiGilde voorbeeld als opdrachtnemer. Geeft de naam "Fundament 2026-2027", zegt wat ze vraagt en vult de begindatum en einddatum in. Kiest "Verstuur aanvraag". De rij zegt of de aanvraag is aangekomen | `sendAssignmentRequest` |
| Daarna | Bente Beheer ([GLD-BEH](../personas/GLD-BEH.md)) | DigiGilde, Opdrachten, Gegevens | De aanvraag staat onder Potentieel en onder Aanvragen, Ontvangen aanvragen. Ze heeft nog geen eigenaar. Bente wijst Priya aan | niets |
| Daarna | Lars ([GLD-ACC](../personas/GLD-ACC.md)) | DigiGilde, Opdrachten | Leest mee. Hij tekent niets en maakt niets | niets |
| 6 juli 2026 | Priya ([GLD-EIG](../personas/GLD-EIG.md)) | DigiGilde, Begroting | Taak "Maak de begroting". Vijf regels: Productmanager (0,2 FTE), twee keer Platformengineer (1 FTE) en de hosting van de testomgeving voor 2026 en voor 2027 | niets |
| 6 juli 2026 | Priya | DigiGilde, Offerte | Taak "Maak de offerte", knop "Maak offerte". De offerte krijgt een kenmerk en een echtheidskenmerk en wijzigt daarna niet meer | niets |
| Binnen 3 werkdagen | Priya en Sem ([GLD-GOED](../personas/GLD-GOED.md)) | DigiGilde, Offerte; Taken | Priya kiest "Vraag goedkeuring". Sem krijgt de taak "Beoordeel offerte {kenmerk}" en opent Offerte goedkeuren. Hij kiest "Keur goed" of "Stuur terug", met een reden ([ADR 0025](../adr/0025-interne-goedkeuring-van-een-offerte.md)). Priya kan haar eigen offerte niet goedkeuren | niets: de interne goedkeuring blijft bij DigiGilde |
| Na de goedkeuring | Priya | DigiGilde, Offerte | Taak "Bied de offerte aan". In "Offerte aanbieden" kiest ze "Via het grip van de opdrachtgever" en "Bied aan" ([ADR 0021](../adr/0021-kanaal-per-aanbieding-van-een-offerte.md)). Dat kan alleen omdat beide instanties zijn gekoppeld voor `grip-opdrachtverkeer` | `sendQuote`: de bevroren offerte met haar hash. NLDD rekent de hash na en bewaart dezelfde bytes |
| Daarna | Daphne ([NLDD-DIR](../personas/NLDD-DIR.md)) | NLDD, Taken; Aanvragen, Ontvangen offertes | Taak "Beoordeel de ontvangen offerte". Floor kan de offerte lezen als eigenaar van de aanvraag, maar beslist niet. Het traject van de opdracht staat op Offerte ontvangen | niets |
| Tot en met 31 juli 2026 | Daphne | NLDD, Ontvangen offerte | Leest de regels en het bedrag en kiest "Geef akkoord". In "Akkoord geven" kiest ze "Log in en geef akkoord": ze meldt zich opnieuw aan bij de identiteitsprovider en grip legt het bewijs vast ([ADR 0029](../adr/0029-bewijs-van-een-akkoord.md)). Ze geeft ook de factuurinformatie op ([ADR 0058](../adr/0058-factuurinformatie-bij-het-akkoord.md)) | `sendAcceptance` in de vorm `eigen_instantie`: ondertekend door de instantie van NLDD, met de factuurinformatie buiten de handtekening |
| Vanaf het akkoord | Floor en Daphne | NLDD, de opdracht | Het traject toont de stap Uitvoering met de zin "De opdrachtnemer voert de opdracht uit." (takenplan 2026.5, traject `ontvangen`). Dat begint bij het akkoord: dat Priya de opdracht in uitvoering zet, hoort NLDD niet. Heeft DigiGilde het bij de koppeling aangezet, dan kunnen ze de uitputting opvragen | de uitputting alleen als zij erom vragen (`getBudgetUsage`) |
| Zodra het akkoord er is | Priya | DigiGilde, Offerte; Taken | De offerte is getekend. Priya krijgt de taak "Zet de opdracht in uitvoering" | niets |
| Daarna | Priya | DigiGilde, de opdracht | Kiest "Zet in uitvoering". Nu volgen Team en Afsluiten en factureren | niets |

Komt een bericht niet aan, dan blijft grip het zeven dagen proberen en staat het als "Niet aangekomen" bij de verzending ([ADR 0061](../adr/0061-een-bericht-dat-niet-aankomt-blijft-proberen-en-valt-op.md)).

## Werkt het al?

Deels.

- **Werkt:** aanvragen, de offerte maken en goedkeuren, aanbieden via de koppeling, tekenen bij NLDD en de opdracht starten.
- **Nog niet:** wat in het volgende kopje staat, zoals een eigenaar bij binnenkomst.

## Wat grip nog niet kan

- **Eigenaar bij binnenkomst.** Een aanvraag komt zonder eigenaar binnen. Een beheerder wijst Priya met de hand aan.
- **Floor in het besluit.** Floor bereidt het akkoord voor, maar grip heeft daar geen stap voor. Het besluit en de taak zijn van Daphne. Overleg tussen Floor en Priya gaat buiten grip.
- **Een grens aan de goedkeuring.** De interne goedkeuring bij DigiGilde kent geen bedrag waarboven iemand anders moet kijken, en bij NLDD is tekenbevoegd ja of nee, zonder bedrag.
- **Afronden.** De opdracht loopt hier. Het eindrapport opstellen en versturen werkt; dat de opdrachtgever het goedkeurt, wordt ontworpen ([scenario Fundament afronden](fundament-afronden.md)).
- **Verlengen of groeien.** Een aanvullende offerte op een lopende opdracht is ontworpen, niet gebouwd ([werkstromen](../werkstromen.md#ontwerp-verlengen-of-groeien-na-akkoord)).

## Zie ook

- [ADR 0021](../adr/0021-kanaal-per-aanbieding-van-een-offerte.md), [ADR 0025](../adr/0025-interne-goedkeuring-van-een-offerte.md), [ADR 0029](../adr/0029-bewijs-van-een-akkoord.md), [ADR 0058](../adr/0058-factuurinformatie-bij-het-akkoord.md), [ADR 0060](../adr/0060-het-contract-staat-in-grip.md), [ADR 0061](../adr/0061-een-bericht-dat-niet-aankomt-blijft-proberen-en-valt-op.md)
- [Een opdracht winnen](../werkstromen.md#een-opdracht-winnen) en de takentabellen in werkstromen
- [Taken](../taken.md) en [organisaties](../organisaties.md)
- Personas: [NLDD-TRJ](../personas/NLDD-TRJ.md), [NLDD-DIR](../personas/NLDD-DIR.md), [GLD-EIG](../personas/GLD-EIG.md), [GLD-GOED](../personas/GLD-GOED.md), [GLD-ACC](../personas/GLD-ACC.md), [GLD-BEH](../personas/GLD-BEH.md)
