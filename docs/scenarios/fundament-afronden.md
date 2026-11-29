# DigiGilde rondt Fundament af en levert het eindrapport

## Het verhaal

Fundament 2026-2027 liep van 1 augustus 2026 tot en met 31 juli 2027. Priya Product is de eigenaar van de opdracht bij DigiGilde voorbeeld. Het verhaal begint waar [het scenario van de offerte](fundament-offerte.md) eindigt. Op maandag 2 augustus 2027 is het werk klaar. Ze zet de opdracht op Afgerond. Daarna moet ze nog één ding doen: laten zien aan NLDD voorbeeld wat er is gedaan, in een eindrapport.

Ze hoeft dat rapport niet in een tekstverwerker te maken. Grip heeft de offerte, de periode en de kosten. Priya opent het formulier en vindt de afspraken uit de offerte al staan, met de periode en de totale kosten erbij. Ze past de afspraken aan waar dat moet en vult aan wat alleen zij weet: wat er is geleverd, en een punt dat niet is gehaald, met de reden. Dan verstuurt ze het.

Bij NLDD voorbeeld ziet Floor Fundament het rapport op de pagina van de opdracht. Ze leest wat is afgesproken, wat is geleverd en wat niet, en waarom niet. Daphne Dienst kan het ook lezen. Een eigen oordeel vragen aan Floor, met de keuze tussen aanvaarden en afwijzen, hoort bij het ontwerp en bestaat nog niet.

Bedragen en data komen uit de voorbeeldgegevens, zoals bij de offerte van 6 juli 2026: € 426.960, waarvan € 173.000 in 2026 en € 253.960 in 2027. De opdracht kwam via de koppeling met NLDD voorbeeld, dus het rapport gaat ook via de koppeling terug.

## Wie doet mee

**Personas:**

- Priya Product: opdrachteigenaar en opdrachtmanager ([GLD-EIG](../personas/GLD-EIG.md))
- Floor Fundament: trajectleider, opdrachtgever namens NLDD ([NLDD-TRJ](../personas/NLDD-TRJ.md))
- Daphne Dienst: directeur NLDD ([NLDD-DIR](../personas/NLDD-DIR.md))

**Instanties:**

- [DigiGilde voorbeeld](../instanties/digigilde.md) (opdrachtnemer)
- [NLDD voorbeeld](../instanties/nldd.md) (opdrachtgever)

## Stap voor stap

| Dag | Wie | Waar | Wat gebeurt er | Over de lijn |
|---|---|---|---|---|
| Maandag 2 augustus 2027 | Priya ([GLD-EIG](../personas/GLD-EIG.md)) | DigiGilde, de opdracht | De einddatum is voorbij. Ze kiest "Rond af". De status wordt Afgerond. Ze krijgt de taak "Lever het eindrapport op", met de knop "Stel het eindrapport op" | niets |
| Dezelfde dag | Priya | DigiGilde, Eindrapport | Op de pagina Eindrapport staat de knop "Stel het eindrapport op". Ze opent het formulier "Eindrapport" | niets |
| Dezelfde dag | grip DigiGilde | Eindrapport | Zolang een maand open is, zegt het formulier dat bij het openen en biedt het geen knop om te versturen. Is juli 2027 nog open, dan staat er: "Sluit eerst de maanden af: juli 2027." Zijn er meer maanden open of heropend, dan staan ze er allemaal in: "Sluit eerst de maanden af: juni 2027 en juli 2027." Ook de server weigert het versturen met die zin. Er is niets verstuurd | niets |
| Dezelfde dag | Priya | DigiGilde, Afsluiten en factureren | Ze sluit de maand af met "Sluit juli 2027 af". Daarna is geen maand meer open | niets |
| Dezelfde dag | Priya | DigiGilde, Eindrapport | Ze kiest opnieuw "Stel het eindrapport op". Het formulier is voorgevuld: onder "Afgesproken" staan de regels van de offerte, een punt per regel. "Geleverd" is leeg. Onder "Periode" en "Totale kosten" staat wat grip zelf weet, als tekst: die twee kan ze niet wijzigen. De totale kosten zijn het verwachte totaal met alle maanden afgesloten: de gerealiseerde inzet plus de kostenposten, ook verwachte facturen. Kan grip ze niet berekenen, dan staat er "niet te berekenen" | niets |
| Dezelfde dag | Priya | DigiGilde, Eindrapport | Ze zet onder "Geleverd" wat er is geleverd, een punt per regel, en past "Afgesproken" aan waar dat nodig is. Eén punt is niet gehaald. Ze kiest "Voeg regel toe" en vult bij "Niet geleverd 1" de omschrijving in en bij "Reden 1" waarom niet. Laat ze de omschrijving leeg, dan weigert grip: "Een regel onder Niet geleverd heeft een omschrijving nodig." Staat er niets onder "Geleverd" en niets onder "Niet geleverd", dan weigert grip: "Noem wat is geleverd of wat niet is geleverd." Bij "Samenvatting" schrijft ze twee zinnen over het jaar | niets |
| Dezelfde dag | Priya | DigiGilde, Eindrapport | Fundament is gedeeld met de grip van NLDD, dus de knop in het formulier heet "Verstuur het eindrapport". Ze kiest hem. De geschiedenis van de opdracht heeft een moment "Eindrapport uitgebracht", met wie en wanneer. De tekst van het rapport staat niet in dat moment, alleen welk rapport het is | `sendFinalReport`: het rapport met zijn id. Een herzien rapport krijgt een nieuw id; het laatste telt |
| Daarna | Floor ([NLDD-TRJ](../personas/NLDD-TRJ.md)) | NLDD, de opdracht | Op de pagina van de opdracht staat een kop "Eindrapport": Ontvangen op, Periode, Afgesproken, Geleverd, Kosten en de samenvatting. Is er iets niet geleverd, dan staat het in een tabel "Niet geleverd" met de kolom "Reden". Ze leest het | niets |
| Daarna | Daphne ([NLDD-DIR](../personas/NLDD-DIR.md)) | NLDD, de opdracht | Ze kan hetzelfde lezen. Ze hoeft nu niets te doen | niets |
| Ontwerp | Floor | NLDD, Taken; de opdracht | Taak "Beoordeel het eindrapport", met "Aanvaard" en "Wijs af". Floor is de eigenaar van de opdracht bij NLDD, dus de taak is van haar. Heeft de opdracht daar geen eigenaar, dan krijgen de tekenbevoegden de taak, zoals Daphne | `sendFinalReportApproval` of `sendFinalReportRejection` |
| Ontwerp | grip DigiGilde | automatisch | Bij aanvaarden wordt de opdracht bij DigiGilde Verantwoord. Pas daarna kan Priya het dossier sluiten ([ADR 0057](../adr/0057-bewaren-en-vernietigen-per-zaak.md)) | antwoord 201 |

