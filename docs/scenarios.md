# Scenario's

Een scenario vertelt met voorbeeldpersonen, data en bedragen hoe grip een stuk werk van begin tot eind draagt. Een ketenscenario volgt dat werk over meer organisaties, elk met een eigen grip, en zegt bij elke stap wat er tussen de instanties over de lijn gaat.

De [praktijkgevallen in werkstromen.md](werkstromen.md#praktijkgevallen) zeggen per verloop welke varianten er zijn, met rollen en zonder namen. Een scenario kiest één weg daardoorheen en maakt die concreet, zodat te lezen is hoe de delen samen werken. De mensen komen uit het [personaboek](personas/README.md) en zijn verzonnen; de organisaties dragen hun echte naam met "voorbeeld" erachter.

## Opbouw

Elk scenario heeft dezelfde koppen in dezelfde volgorde.

- **Het verhaal.** Een paar alinea's: wie wat wil en waarom, zoals een collega het zou vertellen.
- **Wie doet mee.** De personas (naam en rol, met de code als link) en de instanties, elk in een lijst.
- **Stap voor stap.** Een tabel met per stap de dag, wie handelt, waar (instantie en scherm), wat er gebeurt, en wat er over de lijn gaat (het bericht uit het contract `grip-opdrachtverkeer`, of niets).
- **Werkt het al?** Ja, deels of nog niet, met wat al werkt en wat nog ontwerp is.
- **Wat grip nog niet kan.** Waar het verhaal nu stokt of met de hand gaat.
- **Zie ook.** De ADR's, documenten en personas waar het scenario op leunt.

Een scenario beschrijft wat grip doet, niet hoe het gebouwd is. Een besluit staat in een ADR; het scenario linkt ernaar. Verandert grip, dan verandert het scenario in dezelfde pull request.

## De scenario's

| Scenario | Personas | Instanties | Werkt het al? |
|---|---|---|---|
| [NLDD geeft DigiGilde de opdracht Fundament](scenarios/fundament-offerte.md) | [NLDD-TRJ](personas/NLDD-TRJ.md), [NLDD-DIR](personas/NLDD-DIR.md), [GLD-EIG](personas/GLD-EIG.md), [GLD-GOED](personas/GLD-GOED.md), [GLD-ACC](personas/GLD-ACC.md), [GLD-BEH](personas/GLD-BEH.md) | NLDD voorbeeld, DigiGilde voorbeeld | deels |
| [MOZa vraagt DigiGilde om een kostenpost](scenarios/moza-kostenpost.md) | [PRG-CTRL](personas/PRG-CTRL.md), [GLD-EIG](personas/GLD-EIG.md), [PRG-BEH](personas/PRG-BEH.md), [GLD-BEH](personas/GLD-BEH.md) | MOZa voorbeeld, DigiGilde voorbeeld | deels |
| [Twee instanties raken gekoppeld](scenarios/koppeling.md) | [GLD-BEH](personas/GLD-BEH.md), [PRG-BEH](personas/PRG-BEH.md) | DigiGilde voorbeeld, MOZa voorbeeld | deels |
| [DigiGilde rondt Fundament af en levert het eindrapport](scenarios/fundament-afronden.md) | [GLD-EIG](personas/GLD-EIG.md), [NLDD-TRJ](personas/NLDD-TRJ.md), [NLDD-DIR](personas/NLDD-DIR.md) | DigiGilde voorbeeld, NLDD voorbeeld | deels |
| [GDI, BZK en MOZa](scenarios/gdi-bzk-moza.md) | [GDI-VZ](personas/GDI-VZ.md), [GDI-SEC](personas/GDI-SEC.md), [MIN-DG](personas/MIN-DG.md), [MIN-BEL](personas/MIN-BEL.md), [MIN-DIR](personas/MIN-DIR.md), [MIN-FEZ](personas/MIN-FEZ.md), [PRG-DIR](personas/PRG-DIR.md), [PRG-CTRL](personas/PRG-CTRL.md), [GLD-MGR](personas/GLD-MGR.md), [GLD-PGM](personas/GLD-PGM.md), [ODI-DIG](personas/ODI-DIG.md), [ODI-BC](personas/ODI-BC.md) | GDI voorbeeld, Ministerie van BZK voorbeeld, MOZa voorbeeld, ODI voorbeeld, DigiGilde voorbeeld | nog niet |
