# 0064 Een moeder leest de opdrachten van haar dochters live onder Geld

Status: voorgesteld (2026-11-29)

## Context

Een moederinstantie haalt op wat haar dochters doen (ADR 0016). De dochter levert dat al: de operatie `getHandoverAssignments` geeft alle opdrachten met status, periode en bedragen, zonder namen van mensen, en alleen aan een peer met de rol moeder. Maar geen grip haalde het op en geen scherm toonde het. Het Ministerie van BZK voorbeeld zag niet hoe MOZa voorbeeld ervoor staat, ODI voorbeeld niet wat DigiGilde voorbeeld doet, en het Ministerie van EZK voorbeeld niet wat NLDD voorbeeld doet.

De eigenaar gaf vooraf akkoord dat de ontwerper de keuzes maakt en bouwt. Ze staan hieronder als voorstel; de eigenaar valideert ze.

## Besluit

**Waar.** Onder Geld staat een rij "Onderdelen", alleen bij een instantie met dochters, met het aantal als korte waarde. De rij leidt naar de pagina `/geld/onderdelen`. Het onderdeel hoort bij Geld en niet bij een eigen plek: het gaat om cijfers, en de lezers van Geld zijn de mensen die het moeten zien. Het woord dochter staat niet op het scherm: de pagina heet "Onderdelen".

**Voor wie.** Wie onder Geld de cijfers over alle opdrachten mag lezen, de beheerder en de lezer, leest elke dochter. Daarnaast leest de opdrachtgeverskant van een dochter die ene dochter (besluit van de eigenaar, 29 november 2026):

- de eigenaar van een opdracht die deze instantie aan de organisatie van de dochter gaf en die is overeengekomen: aanvaard, in uitvoering, afgerond of verantwoord. Een concept, aanvraag, offerte, mondeling akkoord, afgewezen of geannuleerde opdracht telt niet. De dochter en de organisatie horen bij elkaar door de basis-URI: `peer.base_uri` is `organisation.instance_uri`, zoals bij elke andere peer. Noemt de koppeling met de dochter een TOOI-URI, dan moet de organisatie die ook dragen. De TOOI-URI alleen kan het niet: MOZa voorbeeld en het Ministerie van BZK voorbeeld delen er een;
- wie boven zo'n eigenaar staat in de lijn: via `manager_id` een stap per keer omhoog, tot en met de eerste persoon boven de eigenaar wiens functie op de dag van lezen "directeur" is. Is de eigenaar zelf directeur of hoger, dan gaat de lijn boven haar door tot de top: de DG en de SG (besluit van de eigenaar van grip, 29 november 2026). Zonder directeur gaat de lijn ook tot de top. Een kring of twintig stappen beëindigen de lijn ook.

Afdelingen kent grip niet; die wachten. De beslissing loopt via `decide()` met de resource `child_instance` en het peer-id als eigenschap, voor de klassen A en B. De server haalt alleen de dochters op die de lezer mag lezen. Wie geen enkele dochter mag lezen en ook niet alle cijfers, krijgt een 403. Het aantal op Geld telt alleen de dochters die de lezer mag lezen, en is nul voor wie er geen mag lezen; de rij staat er zodra het aantal groter is dan nul, ook voor wie de cijfers alleen van de eigen opdrachten ziet. De sessie zegt met `reads_children` of de lezer minstens één dochter mag lezen; dan staat Geld in de balk.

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

**Aantal op Geld.** Het aantal op de rij komt uit een eigen route die alleen het register en de eigen gegevens leest en de outway niet aanroept, zodat Geld niet wacht op de dochters.

## Gevolgen

- Een moeder ziet wat haar dochters doen zonder dat iemand bij de dochter een overzicht maakt. De stand is die van het moment van ophalen en de pagina zegt dat, onder "Stand van". Gezien tussen lokale FSC-instanties (`just local-up fsc`): het Ministerie van BZK voorbeeld leest MOZa voorbeeld, en toont "Niet op te halen" als de inway van MOZa uit staat. ODI en EZK lezen met dezelfde code; dat is nog niet tussen echte instanties gezien.
- Een dochter die langzaam of niet antwoordt, houdt de pagina hooguit 8 seconden op.
- De moeder kan niet zien wat de dochter wegliet. Een opdracht die de dochter niet kan prijzen, slaat ze over zonder melding (`getHandoverAssignments`). Een totaal kan dus te laag zijn. Dit te veranderen vraagt een wijziging van het contract, en dat staat niet in deze stap.
- Een dochter die de moeder niet in haar register heeft, geeft `refused`. De beheerder van de dochter lost dat op met de koppeling, zoals bij elke andere koppeling.
- Niet gebouwd en nog open: GDI die via BZK meeleest, volgen door een partij die geen moeder is, en bezetting, capaciteit, factuurgegevens en kosten van de dochter. Het scenario "GDI, BZK en MOZa" houdt de bijbehorende vragen.
- Het onderdeel staat in de balk van de beheerder en de lezer van elke moeder. Of de lezers bij BZK allemaal MOZa mogen zien, is een keuze van de eigenaar van de moeder: de rol lezer geeft het nu aan allen.
- In de dataset `bzk` leest Anouk Aanvraag MOZa voorbeeld als eigenaar van MOZa voorbeeld 2026, en Tess Teken als haar leidinggevende met de functie directeur. Dorien Digitalisering staat boven Tess en leest als lezer. Het ODI voorbeeld is bij BZK geen dochter, dus de opdracht aan ODI geeft niets. BZK leest ODI als eigenaar van een agentschap ([ADR 0066](0066-de-eigenaar-van-een-agentschap-leest-eigen-opdrachten-en-totalen.md)).
- Wie alleen via de lijn leest en geen opdracht beheert, zoals Tess Teken, heeft Geld in de balk door de vlag in de sessie. Op Geld staat voor haar alleen de rij Onderdelen.
- Een afgeronde of verantwoorde opdracht blijft tellen: de eigenaar en de lijn erboven lezen de dochter zolang die opdracht bestaat. De eigenaar van grip stemde daarmee in op 29 november 2026.
- Of een opdracht overeengekomen is, leest de regel uit haar status. Is de opdrachtnemer een andere grip, dan zet niemand bij de opdrachtgever die status zelf: akkoord volgt alleen uit het aanvaarden van een ontvangen offerte, met tekenbevoegdheid of mandaat (ADR 0063), en vanaf de offerte liggen opdrachtgever en opdrachtnemer vast. Daardoor is de eis van een overeengekomen opdracht een grens tegen wie zelf een opdracht aan de dochter aanmaakt. Dat zit in een eigen wijziging (PR #62); zonder die wijziging is de grens er niet.