## Varianten

**De opdrachtgever zonder grip.** Is Fundament niet gedeeld met een grip van de opdrachtgever, dan heet de knop in het formulier "Geef het eindrapport uit". Grip legt het rapport vast en er gaat niets over de lijn. Priya geeft het rapport aan de opdrachtgever buiten grip, bijvoorbeeld als document. Het oordeel van de opdrachtgever vastleggen in grip (wie het gaf, wanneer, aanvaard of afgewezen) is ontwerp: Priya kiest dan "Leg het oordeel van de opdrachtgever vast". De geschiedenis zegt dan dat zij vastlegde wat de opdrachtgever besliste, en niet dat de opdrachtgever het zelf deed.

**Floor wijst af.** Ontwerp. Floor kiest "Wijs af" en geeft een reden. Het oordeel gaat terug naar DigiGilde. Priya krijgt de taak "Herzie het eindrapport", met de reden erbij. Het formulier begint dan bij het laatst uitgebrachte rapport, met periode en totale kosten opnieuw uit de cijfers van grip. Ze past het rapport aan en geeft het opnieuw uit; het nieuwe rapport heeft een nieuw id en begint weer bij het oordeel van Floor. Zolang een rapport op een oordeel wacht, kan Priya het niet vervangen. Dat is nog niet gebouwd: nu kan ze een rapport opnieuw uitgeven, ook als Floor het nog niet las, en elke versie krijgt een nieuw id.

**De opdrachtgever rondt af zonder rapport.** Ontwerp. Komt er geen rapport, bijvoorbeeld omdat de opdrachtnemer stopt, dan kan de eigenaar van de opdracht bij NLDD of een tekenbevoegde de opdracht toch afronden. De reden is verplicht en staat bij de opdracht.

## Werkt het al?

Deels.

- **Werkt:** het eindrapport opstellen en versturen.
- **Ontwerp:** het oordeel van de opdrachtgever en het verantwoorden ([het ontwerp](../superpowers/specs/2026-11-28-afronden-met-akkoord-design.md)). In de stappen hierboven heet wat ontwerp is ook zo.

## Wat grip nog niet kan

- **Het oordeel van de opdrachtgever.** Floor kan het rapport lezen, niet aanvaarden of afwijzen. Priya hoort van grip niet of NLDD tevreden is.
- **Verantwoorden na een oordeel.** De opdracht wordt nu niet Verantwoord doordat de opdrachtgever het rapport aanvaardt. Wat Priya nu kan, is de status zelf zetten. Verantwoorden na een aanvaard rapport is ontwerp.
- **Verantwoorden en dossier sluiten.** Dat de opdracht pas Verantwoord wordt als het rapport is aanvaard, en het dossier pas daarna dicht kan, is ontwerp. Een ADR daarover komt er nog bij.
- **Een rapport niet vervangen terwijl het wacht.** Priya kan nu een nieuwe versie uitgeven, ook als Floor nog moet beoordelen.
- **Het oordeel vastleggen voor een opdrachtgever zonder grip.** Ontwerp.
- **Afronden voor het einde van de inzet.** Rondt Priya een opdracht af voordat de inzet eindigt, dan noemt het formulier ook de maanden die nog moeten komen als open. Dan is de inzet inkorten de weg.

## Zie ook

- [het ontwerp van afronden met akkoord](../superpowers/specs/2026-11-28-afronden-met-akkoord-design.md)
- [een opdracht uitvoeren en factureren](../werkstromen.md#een-opdracht-uitvoeren-en-factureren) en de tabel van Uitvoering in werkstromen
- [kroniek van een opdracht](../kroniek.md): het moment "Eindrapport uitgebracht"
- [ADR 0057](../adr/0057-bewaren-en-vernietigen-per-zaak.md), [ADR 0060](../adr/0060-het-contract-staat-in-grip.md)
- Personas: [GLD-EIG](../personas/GLD-EIG.md), [NLDD-TRJ](../personas/NLDD-TRJ.md), [NLDD-DIR](../personas/NLDD-DIR.md)
