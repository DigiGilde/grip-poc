# DigiGilde voorbeeld

*Merk van ODI voorbeeld, een gilde van experts. Spiegelt DigiGilde.*

## Rol in het stelsel

DigiGilde voorbeeld doet het werk: het maakt offertes, zet mensen in, sluit maanden af en levert aan voor de factuur. Het is een merk van ODI voorbeeld; in grip is ODI de moeder. Voor NLDD voorbeeld voert het de projecten Fundament en RegelRecht uit, als opdrachtnemer. Voor MOZa voorbeeld voert het kosten uit, zoals de zaalhuur voor een bijeenkomst, en ODI laat het werk voor de uitvoering van MOZa door DigiGilde doen. De programmamanager van MOZa komt uit een team van DigiGilde en werkt elke dag in het programma. Het gilde heeft ook opdrachtgevers zonder eigen grip; daarmee gaat het verkeer per document.

**De afgesproken route voor het werk van BZK (ontwerp, niet gebouwd)**

- BZK stuurt de aanvraag naar DigiGilde, als merk van ODI. Op de offerte is ODI de opdrachtnemer en DigiGilde het merk dat het werk doet; iemand met mandaat binnen ODI tekent, bijvoorbeeld het hoofd van DigiGilde tot een grens.
- De grip van DigiGilde doet het werk: begroting, team, maanden en eindrapport. In dat team zit de programmamanager van MOZa ([GLD-PGM](../personas/GLD-PGM.md)). Er is geen tweede opdracht van ODI aan DigiGilde.
- ODI is de moeder en houdt de facturen, de goedkeuringen en het betaalbaar stellen.
- ODI is de eigenaar van het werk; de managers van DigiGilde hebben de dagelijkse leiding. In de grip van DigiGilde heeft een manager van DigiGilde de rol eigenaar van de opdracht.
- De programmamanager is in dienst bij ODI en werkt vanuit DigiGilde. De kosten komen ten laste van MOZa en BZK, tegen de vastgestelde tarieven.

**Wie koppelt met wie**

Een koppeling loopt tussen twee grips. Het werk staat in de grip van DigiGilde, dus koppelt een opdrachtgever technisch met DigiGilde. Juridisch is de partij ODI: DigiGilde is een merk en geen eigen rechtspersoon. In het echt draait de grip van DigiGilde daarom onder de identiteit van ODI, bijvoorbeeld met een sub-OIN die Logius voor een organisatieonderdeel van ODI uitgeeft. In de demo heeft elke instantie een eigen peer-id.

## Hoort bij

- **Moeder:** [ODI voorbeeld](odi.md)
- **Dochters:** geen

## Koppelingen

**[ODI voorbeeld](odi.md): moeder (`parent`)**

- De moeder mag de klassen A, B en C van de opdrachten van DigiGilde lezen ([ADR 0016](../adr/0016-symmetrische-instanties.md)). Namen gaan alleen mee als de beheerder dat aanzet.
- ODI leest de opdrachten van DigiGilde mee onder Geld, Onderdelen, en bewaart niets ([ADR 0064](../adr/0064-een-moeder-leest-de-opdrachten-van-haar-dochters-live-onder-geld.md)). Meer haalt ODI nog niet op.

**[NLDD voorbeeld](nldd.md): opdrachtgever of opdrachtnemer (`counterpart`), met financiële inzage**

- Aanvraag, offerte en akkoord: `sendAssignmentRequest`, `sendQuote`, `sendAcceptance`.
- De stand van Fundament en RegelRecht, als iemand bij NLDD de opdracht opent.
- De uitputting, als iemand bij NLDD erom vraagt (`getBudgetUsage`). De bootstrap zet de financiële inzage alleen voor deze koppeling aan.
- Het eindrapport: `sendFinalReport`.

**[MOZa voorbeeld](moza.md): opdrachtgever of opdrachtnemer (`counterpart`)**

