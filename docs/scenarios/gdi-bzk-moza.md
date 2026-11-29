# GDI, BZK en MOZa

## Het verhaal

GDI voorbeeld keurt het programma MOZa voorbeeld goed en legt het opdrachtgeverschap bij het Ministerie van BZK voorbeeld. In het echt stelt de Programmeringsraad het plan op en besluit de staatssecretaris van BZK; de demo maakt daar één stap van ([GDI voorbeeld](../instanties/gdi.md)). BZK is gedelegeerd opdrachtgever namens GDI. Het geeft MOZa zijn budget voor 2026 en is de moeder van het programma. MOZa heeft een eigen grip. BZK doet veel meer dan dit programma.

MOZa heeft een programmamanager nodig. BZK vraagt het aan ODI voorbeeld, en ODI neemt het werk aan via zijn merk DigiGilde voorbeeld. Op de offerte staat ODI als opdrachtnemer en DigiGilde als het merk dat het werk doet. In dit verhaal tekent Dana Directie, het hoofd van DigiGilde, met een mandaat van ODI. Het werk zelf staat in de grip van DigiGilde: de begroting, het team met Mark Manager als programmamanager, de maanden en later het eindrapport. ODI geeft DigiGilde geen tweede opdracht. De grip van ODI is de moeder van DigiGilde.

Dan loopt het jaar. Mark werkt elke dag in het programma. Fenna Financien sluit bij MOZa de maanden af, en DigiGilde sluit de maanden van zijn opdracht af. Dat werkt nu al, elk in de eigen grip.

Het hart van dit scenario komt daarna: meelezen. BZK wil zien wat MOZa uitgeeft en hoe het programma ervoor staat, zonder dat iemand bij MOZa een overzicht maakt. GDI wil hetzelfde, waarschijnlijk via BZK. En ODI wil zien wat zijn merk DigiGilde voor BZK doet. Een moeder haalt dat op als iemand kijkt en bewaart het niet ([ADR 0016](../adr/0016-symmetrische-instanties.md)). Dat werkt nu deels: een moeder leest de opdrachten van haar dochters onder Geld, Onderdelen ([ADR 0064](../adr/0064-een-moeder-leest-de-opdrachten-van-haar-dochters-live-onder-geld.md)). GDI via BZK en de rest van de doorgifte werken nog niet. Veel keuzes zijn nog niet gemaakt; die staan onder Open vragen.

Daarnaast kwam een andere vraag op: mogen NLDD voorbeeld en het Ministerie van EZK voorbeeld de voortgang van MOZa volgen? Volgen is een andere verhouding dan moeder. Grip kent haar niet, en of het mag, is niet besloten.

## Wie doet mee

**Personas:**

- Petra Programmering: voorzitter van de Programmeringsraad, keurt het programma goed ([GDI-VZ](../personas/GDI-VZ.md))
- Stef Stelsel: secretaris van de Programmeringsraad, opdrachtgever namens GDI ([GDI-SEC](../personas/GDI-SEC.md))
- Dorien Digitalisering: directeur-generaal, beleidsverantwoordelijke ([MIN-DG](../personas/MIN-DG.md))
- Anouk Aanvraag: senior beleidsmedewerker, opdrachtgever namens de directie ([MIN-BEL](../personas/MIN-BEL.md))
- Tess Teken: directeur, budgethouder ([MIN-DIR](../personas/MIN-DIR.md))
- Coen Controle: controller FEZ ([MIN-FEZ](../personas/MIN-FEZ.md))
- Mila Programma: programmadirecteur ([PRG-DIR](../personas/PRG-DIR.md))
- Fenna Financien: programmacontroller, ondersteunt de budgethouder ([PRG-CTRL](../personas/PRG-CTRL.md))
- Dana Directie: hoofd DigiGilde ([GLD-MGR](../personas/GLD-MGR.md))
- Mark Manager: programmamanager van MOZa voorbeeld, in het team voor MOZa ([GLD-PGM](../personas/GLD-PGM.md))
- Dilara Digitaal: directeur digitalisering ([ODI-DIG](../personas/ODI-DIG.md))
- Bo Begroting: business controller ([ODI-BC](../personas/ODI-BC.md))

**Instanties:**

