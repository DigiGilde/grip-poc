---
code: NLDD-DIR
naam: Daphne Dienst
rol: Directeur NLDD
organisatie: NLDD voorbeeld
eenheid: Leiding NLDD
fgr:
  functie: Topmanager
  familie: Lijnmanagement
  schaal: "16-18"
  url: https://www.functiegebouwrijksoverheid.nl/functiegebouw/functiefamilies/lijnmanagement/topmanager-s16-18
  inschatting: true
mandaat:
  tekst: "Gaat verplichtingen aan voor de dienst; het bedrag in het mandaatbesluit van EZK is niet nagezocht"
  bron: aanname
grips:
  - instantie: NLDD voorbeeld
    toegang: account
    rechten: [tekenbevoegde, lezer]
    relaties: []
    voorbeeldpersoon: Daphne Dienst
    dataset: nldd
  - instantie: DigiGilde voorbeeld
    toegang: via-federatie
    rechten: []
    relaties: []
    voorbeeldpersoon: null
    dataset: null
---

# NLDD-DIR Daphne Dienst

## Wie

Daphne leidt NLDD voorbeeld, naar het voorbeeld van de Nederlandse Digitale Dienst, in de test- en leerfase en legt vanaf 1 januari 2027 verantwoording af aan het directoraat-generaal ([EZK-DG](EZK-DG.md)). Zij wil weten welke projecten van NLDD bij DigiGilde lopen, hoe ze ervoor staan en wat ze kosten.

## Verantwoordelijk voor

- De projecten van NLDD en wat ze opleveren.
- Het tekenen van offertes van DigiGilde voor die projecten.
- Verantwoording aan het directoraat-generaal [aanname].

## Mandaat en handtekening

Zij gaat verplichtingen aan voor de dienst; het bedrag in het mandaatbesluit van EZK is niet nagezocht [aanname]. In grip tekent zij de offertes die DigiGilde voorbeeld aanbiedt.

## Wat die nodig heeft

- Welke projecten van NLDD bij DigiGilde lopen en hoe ze ervoor staan.
- De uitputting van elke opdracht, zonder erom te mailen.
- Een plek om een offerte te beoordelen en te tekenen.

## Ritme

- Per kwartaal verantwoording aan het directoraat-generaal [aanname].
- Maandelijks de stand van de projecten bekijken [aanname].

## In Grip

**NLDD voorbeeld** (account, tekenbevoegde en lezer; voorbeeldpersoon Daphne Dienst in de dataset `nldd`). Zij landt op Start en ziet Start, Taken, Opdrachten, Aanvragen, Vacatures en Geld. Onder Aanvragen staan de opdrachten van NLDD bij DigiGilde: Fundament 2026-2027 en RegelRecht 2026-2027, beide in uitvoering, als ontvangen offerte met het akkoord erbij. Haar functie in grip is directeur, met ondermandaat van de directeur-generaal Digitale Samenleving en Overheid, Nina Directie, en ze gaf Hanna Hoofd ondermandaat tot € 50.000. Het besluit is vastgesteld, dus haar keten beslist over een ontvangen offerte, niet het recht tekenbevoegde ([ADR 0065](../adr/0065-een-mandaat-volgt-uit-het-mandaatbesluit-en-de-keten.md)). Zij tekent een nieuwe offerte tot € 2 miljoen in de eigen grip en vraagt de uitputting op, als DigiGilde dat in de koppeling toestaat. Wie aan een opdracht werkt, ziet NLDD niet.

**DigiGilde voorbeeld** (via federatie). Zij komt daar nooit binnen. De stand en de uitputting komen via de koppeling.

Zij kan het eindrapport van een opdracht lezen op de pagina van de opdracht.

Scenario's: [NLDD geeft DigiGilde de opdracht Fundament](../scenarios/fundament-offerte.md), [DigiGilde rondt Fundament af en levert het eindrapport](../scenarios/fundament-afronden.md).

## Wat Grip nog niet kan

- **Het eindrapport beoordelen.** Beoordelen is ontworpen, niet gebouwd: het is aan de eigenaar van de opdracht, en heeft de opdracht geen eigenaar aan de tekenbevoegde ([het ontwerp](../superpowers/specs/2026-11-28-afronden-met-akkoord-design.md)).
- **Volgen.** Grip kan niet inrichten dat NLDD de opdrachten van MOZa voorbeeld volgt.
- **Namen naar een opdrachtgever.** Wie aan de opdracht werkt, gaat alleen mee als DigiGilde dat voor de koppeling aanzet; nu ziet NLDD de stand en de uitputting.
- **Verantwoording aan EZK.** NLDD legt geen verantwoording af aan het ministerie in grip.
- **Een budget van de dienst.** Geen budget boven de opdrachten.
- **Mandaatgrenzen.** Het DG Digitale Samenleving en Overheid heeft nog geen eigen mandaatbesluit; grip rekent met het tijdelijke besluit voor digitale zaken en de bedragen van BZK, voor een directeur € 2 miljoen ([mandaten en RegelRecht](../mandaten.md)).
- **Verrekenen tussen onderdelen.** Factuur, doorbelasting of overboeking tussen ministeries staat open.

## Bronnen

- [Digitale Dienst](https://digitaledienst.overheid.nl/)
- [Functiegebouw Rijk, Topmanager](https://www.functiegebouwrijksoverheid.nl/functiegebouw/functiefamilies/lijnmanagement/topmanager-s16-18). De schaal is een inschatting