- Een kostenpost die MOZa vraagt: `requestCostItem`. Het gilde maakt hem aan met "Gevraagd door MOZa voorbeeld".
- MOZa haalt de kostenpost op als iemand daar hem opent: `getCostItems`.

## Wie werkt er

- Dana Directie: hoofd DigiGilde ([GLD-MGR](../personas/GLD-MGR.md))
- Lars Lezer: accountmanager ([GLD-ACC](../personas/GLD-ACC.md))
- Priya Product: opdrachteigenaar en opdrachtmanager ([GLD-EIG](../personas/GLD-EIG.md))
- Pim Planner: planner en teamleider ([GLD-PLAN](../personas/GLD-PLAN.md))
- Lotte Leiding: vakgroepleider, leidinggevende ([GLD-VAK](../personas/GLD-VAK.md))
- Mark Manager: programmamanager van MOZa voorbeeld, in het team voor MOZa ([GLD-PGM](../personas/GLD-PGM.md))
- Daan Developer: ontwikkelaar ([GLD-DEV](../personas/GLD-DEV.md))
- Sem Senior: senior adviseur, interne goedkeurder van offertes ([GLD-GOED](../personas/GLD-GOED.md))
- Bente Beheer: beheerder van de grip van het gilde ([GLD-BEH](../personas/GLD-BEH.md))

**Als gast, om een offerte te tekenen:** Tess Teken ([MIN-DIR](../personas/MIN-DIR.md)) en Pepijn Portfolio ([BHO-PM](../personas/BHO-PM.md)).

**Via de koppeling, vanuit de eigen grip:** Mila Programma ([PRG-DIR](../personas/PRG-DIR.md)) en Fenna Financien ([PRG-CTRL](../personas/PRG-CTRL.md)) van MOZa, Daphne Dienst ([NLDD-DIR](../personas/NLDD-DIR.md)) en Floor Fundament ([NLDD-TRJ](../personas/NLDD-TRJ.md)) van NLDD, en de vier personas van ODI ([ODI-AD](../personas/ODI-AD.md), [ODI-DIG](../personas/ODI-DIG.md), [ODI-BV](../personas/ODI-BV.md), [ODI-BC](../personas/ODI-BC.md)).

## In de voorbeelddata

Dataset `voorbeeld`, de standaarddataset. Daarin heet de eigen organisatie Voorbeeldgilde; het is hetzelfde onderdeel.

**Mensen**

- Bente Beheer (beheerder), Pim Planner (planner), Lotte Leiding, Dana Directie, Lars Lezer (lezer), Priya Product en Sem Senior (offertegoedkeurder).
- Ontwikkelaars, een ontwerper en een analist: Daan Developer, Dewi Developer, Olaf Ontwerp en Anna Analist. Ilse Inhuur is ingehuurd.
- Voor de opdrachten van NLDD: Cas Cloud, Pleun Platform, Joost Jurist, Kim Kode en Erik Extern (ingehuurd).
- Anouk Aanvraag (aanvrager) en Tess Teken (tekenbevoegde), zonder functie.
- Arjan Agentschap (lezer), de directeur van ODI.

**Opdrachten van NLDD voorbeeld**, via de koppeling binnengekomen, beide van 1 augustus 2026 tot en met 31 juli 2027

- Fundament 2026-2027. Eigenaar Priya, manager Pim. Priya (20%), Cas en Pleun (100%) zijn ingezet. In september werkte Pleun 80%.
- RegelRecht 2026-2027. Eigenaar Lotte, manager Pim. Joost, Kim en Erik zijn ingezet.
- Offerte van 6 juli 2026, akkoord op 20 juli 2026. Augustus en september zijn afgesloten.

**Opdrachten van opdrachtgevers zonder grip**, met de offerte als document