- [GDI voorbeeld](../instanties/gdi.md) (keurt het programma goed)
- [Ministerie van BZK voorbeeld](../instanties/bzk.md) (gedelegeerd opdrachtgever, moeder van MOZa)
- [MOZa voorbeeld](../instanties/moza.md) (programma, dataset `programma`)
- [ODI voorbeeld](../instanties/odi.md) (opdrachtnemer op de offerte, moeder van DigiGilde)
- [DigiGilde voorbeeld](../instanties/digigilde.md) (merk van ODI, doet het werk)

## Stap voor stap

De data en bedragen komen uit de voorbeelddata. De stappen vanaf de aanvraag aan DigiGilde volgen de afgesproken route; de voorbeelddata volgen die route nog niet. Wat over de lijn gaat, is een operatie uit het contract `grip-opdrachtverkeer`. Staat er "nog geen bericht", dan is er geen operatie voor, en hoort er een open vraag bij.

| Dag | Wie | Waar | Wat gebeurt er | Over de lijn |
|---|---|---|---|---|
| Maandag 20 oktober 2025 | Dorien ([MIN-DG](../personas/MIN-DG.md)) | BZK, de opdracht Gedelegeerd opdrachtgeverschap MOZa voorbeeld 2026 | BZK biedt GDI de offerte voor het opdrachtgeverschap aan: Programmabudget MOZa voorbeeld 2026 (€ 1.580.000) en Uitvoering via ODI voorbeeld 2026 (€ 300.000). Stef is bij GDI de eigenaar | `sendQuote` |
| Maandag 10 november 2025 | Petra ([GDI-VZ](../personas/GDI-VZ.md)) | GDI, de opdracht | Petra tekent. Daarmee is het programma goedgekeurd en ligt het opdrachtgeverschap bij BZK. Grip kent geen goedgekeurd programma; de opdracht staat ervoor | `sendAcceptance` |
| Maandag 17 november 2025 | Mila ([PRG-DIR](../personas/PRG-DIR.md)) | MOZa, de opdracht MOZa voorbeeld 2026 | Mila biedt BZK de offerte voor het programmabudget aan, € 1.580.000 voor 2026. De voorbeelddata hebben de opdracht aan beide kanten, zonder berichten (vraag 11) | `sendQuote` |
| Maandag 24 november 2025 | Anouk ([MIN-BEL](../personas/MIN-BEL.md)) | BZK, Aanvragen | Ontwerp. Anouk vraagt DigiGilde, als merk van ODI, om een programmamanager voor MOZa met een team. Zij wordt eigenaar van de aanvraag bij BZK | `sendAssignmentRequest`, als er een koppeling tussen BZK en DigiGilde is (vraag 9) |
| Daarna | de eigenaar bij DigiGilde (vraag 10) | DigiGilde, de opdracht | Ontwerp. De aanvraag komt binnen als potentiële opdracht, gedeeld met BZK. De eigenaar maakt de begroting voor 2026, € 300.000, met een regel voor de programmamanager | niets |
| Maandag 1 december 2025 | Dana ([GLD-MGR](../personas/GLD-MGR.md)) | DigiGilde, de offerte | Ontwerp. Dana keurt de offerte goed en tekent namens ODI. Volgens het personaboek mag zij tot € 500.000 per verplichting. Op de offerte staat ODI als opdrachtnemer en DigiGilde als het merk dat het werk doet (vraag 8) | `sendQuote` |
| Donderdag 11 december 2025 | Tess ([MIN-DIR](../personas/MIN-DIR.md)) | BZK, de opdracht MOZa voorbeeld 2026 | Tess geeft akkoord op de offerte van Mila, onder de opdracht van GDI. De opdracht staat in de voorbeelddata aan beide kanten | `sendAcceptance` |
| Maandag 15 december 2025 | Tess | BZK, de ontvangen offerte | Ontwerp voor deze opdracht; de stap zelf bestaat. Tess geeft akkoord en geeft de factuurinformatie op | `sendAcceptance` |
| Januari 2026 | de eigenaar bij DigiGilde | DigiGilde, het team | Ontwerp. Mark staat in het team als programmamanager. Bij MOZa heeft hij een account als ingehuurde; die twee zijn niet aan elkaar gekoppeld | niets |
| Elke maand van 2026 | Fenna ([PRG-CTRL](../personas/PRG-CTRL.md)) | MOZa, Geld | Fenna sluit de maanden van MOZa voorbeeld 2026 af, zoals nu al kan. In de voorbeelddata zijn januari tot en met september afgesloten | niets |
| Elke maand van 2026 | de eigenaar bij DigiGilde | DigiGilde, de opdracht | Ontwerp voor deze opdracht; afsluiten bestaat. DigiGilde sluit de maanden van zijn opdracht af. BZK vraagt de factuurgegevens op als de financiële inzage aanstaat | `getBillingData`, op verzoek |
| Maandag 5 oktober 2026 | Coen ([MIN-FEZ](../personas/MIN-FEZ.md)) en Dorien | BZK, Geld, Onderdelen | Coen wil weten wat MOZa uitgeeft. Onder Geld staat de rij Onderdelen met het aantal dochters. Hij opent de pagina en de grip van BZK haalt op dat moment bij MOZa de opdrachten op. Per opdracht ziet hij de naam, de opdrachtgever, de periode, de status en "uitgeput € x van € y"; bij een potentiële opdracht "offerte € x". In de groep Lopend staan eerst begroot en uitgeput van de lopende opdrachten. Is MOZa niet bereikbaar, dan staat er "Niet op te halen bij MOZa voorbeeld" met de reden, en geen cijfers. BZK bewaart niets. Namen van mensen en de kosten met prognose en dekking ziet hij niet; die haalt grip nog niet op (vraag 1 en 2) | `getHandoverAssignments`, `GET /doorgifte/opdrachten`, elke keer dat de pagina opent. `getHandoverCosts` bestaat in het contract; nog geen grip vraagt het |
| Dezelfde dag | Anouk | BZK, de opdracht aan DigiGilde | Anouk opent de opdracht voor de programmamanager en ziet de stand. De uitputting vraagt ze op als de financiële inzage aanstaat | `getProgress`; `getBudgetUsage`, op verzoek |
| Dezelfde dag | Stef ([GDI-SEC](../personas/GDI-SEC.md)) en Petra | GDI, de opdracht Gedelegeerd opdrachtgeverschap | Stef ziet de stand van de opdracht bij BZK, zoals nu al kan. Ontwerp: hij leest ook mee op MOZa, via BZK. Onderdelen leest alleen BZK zelf; GDI via BZK is niet gebouwd. Of GDI via BZK leest of direct, en wat GDI dan ziet, is open (vraag 3) | `getProgress` voor de stand bij BZK; voor MOZa nog geen bericht |
| Dezelfde dag | Dilara ([ODI-DIG](../personas/ODI-DIG.md)) en Bo ([ODI-BC](../personas/ODI-BC.md)) | ODI, Geld, Onderdelen | Dilara ziet onder Onderdelen de opdrachten van DigiGilde, met status, periode, begroot en uitgeput; dat is gebouwd en getest, nog niet tussen echte instanties gezien. Ontwerp: Bo leest de factuurgegevens en de kosten met dekking. De bezetting ziet ODI als aantallen per rol; namen alleen als de beheerder van DigiGilde dat aanzet. ODI ziet nu alle opdrachten van DigiGilde, ook die voor NLDD; of dat zo blijft, is open (vraag 4) | `getHandoverAssignments` (gebruikt); `getHandoverBillingData`, `getHandoverCosts`, `getHandoverCapacity`; namen alleen met `getHandoverStaffing`. Die laatste bestaan in het contract; nog geen grip vraagt ze |
| Later | NLDD voorbeeld en EZK voorbeeld | nog geen plek | Vraag. Mogen NLDD en EZK de voortgang van MOZa volgen? Of dat mag en wie het toestaat, is niet besloten (vraag 5) | nog geen bericht |

