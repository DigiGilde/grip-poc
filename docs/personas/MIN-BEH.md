---
code: MIN-BEH
naam: Berend Beheer
rol: Beheerder van de grip van het ministerie
organisatie: Ministerie van BZK voorbeeld
eenheid: SG BZK voorbeeld
fgr:
  functie: Senior Adviseur Bedrijfsvoering
  familie: Bedrijfsvoering
  schaal: "11-13"
  url: https://www.functiegebouwrijksoverheid.nl/functiegebouw/functiefamilies/bedrijfsvoering/senior-adviseur-bedrijfsvoering
  inschatting: true
mandaat:
  tekst: "Geen financieel mandaat; beheert de rechten in grip in opdracht van de secretaris-generaal [aanname]"
  bron: aanname
grips:
  - instantie: Ministerie van BZK voorbeeld
    toegang: account
    rechten: [beheerder]
    relaties: []
    voorbeeldpersoon: Berend Beheer
    dataset: bzk
---

# MIN-BEH Berend Beheer

## Wie

Berend regelt de grip van het ministerie naast ander werk in de bedrijfsvoering. Hij zet collega's erin, kent rechten toe en onderhoudt de koppelingen met GDI voorbeeld, MOZa voorbeeld en ODI voorbeeld. Zijn plaats in de boom is een aanname.

## Verantwoordelijk voor

- Personen en rechten in grip.
- De koppelingen met andere grips, en per koppeling of de tegenpartij de uitputting mag opvragen.
- Een eigenaar aanwijzen als die is vertrokken.

## Mandaat en handtekening

Geen financieel mandaat [aanname]. Een beheerder wijzigt geen begroting of opdracht; hij geeft rechten op aanwijzing van de secretaris-generaal [aanname].

## Wat die nodig heeft

- Wie welk recht heeft, sinds wanneer en van wie.
- Welke koppelingen werken en wat er via de outbox niet aankwam.
- Wat er in de instantie gebeurde (Activiteit).

## Ritme

- Bij elke nieuwe of vertrekkende collega.
- Op verzoek: een eigenaar aanwijzen, een koppeling nakijken.

## In Grip

**Ministerie van BZK voorbeeld** (account, beheerder). Hij landt op Start en ziet alle plekken behalve Aanvragen, met Beheer apart aan het eind. Hij leest alle gegevensklassen. Hij maakt personen aan, kent rechten toe, wijst eigenaren aan en regelt de koppelingen. In de voorbeeldketen zet de bootstrap ze al. Berichten die niet aankomen ziet hij onder Beheer, Koppelingen en als taak per koppeling; hij zet ze opnieuw in de wachtrij of legt ze opzij. Onder Geld staat de rij Onderdelen met de opdrachten van MOZa voorbeeld, live opgehaald ([ADR 0064](../adr/0064-een-moeder-leest-de-opdrachten-van-haar-dochters-live-onder-geld.md)). Een offerte maken of een maand afsluiten kan hij niet, ook als beheerder niet. Als eerste beheerder is hij de persoon waarmee een bezoeker van het voorbeeld binnenkomt.

Scenario's: [GDI, BZK en MOZa](../scenarios/gdi-bzk-moza.md).

## Wat Grip nog niet kan

- **Mandaatgrenzen.** Hij kan iemand tekenbevoegd maken, maar geen bedrag bij dat recht zetten.
- **Meer van MOZa voorbeeld.** Onderdelen toont de opdrachten; bezetting, capaciteit, factuurgegevens en kosten van MOZa haalt grip niet op.
- **Volgen.** Hij kan niet inrichten dat het ministerie opdrachten van MOZa voorbeeld volgt.

## Bronnen

- [Functiegebouw Rijk, Senior Adviseur Bedrijfsvoering](https://www.functiegebouwrijksoverheid.nl/functiegebouw/functiefamilies/bedrijfsvoering/senior-adviseur-bedrijfsvoering). De groep is een inschatting: het Functiegebouw kent geen beheerder van een systeem
- [toegang.md](../toegang.md)
