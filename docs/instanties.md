# Instantieboek

Grip draait per organisatie een eigen instantie: een eigen database, eigen mensen en een eigen beheerder. Instanties praten met elkaar over FSC, en alleen met de instanties die ze in hun peerregister kennen. De demo heeft zeven voorbeeldinstanties, omdat de keten van een echt programma zoveel organisaties raakt: wie het programma goedkeurt, wie het namens die partij opdraagt, het programma zelf, wie de uitvoering aanneemt en wie het werk doet, en daarnaast een ministerie met een dienst die bij dezelfde uitvoerder opdrachten legt. Dit boek beschrijft die zeven zoals het [personaboek](personas/README.md) de mensen beschrijft. De organisaties dragen hun echte naam met "voorbeeld" erachter; de mensen en bedragen zijn verzonnen.

## De keten

`└──` is een dochter van de instantie erboven, `◆` een agentschap waarvan de instantie erboven de eigenaar is, `→` een opdracht of kostenpost die de instantie geeft. De letter is de peer in FSC.

```
GDI voorbeeld                                  peer g   keurt het programma MOZa goed
  → Ministerie van BZK voorbeeld               peer b   gedelegeerd opdrachtgever namens GDI
      └── MOZa voorbeeld                       peer d   programma, krijgt het programmabudget als opdracht
            → DigiGilde voorbeeld                       voert een kostenpost voor het programma uit
      ◆ ODI voorbeeld                          peer o   agentschap, BZK is eigenaar; opdrachtnemer van de uitvoering
          └── DigiGilde voorbeeld              peer a   merk van ODI, doet het werk (nog niet in grip)

Ministerie van EZK voorbeeld                   peer z   moeder van NLDD
  └── NLDD voorbeeld                           peer e   dienst, opdrachtgever
        → DigiGilde voorbeeld                  peer a   voert Fundament en RegelRecht uit
```

- DigiGilde voorbeeld staat drie keer in de boom. Het is één instantie, met drie verhoudingen.
- BZK is de eigenaar van ODI en ook opdrachtgever van de uitvoering. Als eigenaar leest alleen de continuïteitsverantwoordelijke mee: de opdrachten van BZK aan ODI per stuk, en de andere opdrachten van ODI in totalen per soort opdrachtgever en per merk ([ADR 0066](adr/0066-de-eigenaar-van-een-agentschap-leest-eigen-opdrachten-en-totalen.md)). Een merk is een eenheid van ODI zonder eigen grip, zoals Rijksconsultants voorbeeld en Intercoach voorbeeld; DigiGilde heeft een eigen grip en is daarom een dochter.
- Dat ODI het werk voor MOZa door DigiGilde laat doen, staat nog niet in grip. De afgesproken route is ontwerp: BZK vraagt DigiGilde als merk van ODI, ODI is de opdrachtnemer op de offerte, en het werk staat in de grip van DigiGilde, zonder tweede opdracht van ODI aan DigiGilde ([ODI voorbeeld](instanties/odi.md)).

## De zeven

