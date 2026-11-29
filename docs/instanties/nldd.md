# NLDD voorbeeld

*Dienst onder het Ministerie van EZK voorbeeld. Spiegelt de Nederlandse Digitale Dienst (NLDD).*

## Rol in het stelsel

NLDD voorbeeld is een dienst onder het directoraat-generaal van het Ministerie van EZK voorbeeld. De dienst heeft eigen trajecten en laat het werk daarvan doen door DigiGilde voorbeeld: Fundament en RegelRecht. In grip is NLDD opdrachtgever: het vraagt een offerte aan, tekent het akkoord en volgt daarna de stand en de uitputting van de opdracht. NLDD maakt zelf geen offertes en zet geen mensen in. Het geeft informatie door aan EZK, zodat het ministerie op een hoger niveau ziet hoe NLDD ervoor staat; dat is nog niet gebouwd. De echte NLDD noemt Fundament, MijnOverheid Zakelijk en RegelRecht als de trajecten waarmee ze begon ([Digitale Dienst](https://digitaledienst.overheid.nl/)); waar de dienst precies hangt, is in de demo een aanname.

## Hoort bij

- **Moeder:** [Ministerie van EZK voorbeeld](ezk.md)
- **Dochters:** geen

## Koppelingen

**[Ministerie van EZK voorbeeld](ezk.md): moeder (`parent`)**

- De moeder mag de klassen A, B en C van de opdrachten van NLDD lezen ([ADR 0016](../adr/0016-symmetrische-instanties.md), [toegang](../toegang.md#peers)).
- Het ministerie leest de opdrachten van NLDD mee onder Geld, Onderdelen, en bewaart niets ([ADR 0064](../adr/0064-een-moeder-leest-de-opdrachten-van-haar-dochters-live-onder-geld.md)). Meer haalt EZK nog niet op.

**[DigiGilde voorbeeld](digigilde.md): opdrachtgever of opdrachtnemer (`counterpart`)**

- Aanvraag, offerte en akkoord: `sendAssignmentRequest`, `sendQuote`, `sendAcceptance`.
- De stand van een opdracht, als iemand bij NLDD de opdracht opent.
- De uitputting, alleen als iemand erom vraagt (`getBudgetUsage`). DigiGilde heeft de financiële inzage voor NLDD aangezet.
- Het eindrapport van DigiGilde: `sendFinalReport`.

## Wie werkt er

- Daphne Dienst: directeur NLDD ([NLDD-DIR](../personas/NLDD-DIR.md))
- Floor Fundament: trajectleider, opdrachtgever namens NLDD ([NLDD-TRJ](../personas/NLDD-TRJ.md))
- Boris Beheer: beheerder van de grip van NLDD ([NLDD-BEH](../personas/NLDD-BEH.md))

**Via de koppeling, vanuit de grip van DigiGilde:** Priya Product ([GLD-EIG](../personas/GLD-EIG.md)) en Lotte Leiding ([GLD-VAK](../personas/GLD-VAK.md)).

## In de voorbeelddata

Dataset `nldd`.

**Mensen**

- Boris Beheer, beheerder.
- Daphne Dienst, tekenbevoegde en lezer.
- Floor Fundament, aanvrager, trajectleider Fundament.
- Romy Recht, aanvrager, trajectleider RegelRecht. Zij heeft geen persona.
- Nina Directie, lezer, directeur-generaal Digitale Samenleving en Overheid. Hanna Hoofd, lezer, hoofd platformen. Zij hebben geen persona.

**Mandaat:** het Besluit mandaat, volmacht en machtiging EZK 2026 met het tijdelijke besluit voor digitale zaken, onderdeel DG Digitale Samenleving en Overheid, met de directeur-generaal als hoofd. Nina Directie is eigenaar van de organisatie en gaf Daphne Dienst, directeur, ondermandaat; Daphne gaf Hanna Hoofd, afdelingshoofd, ondermandaat tot € 50.000. Zie [de voorbeelden](../mandaten.md#de-voorbeelden) in mandaten en RegelRecht.

**Opdrachten aan DigiGilde voorbeeld** (bij NLDD heet het gilde Voorbeeldgilde)

- Fundament 2026-2027, van 1 augustus 2026 tot en met 31 juli 2027. Eigenaar Floor. Regels: Productmanager (0,2 FTE), Platformengineer #1 en #2 (1 FTE), Hosting testomgeving 2026 (€ 5.000) en 2027 (€ 7.000). Offerte van 6 juli 2026, € 426.960.
- RegelRecht 2026-2027, zelfde periode. Eigenaar Romy. Regels: Juridisch analist, Developer #1 en Developer #2 (inhuur), elk 1 FTE.
- Daphne tekende beide offertes op 20 juli 2026. Beide opdrachten zijn in uitvoering en gedeeld met de grip van DigiGilde.

**Organisaties:** NLDD voorbeeld, Ministerie van EZK voorbeeld als moeder, Voorbeeldgilde.

## Op de demo-omgeving

- **Draait:** sinds 28 november 2026; open de instantie via de startpagina https://grip-voorbeeld.rijks.app/
- **Uitrol:** `nldd`, in het project `gv-ukr`
- **Peer in FSC:** `e`
- **Adres:** `https://component-1-nldd-<project>.<basisdomein>/`
- **Op de startpagina:** rol "Opdrachtgever", met de zin "Geeft DigiGilde voorbeeld opdrachten en volgt ze: de stand en de uitputting."

## Scenario's

- [NLDD geeft DigiGilde de opdracht Fundament](../scenarios/fundament-offerte.md)
- [DigiGilde rondt Fundament af en levert het eindrapport](../scenarios/fundament-afronden.md)

## Wat grip hier nog niet kan

- **Verantwoording aan EZK.** NLDD geeft in grip niets door aan het ministerie, en er is geen budget van de dienst.
- **MOZa volgen.** NLDD volgt de opdrachten van MOZa voorbeeld niet; volgen is niet gebouwd.
- **Wie aan de opdracht werkt.** NLDD ziet de stand en de uitputting, niet de namen.
- **Een oordeel over het eindrapport.** Floor kan het rapport lezen, niet aanvaarden of afwijzen; dat is ontwerp.
- **Een grens aan tekenen.** Tekenbevoegd is ja of nee, zonder bedrag.

## Bronnen

- [Digitale Dienst](https://digitaledienst.overheid.nl/): de trajecten Fundament, MijnOverheid Zakelijk en RegelRecht
