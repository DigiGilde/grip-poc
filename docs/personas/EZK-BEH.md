---
code: EZK-BEH
naam: Babette Beheer
rol: Beheerder van de grip van het ministerie
organisatie: Ministerie van EZK voorbeeld
eenheid: Secretariaat-generaal EZK voorbeeld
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
  - instantie: Ministerie van EZK voorbeeld
    toegang: account
    rechten: [beheerder]
    relaties: []
    voorbeeldpersoon: Babette Beheer
    dataset: ezk
---

# EZK-BEH Babette Beheer

## Wie

Babette regelt de grip van het ministerie van EZK voorbeeld, de moederinstantie van NLDD voorbeeld, naast ander werk. Zij zet de directeur-generaal en de controller erin. Haar plaats in de boom is een aanname.

## Verantwoordelijk voor

- Personen en rechten in grip.
- De koppelingen met andere grips, en per koppeling of de tegenpartij de uitputting mag opvragen.
- Een eigenaar aanwijzen als die is vertrokken.

## Mandaat en handtekening

Geen financieel mandaat [aanname]. Een beheerder wijzigt geen begroting of opdracht; zij geeft rechten op aanwijzing van de secretaris-generaal [aanname].

## Wat die nodig heeft

- Wie welk recht heeft, sinds wanneer en van wie.
- Welke koppelingen werken en wat er via de outbox niet aankwam.
- Wat er in de instantie gebeurde (Activiteit).

## Ritme

- Bij elke nieuwe of vertrekkende collega.
- Op verzoek: een eigenaar aanwijzen, een koppeling nakijken.

## In Grip

**Ministerie van EZK voorbeeld** (account, beheerder). Zij landt op Start en ziet alle plekken behalve Aanvragen, met Beheer apart aan het eind. Zij leest alle gegevensklassen. Zij maakt personen aan, kent rechten toe, wijst eigenaren aan en regelt de koppelingen. In de voorbeeldketen zet de bootstrap ze al. Berichten die niet aankomen ziet zij onder Beheer, Koppelingen en als taak per koppeling; zij zet ze opnieuw in de wachtrij of legt ze opzij. Onder Geld staat de rij Onderdelen met de opdrachten van NLDD voorbeeld, live opgehaald ([ADR 0064](../adr/0064-een-moeder-leest-de-opdrachten-van-haar-dochters-live-onder-geld.md)). Een offerte maken of een maand afsluiten kan zij niet, ook als beheerder niet. Als eerste beheerder is zij de persoon waarmee een bezoeker van het voorbeeld binnenkomt.

Scenario's: [GDI, BZK en MOZa](../scenarios/gdi-bzk-moza.md).

## Wat Grip nog niet kan

- **Mandaatgrenzen.** Zij kan iemand tekenbevoegd maken, maar geen bedrag bij dat recht zetten.
- **Meer van NLDD voorbeeld.** Onderdelen toont de opdrachten; bezetting, capaciteit, factuurgegevens en kosten van NLDD haalt grip niet op.
- **Verantwoording aan EZK.** NLDD legt geen verantwoording af in grip.

## Bronnen

- [Functiegebouw Rijk, Senior Adviseur Bedrijfsvoering](https://www.functiegebouwrijksoverheid.nl/functiegebouw/functiefamilies/bedrijfsvoering/senior-adviseur-bedrijfsvoering). De groep is een inschatting: het Functiegebouw kent geen beheerder van een systeem
- [toegang.md](../toegang.md)
