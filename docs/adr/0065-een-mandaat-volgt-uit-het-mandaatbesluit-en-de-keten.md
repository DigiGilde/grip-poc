# 0065 Een mandaat volgt uit het mandaatbesluit en de keten van ondermandaat

Status: voorgesteld (2026-11-29)

Herziet op een punt: [0063 een mandaat volgt uit regeling en functie](0063-een-mandaat-volgt-uit-regeling-en-functie.md)

## Context

ADR 0063 liet een verzonnen mandaatregeling per functie beslissen wie een ontvangen offerte aanvaardt. Bij het Rijk gaat het anders. De minister geeft in een mandaatbesluit mandaat aan functies, per organisatieonderdeel met een maximum per verplichting. Wie mandaat heeft, geeft een deel door aan wie onder hem werkt; de Awb laat dat toe als de mandaatgever het toestaat (art. 10:9). Het Mandaatbesluit BZK 2025 (BWBR0051453) staat één schakel verder toe en kent voor grote ICT-verplichtingen een gezamenlijke bevoegdheid (art. 3.3 lid 2). Het EZ-besluit (BWBR0052019) heeft geen bijlage met bedragen: elk hoofd van dienst legt ze vast in een eigen ondermandaatbesluit.

De opdrachtgever wil dat grip het echte besluit uitvoert, de keten volgt, en daarop ook inkoopfacturen en het uitgeven van offertes laat rusten. RegelRecht heeft daar nog geen constructie voor: RFC-042 stelt er een voor, maar is niet gebouwd en kent geen bedragen, lengte van de keten of gezamenlijke bevoegdheid.

## Besluit

1. **Het echte besluit is de regeling.** Grip voert het financiële deel van het Mandaatbesluit BZK 2025 en het EZ-besluit uit (aangaan van verplichtingen en doen van uitgaven, ondermandaat, gezamenlijke bevoegdheid); de rest staat er als tekst in. Elke regeling noemt haar vindplaats in Staatscourant en BWB.
2. **RFC-042 is de basis, grip vult aan.** Mandaat gaat naar een functie, nooit naar een persoon; ondermandaat is een keten; de uitkomst is bevoegd, onbevoegd of niet te controleren. Grip voegt het maximum per verplichting, de lengte van de keten, de gezamenlijke bevoegdheid en "nooit boven de gever" toe, in gewone artikelen van schema v0.8.24, en biedt dat RegelRecht als voorbeeld aan.
3. **De regels staan in de regeling, de feiten in grip.** Wie welke functie heeft en wie wie ondermandaat gaf, legt grip vast als feit in de kroniek. Grip stelt de keten samen en geeft haar de engine als functies en bedragen; de engine beslist of de keten mag en tot welk bedrag.
4. **Een instantie is een organisatieonderdeel.** Een instelling zegt welk onderdeel uit het besluit de instantie is en welke functie haar hoofd is. Wie die functie heeft, is de eigenaar van de organisatie; dat vervangt de vaststeller uit de regeling (0063, punt 6).
5. **Voorlopig stelt het platform vast.** Een versie van een regeling vaststellen blijft een handeling met datum en hash, maar het platform doet haar, niet een persoon in de instantie. Later een persoon met het juiste mandaat.
6. **Een factuur volgt optie B.** Wie aan de kostenpost gekoppeld is, verklaart dat er geleverd is; daarna krijgt de laagste in zijn keten wiens mandaat het bedrag dekt een taak. Wie ertussen staat, ziet de factuur maar tekent niet. Wie dekt, mag eerder akkoord geven; de administratie kan zijn taak eerder aanvragen. Afkeuren vraagt een reden en een vervolgactie; overrulen vraagt een argumentatie, staat in de kroniek, en de afkeurder krijgt een melding. Uitgewerkt in een eigen spec (stap 2).
7. **Gezamenlijke bevoegdheid komt uit de regeling.** De engine zegt of er een tweede akkoord nodig is en van welke functies; grip vraagt het en houdt de handeling vast tot het er is. Wie al tekende, telt niet als tweede.
8. **Een offerte uitgeven vraagt ook mandaat.** Bovenop het beheren van de opdracht: boven het eigen mandaat gaat de offerte pas weg na een akkoord hoger in de keten (stap 4).

## Gevolgen

- De voorbeelden krijgen echte functies, een SG bij BZK en EZK, en ketens van ondermandaat; namen blijven verzonnen.
- De regelingen staan in `regels/nl/<laag>/<regeling>/` in de root van de repository, de indeling van RegelRecht, met scenario's die CI met hun testloper draait.
- Een nieuwe versie van een besluit (een wijziging in de Staatscourant) is een nieuw bestand en een nieuwe vaststelling.
- Grip kent geen btw; het besluit rekent inclusief btw. Die vraag staat al bij de juristen.
- NLDD valt onder het DG DSO van EZK, dat nog geen eigen besluit heeft; tot dan geldt het tijdelijke besluit voor digitale zaken (Stcrt. 2026, 24099). GDI valt onder de DG Digitalisering en Overheidsorganisatie van BZK.
- Personele bevoegdheden uit het besluit (zoals mensen aannemen) zijn niet uitvoerbaar; ze zijn een kandidaat voor later.

## Later gewijzigd (2026-11-30)

[ADR 0067](0067-een-inkoopfactuur-volgt-de-lijn-en-het-mandaat.md) werkt punt 6 uit: de stroom van een inkoopfactuur, de factuur als werkelijk bedrag en afwezigheid met een vervanger. Daarvoor krijgen de regelingen een uitvoer voor vervanging, en kan een afwezige een tijdelijk ondermandaat geven.
