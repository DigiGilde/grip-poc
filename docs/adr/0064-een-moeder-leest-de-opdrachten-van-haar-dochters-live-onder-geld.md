# 0064 Een moeder leest de opdrachten van haar dochters live onder Geld

Status: voorgesteld (2026-11-29)

## Context

Een moederinstantie haalt op wat haar dochters doen (ADR 0016). De dochter levert dat al: de operatie `getHandoverAssignments` geeft alle opdrachten met status, periode en bedragen, zonder namen van mensen, en alleen aan een peer met de rol moeder. Maar geen grip haalde het op en geen scherm toonde het. Het Ministerie van BZK voorbeeld zag niet hoe MOZa voorbeeld ervoor staat, ODI voorbeeld niet wat DigiGilde voorbeeld doet, en het Ministerie van EZK voorbeeld niet wat NLDD voorbeeld doet.

De eigenaar gaf vooraf akkoord dat de ontwerper de keuzes maakt en bouwt. Ze staan hieronder als voorstel; de eigenaar valideert ze.

## Besluit

**Waar.** Onder Geld staat een rij "Onderdelen", alleen bij een instantie met dochters, met het aantal als korte waarde. De rij leidt naar de pagina `/geld/onderdelen`. Het onderdeel hoort bij Geld en niet bij een eigen plek: het gaat om cijfers, en de lezers van Geld zijn de mensen die het moeten zien. Het woord dochter staat niet op het scherm: de pagina heet "Onderdelen".

**Voor wie.** Alleen wie onder Geld de cijfers over alle opdrachten mag lezen: de beheerder en de lezer. Wie één opdracht ziet, ziet de rij niet en krijgt van de server een 403. De server beslist; de balk volgt.

**Hoe opgehaald.** Elke keer dat iemand de pagina opent, vraagt de moeder `getHandoverAssignments` aan alle dochters tegelijk: de actieve peers aan dezelfde kant van de grens tussen voorbeeld en echt werk, met de rol dochter en een grant voor `grip-opdrachtverkeer`, op naam gesorteerd. Elke dochter krijgt een eigen grens van 8 seconden. Een antwoord wordt tegen het schema gecontroleerd. De moeder bewaart niets en heeft geen cache (ADR 0053).

**Wat de pagina toont.** Per dochter een sectie met de naam als kop. Daarin de opdrachten in drie groepen:

- Lopend: akkoord en in uitvoering.
- Potentieel: aangevraagd en offerte gemaakt.
- Afgerond: afgerond en verantwoord.

Een opdracht in voorbereiding, afgewezen of geannuleerd laat de moeder weg. Per opdracht staan de naam, de status als label, en in de stille regel eronder de opdrachtgever, de periode en de bedragen: "uitgeput € x van € y" bij lopend en afgerond, "offerte € x" bij potentieel. Een lopende opdracht met een begroting van nul heeft geen begroting: dan staat er "uitgeput € x van offerte € y", of "uitgeput € x van € 0" zonder offerte, met het label "Geen begroting" in plaats van de status. Het offertebedrag telt dan mee als begroot. Begroot en uitgeput worden opgeteld over de lopende opdrachten en staan in de groep Lopend, alleen als er iets loopt; potentieel en afgerond staan erbij zonder totaal. Er is geen link naar de opdracht bij de dochter: de moeder heeft daar geen account.

**Wat niet.** Alleen de klassen A en B komen mee: opdrachtnaam, status, periode en organisaties, en de bedragen. Geen namen van mensen, geen bezetting of capaciteit, geen factuurgegevens, geen kosten van de dochter.

**Als een dochter niet antwoordt.** De pagina toont bij die dochter "Niet op te halen bij {naam}" met een korte reden, zonder cijfers. De andere dochters staan er gewoon. Drie redenen:

- `unreachable`: geen antwoord, een time-out of een fout in de outway.
- `refused`: de dochter antwoordt met een 403 en kent deze instantie niet als moeder.
- `bad_answer`: het antwoord voldoet niet aan het schema.

Een dochter met een probleem heeft geen cijfers, ook niet uit een eerdere keer.

**Aantal op Geld.** Het aantal op de rij komt uit een eigen route die alleen het register leest en de outway niet aanroept, zodat Geld niet wacht op de dochters.

## Gevolgen

- Een moeder ziet wat haar dochters doen zonder dat iemand bij de dochter een overzicht maakt. De stand is die van het moment van ophalen en de pagina zegt dat, onder "Stand van". Gezien tussen lokale FSC-instanties (`just local-up fsc`): het Ministerie van BZK voorbeeld leest MOZa voorbeeld, en toont "Niet op te halen" als de inway van MOZa uit staat. ODI en EZK lezen met dezelfde code; dat is nog niet tussen echte instanties gezien.
- Een dochter die langzaam of niet antwoordt, houdt de pagina hooguit 8 seconden op.
- De moeder kan niet zien wat de dochter wegliet. Een opdracht die de dochter niet kan prijzen, slaat ze over zonder melding (`getHandoverAssignments`). Een totaal kan dus te laag zijn. Dit te veranderen vraagt een wijziging van het contract, en dat staat niet in deze stap.
- Een dochter die de moeder niet in haar register heeft, geeft `refused`. De beheerder van de dochter lost dat op met de koppeling, zoals bij elke andere koppeling.
- Niet gebouwd en nog open: GDI die via BZK meeleest, volgen door een partij die geen moeder is, en bezetting, capaciteit, factuurgegevens en kosten van de dochter. Het scenario "GDI, BZK en MOZa" houdt de bijbehorende vragen.
- Het onderdeel staat in de balk van de beheerder en de lezer van elke moeder. Of de lezers bij BZK allemaal MOZa mogen zien, is een keuze van de eigenaar van de moeder: de rol lezer geeft het nu aan allen.
