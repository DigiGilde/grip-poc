---
code: MIN-DIR
naam: Tess Teken
rol: Directeur, budgethouder
organisatie: Ministerie van BZK voorbeeld
eenheid: Directie Digitale Overheid voorbeeld
fgr:
  functie: Manager
  familie: Lijnmanagement
  schaal: "12-15"
  url: https://www.functiegebouwrijksoverheid.nl/functiegebouw/functiefamilies/lijnmanagement/manager-s12-15
  inschatting: false
mandaat:
  tekst: "Naar het voorbeeld van het Mandaatbesluit BZK 2025: tot € 2 miljoen per verplichting; meer alleen met instemming van de FEZ-controller (art. 7.6). Mag ondermandaat geven tot € 50.000 zonder instemming (art. 7.8)"
  bron: https://wetten.overheid.nl/BWBR0051453/
grips:
  - instantie: Ministerie van BZK voorbeeld
    toegang: account
    rechten: [tekenbevoegde]
    relaties: [leidinggevende]
    voorbeeldpersoon: Tess Teken
    dataset: bzk
  - instantie: DigiGilde voorbeeld
    toegang: gast
    rechten: []
    relaties: [gast-ondertekenaar]
    voorbeeldpersoon: null
    dataset: null
---

# MIN-DIR Tess Teken

## Wie

Tess is directeur van de directie die de programma's van het DG uitvoert, en budgethouder van MOZa voorbeeld. Haar agenda zit vol; een offerte tekent ze tussen twee overleggen door, op basis van wat haar beleidsmedewerker en de controller erover zeggen.

## Verantwoordelijk voor

- Het budget van de directie en de verplichtingen die daaruit worden aangegaan.
- Het akkoord op opdrachten aan het gilde, de beheerorganisatie en het eigen programma.
- Ondermandaat aan de programmadirecteur en de programmacontroller [aanname].

## Mandaat en handtekening

Naar het voorbeeld van het Mandaatbesluit BZK 2025 gaat een directeur verplichtingen aan tot € 2 miljoen; meer alleen met instemming van de FEZ-controller (art. 7.6). Zij mag zonder instemming ondermandaat geven tot € 50.000 (art. 7.8) ([bron](https://wetten.overheid.nl/BWBR0051453/)). Haar handtekening onder een offerte van een ander onderdeel van het Rijk is geen contract maar een vastgelegde afspraak; de Staat is één rechtspersoon ([Fiche verplichtingenbeheer](https://rijksfinancien.nl/sites/default/files/hafir/fiches/Fiche-Verplichtingenbeheer-bij-het-Rijk.pdf)).

## Wat die nodig heeft

- Bij een offerte: wat er wordt geleverd, wat het kost, of het past in het budget en of het binnen haar mandaat valt.
- Na het akkoord: de uitputting per opdracht en een seintje als iets dreigt te lopen.
- De positie van het programma voor de Voorjaarsnota en de Najaarsnota.

## Ritme

- Offertes tekenen als ze binnenkomen, met een termijn die de opdrachtnemer stelt.
- Maandelijks een gesprek met de programmadirecteur over budget en voortgang [aanname].
- Stuurgroep per kwartaal, begrotingsmomenten van de P&C-cyclus.

## In Grip

**Ministerie van BZK voorbeeld** (account, tekenbevoegde, leidinggevende). Ze landt op Start en ziet Start, Taken, Aanvragen, Vacatures, Mensen en Geld; Mensen omdat Anouk Aanvraag ([MIN-BEL](MIN-BEL.md)) haar als leidinggevende heeft, Geld omdat ze een onderdeel mag lezen. Haar functie in grip is directeur, met mandaat uit het Mandaatbesluit BZK 2025 zelf tot € 2 miljoen (art. 7.6), en ze gaf Anouk Aanvraag ondermandaat tot € 50.000. Het besluit is vastgesteld, dus haar keten beslist over een ontvangen offerte, niet het recht tekenbevoegde ([ADR 0065](../adr/0065-een-mandaat-volgt-uit-het-mandaatbesluit-en-de-keten.md)). Onder Taken staat "Beoordeel de ontvangen offerte" voor een offerte die haar mandaat van € 2 miljoen dekt; de knop brengt haar naar de ontvangen offerte, waar ze akkoord geeft of afwijst. Dat is de werkstroom "Ontvangen offerte bij de opdrachtgever". Bij het akkoord geeft ze ook de factuurinformatie op, en het adres kan ze later zelf wijzigen. Bij een aanvraag kan zij de uitputting opvragen bij de grip van de opdrachtnemer, als die dat toestaat. Als directeur boven Anouk leest ze ook wat MOZa voorbeeld aan het ministerie doorgeeft: onder Geld staat alleen de rij Onderdelen, en op de pagina Onderdelen staat MOZa voorbeeld met de opdrachten onder Lopend, Potentieel en Afgerond, met status, periode, begroot en uitgeput. Andere onderdelen ziet ze niet ([ADR 0064](../adr/0064-een-moeder-leest-de-opdrachten-van-haar-dochters-live-onder-geld.md)). De voorbeeldpersoon is Tess Teken in de dataset `bzk`, met Dorien Digitalisering ([MIN-DG](MIN-DG.md)) als leidinggevende.

**DigiGilde voorbeeld** (gast). Biedt het gilde een offerte aan met een tekenlink, dan logt zij in, krijgt een gastsessie en tekent op de tekenpagina. Ze ziet alleen die offerte en geeft op de tekenpagina ook de factuurinformatie op. In de dataset `voorbeeld` gaat Opdracht Delta 2026-2027 zo naar een tekenaar van het ministerie.

Tess Teken staat ook in de dataset `voorbeeld`, waar ze de tekenbevoegde van de opdrachtgever binnen DigiGilde voorbeeld naspeelt. Daar heeft ze het recht tekenbevoegde maar geen functie: ze tekent als gast, met het mandaat van haar eigen organisatie; zie de [README](README.md).

Scenario's: [GDI, BZK en MOZa](../scenarios/gdi-bzk-moza.md).

## Wat Grip nog niet kan

- **Mandaatgrenzen.** Grip kent haar grens van € 2 miljoen uit het besluit en zegt het als een offerte erboven ligt, en ze geeft in grip ondermandaat. De instemming van FEZ boven haar grens kent grip niet.
- **Verplichtingen met kasprognose.** Het akkoord wordt geen verplichting met einddatum en kasritme per jaar.
- **Budget van een programma.** Geen budget boven de opdrachten van het programma.
- **Verlengen of groeien na akkoord.** Een aanvullende offerte bestaat nog niet; een verlenging is een nieuwe opdracht of een nieuwe offerte.
- **Overleg.** Stuurgroepbesluiten en acties leven buiten grip.

## Bronnen

- [Mandaatbesluit BZK 2025](https://wetten.overheid.nl/BWBR0051453/), bijlage 1, art. 7.6 en 7.8
- [Fiche verplichtingenbeheer](https://rijksfinancien.nl/sites/default/files/hafir/fiches/Fiche-Verplichtingenbeheer-bij-het-Rijk.pdf)
- [Regeling financieel beheer van het Rijk 2026](https://wetten.overheid.nl/BWBR0051547/2026-07-01/0)
- [Functiegebouw Rijk, Manager](https://www.functiegebouwrijksoverheid.nl/functiegebouw/functiefamilies/lijnmanagement/manager-s12-15)
