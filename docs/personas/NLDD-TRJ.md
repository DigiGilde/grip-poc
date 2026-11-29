---
code: NLDD-TRJ
naam: Floor Fundament
rol: Trajectleider, opdrachtgever namens NLDD
organisatie: NLDD voorbeeld
eenheid: Traject Fundament
fgr:
  functie: Project-/Programmamanager
  familie: Project- en programmamanagement
  schaal: "12-15"
  url: https://www.functiegebouwrijksoverheid.nl/functiegebouw/functiefamilies/project---programmamanagement/project--programmamanager
  inschatting: true
mandaat:
  tekst: "Geen mandaat om te verplichten; vraagt aan, de directeur tekent"
  bron: aanname
grips:
  - instantie: NLDD voorbeeld
    toegang: account
    rechten: [aanvrager]
    relaties: [eigenaar]
    voorbeeldpersoon: Floor Fundament
    dataset: nldd
  - instantie: DigiGilde voorbeeld
    toegang: via-federatie
    rechten: []
    relaties: []
    voorbeeldpersoon: null
    dataset: null
---

# NLDD-TRJ Floor Fundament

## Wie

Floor leidt het traject Fundament van NLDD voorbeeld en is de vaste opdrachtgever van DigiGilde voor dat traject. Romy Recht doet hetzelfde voor het traject RegelRecht; zij staat bij de voorbeeldpersonen in de [README](README.md) en is geen eigen persona.

## Verantwoordelijk voor

- De vraag aan DigiGilde: wat moet er komen en waarom.
- Het voorbereiden van het akkoord voor de directeur ([NLDD-DIR](NLDD-DIR.md)).
- Volgen of het traject levert wat is afgesproken.

## Mandaat en handtekening

Geen mandaat om te verplichten [aanname]. Zij vraagt aan; de directeur tekent.

## Wat die nodig heeft

- Een plek om een aanvraag met context te sturen en de offerte terug te krijgen.
- De stand en de uitputting van de opdracht van het eigen traject.
- Overleg met DigiGilde over de voortgang [aanname].

## Ritme

- Voortgangsoverleg met DigiGilde, maandelijks of per sprint [aanname].
- Een nieuwe aanvraag als het traject groeit.

## In Grip

**NLDD voorbeeld** (account, aanvrager en eigenaar; voorbeeldpersoon Floor Fundament in de dataset `nldd`, Romy Recht voor RegelRecht). Zij landt op Start en ziet Start, Taken, Opdrachten, Aanvragen, Vacatures, Mensen en Geld. Onder Aanvragen ziet zij de opdracht van het eigen traject (Fundament 2026-2027) met de stand en de uitputting, en vraagt zij een nieuwe offerte aan bij DigiGilde voorbeeld. Wie aan de opdracht werkt, ziet NLDD niet.

**DigiGilde voorbeeld** (via federatie). Zij komt daar nooit binnen. De offerte en de uitputting komen via de koppeling.

Een eindrapport dat DigiGilde verstuurt, staat op de pagina van de opdracht onder "Eindrapport", met wat is geleverd en bij wat niet is geleverd de reden.

Scenario's: [NLDD geeft DigiGilde de opdracht Fundament](../scenarios/fundament-offerte.md), [DigiGilde rondt Fundament af en levert het eindrapport](../scenarios/fundament-afronden.md).

## Wat Grip nog niet kan

- **Overleg.** Gepland: overleg met DigiGilde als taken die zij kan volgen.
- **Prestatieverklaring.** Zij kan het eindrapport lezen, maar er is nog geen stap waarin de opdrachtgever het aanvaardt of afwijst. Dat is ontworpen, niet gebouwd ([het ontwerp](../superpowers/specs/2026-11-28-afronden-met-akkoord-design.md)): de taak "Beoordeel het eindrapport" is van haar als eigenaar van de opdracht.
- **Namen naar een opdrachtgever.** Wie aan de opdracht werkt, gaat alleen mee als DigiGilde dat voor de koppeling aanzet; nu ziet NLDD de stand en de uitputting.
- **Volgen.** Zij kan niet inrichten dat NLDD andere opdrachten volgt.
- **Het akkoord voorbereiden.** Tussen de ontvangen offerte en het besluit van de directeur heeft grip geen stap voor haar: zij kan de offerte lezen, de taak is van wie een mandaat heeft dat de offerte dekt.

## Bronnen

- [Digitale Dienst](https://digitaledienst.overheid.nl/)
- [Functiegebouw Rijk, Project-/Programmamanager](https://www.functiegebouwrijksoverheid.nl/functiegebouw/functiefamilies/project---programmamanagement/project--programmamanager). De schaal is een inschatting
