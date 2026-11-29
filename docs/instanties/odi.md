# ODI voorbeeld

*Agentschap onder het Ministerie van BZK voorbeeld. Spiegelt Rijksorganisatie ODI.*

## Rol in het stelsel

ODI voorbeeld is een agentschap en de contractpartij van het programma MOZa. Het Ministerie van BZK voorbeeld geeft ODI de opdracht voor de uitvoering, en ODI laat het werk doen door DigiGilde voorbeeld. DigiGilde is een merk van ODI; in grip is ODI de moeder van DigiGilde. ODI voert de administratie: facturen en kosten horen daar. Hoe dat in grip gaat, met goedkeuring vooraf en achteraf, is een ontwerp en nog niet gebouwd. De echte Rijksorganisatie ODI hoort bij BZK en biedt tijdelijke versterking bij complexe vraagstukken ([Rijksorganisatie ODI](https://www.rijksorganisatieodi.nl)).

**BZK is de eigenaar.** ODI is een agentschap binnen het DG Vastgoed en Bedrijfsvoering Rijk van BZK ([Organisatiebesluit BZK 2025](https://zoek.officielebekendmakingen.nl/stcrt-2025-29668.pdf), art. 14). De Regeling agentschappen 2024 kent drie rollen; tussen haakjes staat de oude naam ([Regeling agentschappen 2024](https://zoek.officielebekendmakingen.nl/stcrt-2024-32572.pdf), art. 1 en 6):

- **Continuïteitsverantwoordelijke (eigenaar):** de SG van BZK of diens plaatsvervanger. Bij ODI treedt de plaatsvervangend DG Vastgoed en Bedrijfsvoering Rijk op met mandaat. Die toetst en keurt de begroting, de tarieven, het jaarplan en de jaarrekening goed.
- **Beleidsverantwoordelijke (opdrachtgever):** de DG of directeur die ODI om werk vraagt. In de demo is dat het ministerie met de opdracht Uitvoering MOZa voorbeeld 2026.
- **Eindverantwoordelijke (opdrachtnemer):** de hoogste ambtenaar van ODI, in de demo Arjan Agentschap. Die is verantwoordelijk voor de uitvoering, het financieel beheer en de bedrijfsvoering.

In grip staat alleen de rol van beleidsverantwoordelijke: het ministerie is opdrachtgever van ODI. De eigenaar leest de begroting en de cijfers van ODI niet mee. Wie bij BZK waarover beslist, staat bij [het ministerie](bzk.md).

**De afgesproken route voor het werk van BZK (ontwerp, niet gebouwd)**

- BZK stuurt de aanvraag naar DigiGilde, als merk van ODI.
- Op de offerte is ODI de opdrachtnemer en DigiGilde het merk dat het werk doet. Iemand met mandaat binnen ODI tekent, bijvoorbeeld het hoofd van het merk tot een grens.
- Het werk staat in de grip van DigiGilde: begroting, team met de programmamanager van MOZa, maanden en eindrapport. Er komt geen tweede opdracht van ODI aan DigiGilde.
- De grip van ODI is de moeder. ODI ziet wat al zijn merken doen, en houdt volgens het ontwerp van de administratie de facturen, de goedkeuringen en het betaalbaar stellen.
- ODI is de eigenaar van het werk en de werkgever van de programmamanager. De dagelijkse leiding ligt bij de managers van DigiGilde.
- BZK koppelt technisch met de grip van DigiGilde en juridisch met ODI; zie [Wie koppelt met wie](digigilde.md).

## Hoort bij

- **Moeder:** geen moeder in de demo. In het personaboek hangt ODI onder het Ministerie van BZK voorbeeld, en in het echt is BZK de eigenaar; in grip is het ministerie opdrachtgever, geen moeder.
- **Dochters:** [DigiGilde voorbeeld](digigilde.md)

## Koppelingen

**[Ministerie van BZK voorbeeld](bzk.md): opdrachtgever of opdrachtnemer (`counterpart`)**

- Het ministerie is opdrachtgever van Uitvoering MOZa voorbeeld 2026 en vraagt de stand op als iemand daar de opdracht opent.

**[DigiGilde voorbeeld](digigilde.md): dochter (`child`)**

- Als moeder mag ODI de klassen A, B en C van de opdrachten van DigiGilde lezen ([ADR 0016](../adr/0016-symmetrische-instanties.md)). Namen komen alleen mee als de beheerder van DigiGilde dat aanzet.
- Onder Geld staat de rij Onderdelen. De pagina toont de opdrachten van DigiGilde met status, periode, begroot en uitgeput. ODI haalt ze op als iemand de pagina opent en bewaart niets. Gebouwd en getest, nog niet tussen echte instanties gezien ([ADR 0064](../adr/0064-een-moeder-leest-de-opdrachten-van-haar-dochters-live-onder-geld.md)).

## Wie werkt er

- Arjan Agentschap: algemeen directeur, eindverantwoordelijke ([ODI-AD](../personas/ODI-AD.md))
- Dilara Digitaal: directeur digitalisering, directeur van het hoofd van het gilde ([ODI-DIG](../personas/ODI-DIG.md))
- Bas Bedrijfsvoering: directeur bedrijfsvoering ([ODI-BV](../personas/ODI-BV.md))
- Bo Begroting: business controller ([ODI-BC](../personas/ODI-BC.md))
- Benno Beheer: beheerder van de grip van ODI ([ODI-BEH](../personas/ODI-BEH.md))

**Via de koppeling, vanuit de grip van BZK:** Anouk Aanvraag ([MIN-BEL](../personas/MIN-BEL.md)).

## In de voorbeelddata

Dataset `odi`.

**Mensen**

- Benno Beheer, beheerder.
- Arjan Agentschap, Dilara Digitaal, Bas Bedrijfsvoering en Bo Begroting, lezer.
- Aafke Afdeling, hoofd inkoop, en Teun Team, teamleider platformen, lezer. Zij hebben geen persona.

**Mandaat:** het Mandaatbesluit BZK 2025, onderdeel ODI, met de directeur als hoofd. Arjan Agentschap is eigenaar van de organisatie, met mandaat tot € 5 miljoen. Hij gaf Dilara Digitaal (tot € 500.000, met instemming van de DG) en Bas Bedrijfsvoering (tot € 50.000) ondermandaat, en zij gaven het een schakel verder aan Teun Team en Aafke Afdeling. Zie [de voorbeelden](../mandaten.md#de-voorbeelden) in mandaten en RegelRecht.

**Opdracht**

- Uitvoering MOZa voorbeeld 2026, van het Ministerie van BZK voorbeeld, heel 2026. Eén regel: Inzet DigiGilde voorbeeld via ODI voorbeeld (€ 300.000). Offerte van 1 december 2025, akkoord op 15 december 2025. Eigenaar Dilara. De opdracht is in uitvoering.
- ODI heeft geen tariefkaart en geeft DigiGilde in grip geen opdracht.

**Organisaties:** ODI voorbeeld, Voorbeeldgilde als dochter, en het Ministerie van BZK voorbeeld.

## Op de demo-omgeving

- **Draait:** sinds 28 november 2026; open de instantie via de startpagina https://grip-voorbeeld.rijks.app/
- **Uitrol:** `odi`, in het project `gv-ukr`
- **Peer in FSC:** `o`
- **Adres:** `https://component-1-odi-<project>.<basisdomein>/`
- **Op de startpagina:** rol "Opdrachtnemer", met de zin "Agentschap en contractpartij van het programma; moeder van DigiGilde voorbeeld."

## Scenario's

- [GDI, BZK en MOZa](../scenarios/gdi-bzk-moza.md)

## Wat grip hier nog niet kan

- **Meer van DigiGilde dan de opdrachten.** Bezetting, capaciteit, factuurgegevens en kosten van DigiGilde haalt grip niet op. Een opdracht die DigiGilde niet kan prijzen, ontbreekt onder Onderdelen zonder melding.
- **De route via het merk.** Dat ODI opdrachtnemer is en DigiGilde als merk het werk doet, is ontwerp. In de voorbeelddata staat Uitvoering MOZa voorbeeld 2026 in de grip van ODI, niet in die van DigiGilde.
- **De administratie bij ODI.** Inkoop, factuur en betaalbaar stellen, met goedkeuring op mandaat vooraf en achteraf: ontwerp.
- **Tertaalrapportage.** Rapportage staat per jaar; een stand per tertaal ontbreekt.
- **Afstemmen met bedrijfsvoering.** De cijfers van het gilde worden buiten grip naast de administratie van ODI gelegd.

## Bronnen

- [Rijksorganisatie ODI](https://www.rijksorganisatieodi.nl): hoort bij BZK, tijdelijke versterking bij complexe vraagstukken
- [Regeling agentschappen 2024](https://zoek.officielebekendmakingen.nl/stcrt-2024-32572.pdf): de drie rollen en wat de continuïteitsverantwoordelijke goedkeurt (art. 1 en 6)
- [Organisatiebesluit BZK 2025](https://zoek.officielebekendmakingen.nl/stcrt-2025-29668.pdf): ODI hoort bij het DG Vastgoed en Bedrijfsvoering Rijk (art. 14)
- [Wijziging Mandaatbesluit BZK 2025, bijlage 1](https://zoek.officielebekendmakingen.nl/stcrt-2026-8144.pdf): de mandaten bij ODI
