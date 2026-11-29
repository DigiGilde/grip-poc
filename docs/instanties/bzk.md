# Ministerie van BZK voorbeeld

*Ministerie. Spiegelt het Ministerie van Binnenlandse Zaken en Koninkrijksrelaties (BZK).*

## Rol in het stelsel

Het Ministerie van BZK voorbeeld is gedelegeerd opdrachtgever namens GDI voorbeeld: GDI keurt het programma MOZa goed en legt het opdrachtgeverschap bij het ministerie. Het ministerie is opdrachtgever en moeder van MOZa voorbeeld en geeft het programma zijn jaarbudget. Binnen dat budget geeft het ODI voorbeeld de opdracht voor de uitvoering. Het ministerie doet veel meer dan dit programma; in de demo staat alleen dit deel. De generieke digitale infrastructuur wordt sinds 2023 betaald uit een centraal budget dat BZK beheert ([Logius, financiering](https://www.logius.nl/financiering)). Dat de minister van BZK stelselverantwoordelijk is voor de GDI, is in de demo een aanname.

**De afgesproken route voor de uitvoering (ontwerp, niet gebouwd)**

- BZK stuurt de aanvraag naar DigiGilde, als merk van ODI. Op de offerte is ODI de opdrachtnemer en DigiGilde het merk dat het werk doet; iemand met mandaat binnen ODI tekent.
- Het werk, ook de programmamanager van MOZa, staat in de grip van DigiGilde. ODI is daar de moeder van en houdt de facturen, de goedkeuringen en het betaalbaar stellen.

## Hoort bij

- **Moeder:** geen moeder in de demo
- **Dochters:** [MOZa voorbeeld](moza.md)
- ODI voorbeeld hangt in het personaboek onder het ministerie, maar is in grip geen dochter: het is opdrachtnemer.

## Koppelingen

**[GDI voorbeeld](gdi.md): opdrachtgever of opdrachtnemer (`counterpart`)**

- GDI is opdrachtgever van de opdracht Gedelegeerd opdrachtgeverschap MOZa voorbeeld 2026. GDI ziet de stand als iemand daar de opdracht opent.

**[MOZa voorbeeld](moza.md): dochter (`child`)**

- Als moeder mag het ministerie de klassen A, B en C van de opdrachten van MOZa lezen ([ADR 0016](../adr/0016-symmetrische-instanties.md)).
- Onder Geld staat de rij Onderdelen. De pagina toont de opdrachten van MOZa met status, periode, begroot en uitgeput, en de totalen over de lopende opdrachten. Het ministerie haalt ze op als iemand de pagina opent en bewaart niets. Alleen wie alle cijfers leest (beheerder en lezer) ziet het. Gezien tussen lokale FSC-instanties ([ADR 0064](../adr/0064-een-moeder-leest-de-opdrachten-van-haar-dochters-live-onder-geld.md)).
- Het ministerie is ook opdrachtgever van MOZa voorbeeld 2026 en ziet de stand als iemand de opdracht opent.

**[ODI voorbeeld](odi.md): opdrachtgever of opdrachtnemer (`counterpart`)**

- Het ministerie is opdrachtgever van Uitvoering MOZa voorbeeld 2026 en ziet de stand als iemand de opdracht opent.
- De uitputting alleen als iemand erom vraagt en ODI de financiële inzage aanzet. De bootstrap zet die niet.

## Wie werkt er

- Dorien Digitalisering: directeur-generaal, beleidsverantwoordelijke ([MIN-DG](../personas/MIN-DG.md))
- Tess Teken: directeur, budgethouder ([MIN-DIR](../personas/MIN-DIR.md))
- Anouk Aanvraag: senior beleidsmedewerker, opdrachtgever namens de directie ([MIN-BEL](../personas/MIN-BEL.md))
- Coen Controle: controller FEZ ([MIN-FEZ](../personas/MIN-FEZ.md))
- Astrid Administratie: medewerker financiële administratie, prestatieverklaarder ([MIN-ADM](../personas/MIN-ADM.md))
- Ivo Informatie: adviseur CIO-office ([MIN-CIO](../personas/MIN-CIO.md))
- Berend Beheer: beheerder van de grip van het ministerie ([MIN-BEH](../personas/MIN-BEH.md))

**Via de koppeling, vanuit de eigen grip:** Petra Programmering ([GDI-VZ](../personas/GDI-VZ.md)) en Stef Stelsel ([GDI-SEC](../personas/GDI-SEC.md)) van GDI, Mila Programma ([PRG-DIR](../personas/PRG-DIR.md)) van MOZa.

## In de voorbeelddata

Dataset `bzk`.

**Mensen**

- Berend Beheer, beheerder.
- Dorien Digitalisering, lezer. Zij aanvaardt het opdrachtgeverschap van GDI.
- Tess Teken, tekenbevoegde, budgethouder.
- Anouk Aanvraag, aanvrager, opdrachtgever namens de directie.
- Coen Controle, Astrid Administratie en Ivo Informatie, lezer.

**Opdracht die het ministerie ontving**

- Gedelegeerd opdrachtgeverschap MOZa voorbeeld 2026, van GDI voorbeeld, 1 januari tot en met 31 december 2026. Regels: Programmabudget MOZa voorbeeld 2026 (€ 1.580.000) en Uitvoering via ODI voorbeeld 2026 (€ 300.000). Offerte van 20 oktober 2025, akkoord op 10 november 2025. Eigenaar Dorien.

**Opdrachten die het ministerie gaf**, beide onder de opdracht van GDI, eigenaar Anouk, getekend door Tess

- MOZa voorbeeld 2026, aan MOZa voorbeeld, heel 2026. Regels: Programmamanager (1 FTE), Financieel adviseur (0,5 FTE), Productowner (1 FTE), Adviseur dienstverlening (1 FTE), Communicatieadviseur (0,6 FTE), Bijeenkomsten en reizen (€ 60.000) en Opdrachten aan leveranciers (€ 650.000). Offerte van 17 november 2025, akkoord op 11 december 2025.
- Uitvoering MOZa voorbeeld 2026, aan ODI voorbeeld, heel 2026. Eén regel: Inzet DigiGilde voorbeeld via ODI voorbeeld (€ 300.000). Offerte van 1 december 2025, akkoord op 15 december 2025.

**Organisaties:** het ministerie, MOZa voorbeeld als dochter, GDI voorbeeld en ODI voorbeeld.

Het ministerie heeft geen tariefkaart en zet niemand in.

## Op de demo-omgeving

- **Draait:** sinds 28 november 2026; open de instantie via de startpagina https://grip-voorbeeld.rijks.app/
- **Uitrol:** `bzk`, in het project `gv-ukr`
- **Peer in FSC:** `b`
- **Adres:** `https://component-1-bzk-<project>.<basisdomein>/`
- **Op de startpagina:** rol "Ministerie", met de zin "Gedelegeerd opdrachtgever namens GDI: geeft MOZa voorbeeld het jaarbudget en ODI voorbeeld de opdracht voor de uitvoering."

## Scenario's

- [GDI, BZK en MOZa](../scenarios/gdi-bzk-moza.md)

## Wat grip hier nog niet kan

- **Meer van MOZa dan de opdrachten.** Bezetting, capaciteit, factuurgegevens en kosten van MOZa haalt grip niet op. Een opdracht die MOZa niet kan prijzen, slaat MOZa over zonder melding, dus ontbreekt ze ook onder Onderdelen.
- **Berichten met MOZa.** Een aanvraag, offerte of akkoord vraagt de soort opdrachtgever of opdrachtnemer. BZK en MOZa kennen elkaar als moeder en dochter, dus de opdracht MOZa voorbeeld 2026 staat alleen in de voorbeeldgegevens aan beide kanten.
- **Een budget van een programma.** Het jaarbudget van MOZa is een opdracht met een offerte en een akkoord. In het echt is het een toedeling uit de begroting.
- **GDI laten meelezen.** Dat GDI via het ministerie meeleest op MOZa, is niet gebouwd. Onderdelen leest alleen het ministerie.
- **Een overzicht als opdrachtgever.** Wat het ministerie vroeg, tekende en uitgaf, staat niet bij elkaar.
- **De route via het merk van ODI.** Dat de aanvraag naar DigiGilde als merk van ODI gaat en de offerte ODI als opdrachtnemer noemt, is ontwerp. In de voorbeelddata gaat de opdracht naar ODI en ligt het werk niet bij DigiGilde.
- **Prestatieverklaring en verrekenen.** Grip legt niet vast dat geleverd is wat gefactureerd wordt, en kent geen doorbelasting tussen onderdelen van het Rijk.

## Bronnen

- [Logius, financiering](https://www.logius.nl/financiering): de GDI wordt vanaf 2023 betaald uit een centraal budget, dat BZK beheert