## Werkt het al?

Deels.

- **Werkt:** de opdracht van GDI aan BZK staat in de voorbeelddata aan beide kanten, en GDI ziet de stand als iemand de opdracht opent. Offerte en akkoord gaan tussen twee gekoppelde grips over de lijn, zoals bij Fundament. Dat geldt ook tussen een moeder en een dochter, zoals BZK en MOZa; dat is getest, nog niet tussen echte instanties gezien. De opdracht MOZa voorbeeld 2026 en het afsluiten van de maanden bij MOZa werken in de grip van MOZa. De doorgifte aan een moeder bestaat aan de kant die levert, met tests. BZK leest de opdrachten van MOZa mee, onder Geld, Onderdelen: per opdracht status, periode, begroot en uitgeput, met de totalen over de lopende opdrachten, live opgehaald en niet bewaard. Dat is gezien tussen lokale FSC-instanties. ODI en EZK lezen op dezelfde manier DigiGilde en NLDD; dat is gebouwd en getest, nog niet tussen echte instanties gezien. Is een dochter niet te bereiken, dan zegt de pagina dat bij die dochter. Alleen wie alle cijfers leest (beheerder en lezer) ziet het.
- **Ontwerp:** de route via DigiGilde als merk van ODI, en het meelezen dat verder gaat dan de opdrachten: GDI via BZK, en bezetting, factuurgegevens en kosten van een dochter. In de stappen hierboven heet wat ontwerp is ook zo.
- **Vraag:** volgen door NLDD en EZK.

