# Ministerie van EZK voorbeeld

*Ministerie. Spiegelt het ministerie EZK.*

## Rol in het stelsel

Het Ministerie van EZK voorbeeld is de moeder van NLDD voorbeeld. Onder het ministerie valt een directoraat-generaal voor digitaliseringsbeleid, en daaronder de NLDD; die plaats is in de demo een aanname. Het ministerie geeft zelf geen opdrachten aan DigiGilde en neemt er geen aan. Het wil op een hoger niveau zien hoe NLDD ervoor staat: wat de dienst heeft lopen, wat het kost en hoeveel mensen eraan werken. Dat geeft NLDD door aan het ministerie; een scherm daarvoor is er nog niet. De staatssecretarissen van EZK en BZK informeerden samen de Kamer over de start van de echte NLDD ([Digitale Dienst](https://digitaledienst.overheid.nl/)).

## Hoort bij

- **Moeder:** geen moeder in de demo
- **Dochters:** [NLDD voorbeeld](nldd.md)

## Koppelingen

**[NLDD voorbeeld](nldd.md): dochter (`child`)**

- Als moeder mag het ministerie de klassen A, B en C van de opdrachten van NLDD lezen ([ADR 0016](../adr/0016-symmetrische-instanties.md)). Namen van wie aan een opdracht werkt komen alleen mee als de beheerder van NLDD dat aanzet.
- Onder Geld staat de rij Onderdelen. De pagina toont de opdrachten van NLDD met status, periode, begroot en uitgeput. Het ministerie haalt ze op als iemand de pagina opent en bewaart niets. Gebouwd en getest, nog niet tussen echte instanties gezien ([ADR 0064](../adr/0064-een-moeder-leest-de-opdrachten-van-haar-dochters-live-onder-geld.md)).

## Wie werkt er

- Sabine Samenleving: directeur-generaal Digitaliseringsbeleid Samenleving en Overheid, beleidsverantwoordelijke ([EZK-DG](../personas/EZK-DG.md))
- Mirjam Middelen: controller FEZ ([EZK-FEZ](../personas/EZK-FEZ.md))
- Babette Beheer: beheerder van de grip van het ministerie ([EZK-BEH](../personas/EZK-BEH.md))

## In de voorbeelddata

Dataset `ezk`.

**Mensen**

- Babette Beheer, beheerder.
- Sabine Samenleving, lezer, directeur-generaal.
- Mirjam Middelen, lezer, controller.
- Sjoerd Staf, lezer, secretaris-generaal.
- Ruud Richting, lezer, directeur Digitale Overheid.

**Mandaat:** het Besluit mandaat, volmacht en machtiging EZK 2026 met het tijdelijke besluit voor digitale zaken, onderdeel DG Digitale Samenleving en Overheid, met de directeur-generaal als hoofd. Sabine Samenleving is eigenaar van de organisatie en heeft via het tijdelijke besluit het mandaat van de DG van BZK; zij gaf Ruud Richting ondermandaat. Sjoerd Staf heeft in dit onderdeel geen mandaat. Zie [de voorbeelden](../mandaten.md#de-voorbeelden) in mandaten en RegelRecht.

**Organisaties:** het Ministerie van EZK voorbeeld en NLDD voorbeeld.

**Opdrachten:** geen. De instantie bevat alleen de mensen en de organisaties; onder Geld staat bij Onderdelen wat NLDD voorbeeld doet.

## Op de demo-omgeving

- **Draait:** sinds 28 november 2026; open de instantie via de startpagina https://grip-voorbeeld.rijks.app/
- **Uitrol:** `ezk`, in het project `gv-ukr`
- **Peer in FSC:** `z`
- **Adres:** `https://component-1-ezk-<project>.<basisdomein>/`
- **Op de startpagina:** rol "Ministerie", met de zin "Moeder van NLDD voorbeeld."

## Scenario's

Nog geen.

## Wat grip hier nog niet kan

- **Meer van NLDD dan de opdrachten.** Bezetting, capaciteit, factuurgegevens en kosten van NLDD haalt grip niet op. Een opdracht die NLDD niet kan prijzen, ontbreekt onder Onderdelen zonder melding.
- **Verantwoording van NLDD.** Er is geen budget van de dienst en geen stand op een vast moment.
- **Mandaatgrenzen.** Het DG Digitale Samenleving en Overheid heeft nog geen eigen mandaatbesluit; grip rekent met het tijdelijke besluit en de bedragen van BZK.

## Bronnen

- [Digitale Dienst](https://digitaledienst.overheid.nl/): de start van de NLDD, gemeld door de staatssecretarissen van EZK en BZK
