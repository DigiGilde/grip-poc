# MOZa vraagt DigiGilde om een kostenpost

## Het verhaal

MOZa voorbeeld houdt in november een bijeenkomst voor ondernemers. De zaal huurt en betaalt niet het programma zelf, maar DigiGilde voorbeeld, dat al werk voor het programma doet. De factuur komt dus bij het gilde binnen en staat in de administratie van het gilde. Het programma wil de uitgave toch in zijn eigen uitputting zien, vanaf het moment dat de zaal is geboekt.

Fenna Financien ([PRG-CTRL](../personas/PRG-CTRL.md)) legt daarom in grip van het programma een kostenpost vast, "Zaalhuur bijeenkomst ondernemers november", begroot op € 12.000, en kiest bij "Uitgevoerd door" DigiGilde voorbeeld. Grip van het programma vraagt het gilde om de kostenpost aan te maken. Bij het programma blijft een verwijzing staan met de eigen dekking: de begrotingsregel "Bijeenkomsten en reizen". Omschrijving, bedrag en facturen zijn van het gilde ([ADR 0052](../adr/0052-een-kostenpost-bij-een-andere-partij.md), [ADR 0053](../adr/0053-een-gegeven-heeft-een-eigenaar-elders-een-verwijzing.md)).

Bij het gilde ontstaat de kostenpost zonder dat iemand iets hoeft te doen. Priya Product ([GLD-EIG](../personas/GLD-EIG.md)) dekt hem met een begrotingsregel van een opdracht van het gilde en legt de factuur vast zodra die er is. Fenna ziet de kostenpost in grip van het programma, steeds zoals het gilde hem op dat moment heeft.

## Wie doet mee

**Personas:**

- Fenna Financien: programmacontroller, ondersteunt de budgethouder ([PRG-CTRL](../personas/PRG-CTRL.md))
- Priya Product: opdrachteigenaar en opdrachtmanager ([GLD-EIG](../personas/GLD-EIG.md))
- Bram Beheer: beheerder van de grip van het programma ([PRG-BEH](../personas/PRG-BEH.md))
- Bente Beheer: beheerder van de grip van het gilde ([GLD-BEH](../personas/GLD-BEH.md))

**Instanties:**

- [MOZa voorbeeld](../instanties/moza.md) (dataset `programma`)
- [DigiGilde voorbeeld](../instanties/digigilde.md)

## Stap voor stap

| Dag | Wie | Waar | Wat gebeurt er | Over de lijn |
|---|---|---|---|---|
| 1 | Fenna | MOZa, Geld, Kosten | Kiest "Nieuwe kostenpost". Vult Omschrijving, Begroot bedrag (€ 12.000), Uitgevoerd door (DigiGilde voorbeeld) en Periode (november 2026) in en slaat op. Alleen een organisatie met een actieve koppeling staat in de keuze | Niets |
| 1 | Fenna | MOZa, de kostenpost | Wijst de dekking toe met "Leg dekking vast": begrotingsregel "Bijeenkomsten en reizen", 100%. De kostenpost toont "Wacht op DigiGilde voorbeeld" en het totaal is onvolledig | Niets |
| 1 | Grip MOZa | MOZa, outbox | Zet het verzoek in de outbox en verstuurt het bij de eerstvolgende ronde | `requestCostItem`, `POST /kostenpostverzoeken`: id, `verwijzing_uri`, `volgnummer` 1, omschrijving, `begroot`, `periode` |
| 1 | Grip DigiGilde | DigiGilde, inkomend | Weet uit de FSC-peer wie vraagt, controleert met `decide()` en maakt de kostenpost aan met "Gevraagd door MOZa voorbeeld". Het verwachte bedrag wordt een verwachte factuurregel in november. Een tweede aanlevering van hetzelfde bericht doet niets | Antwoord 201, bij een herhaling 200 |
| 1 | Grip MOZa | MOZa, de kostenpost | Zet de verwijzing van "Wacht op" naar het antwoord van het gilde en bewaart het verzoek niet meer | Niets |
| Later | Priya | DigiGilde, Geld, Kosten | Opent de kostenpost, ziet "Gevraagd door MOZa voorbeeld" en kiest "Leg dekking vast" met een begrotingsregel van haar opdracht | Niets |
| Later | Priya | DigiGilde, de kostenpost | Kiest "Voeg factuur toe" zodra het gilde de factuur ontvangt, als Ontvangen. De verwachte factuur van € 12.000 blijft Nog verwacht tot iemand haar wijzigt of verwijdert | Niets |
| Elke keer | Fenna | MOZa, Geld, Kosten | Opent de lijst of de kostenpost. Grip van het programma haalt omschrijving, bedrag en factuurregels op bij het gilde, met één verzoek voor alle verwijzingen. De kostenpost toont "Uitgevoerd door DigiGilde voorbeeld"; het programma rekent met wat het ophaalt en bewaart het niet | `getCostItems`, `GET /kostenposten?verwijzingUri=...` |
| Een week later | Fenna | MOZa, de kostenpost | Wijzigt het bedrag of de omschrijving. Dat is een nieuw verzoek met een hoger `volgnummer`; tot het gilde het heeft uitgevoerd staat er "Wijziging gevraagd, wacht op DigiGilde voorbeeld" | `requestCostItem`, `volgnummer` 2 |

