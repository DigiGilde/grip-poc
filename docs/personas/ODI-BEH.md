---
code: ODI-BEH
naam: Benno Beheer
rol: Beheerder van de grip van ODI voorbeeld
organisatie: ODI voorbeeld
eenheid: Directie Bedrijfsvoering ODI
fgr:
  functie: Senior Adviseur Bedrijfsvoering
  familie: Bedrijfsvoering
  schaal: "11-13"
  url: https://www.functiegebouwrijksoverheid.nl/functiegebouw/functiefamilies/bedrijfsvoering/senior-adviseur-bedrijfsvoering
  inschatting: true
mandaat:
  tekst: "Geen financieel mandaat; beheert de rechten in grip in opdracht van de directeur bedrijfsvoering [aanname]"
  bron: aanname
grips:
  - instantie: ODI voorbeeld
    toegang: account
    rechten: [beheerder]
    relaties: []
    voorbeeldpersoon: Benno Beheer
    dataset: odi
---

# ODI-BEH Benno Beheer

## Wie

Benno regelt de grip van ODI voorbeeld vanuit bedrijfsvoering, naast ander werk. Hij zet collega's erin en onderhoudt de koppelingen met het Ministerie van BZK voorbeeld en DigiGilde voorbeeld, het gilde dat onder ODI valt.

## Verantwoordelijk voor

- Personen en rechten in grip.
- De koppelingen met andere grips, en per koppeling of de tegenpartij de uitputting mag opvragen.
- Een eigenaar aanwijzen als die is vertrokken.

## Mandaat en handtekening

Geen financieel mandaat [aanname]. Een beheerder wijzigt geen begroting of opdracht; hij geeft rechten op aanwijzing van de directeur bedrijfsvoering [aanname].

## Wat die nodig heeft

- Wie welk recht heeft, sinds wanneer en van wie.
- Welke koppelingen werken en wat er via de outbox niet aankwam.
- Wat er in de instantie gebeurde (Activiteit).

## Ritme

- Bij elke nieuwe of vertrekkende collega.
- Op verzoek: een eigenaar aanwijzen, een koppeling nakijken.

## In Grip

**ODI voorbeeld** (account, beheerder). Hij landt op Start en ziet alle plekken behalve Aanvragen, met Beheer apart aan het eind. Hij leest alle gegevensklassen. Hij maakt personen aan, kent rechten toe, wijst eigenaren aan en regelt de koppelingen. Onder Geld staat de rij Onderdelen met de opdrachten van DigiGilde voorbeeld, live opgehaald ([ADR 0064](../adr/0064-een-moeder-leest-de-opdrachten-van-haar-dochters-live-onder-geld.md)). Een offerte maken of een maand afsluiten kan hij niet, ook als beheerder niet. Hij ziet de opdracht Uitvoering MOZa voorbeeld 2026 en zet de koppeling met het gilde aan. De koppeling met het ministerie heeft de rol Eigenaar: het ministerie haalt de opdrachten op waarvan het opdrachtgever is, en van de rest alleen totalen ([ADR 0066](../adr/0066-de-eigenaar-van-een-agentschap-leest-eigen-opdrachten-en-totalen.md)). Komen berichten aan een koppeling niet aan, dan krijgt hij de taak "Kijk waarom berichten aan {koppeling} niet aankomen"; onder Beheer, Koppelingen zet hij ze opnieuw in de wachtrij of zet ze opzij (ADR 0061). Als eerste beheerder is hij de persoon waarmee een bezoeker van het voorbeeld binnenkomt.

## Wat Grip nog niet kan

- **Mandaatgrenzen.** Hij kan iemand tekenbevoegd maken, maar geen bedrag bij dat recht zetten.
- **Meer van DigiGilde voorbeeld.** Onderdelen toont de opdrachten; bezetting, capaciteit, factuurgegevens en kosten van het gilde haalt grip niet op.

## Bronnen

- [Functiegebouw Rijk, Senior Adviseur Bedrijfsvoering](https://www.functiegebouwrijksoverheid.nl/functiegebouw/functiefamilies/bedrijfsvoering/senior-adviseur-bedrijfsvoering). De groep is een inschatting: het Functiegebouw kent geen beheerder van een systeem
- [Toegang](../toegang.md)
