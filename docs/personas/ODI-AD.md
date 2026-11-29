---
code: ODI-AD
naam: Arjan Agentschap
rol: Algemeen directeur
organisatie: ODI voorbeeld
eenheid: Directie ODI
fgr:
  functie: Topmanager
  familie: Lijnmanagement
  schaal: "16-18"
  url: https://www.functiegebouwrijksoverheid.nl/functiegebouw/functiefamilies/lijnmanagement/topmanager-s16-18
  inschatting: true
mandaat:
  tekst: "Naar het voorbeeld van het Mandaatbesluit BZK 2025: directeur bij ODI tot € 5.000.000 per verplichting. De rij algemeen directeur noemt het besluit voor ODI niet; dat dezelfde grens geldt, is een aanname"
  bron: https://wetten.overheid.nl/BWBR0051453/
grips:
  - instantie: ODI voorbeeld
    toegang: account
    rechten: [lezer]
    relaties: []
    voorbeeldpersoon: Arjan Agentschap
    dataset: odi
  - instantie: DigiGilde voorbeeld
    toegang: account
    rechten: [lezer]
    relaties: [leidinggevende]
    voorbeeldpersoon: Arjan Agentschap
    dataset: voorbeeld
---

# ODI-AD Arjan Agentschap

## Wie

Arjan is algemeen directeur van ODI en daarmee de eindverantwoordelijke van het agentschap in de zin van de Regeling agentschappen 2024. Hij stuurt de directeur digitalisering en de directeur bedrijfsvoering aan en verstuurt de tertaalrapportage aan het ministerie.

## Verantwoordelijk voor

- Het resultaat en de bedrijfsvoering van het agentschap, als eindverantwoordelijke uit de [Regeling agentschappen 2024](https://wetten.overheid.nl/BWBR0050264/).
- De tertaalrapportage aan het ministerie, nadat de directeur digitalisering en de directeur bedrijfsvoering die hebben vastgesteld [aanname].
- Het jaarplan en de tarieven van ODI, in overleg met de beleidsverantwoordelijke.

## Mandaat en handtekening

Naar het voorbeeld van het Mandaatbesluit BZK 2025 (bijlage 1) gaat een directeur bij ODI verplichtingen aan tot € 5.000.000 ([bron](https://wetten.overheid.nl/BWBR0051453/)). Of dat voor deze functie geldt, is een aanname. De Regeling agentschappen 2024 maakt hem eindverantwoordelijk; de rij algemeen directeur komt voor ODI niet in het besluit voor [aanname].

## Wat die nodig heeft

- Per tertaal omzet, bezetting, kosten en resultaat van het agentschap, zonder dat iemand ze uit losse bestanden samenstelt.
- Wat DigiGilde en de andere onderdelen hebben beloofd en uitgegeven.

## Ritme

- Per tertaal de rapportage aan het ministerie [aanname].
- Maandelijks het overleg met de directeuren [aanname].

## In Grip

**ODI voorbeeld** (account, lezer; de moederinstantie van DigiGilde, agentschap van het Ministerie van BZK voorbeeld, dat er eigenaar en opdrachtgever van is). Hij ziet de opdracht Uitvoering MOZa voorbeeld 2026 die ODI van het ministerie ontving. Onder Geld staat de rij Onderdelen met het aantal. De pagina toont per onderdeel (DigiGilde voorbeeld) de opdrachten met status, periode, begroot en uitgeput, live opgehaald en niet bewaard ([ADR 0064](../adr/0064-een-moeder-leest-de-opdrachten-van-haar-dochters-live-onder-geld.md)). De rest van wat hieronder staat, haalt grip nog niet op. Zijn functie in grip is directeur, de functie die Bijlage 1 voor ODI noemt: hij is het hoofd van ODI in het Mandaatbesluit BZK 2025 en de eigenaar van de organisatie, met mandaat tot € 5 miljoen. Hij gaf de directeur digitalisering en de directeur bedrijfsvoering ondermandaat ([ADR 0065](../adr/0065-een-mandaat-volgt-uit-het-mandaatbesluit-en-de-keten.md)).

**DigiGilde voorbeeld** (account, lezer). DigiGilde is een merk van ODI, dus ook daar is hij het hoofd in het besluit en de eigenaar van de organisatie; hij gaf Dana Directie ondermandaat. Als lezer leest hij de basis en de bedragen van de opdrachten van het gilde. Wat de moeder via de doorgifte ontvangt, leest de directeur digitalisering.

De moeder haalt op wat het gilde doorgeeft: opdrachten met status en bedragen, factuurgegevens, bezetting en capaciteit als aantallen per rol (namen alleen als de beheerder van het gilde dat aanzet), en kosten met overhead en dekking (ADR 0016, [architectuur](../architectuur.md)). Klasse D t/m F blijven in het gilde. Alleen de opdrachten haalt grip nu op; de andere routes bestaan met tests en worden nog niet gebruikt.

## Wat Grip nog niet kan

- **Meer van DigiGilde voorbeeld.** Onderdelen toont de opdrachten; bezetting, capaciteit, factuurgegevens en kosten van het gilde haalt grip niet op.
- **Tertaalrapportage.** Rapportage staat per jaar, niet per tertaal.
- **Mandaatgrenzen.** Grip kent zijn grens en de ondermandaten, maar alleen voor een ontvangen offerte; inkoop en facturen van ODI lopen nog buiten grip.

## Bronnen

- [Regeling agentschappen 2024](https://wetten.overheid.nl/BWBR0050264/)
- [Mandaatbesluit BZK 2025](https://wetten.overheid.nl/BWBR0051453/), bijlage 1, ODI
- [Functiegebouw Rijk, Topmanager](https://www.functiegebouwrijksoverheid.nl/functiegebouw/functiefamilies/lijnmanagement/topmanager-s16-18). De schaal is een inschatting; een directeur in een agentschap kan binnen 16-18 hoger zitten