Is het gilde niet te bereiken als Fenna de kostenpost opent, dan toont de verwijzing "Niet op te halen bij DigiGilde voorbeeld", zonder bedrag, en heet elk totaal waar ze in hoort "Onvolledig: niet alles is op te halen bij DigiGilde voorbeeld".

### Als het gilde het programma nog niet kent

Zo ging het op de voorbeeldomgeving. Het gilde antwoordt op het verzoek met 403, "Deze peer is niet bekend bij deze instantie". Dat is geen weigering: grip van het programma blijft het zeven dagen proberen, met een groeiende pauze tot vier uur ([ADR 0061](../adr/0061-een-bericht-dat-niet-aankomt-blijft-proberen-en-valt-op.md)). De kostenpost blijft zolang op "Wacht op DigiGilde voorbeeld". Vanaf de derde mislukte poging krijgt de beheerder van het programma ([PRG-BEH](../personas/PRG-BEH.md)) de taak "Kijk waarom berichten aan DigiGilde voorbeeld niet aankomen", en toont Beheer, Koppelingen "Berichten komen niet aan". Legt de beheerder van het gilde ([GLD-BEH](../personas/GLD-BEH.md)) de koppeling, dan komt het verzoek bij de eerstvolgende poging aan. Is de week om, dan staat de kostenpost op "Niet aangekomen bij DigiGilde voorbeeld" en kiest de beheerder bij de peer "Opnieuw versturen" of "Niet meer versturen".

## Werkt het al?

Deels.

- **Werkt:** de kostenpost vragen, aanmaken bij het gilde en ophalen bij het programma, ook na een 403.
- **Nog niet:** wat in het volgende kopje staat, zoals een melding bij het gilde.

## Wat grip nog niet kan

- **Een melding bij het gilde.** Een binnengekomen verzoek maakt geen taak en geen melding. Priya ziet de kostenpost pas als ze onder Geld, Kosten kijkt, en dekt hem dan met de hand.
- **Een nieuwe kostenpost zonder dekking bij het gilde.** Tot Priya dekking vastlegt, staat het bedrag bij het gilde als ongedekt.
- **Verrekenen.** Of het gilde de uitgave later factureert of doorbelast aan het programma, staat open ([ADR 0039](../adr/0039-afsluiten-per-maand-aanleveren-per-periode.md)). Deze koppeling gaat alleen over zien wat er is uitgegeven.
- **Meldingen bij wijziging.** Het programma leest de kostenpost bij het gilde op het moment dat het hem nodig heeft; het gilde meldt een nieuwe factuur niet.
- **De dataset.** De dataset `programma` bevat de kostenpost met een verwijzing die op het gilde wacht, maar verstuurt niets: het verzoek gaat pas weg als de koppeling met het gilde loopt.

## Zie ook

- [ADR 0052](../adr/0052-een-kostenpost-bij-een-andere-partij.md), [ADR 0053](../adr/0053-een-gegeven-heeft-een-eigenaar-elders-een-verwijzing.md) en [ADR 0061](../adr/0061-een-bericht-dat-niet-aankomt-blijft-proberen-en-valt-op.md)
- [ADR 0054](../adr/0054-voorbeeldinstanties-federeren-in-een-besloten-groep.md), de koppeling tussen voorbeeldinstanties
- [Domein](../domein.md), onder Kostenpost, Verwijzing en Gevraagd door
- [Organisaties](../organisaties.md)
- Het contract `grip-opdrachtverkeer`, operaties `requestCostItem` en `getCostItems`