## Wat grip nog niet kan

- **De rest van de doorgifte.** Een moeder haalt alleen de opdrachten op. Bezetting, capaciteit, factuurgegevens en kosten van een dochter haalt geen grip op. Een opdracht die de dochter niet kan prijzen, slaat ze over zonder melding; de moeder ziet dat niet, dus een totaal kan te laag zijn.
- **Doorgeven aan wie boven de moeder staat.** GDI kan niet via BZK meelezen. Er is geen operatie waarmee BZK doorgeeft wat het bij MOZa ophaalt.
- **Volgen.** Grip kent geen verhouding waarin een partij die geen opdrachtgever en geen moeder is, de voortgang ziet.
- **De route via het merk.** BZK heeft geen koppeling met DigiGilde, en een offerte uit de grip van DigiGilde noemt ODI niet als opdrachtnemer.
- **Een goedgekeurd programma.** GDI legt de goedkeuring vast als een opdracht aan BZK.
- **De programmamanager aan twee kanten.** Mark staat in geen dataset. Zijn inzet bij DigiGilde en zijn account bij MOZa zijn niet gekoppeld.
- **De voorbeelddata.** Ze volgen de oude route. BZK geeft Uitvoering MOZa voorbeeld 2026 aan ODI, en in de grip van ODI is Dilara de eigenaar. De begroting van MOZa voorbeeld 2026 heeft een eigen regel Programmamanager (1 FTE), in de datasets `bzk` en `programma`.

## Open vragen

De ontwerper heeft voor elke vraag een keuze gemaakt, zodat het werk door kan. De eigenaar van grip besprak ze op 29 november 2026 en besloot over elke vraag; het besluit staat erbij.

1. Wat ziet BZK van MOZa: de totalen van het programma, elke opdracht met status en bedragen, of ook wie er werkt?

   Dat bepaalt welke doorgifte BZK vraagt, en of namen uit klasse C over de lijn gaan.

   **Besloten (eigenaar, 29 november 2026):** Elke opdracht van MOZa met status, periode en bedragen (begroot en uitgeput), en de totalen daarvan. Geen namen: wie er werkt blijft bij MOZa, tot er een reden is om het te delen.

2. Wie bij BZK zet het meelezen aan en voor wie, en wie bij MOZa stemt in?

   Nu geeft de verhouding moeder de klassen A, B en C zonder dat iemand iets beslist, en BZK heeft veel lezers die niets met MOZa te maken hebben.

   **Gebouwd:** De beheerder van MOZa stemt in door BZK in het register als moeder te zetten; dat is nu al zo. Bij BZK leest wie onder Geld de cijfers over alle opdrachten mag lezen: de lezers met financiële inzage, niet iedereen.

   **Besloten (eigenaar, 29 november 2026), gebouwd:** Ook de opdrachtgever bij BZK ziet het, met de lijn tot de directeur. In de voorbeelddata is dat Anouk Aanvraag, eigenaar van de opdracht MOZa voorbeeld 2026, en boven haar Tess Teken, directeur. Grip volgt de lijn via de leidinggevende van elke persoon (`manager_id`) omhoog, tot en met de eerste directeur boven de eigenaar. Is de eigenaar zelf directeur, dan gaat de lijn door naar de DG en de SG; boven de SG staan de bewindspersonen, die niet in grip staan ([ADR 0064](../adr/0064-een-moeder-leest-de-opdrachten-van-haar-dochters-live-onder-geld.md)). Een afdeling kent grip niet; de lijn staat ervoor.

   **Besloten (eigenaar, 29 november 2026):** Alleen een overeengekomen opdracht geeft de eigenaar en de lijn erboven toegang: aanvaard, in uitvoering, afgerond of verantwoord. Een concept, aanvraag, offerte, mondeling akkoord, afgewezen of geannuleerde opdracht telt niet. Een afgeronde of verantwoorde opdracht blijft tellen zolang ze bestaat: wie een dochter een opdracht gaf, mag ook later nog zien hoe die liep. Een opdracht aan de kant van de opdrachtgever wordt alleen overeengekomen door een ontvangen offerte te aanvaarden, met tekenbevoegdheid of mandaat (ADR 0063); zelf de status zetten kan niet.