| Instantie | Soort organisatie | Rol in de keten | Moeder | Personas |
|---|---|---|---|---|
| [NLDD voorbeeld](instanties/nldd.md) | Dienst | Opdrachtgever van DigiGilde | [Ministerie van EZK voorbeeld](instanties/ezk.md) | [NLDD-DIR](personas/NLDD-DIR.md), [NLDD-TRJ](personas/NLDD-TRJ.md), [NLDD-BEH](personas/NLDD-BEH.md) |
| [Ministerie van EZK voorbeeld](instanties/ezk.md) | Ministerie | Moeder van NLDD | geen | [EZK-DG](personas/EZK-DG.md), [EZK-FEZ](personas/EZK-FEZ.md), [EZK-BEH](personas/EZK-BEH.md) |
| [Ministerie van BZK voorbeeld](instanties/bzk.md) | Ministerie | Gedelegeerd opdrachtgever namens GDI, opdrachtgever van MOZa en ODI, moeder van MOZa, eigenaar van ODI | geen | [MIN-DG](personas/MIN-DG.md), [MIN-DIR](personas/MIN-DIR.md), [MIN-BEL](personas/MIN-BEL.md), [MIN-FEZ](personas/MIN-FEZ.md), [MIN-ADM](personas/MIN-ADM.md), [MIN-CIO](personas/MIN-CIO.md), [MIN-BEH](personas/MIN-BEH.md) |
| [GDI voorbeeld](instanties/gdi.md) | Programmeringsraad | Keurt het programma goed, legt het opdrachtgeverschap bij BZK | geen | [GDI-VZ](personas/GDI-VZ.md), [GDI-SEC](personas/GDI-SEC.md), [GDI-BEH](personas/GDI-BEH.md) |
| [MOZa voorbeeld](instanties/moza.md) | Programma | Opdrachtnemer van BZK, opdrachtgever van leveranciers | [Ministerie van BZK voorbeeld](instanties/bzk.md) | [PRG-DIR](personas/PRG-DIR.md), [PRG-CTRL](personas/PRG-CTRL.md), [PRG-SEC](personas/PRG-SEC.md), [PRG-PO](personas/PRG-PO.md), [PRG-TEAM](personas/PRG-TEAM.md), [PRG-BEH](personas/PRG-BEH.md) |
| [ODI voorbeeld](instanties/odi.md) | Agentschap | Opdrachtnemer van BZK voor de uitvoering van MOZa, en van andere opdrachtgevers; BZK is eigenaar | geen | [ODI-AD](personas/ODI-AD.md), [ODI-DIG](personas/ODI-DIG.md), [ODI-BV](personas/ODI-BV.md), [ODI-BC](personas/ODI-BC.md), [ODI-BEH](personas/ODI-BEH.md) |
| [DigiGilde voorbeeld](instanties/digigilde.md) | Merk van ODI | Opdrachtnemer van NLDD, uitvoerder voor MOZa | [ODI voorbeeld](instanties/odi.md) | [GLD-MGR](personas/GLD-MGR.md), [GLD-PGM](personas/GLD-PGM.md), [GLD-ACC](personas/GLD-ACC.md), [GLD-EIG](personas/GLD-EIG.md), [GLD-PLAN](personas/GLD-PLAN.md), [GLD-VAK](personas/GLD-VAK.md), [GLD-DEV](personas/GLD-DEV.md), [GLD-GOED](personas/GLD-GOED.md), [GLD-BEH](personas/GLD-BEH.md) |

De Voorbeeldbeheerorganisatie ([BHO-SVC](personas/BHO-SVC.md), [BHO-PM](personas/BHO-PM.md)) heeft geen eigen grip en staat daarom niet in dit boek.

## Op de demo-omgeving

- Elke instantie heeft een eigen uitrol in het ZAD-project `gv-ukr`, met een eigen database en een eigen peer in de FSC-groep `grip-voorbeeld` ([uitrollen op ZAD](uitrol-zad.md#de-keten-van-zeven)).
- De startpagina https://grip-voorbeeld.rijks.app/ heeft een knop naar elke instantie.
- Elke instantie laadt haar eigen dataset en zet die elke nacht terug. De bootstrap van FSC vult het peerregister ([ADR 0062](adr/0062-de-bootstrap-zet-de-koppelingen-van-de-voorbeeldgroep.md)); dat blijft staan.

## Hoe een pagina is opgebouwd

Elke instantie heeft dezelfde koppen in dezelfde volgorde: Rol in het stelsel, Hoort bij, Koppelingen, Wie werkt er, In de voorbeelddata, Op de demo-omgeving, Scenario's, Wat grip hier nog niet kan, Bronnen.
Een feit over de echte organisatie heeft een bron; wat de demo aanneemt, staat er als aanname.
