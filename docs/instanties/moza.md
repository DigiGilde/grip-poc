# MOZa voorbeeld

*Programma onder het Ministerie van BZK voorbeeld. Spiegelt het programma MijnOverheid Zakelijk (MOZa).*

## Rol in het stelsel

MOZa voorbeeld is een programma en heeft een eigen instantie. GDI voorbeeld keurt het programma goed, en het Ministerie van BZK voorbeeld is opdrachtgever namens GDI: het geeft het programma zijn jaarbudget en is ook de moeder. Het programma geeft zelf werk aan leveranciers, zoals DigiGilde voorbeeld en de Voorbeeldbeheerorganisatie, en boekt kosten die een leverancier voor het programma maakt. De uitvoering loopt via ODI voorbeeld, dat het werk door DigiGilde laat doen. De programmamanager komt uit het team van DigiGilde dat voor het programma werkt ([GLD-PGM](../personas/GLD-PGM.md)); hij werkt elke dag in het programma, als ingehuurde. Op de site van de echte NLDD staat MijnOverheid Zakelijk als een van de drie trajecten waarmee de NLDD begon ([Digitale Dienst](https://digitaledienst.overheid.nl/)); in de demo hangt MOZa onder BZK.

## Hoort bij

- **Moeder:** [Ministerie van BZK voorbeeld](bzk.md)
- **Dochters:** geen

## Koppelingen

**[Ministerie van BZK voorbeeld](bzk.md): moeder (`parent`)**

- De moeder mag de klassen A, B en C van de opdrachten van MOZa lezen ([ADR 0016](../adr/0016-symmetrische-instanties.md)).
- Het ministerie leest de opdrachten van MOZa mee onder Geld, Onderdelen, en bewaart niets ([ADR 0064](../adr/0064-een-moeder-leest-de-opdrachten-van-haar-dochters-live-onder-geld.md)).
- Het ministerie is ook opdrachtgever van MOZa voorbeeld 2026 en vraagt de stand op als iemand daar de opdracht opent.
- Een moeder geldt ook als tegenpartij. Aanvraag, offerte, akkoord, factuurgegevens en kostenposten gaan tussen MOZa en het ministerie zoals tussen andere instanties. Daarbovenop krijgt MOZa niets. In de voorbeeldgegevens staat MOZa voorbeeld 2026 aan beide kanten, zonder berichten.

**[DigiGilde voorbeeld](digigilde.md): opdrachtgever of opdrachtnemer (`counterpart`)**

- Een kostenpost die DigiGilde voor het programma uitvoert: het verzoek `requestCostItem`, en het ophalen `getCostItems` als iemand bij MOZa de kostenpost opent ([ADR 0052](../adr/0052-een-kostenpost-bij-een-andere-partij.md)).
- De opdracht Ontwikkeling ondernemersportaal 2026 gaat niet over de lijn: de offerte kwam als document binnen.

## Wie werkt er

- Mila Programma: programmadirecteur ([PRG-DIR](../personas/PRG-DIR.md))
- Fenna Financien: programmacontroller, ondersteunt de budgethouder ([PRG-CTRL](../personas/PRG-CTRL.md))
- Sanne Secretariaat: secretaris en PMO ([PRG-SEC](../personas/PRG-SEC.md))
- Pieter Product: product owner van een dienst ([PRG-PO](../personas/PRG-PO.md))
- Dirk Dienstverlening: teamlid van een dienst ([PRG-TEAM](../personas/PRG-TEAM.md))
- Bram Beheer: beheerder van de grip van het programma ([PRG-BEH](../personas/PRG-BEH.md))

**Ingehuurd, met een account:** Mark Manager, programmamanager uit het team van DigiGilde ([GLD-PGM](../personas/GLD-PGM.md)), lezer.

**Via de koppeling, vanuit de eigen grip:** Lars Lezer ([GLD-ACC](../personas/GLD-ACC.md)) en Priya Product ([GLD-EIG](../personas/GLD-EIG.md)) van DigiGilde, Anouk Aanvraag ([MIN-BEL](../personas/MIN-BEL.md)) van BZK.

## In de voorbeelddata

Dataset `programma`, geschreven voor oktober 2026: januari tot en met september zijn afgesloten.

**Mensen**

- Bram Beheer, beheerder.
- Mila Programma, aanvrager en tekenbevoegde, programmadirecteur.
- Fenna Financien, planner en lezer, financieel adviseur en budgethouder.
- Pieter Product, productowner.
- Dirk Dienstverlening, adviseur dienstverlening.
- Chantal Communicatie, communicatieadviseur. Zij heeft geen persona.
- Dora Directie, lezer, secretaris-generaal. Merel Mijlpaal, lezer, programmamanager. Zij hebben geen persona.
- Mark Manager en Sanne Secretariaat staan niet in de dataset.

**Mandaat:** het Mandaatbesluit BZK 2025, onderdeel BZK Kerndepartement en ABD, met de secretaris-generaal als hoofd. Dora Directie is eigenaar van de organisatie. Mila Programma heeft de functie directeur, met mandaat uit het besluit, en gaf Merel Mijlpaal ondermandaat tot € 50.000. Zie [de voorbeelden](../mandaten.md#de-voorbeelden) in mandaten en RegelRecht.

**Het programmabudget**

- MOZa voorbeeld 2026, van het Ministerie van BZK voorbeeld, heel 2026. Eigenaar Mila, manager Fenna. Mila, Pieter en Dirk werken er voor 100% op, Fenna voor 50% en Chantal voor 60%. In mei werkte Chantal 40%.

**Opdrachten aan leveranciers**, beide met de offerte als document en getekend door Mila

- Ontwikkeling ondernemersportaal 2026, aan Voorbeeldgilde, 1 maart tot en met 31 december 2026: Productmanager (0,5 FTE), Developers (2 FTE) en Ontwerper (0,5 FTE).
- Beheer en hosting 2026, aan de Voorbeeldbeheerorganisatie, heel 2026: Hosting (€ 120.000) en Beheer en monitoring (€ 60.000).

**Kostenposten**

- Zaalhuur bijeenkomst ondernemers november, € 12.000, uitgevoerd door DigiGilde voorbeeld. Het verzoek wacht tot de koppeling met het gilde loopt.
- Hotelovernachtingen werksessie september, € 4.000, met een factuur van € 3.864.
- Ontwikkeling ondernemersportaal (Voorbeeldgilde), € 415.000, met ontvangen en verwachte facturen per kwartaal.
- Beheer en hosting (Voorbeeldbeheerorganisatie), € 180.000, met ontvangen en verwachte facturen per kwartaal.

**Ook:** tariefkaarten voor 2026 en 2027, gelijk aan die van DigiGilde, en de organisaties Ministerie van BZK voorbeeld, Voorbeeldgilde en Voorbeeldbeheerorganisatie.

## Op de demo-omgeving

- **Draait:** sinds 28 november 2026; open de instantie via de startpagina https://grip-voorbeeld.rijks.app/
- **Uitrol:** `programma`, in het project `gv-ukr`
- **Peer in FSC:** `d`
- **Adres:** `https://component-1-programma-<project>.<basisdomein>/`
- **Op de startpagina:** rol "Programma", met de zin "Geeft opdrachten aan DigiGilde voorbeeld en boekt kosten die een leverancier voor het programma doet."

## Scenario's

- [MOZa vraagt DigiGilde om een kostenpost](../scenarios/moza-kostenpost.md)
- [Twee instanties raken gekoppeld](../scenarios/koppeling.md)
- [GDI, BZK en MOZa](../scenarios/gdi-bzk-moza.md)

## Wat grip hier nog niet kan

- **Diensten.** Een programma deelt zijn werk in naar diensten; grip kent dat begrip nog niet.
- **Een budget van een programma.** Het jaarbudget is de begroting van één opdracht van het ministerie.
- **GDI laten meelezen.** Dat GDI op het programma meeleest, waarschijnlijk via BZK, is niet gebouwd.
- **Een uitvoerder zonder grip.** Alleen een organisatie met een actieve koppeling kan een kostenpost uitvoeren. Facturen van de Voorbeeldbeheerorganisatie legt het programma zelf vast.
- **Overleg.** Besluiten en acties van het programmaoverleg staan nergens in grip.
- **De programmamanager via DigiGilde.** Dat hij uit het team van DigiGilde komt, staat niet in grip: zijn account bij MOZa en zijn inzet bij DigiGilde zijn niet gekoppeld.

## Bronnen

- [Digitale Dienst](https://digitaledienst.overheid.nl/): MijnOverheid Zakelijk als traject van de NLDD