3. Leest GDI via BZK mee of direct bij MOZa, en ziet GDI dan het programma als totaal of dezelfde opdrachten als BZK?

   GDI is opdrachtgever van BZK en geen moeder van MOZa; via BZK moet de grip van BZK doorgeven wat ze ophaalt, direct vraagt een verhouding die grip niet kent.

   **Besloten (eigenaar akkoord, 29 november 2026):** Via BZK, als totaal per programma. GDI ziet niet dezelfde opdrachten als BZK. Dat komt in een volgende stap; nu leest alleen BZK mee.

4. Hoever kijkt ODI in de opdrachten van DigiGilde: alleen in het werk dat op naam van ODI loopt, of ook in de opdrachten van NLDD?

   De doorgifte geeft nu alle opdrachten van een dochter tegelijk.

   **Besloten (eigenaar akkoord, 29 november 2026):** Alles van DigiGilde. ODI is volgens de route de opdrachtnemer op papier van al het werk van zijn merk, dus ook van de opdrachten voor NLDD.

5. Mogen NLDD en EZK de voortgang van MOZa volgen, en wie staat dat toe: MOZa, BZK of GDI?

   Volgen is geen moeder en geen opdrachtgever, dus de matrix van toegang heeft er geen rij voor.

   **Besloten (eigenaar akkoord, 29 november 2026):** Ja, als MOZa het toestaat: wie de gegevens heeft, besluit erover, zoals DigiGilde dat doet bij een gevolgde opdracht. Dat komt in een volgende stap.

6. Hoe veranderen de voorbeelddata: verdwijnt de regel Programmamanager (1 FTE) uit de begroting van MOZa voorbeeld 2026, en verhuist Uitvoering MOZa voorbeeld 2026 van de grip van ODI naar die van DigiGilde?

   Met Mark bij DigiGilde staat dezelfde functie anders op twee plekken begroot, en volgens de route heeft ODI geen eigen opdracht voor dit werk.

   **Besloten (eigenaar, 29 november 2026):** Ja voor beide, in een volgende stap met de route zelf. Voor een realistisch voorbeeld telt dat de programmamanager bij ODI in dienst is en vanuit DigiGilde komt. De kosten komen ten laste van MOZa en BZK, tegen de vastgestelde tarieven. De regel Programmamanager verdwijnt uit MOZa voorbeeld 2026, en de uitvoering verhuist naar de grip van DigiGilde met ODI als opdrachtnemer op papier.

7. Hangt de opdracht voor de uitvoering onder het programma MOZa voorbeeld 2026 of naast het programma onder de opdracht van GDI?

   In de data verwijst ze naar het programma, op de pagina van BZK staat ze onder de opdracht van GDI; dat bepaalt of BZK en GDI haar bij MOZa meetellen.

   **Besloten (eigenaar akkoord, 29 november 2026):** Onder het programma MOZa voorbeeld 2026: het werk dient het programma, en zo telt BZK het bij MOZa mee.

8. Hoe komt ODI als opdrachtnemer op de offerte: een veld per offerte, of een instelling voor alle offertes van DigiGilde?

   Een instelling verandert ook de offertes aan NLDD; een veld vraagt een keuze bij elke offerte.

   **Besloten (eigenaar akkoord, 29 november 2026):** Een instelling voor de hele instantie van DigiGilde: alle offertes noemen ODI als opdrachtnemer en DigiGilde als merk, ook die aan NLDD. Juridisch is al het werk van het merk werk van ODI.