- Opdracht Gamma 2025, van Voorbeelddienst Uitvoering, 1 juli tot en met 31 december 2025. Afgerond, met een eindrapport.
- Opdracht Alfa 2026, van het Ministerie van BZK voorbeeld, heel 2026. In uitvoering.
- Opdracht Beta 2026, van Voorbeelddienst Uitvoering, 1 maart tot en met 31 december 2026. In uitvoering.
- Opdracht Delta 2026-2027, van het Ministerie van BZK voorbeeld, 1 juli 2026 tot en met 30 juni 2027. In uitvoering, met een rol zonder inzet die een vacature werd.
- Opdracht Epsilon 2027, van Voorbeelddienst Uitvoering, heel 2027. De offerte ligt bij de opdrachtgever.
- Interne opdracht Kennisdeling 2026, uit eigen middelen.

**Kostenposten:** Hostingcontract (€ 15.000) en Licenties ontwerptooling (€ 6.000).

**Mandaat:** het Mandaatbesluit BZK 2025, onderdeel ODI, met de directeur als hoofd: DigiGilde is een merk van ODI. Arjan Agentschap is eigenaar van de organisatie en gaf Dana Directie, manager organisatie-eenheid, ondermandaat tot € 500.000; zij mag het doorgeven. Zie [de voorbeelden](../mandaten.md#de-voorbeelden) in mandaten en RegelRecht.

**Afwezigheid:** Arjan is vanaf de dag van laden twee weken afwezig, met Dana als vervanger. Hij verdeelde zijn mandaat met een tijdelijk ondermandaat aan Lotte Leiding (tot € 25.000) en Pim Planner (het volle bedrag); als hoofd van de organisatie heeft hij daarvoor geen goedkeuring nodig. Lotte is vijf dagen afwezig, met Sem Senior als vervanger. Een vacature wacht op haar akkoord: Sem ziet de taak maar beslist niet, Dana als haar leidinggevende wel. Dana is de week na Arjans terugkeer afwezig, met Lotte als vervanger, en gaf Lotte voor die week een tijdelijk ondermandaat dat op de goedkeuring van Arjan wacht (zie [goedkeuring](../mandaten.md#goedkeuring) in mandaten).

**Organisaties:** Voorbeeldgilde met ODI voorbeeld als moeder, NLDD voorbeeld, het Ministerie van BZK voorbeeld en Voorbeelddienst Uitvoering.

## Op de demo-omgeving

- **Draait:** sinds 28 november 2026; open de instantie via de startpagina https://grip-voorbeeld.rijks.app/
- **Uitrol:** `gilde`, in het project `gv-ukr`
- **Peer in FSC:** `a`
- **Adres:** `https://component-1-gilde-<project>.<basisdomein>/`
- **Op de startpagina:** rol "Opdrachtnemer", met de zin "Maakt offertes, voert opdrachten uit, sluit maanden af en factureert."

## Scenario's

- [NLDD geeft DigiGilde de opdracht Fundament](../scenarios/fundament-offerte.md)
- [MOZa vraagt DigiGilde om een kostenpost](../scenarios/moza-kostenpost.md)
- [Twee instanties raken gekoppeld](../scenarios/koppeling.md)
- [DigiGilde rondt Fundament af en levert het eindrapport](../scenarios/fundament-afronden.md)
- [GDI, BZK en MOZa](../scenarios/gdi-bzk-moza.md)

## Wat grip hier nog niet kan

- **Het werk van BZK via ODI.** De route met ODI als opdrachtnemer en DigiGilde als merk is ontwerp. In de voorbeelddata van DigiGilde staat geen opdracht voor MOZa, en de programmamanager staat in geen dataset.
- **Facturen bij ODI.** Dat ODI de administratie voert en facturen daar liggen, is een ontwerp.
- **Een melding bij een kostenpost.** Een verzoek van MOZa maakt geen taak; Priya ziet de kostenpost pas onder Geld, Kosten.
- **Eigenaar bij binnenkomst.** Een aanvraag uit een andere grip komt zonder eigenaar binnen; de beheerder wijst die aan.
- **De handtekening van het gilde.** Die is een naam op de offerte, geen handeling met een bewijs.
- **Verrekenen.** Factuur, doorbelasting of budgetoverboeking tussen onderdelen van het Rijk staat open.

## Bronnen

Geen: wat hier staat, is de opzet van de demo.