9. Krijgt BZK een koppeling met DigiGilde, en wie zet daarop de financiële inzage aan: de beheerder van DigiGilde of ODI?

   BZK kent nu alleen ODI, en ODI is de partij die de administratie voert.

   **Keuze voor nu (eigenaar akkoord, 29 november 2026):** Ja. De beheerder van DigiGilde legt de koppeling en zet de financiële inzage aan, zoals nu voor NLDD; ODI ziet het als moeder.

   **Vanuit het stelsel:** de koppeling loopt tussen twee grips, en het werk staat in de grip van DigiGilde, dus technisch koppelt BZK met DigiGilde. Juridisch koppelt BZK met ODI: DigiGilde is een merk en geen eigen rechtspersoon. In het echt draait de grip van DigiGilde daarom onder de identiteit van ODI, bijvoorbeeld met een sub-OIN die Logius voor een organisatieonderdeel van ODI uitgeeft. In de demo heeft elke instantie een eigen peer-id; zie [DigiGilde voorbeeld](../instanties/digigilde.md).

10. Wie is bij DigiGilde de eigenaar van de opdracht voor MOZa?

    Een aanvraag uit een andere grip komt zonder eigenaar binnen, en de eigenaar sluit de maanden af en schrijft het eindrapport.

    **Besloten (eigenaar, 29 november 2026):** ODI is de eigenaar: ODI is de opdrachtnemer en draagt de verantwoordelijkheid. De dagelijkse leiding ligt bij de managers van DigiGilde. In de grip van DigiGilde heeft daarom een manager van DigiGilde de rol eigenaar van de opdracht; in het voorbeeld Priya Product ([GLD-EIG](../personas/GLD-EIG.md)) als opdrachtmanager, met Dana Directie ([GLD-MGR](../personas/GLD-MGR.md)) als hoofd DigiGilde boven haar. Mark Manager is lid van het team.

11. Krijgen BZK en MOZa naast moeder en dochter ook de verhouding opdrachtgever en opdrachtnemer?

    Zonder die verhouding gaan aanvraag, offerte en akkoord voor het programmabudget niet over de lijn.

    **Besloten (eigenaar akkoord, 29 november 2026):** Nog niet. Om mee te lezen is moeder genoeg; het programmabudget blijft aan beide kanten een opdracht die als document is vastgelegd. Een koppeling met twee verhoudingen tegelijk is een eigen stap.

    **Later dezelfde dag (eigenaar akkoord):** Een tweede verhouding is niet nodig. Een moeder en een dochter gelden ook als elkaars tegenpartij, zoals een eigenaar en een agentschap, dus aanvraag, offerte en akkoord tussen BZK en MOZa gaan over de lijn. Wat BZK als moeder leest, blijft; MOZa krijgt er niets bij. De voorbeelddata houden het programmabudget aan beide kanten zonder berichten.

12. Ziet MOZa wat de programmamanager via DigiGilde kost, terwijl BZK de opdrachtgever is?

    Het programma stuurt op zijn eigen uitputting, maar is geen partij in de opdracht aan DigiGilde.

    **Besloten (eigenaar akkoord, 29 november 2026):** Ja, als kostenpost bij DigiGilde die naar de opdracht van BZK verwijst, met het mechanisme van ADR 0052. Dat komt in een volgende stap.

## Zie ook

- [ADR 0016](../adr/0016-symmetrische-instanties.md): een moeder haalt op wat een dochter doorgeeft
- [ADR 0064](../adr/0064-een-moeder-leest-de-opdrachten-van-haar-dochters-live-onder-geld.md): een moeder leest de opdrachten van haar dochters live onder Geld
- [toegang](../toegang.md): de matrix met de rij Moeder
- [architectuur](../architectuur.md), onder "Moeder en dochter"
- Het contract `grip-opdrachtverkeer`, de operaties onder `/doorgifte/`
- [Instantieboek](../instanties.md): [GDI voorbeeld](../instanties/gdi.md), [Ministerie van BZK voorbeeld](../instanties/bzk.md), [MOZa voorbeeld](../instanties/moza.md), [ODI voorbeeld](../instanties/odi.md), [DigiGilde voorbeeld](../instanties/digigilde.md)
- Personas: [GDI-VZ](../personas/GDI-VZ.md), [GDI-SEC](../personas/GDI-SEC.md), [MIN-DG](../personas/MIN-DG.md), [MIN-BEL](../personas/MIN-BEL.md), [MIN-DIR](../personas/MIN-DIR.md), [MIN-FEZ](../personas/MIN-FEZ.md), [PRG-DIR](../personas/PRG-DIR.md), [PRG-CTRL](../personas/PRG-CTRL.md), [GLD-MGR](../personas/GLD-MGR.md), [GLD-PGM](../personas/GLD-PGM.md), [ODI-DIG](../personas/ODI-DIG.md), [ODI-BC](../personas/ODI-BC.md)
