# Toegang

Schaal-, tarief- en KPI-gegevens zijn persoonsgegevens onder de AVG. In Grist was delen alles of niets. Grip schermt af tot op veldniveau, en doet dat op de server.

## Drie begrippen in plaats van rollen

Het woord "rol" dekt in de praktijk drie verschillende dingen: wat iemand in de organisatie doet, hoe iemand zich tot een bepaalde opdracht of persoon verhoudt, en hoe gevoelig een gegeven is. Het model houdt ze uit elkaar.

### Recht in grip

Een recht in grip wordt toegekend, per eenheid en voor een periode. In de code, de API en de database heet het een functie (`function`, tabellen `role` en `person_role`); dat is zo gebleven. Op het scherm heet het een recht, onder de kop "Rechten in grip", omdat "functie" daar al twee andere dingen betekent: de functie van iemand in de organisatie of op een vacature (de functietitel) en de functiegroep uit het Functiegebouw Rijk. Waar deze tekst hieronder "functie" zegt, is het recht in grip bedoeld.

Toekennen en intrekken zijn elk een eigen handeling, nooit het gevolg van het aanraken van een schakelaar. Voor de twee rechten die ver reiken, beheerder en tekenbevoegde, vraagt het scherm om bevestiging. Bij elk recht staat sinds wanneer iemand het heeft en wie het heeft toegekend. De laatste beheerder kan dat recht niet verliezen.

| Recht | Mag |
|---|---|
| Beheerder | Tarievenkaarten, gebruikers, rechten toekennen (behalve HR), gesloten jaren wijzigen met auditregel. Leest de mandaatregeling; inrichten en vaststellen doet het platform |
| Planner | Inzet en open rollen bewerken over alle opdrachten |
| Lezer | Opdrachten en totalen inzien |
| Aanvrager | Aanvragen doen als opdrachtgever |
| Tekenbevoegde | Offertes accepteren namens de eenheid, zolang de instantie nooit een mandaatregeling heeft vastgesteld (zie Nadere regels) |
| Administratie | Een inkoopfactuur opvoeren, vervangen, intrekken en betaald zetten, en het akkoord erop vragen. Leest de facturen en kostenposten van de eigen instantie. Keurt dezelfde factuur nooit goed |
| HR | Vastleggen welke functie iemand in de organisatie heeft, en de functie beëindigen, behalve de functie van het hoofd en een functie met mandaat uit het mandaatbesluit. Leest het rosterbeeld van een andere persoon. Nooit de eigen functie |
| Eigenaar van de organisatie | Geen recht maar een functie: wie vandaag de functie van het hoofd van het organisatieonderdeel heeft (instelling `mandate.head_function`, ADR 0065). Kent het recht HR toe en trekt het in (`grant_hr`, ook bij zichzelf), legt de functie van het hoofd en elke functie met mandaat uit het besluit vast, en legt voor elke gever een ondermandaat vast of trekt het in. Leest de mandaatregeling in Beheer, Mandaatregeling (`/beheer/mandaatregeling`, zie [mandaten en RegelRecht](mandaten.md)), en het rosterbeeld van een andere persoon, om op diens pagina HR toe te kennen. Kiest en stelt geen regeling vast: dat doet het platform. De beheerder heeft hierin geen uitzondering |
| Interne goedkeurder van offertes | Een gemaakte offerte goedkeuren of terugsturen voordat ze wordt aangeboden. Alleen van belang als de instantie interne goedkeuring heeft aangezet |

### Relatie tot een object

Een relatie wordt niet toegekend. Ze volgt uit de gegevens.

| Relatie | Volgt uit |
|---|---|
| Eigenaar of manager van een opdracht | De rol op de opdracht: een eigenaar, een of meer managers |
| Lid van een opdracht | Een inzet op die opdracht |
| Leidinggevende van een persoon | `manager_id` |
| Verantwoordelijke collega van een kostenpost | `responsible_id` van de kostenpost: verklaart de prestatie op haar facturen |
| Vervanger | Een geldige afwezigheid waarin de persoon als vervanger staat: hij doet de taken van bedrijfsvoering van de afwezige (reden `relation:substitute`) |
| Zelf | Het eigen persoonsrecord |
| Gast-ondertekenaar | Een uitnodiging voor een offerte |
| Tegenpartij (peer) | Het peer-id is opdrachtgever van die opdracht |
| Moeder (peer) | Het peer-id is de moederinstantie |
| Eigenaar van een agentschap (peer) | Het peer-id heeft de rol eigenaar en is opdrachtgever van die opdracht |
| Opdrachtgeverslijn van een dochter | Eigenaar van een opdracht die deze instantie aan de organisatie van de dochter gaf en die is overeengekomen (aanvaard, in uitvoering, afgerond of verantwoord; de organisatie met de basis-URI van de peer, en met haar TOOI-URI als de koppeling die noemt), en wie daarboven staat via `manager_id`, tot en met de eerste boven de eigenaar met de functie directeur op de dag van lezen; is de eigenaar zelf directeur of hoger, of is er geen directeur, dan tot de top |
| Continuïteitsverantwoordelijke van een agentschap | Wie op de dag van lezen de functie heeft die de koppeling met het agentschap (rol agentschap, actief) als `continuity_function` noemt; hoofdletters en witruimte tellen niet mee. Noemt de koppeling geen functie, dan is er niemand. De functie vult de eigenaar van de organisatie in, niet de beheerder, op Mandaatregeling onder Agentschappen (`set_continuity_function`); wie de mandaatregeling leest, ziet daar per agentschap de functie en wie haar vandaag heeft |

### Gegevensklasse

Elk veld hoort bij precies een klasse.

| Klasse | Inhoud |
|---|---|
| A Opdracht-basis | Naam, partijen, status, periode, context-URI's, voortgang |
| B Opdracht-financieel | Begroting, uitputting, beschikbaar, offertebedrag, factuurgegevens, kosten en dekking |
| C Inzet | Wie, rol, percentage, periode |
| D Persoon-tarief | Inzetschaal, categorie, inzetbedrag per persoon |
| E Persoon-kosten | Kostprijs van inhuur, marge |
| F Persoon-KPI | Declarabiliteitstarget en realisatie |

De salarisschaal wordt niet opgeslagen. De berekeningen hebben alleen de inzetschaal nodig.

Naast de zes klassen kent de code smallere weergaven, die uit een bredere klasse volgen en nooit meer geven dan die klasse: de teamlijst zonder percentages (wat een lid ziet), aantallen per rol zonder namen (wat de moeder standaard krijgt), het signaal dat een tarief afwijkt zonder het tarief zelf (wat een planner ziet), en een open rol. Een aparte klasse zijn de bedragen van een tarievenkaart: de prijslijst van de organisatie. Zie hieronder onder "Waarom zo".

## Matrix

b = bewerken, l = lezen, leeg = geen toegang.

| Wie | A | B | C | D | E | F |
|---|---|---|---|---|---|---|
| Beheerder | l | l | l | l | l | l |
| Lezer | l | l | | | | |
| Planner | l | | b | | | |
| Eigenaar of manager, eigen opdracht | b | b | b | l | l | |
| Lid, eigen opdracht | l | | l (namen en rollen) | | | |
| Leidinggevende, eigen medewerkers | | | l | l | | l |
| Zelf | | | l | l | | l |
| Gast-ondertekenaar | alleen die offerte | | | | | |
| Tegenpartij | l | op verzoek | | | | |
| Moeder | l | l | l (aantallen) | | | |
| Eigenaar van een agentschap, eigen opdracht | l | l | | | | |

De beheerder bewerkt daarnaast de stamgegevens uit de tabel hierboven: tarievenkaarten, gebruikers en rechten in grip.

Onder Geld, Onderdelen leest een moeder van haar dochters alleen de klassen A en B: opdrachten met status, periode, organisaties en bedragen. Geen namen van mensen ([ADR 0064](adr/0064-een-moeder-leest-de-opdrachten-van-haar-dochters-live-onder-geld.md)). Wie de cijfers over alle opdrachten leest, leest elke dochter. De opdrachtgeverslijn van een dochter leest alleen die dochter; de beslissing gaat over de resource `child_instance` met het peer-id als eigenschap.

Een agentschap staat onder Geld, Onderdelen als eigen blok ([ADR 0066](adr/0066-de-eigenaar-van-een-agentschap-leest-eigen-opdrachten-en-totalen.md)). Het leest alleen de continuïteitsverantwoordelijke, met reden `relation:continuity`; de beslissing gaat over dezelfde resource `child_instance` met het peer-id van het agentschap. De lezers van alle cijfers en de opdrachtgeverslijn lezen een agentschap niet. Het blok heeft de eigen opdrachten van de eigenaar per stuk, de aantallen per soort opdrachtgever (`overheid`, `derden`) en de aantallen per merk; alleen een merk heeft bedragen (klasse B), behalve een klein of onderdrukt merk. Aan de kant van het agentschap leest de peer met rol eigenaar A en B van de opdrachten waarvan hij opdrachtgever is, ook zonder financiële inzage, en de totalen over de andere opdrachten als de resource `agency_totals` (klasse B), die alleen een eigenaar leest. De doorgifte aan een moeder (`getHandoverAssignments`) blijft alleen voor een moeder.

Functies en relaties tellen op. Wie planner is en ook leidinggevende, heeft de rechten van beide.

## Hoe gangbare rollen hierop passen

| In de praktijk | In het model |
|---|---|
| Opdrachtmanager | Manager op een opdracht |
| Opdrachteigenaar | Eigenaar op een opdracht |
| Teamleider | Leidinggevende van eigen medewerkers, meestal ook planner |
| Planner zonder team | Alleen de functie planner |
| Medewerker | Zelf, en lid van de opdrachten waar hij op is ingezet |

## Inkoopfacturen en afwezigheid

Elke beslissing loopt via `decide`. De acties:

| Actie | Wie |
|---|---|
| `record_purchase_invoice` (opvoeren, vervangen, akkoord vragen, intrekken, betaald zetten) | De functie Administratie |
| `declare_performance` (ook afkeuren en een afkeuring terugnemen) | De verantwoordelijke collega, zijn vervanger tijdens een afwezigheid, of wie het bedrag mag goedkeuren |
| `approve_purchase_invoice` (ook overrulen) | Wie een keten heeft die het bedrag dekt: de goedkeurder, iemand hoger in de lijn, een ontvanger van een tijdelijk ondermandaat van de afwezige, of de vervanger volgens het besluit |
| `record_absence`, `read_absence` | De persoon zelf en zijn leidinggevende; lezen ook de vervanger en de beheerder |
| `record_decision` op een vacature, tijdens de afwezigheid van wie genoemd staat | De vervanger volgens het besluit (reden `relation:decree_substitute`) en iedereen boven de afwezige in de lijn (`relation:line_above_absent`); niet de vrij gekozen vervanger |
| `approve_sub_mandate` (goedkeuren en weigeren) | De leidinggevende van de gever van een tijdelijk ondermandaat (`relation:line_manager`); nooit de ontvanger, de gever, de eigenaar of de beheerder |

Functiescheiding: wie een factuur opvoert of betaald zet, verklaart er geen prestatie, keurt haar niet goed of af, neemt geen afkeuring terug en overrult niet; wie de prestatie verklaarde of akkoord gaf, zet haar niet betaald. De weigering heet `separation_of_duties`.

**Wie een factuur ziet.** De bedragen van een factuur zijn gegevensklasse B, zoals de kostenpost. Een factuur lezen mag de administratie en de beheerder, de verantwoordelijke collega, iedereen in de lijn tot en met de goedkeurder, wie het bedrag mag goedkeuren, de eigenaar van de organisatie, de vervolgpersoon van een afkeuring zolang die openstaat, en de vervanger van de collega zolang de factuur wacht of is afgekeurd. Wie een factuur leest, leest ook de kostenpost met haar factuurregels; elke andere inkoopfactuur erop ziet hij alleen als hij die factuur zelf mag lezen.

**Wat een vervanger krijgt.** Alleen de taken van bedrijfsvoering gaan mee (zie [taken bij afwezigheid](taken.md#taken-bij-afwezigheid)); voor de rest krijgt hij geen rechten. Om ze te kunnen doen leest hij tijdens de afwezigheid de klassen A, B en C van de opdrachten waarvan de afwezige eigenaar of manager is, de vacature waarvoor de afwezige is genoemd, en de open facturen van de afwezige collega met hun kostenpost. Een persoon die alleen aan de opdrachtgeverskant staat, kan geen vervanger zijn. Wie een vervanger werd en beslist, blijft na de afwezigheid niet de genoemde persoon: het feit noemt hem apart.

**Een vacature bij afwezigheid.** Het advies en het akkoord op een vacature vallen niet onder een mandaatregeling (opdrachtgever, 30 november 2026). De vrij gekozen vervanger uit de afwezigheid ziet de taak en leest de vacature, maar beslist niet. Tijdens de afwezigheid beslissen in plaats van de genoemde persoon: zijn vervanger volgens het besluit, met dezelfde volgorde en koppeling als bij een factuur, en iedereen boven hem in de lijn. Beiden lezen de vacature met namen. Kan de engine niet antwoorden, dan telt alleen de lijn. De beslissing blijft op naam van de genoemde persoon en zegt wie besliste (`decided_by_id`, `substitutes_for_id`). Na de afwezigheid hebben ze niets meer.

## Waarom zo

De matrix in de oorspronkelijke Grist-beschrijving was bijna helemaal relationeel: "eigen opdrachten", "eigen medewerkers", "het eigen record". Alleen beheerder en lezer waren daar echte functies. Een relatie die uit de gegevens volgt hoeft niemand te beheren, en ze kan niet verouderen wanneer iemand van opdracht wisselt.

Een planner die geen leidinggevende is ziet geen bedragen en ook geen tariefcategorie. Regel R14 signaleert dat iemand in een andere categorie declareert dan de begrotingsregel aanneemt. De planner krijgt dat als signaal ("categorie wijkt af"), zonder de categorie zelf.

Een lid van een opdracht ziet geen geld. Begrotingsregels noemen een tariefcategorie per rol, en een categorie omvat twee schalen. Wie de regels ziet, kent dus de schaalrange van collega's.

Een eigenaar of manager ziet wel het inzetbedrag en de categorie van mensen op de eigen opdracht, want zonder die bedragen valt een begroting niet te bewaken. De KPI van die mensen ziet hij niet.

De tarievenkaart heeft twee lagen. Welke kaarten er zijn, wanneer ze gelden en welke schalen onder een categorie vallen, leest iedereen die is ingelogd: dat is geen geld. De bedragen per categorie zijn de prijslijst van de organisatie. Wie de schaal van een collega kent, weet met die lijst tegen welk tarief die collega wordt ingezet. De bedragen leest daarom alleen wie toch al met geld werkt: de beheerder, de lezer en wie eigenaar of manager van een opdracht is. Een conceptkaart ziet alleen de beheerder. Het eigen tarief en dat van eigen medewerkers komt niet uit de kaart maar uit klasse D.

De relatie "zelf" zit vanaf het begin in het model, ook al krijgen medewerkers in de eerste mijlpaal alleen een eenvoudig scherm. Het past bij het inzagerecht uit de AVG.

Personen, gasten met een tekenlink en andere instanties gaan door dezelfde beslisfunctie. Een verzoek bestaat uit wie, welke actie, welk object en welke context. Dat is de vorm van een AuthZEN-verzoek, zodat Federatieve Toegangsverlening later kan aanhaken zonder de applicatie te verbouwen.

## Peers

Een andere instantie is geen gebruiker. FSC bepaalt per contract welke dienst een peer mag aanroepen. Daarbinnen koppelt de applicatie het peer-id aan een organisatie en beslist per opdracht:

- Elke andere grip-instantie is een tegenpartij: een peer met de rol tegenpartij, moeder, dochter, eigenaar of agentschap. Aanvraag, offerte, akkoord, eindrapport, factuurgegevens en kostenposten gaan tussen hen zoals tussen opdrachtgever en opdrachtnemer, met reden `relation:counterparty`, `relation:contractor` of `relation:requester`. Een moeder leest daarbovenop wat hieronder staat, een eigenaar wat hierboven bij het agentschap staat; een dochter en een agentschap krijgen er niets bij. Een corpus-systeem is geen tegenpartij.
- Een tegenpartij leest klasse A van opdrachten waarvan zij opdrachtgever is. Klasse B levert de opdrachtnemer alleen als de tegenpartij erom vraagt. Klassen C t/m F gaan nooit naar een tegenpartij als tegenpartij.
- De moederinstantie leest A, B en C van de opdrachten van het onderdeel. Klassen D t/m F blijven binnen de instantie.
- Een tegenpartij vraagt om een kostenpost (ADR 0052). Een nieuw verzoek mag van elke tegenpartij komen, een wijziging alleen van de tegenpartij die om de kostenpost vroeg. De URI van de verwijzing moet onder de basis-URI van de aanroeper vallen. Alleen die tegenpartij leest de kostenpost, en alleen klasse B; voor elke andere aanroeper is de kostenpost "niet aangemaakt", zodat zij niet leert wat anderen vroegen.

Wie de afzender is volgt altijd uit het peer-id, nooit uit een veld in het bericht. Een organisatie die het bericht noemt is informatief; noemt ze een andere instantie dan de aanroeper, dan weigert de route het bericht.

Inkomende routes voor peers vertrouwen alleen verzoeken die via de inway binnenkomen.

### Voorbeelden en echt werk

Voorbeeldinstanties federeren alleen met elkaar, in een eigen FSC-groep (ADR 0054). De server dwingt dat af, in beide richtingen en met twee controles die niet van elkaar afhangen:

- **Het peerregister.** Elke peer is wel of niet als voorbeeld gemarkeerd (Beheer > Koppelingen). Een voorbeeldinstantie verstuurt alleen naar peers met die markering en neemt alleen van hen iets aan; een instantie voor echt werk nooit. De outwayclient controleert elke uitgaande aanroep (de outbox, opvragen zoals `getCostItems`, de sleutels van een peer, de verbindingstest), de peer-afhankelijkheid van de listener elke inkomende. Een peer aan de andere kant krijgt hetzelfde antwoord als een onbekende, en voor het domein bestaat hij niet: hij is geen uitvoerder, geen opdrachtnemer en geen ontvanger van een vacature.
- **De groep.** Een voorbeeldinstantie neemt een aanroep alleen aan als het toegangstoken dat de inway doorgeeft (`Fsc-Authorization`) is uitgegeven in haar eigen groep (`EXAMPLE_FSC_GROUP`, de claim `gid`). Een verkeerde regel in het register is dan niet genoeg om verkeer uit een andere groep binnen te laten.

Een instantie voor echt werk kent geen voorbeeldgroep. Haar tweede lijn is FSC zelf: haar inway vertrouwt alleen certificaten van haar eigen groep, en de test-CA van de voorbeelden geeft die niet uit. De instellingen staan het niet anders toe: `EXAMPLE_FSC_GROUP` buiten een voorbeeldinstantie is een startfout, en federatie in een voorbeeldinstantie zonder die groep ook.

## Afdwingen

Een functie neemt elke beslissing:

```
decide(subject, action, resource, data_class)
```

- Functies per eenheid staan in de tabellen `role` en `person_role`, naar het patroon van Bouwmeester.
- Relaties worden bij elke beslissing afgeleid uit de domeingegevens.
- Antwoordschema's zijn per gegevensklasse opgebouwd. Een klasse die niet is toegestaan zit niet in het antwoord; ze wordt niet achteraf weggefilterd in de UI.
- Elke wijziging van domeingegevens komt in de stroom van gebeurtenissen: wie, wanneer, oude en nieuwe waarde, met per veld de gegevensklasse. Wie de geschiedenis leest, ziet een gebeurtenis alleen als hij het onderwerp mag zien, en daarbinnen alleen de velden van klassen die hij mag lezen. Inzage in de klassen D, E en F wordt zelf ook vastgelegd. Zie [gebeurtenissen](gebeurtenissen.md).

## Testen

- Per gegevensklasse en per relatie is er een test op API-niveau met een verzoek dat geweigerd moet worden.
- Een eigenaar van een opdracht kan de KPI van een ander niet opvragen, niet via de UI en niet via de API.
- Een inventaristest loopt alle routes langs en laat de build falen als een route geen autorisatie-afhankelijkheid heeft.

## Wat het scherm zegt als iets niet mag

De server beslist over toegang. Het scherm moet daar de waarheid over zeggen. Daarvoor gelden vier regels, en een meting die ze naloopt.

- Een pagina of een deel van een pagina staat in precies een stand: laden, de inhoud, niets te tonen, geen toegang, niet gevonden, of niet bereikbaar. De laatste vier komen uit een plek (`StateNotice`, `NoAccess`, `NotFound` en `LoadError` in `frontend/src/ui/layout/states.tsx`); geen scherm schrijft een eigen versie.
- Geen toegang zegt voor wie het wel is ("De bedragen van deze opdracht zijn voor de eigenaar, een manager, de beheerder en een lezer") en nooit wat er staat. Niet gevonden zegt "het bestaat niet, of je hebt er geen toegang toe", zoals de server geen onderscheid maakt.
- Een antwoord van de server over de lezer (geen toegang, niet gevonden, geweigerd) wordt niet opnieuw gevraagd. Alleen een uitblijvend antwoord wordt een keer herhaald. Anders blijft "Bezig met laden" seconden staan nadat de server nee heeft gezegd.
- Een onderdeel van een opdracht of vacature waarvoor de lezer geen rij heeft, toont geen toegang als iemand het adres toch opent (`AssignmentPartPage`, `VacancyPartPage`). Een pagina onder Beheer die alleen een beheerder heeft, doet hetzelfde (`AdminOnly`). Acties volgen de rechten die de server meegeeft, nooit de stand van het scherm alleen.

`just check-access` loopt dit na in een echte browser. Het opent elk adres uit de routetabel met echte id's, als elke soort lezer die de voorbeeldgegevens kennen (beheerder, eigenaar, planner die ook manager is, alleen planner, lezer, teamlid, aanvrager, zonder rechten), en meldt per pagina:

| Soort | Betekenis |
|---|---|
| settled | er staat nog "Bezig met laden" als de verzoeken klaar zijn |
| refused | de server weigerde een verzoek (403, 404) en de pagina legt dat niet uit |
| action | een knop die iets wijzigt, bij een lezer die de server zou weigeren |
| leak | een bedrag of tariefcategorie bij een lezer die geen geld mag zien |

De servers moeten draaien. Geef een eigen hostnaam mee (`--base http://toegang.localhost:5183`): de lezer wordt gekozen met het ontwikkelcookie, en dat mag niet op de localhost landen waarin je zelf werkt. `--shots <map>` bewaart een afbeelding van elke pagina met een bevinding. Een soort lezer die in de gegevens niet voorkomt, wordt overgeslagen en genoemd; de voorbeeldgegevens kennen geen persoon die alleen planner is en geen persoon zonder rechten, dus maak die eerst aan in een eigen kopie. Uitgelogd is in de ontwikkelmodus zonder login niet na te lopen.

## Rijen, Start en zoeken

Een rij op een geopend ding of een blok op Start meldt in een zin wat er speelt, en zo'n zin kan meer verraden dan een veld. Hij wordt daarom per gegevensklasse opgebouwd, net als een antwoordschema: de route vraagt welke klassen de lezer heeft, de lader leest alleen de feiten van die klassen, en een pure functie (`parts_of`) vraagt de klassen opnieuw voordat ze een zin schrijft. Een zin van een klasse die niet mag, kan zo niet ontstaan. Elke rij en elk blok heeft een lektest per soort lezer.

### De rijen van een opdracht

`GET /api/assignments/{id}/parts`. Wie klasse A van de opdracht niet mag lezen, krijgt 404, net als bij een opdracht die niet bestaat. Een rij en haar zin zijn klasse A, omdat ze alleen uit toegestane klassen zijn gemaakt.

| Rij | Klasse | Wanneer | Wat ze meldt |
|---|---|---|---|
| Afsluiten en factureren | B of C | Zodra de opdracht maanden mag afsluiten, of er een maand is afgesloten: dezelfde regel als de taak. Zo heet ze met B op een externe opdracht, anders Afsluiten | Met B of C het aantal maanden af te sluiten; alleen met B ook de stap van de factuurperiode of een naverrekening |
| Begroting | B | Altijd | In Potentieel het aantal regels; daarna de regels over de begroting en de regels die niet te berekenen zijn |
| Offerte | B | Op een externe opdracht, of als er een offerte is | De stand van de offerte ("Getekend op 18 dec 2025") |
| Team | C of de teamlijst | Als er een regel met personeel is | Met C het aantal open rollen; met het signaal van R14 hoeveel mensen in een andere schaal werken, nooit de categorie; met alleen de teamlijst niets. Na afsluiten van de opdracht zegt de rij ook met C niets meer |
| Eindrapport | B | Vanaf afgerond, of als het eindrapport is uitgegeven | Of het nog moet worden opgeleverd |
| Gegevens | A | Altijd | De eigenaar |
| Geschiedenis | A | Altijd | Niets |

Is deze instantie de opdrachtgever, dan zijn Afsluiten, Begroting, Team en Eindrapport het werk van de opdrachtnemer en staan ze er niet (`is_client`, klasse A). Een offerte maken of beheren kan dan evenmin: die brengt de opdrachtnemer uit (`api/quote_access.py`). De ontvangen offerte staat onder Aanvragen, Ontvangen offertes. `own_line` is klasse C en wordt beslist op de eigen inzet van de lezer: "Developer, 100%, tot 31 dec 2026". `tasks_link` zegt of de lezer de taken van de opdracht mag wijzigen, volgens de regel van de takenlaag.

Zonder rij is er geen onderdeel. De ene uitzondering is het rapport van een lopende opdracht: dat opent voor wie klasse B van de opdracht leest.

### De rijen van een vacature

`GET /api/vacancies/{id}/parts`. Wie van een vacature alleen de opengestelde tekst mag lezen, krijgt een lege lijst. Voor de anderen vallen de rijen onder de aantallen zonder namen, de smalle weergave van klasse C; een naam in "Wacht op ..." staat er alleen voor wie de vacature mag wijzigen, volgens de naamregel van de takenlaag.

| Rij | Wanneer |
|---|---|
| Aanvraag, Advies en akkoord, Tekst en openstellen | Als de stap bij deze vacature hoort, of als een open taak ernaar leidt. Een gerede kandidaat heeft geen stap Openstellen; is de rij er toch, dan heet ze Tekst |
| Vervullen | Alleen voor wie de vacature mag wijzigen |
| Gegevens | Voor wie de vacature mag wijzigen, voor wie haar kandidaat mag zien (klasse C), of als er een soort contract is vastgelegd |
| Geschiedenis | Altijd |

De stand van een rij komt uit dezelfde feiten als de taken: aan de beurt als een open taak van de lezer naar die rij leidt, wachtend als die taak van een ander is, en anders klaar of nog niet, uit de stappen van het verloop. `tasks_link` betekent hetzelfde als bij een opdracht.

### Start

`GET /api/start`. Elk blok vraagt zijn eigen toegang; een blok zonder recht of zonder inhoud ontbreekt. Er staat geen veld op van de klassen D, E en F: zo'n veld zou bij elk bezoek een inzage vastleggen. Dat geldt per veld, niet per afleiding: de investeerruimte is afgeleid uit de targets (F) en staat er wel, voor wie ze mag zien (zie Hoe staan we ervoor).

| Blok | Voor wie | Klasse |
|---|---|---|
| Te doen | Iedereen | A. Het aantal maanden in "daarna nog 7 maanden" alleen voor wie B of C van de opdracht leest, ook als de taak aan hem is overgedragen; anders telt een maand als een taak. Een rij leidt naar het werk, anders naar de zaak, en alleen als de lezer daar mag komen |
| Je werkt aan | Wie zelf inzet heeft | C, beslist op de eigen inzet |
| Mijn opdrachten | Eigenaar of manager | A, met de zin van de rijen en hun klassen; Ruimte of Overschrijding is B |
| Planning | Wie de inzet op alle opdrachten mag wijzigen en ook C op alle personen leest | Aantallen zonder namen |
| Mijn mensen | Leidinggevende, voor de eigen medewerkers | Namen uit de teamlijst; de inzet nu en vrij vanaf uit C. Geen declarabiliteit |
| Hoe staan we ervoor | Wie B van alle opdrachten leest | B. De investeerruimte valt alleen weg voor wie de targets niet leest (F op personen) en als te weinig mensen een target hebben (minder dan vijf, maar meer dan nul), omdat het verschil dan de som van hun targets verraadt |
| Mijn aanvragen | Aanvrager, voor de aanvragen waarvan hij eigenaar of manager is | A. De stand van de offerte, in de zin van de rij Offerte, is B en staat er alleen voor wie B van die opdracht leest |
| Verbindingen | Beheerder, alleen bij een probleem | Stamgegevens |

Nieuw onder aan Start en de pagina Wat is er gebeurd komen uit het nieuws (ADR 0043): een link gaat alleen naar wat de lezer mag openen.

`GET /api/updates` filtert met `opdracht` (de berichten over die opdracht en haar onderdelen) en `persoon` (de berichten waarvan de zin zegt dat die persoon het deed). Een filter knipt in de berichten die de lezer zonder filter krijgt, over hetzelfde venster van achthonderd gebeurtenissen, en toont nooit meer. Een bericht dat niet zegt door wie, is van niemand. Wie een besluit van een ander alleen vastlegde (een getekende pdf, een afwijzing van elders, advies of akkoord op een vacature), krijgt het niet op zijn naam; de zin zegt dan "vastgelegd door". Een opdracht die de lezer niet mag openen en een persoon die geen zin noemt, vinden niets; het antwoord is gelijk aan dat voor een id dat niet bestaat, nooit 403 of 404.

`GET /api/updates/filters` geeft de keuzes uit dezelfde berichten: de opdrachten waar een bericht over gaat en die de lezer mag openen, en de mensen die een zin noemt, met de naam uit de zin. Een keuze die elk bericht heeft, staat er niet. Alle velden zijn klasse A, zoals bij een taak: elk bericht is per gebeurtenis beslist. De lektests staan in `backend/tests/events/test_news_filters.py`; de veegtest loopt ook de keuzes na.

Het filter op persoon toont alles wat één collega deed, voor ieder die die berichten mag zien. Dat maakt het geschikt voor controle op gedrag of prestaties; voordat grip voor echt werk wordt gebruikt, is instemming van de ondernemingsraad nodig (artikel 27 lid 1 onder l van de Wet op de ondernemingsraden) en moet het onder de AVG noodzakelijk en in verhouding zijn. Zie [de ondernemingsraad](openstaand.md#de-ondernemingsraad) in wat op iemand wacht.

### Zoeken

`GET /api/search?q=`. Eerst zoeken, dan per treffer beslissen, en pas daarna afkappen op twintig per soort. Het antwoord heeft geen totaal en zegt dus niet hoeveel er verborgen blijft. `q` is twee tot honderd tekens; `%` en `_` zijn gewone tekens.

| Soort | Beslissing | Velden |
|---|---|---|
| Opdrachten | Klasse A van de opdracht | Naam, opdrachtgever, fase |
| Vacatures | De opengestelde vacature: wie geen relatie met de vacature heeft, vindt alleen een opengestelde | Functie |
| Mensen | Dezelfde beslissing als de lijst van mensen, zodat de link van een treffer werkt | Naam, uit de teamlijst |

Zoeken legt geen inzage vast: het antwoord bevat niets van D, E of F.

### De weergaven van Mensen

`GET /api/people/views` noemt de weergaven waarin de lezer iets heeft, in een vaste volgorde: de lijst voor wie minstens één persoon ziet, en het bord, Bezetting en Declarabiliteit als ze voor deze lezer niet leeg zijn. Declarabiliteit vraagt de cijfers van een ander. Het eigen cijfer staat op de eigen pagina; dat een teamlid op `/mensen/declarabiliteit` alleen zijn eigen rij ziet, is geen lek.

## Open

- Zonder vastgestelde mandaatregeling is een tekenbevoegdheid ja of nee per eenheid, zonder grens op het bedrag. Met een regeling volgt de grens uit de keten van de persoon (ADR 0065).
- De matrix geeft de moeder klasse C. Of bezetting met namen of alleen als aantallen naar de moeder gaat, is niet beslist.

## Nadere regels

**De eigenaar van de organisatie (ADR 0063, 0065).** Het recht HR geeft alleen de eigenaar (`grant_hr`); alle andere rechten geeft de beheerder (`manage_users`). De functie van het hoofd, en een functie die in het onderdeel van de instantie mandaat uit het besluit zelf heeft, legt alleen de eigenaar vast of beëindigt hij, nooit bij zichzelf (`record_function_title` met de functie als eigenschap van de persoon): HR en de beheerder krijgen 403. Kan de regeling vandaag niet worden uitgevoerd, dan telt elke functie zo. Zolang het platform het mandaat niet heeft ingericht, legt niemand een functie vast (reden `mandate_not_configured`). De eigenaar hoeft daarvoor het recht HR niet te hebben. Wie de eigenaar is, volgt uit de functie van het hoofd en hangt niet af van de engine. De eigenaar leest het rosterbeeld van elke persoon (reden `organisation:owner`) en kent HR toe op de pagina van die persoon. Het antwoord over een persoon zegt in `may_grant` welke rechten de lezer die persoon mag geven of afnemen, en het antwoord over de functies per functie in `may_end` of de lezer haar mag beëindigen; het scherm biedt alleen dat aan.

**Het platform richt in en stelt vast (ADR 0065).** De instellingen `mandate.regulations`, `mandate.organisation_part` en `mandate.head_function` wijzigt niemand via `PATCH /api/instance-settings`: `choose_mandate_regulation` weigert ieder, ook de beheerder (403). Andere instellingen in hetzelfde verzoek vragen zoals altijd `manage_users`. Het platform zet ze met `just mandaat-inrichten`; na een vaststelling kan niemand de regelingen leegmaken ("Na een vaststelling blijft er een mandaatregeling gekozen."). Een versie vaststellen kan in de applicatie niet (`adopt_mandate_regulation` weigert ieder, en er is geen route voor); het platform doet het met `just vaststellen`, zonder persoon (`adopted_by_id` leeg) en met een auditregel met de notitie `platform`. De eerste eigenaar zet het platform met `just eigenaar <e-mailadres> <functie>`; dat weigert als de functie niet die van het hoofd is of als er al een eigenaar is, ook als die functie pas later ingaat, en laat een auditregel met bron `bootstrap` na.

**De mandaatregeling lezen.** De regeling, haar versies, de vaststellingen en het proberen lezen alleen de eigenaar en de beheerder (`read_mandate_regulation`). `GET /api/instance-settings/mandate-regulation` geeft het besluit (`regulation_id`, `name`), de regelingen (`regulations`, `available`), `organisation_part`, `head_function`, de bronnen (`sources`: per link de regeling, de linktekst, de volledige naam en het adres; de bekendmaking, elke wijziging die de nieuwste versie verwerkt en de geconsolideerde tekst), de versies en de vaststellingen, en `in_force` (de versie waarvan de vaststelling vandaag geldt, of niets). `GET /api/instance-settings/mandate-regulation/versions/{valid_from}` geeft de artikelen, het mandaat per functie en de tekst van het regelingbestand (`source`, de bytes waarvan het bestandskenmerk de SHA-256 is). `POST /api/instance-settings/mandate-regulation/trials` rekent met de engine: met een functie (`function_title`) of met de ketens van een persoon (`person_id`, een van de twee), een bedrag (`amount_cents`), een soort verplichting (`kind`, `ict` of `overig`) en een versie. De dag volgt de vaststellingen: de versie die vandaag geldt rekent vandaag, een oudere versie op haar laatste dag (de dag voordat een latere vaststelling ingaat), een versie waarvan de vaststelling nog ingaat op die dag, en een versie zonder vaststelling op haar eerste dag als die nog komt, anders vandaag; regelingen ernaast, functies en ketens zijn die van die dag. Met een persoon vraagt het ook `read_person_mandate` op die persoon. Het antwoord zegt of het bedrag gedekt is, tot welk bedrag (`maximum_cents`, leeg is geen maximum in het besluit), volgens welk artikel, of er een tweede handtekening nodig is (`joint_required`, `co_signers`, `co_signer_functions`), de schakels (`chain`) en de receipt. Een proef legt niets vast en laat niets achter; kan de engine niet draaien, dan is het antwoord 503 en toont de server geen bedrag. Alles over de regeling is stamgegevens; de schakels van een keten horen bij het rosterbeeld, zoals hieronder.

**Ondermandaat geven en intrekken (ADR 0065).** `POST /api/people/{person_id}/sub-mandates` geeft de persoon een ondermandaat, met `giver_id`, `giver_function`, `receiver_function`, `organisation_part` (leeg is het onderdeel van de instantie), `maximum_cents` (leeg is zoveel als het besluit en de keten van de gever toestaan), `may_pass_on`, `effective_from`, `decision_reference` en eventueel `consent` (`function`, `on`, `reference`; bij een tijdelijk ondermandaat dat goedkeuring vraagt mogen `on` en `reference` leeg zijn, zie [goedkeuring](mandaten.md#goedkeuring) in mandaten). Het mag (`grant_sub_mandate`) voor de eigenaar, voor elke gever en ook met een ingangsdatum in het verleden (reden `organisation:owner`), en voor de gever zelf als een van zijn ketens vandaag toestaat dat hij doorgeeft (reden `mandate:giver`). Geeft de gever met een ingangsdatum voor vandaag, dan is het antwoord 422 (reden `backdated`); kan de engine niet zeggen of hij mag doorgeven, dan 503 (reden `mandate_unavailable`). Daarna controleert grip dat de ontvanger op de ingangsdatum de genoemde functie heeft en dat de nieuwe keten volgens het besluit mag; anders 422 met het artikel. Is er al een ondermandaat met dezelfde gever, ontvanger, functies en organisatieonderdeel dat niet is ingetrokken voor de nieuwe ingangsdatum, dan 409 ("Dit ondermandaat bestaat al."). `POST /api/sub-mandates/{id}/withdrawal` met `on` trekt een ondermandaat in (`withdraw_sub_mandate`): de gever (`mandate:giver`), wie boven hem in een van zijn ketens staat (`mandate:above_giver`) en de eigenaar (`organisation:owner`). `on` is vandaag of later en niet voor de ingangsdatum; een tweede keer intrekken geeft 409. Voor een onbekend id geldt eerst de strengste regel, zodat alleen wie elk ondermandaat mag intrekken ziet of een id bestaat. Na geven of intrekken komen de ketens van de ontvanger terug zoals de vrager ze mag zien, of een leeg antwoord als dat niet mag of de engine niet antwoordt; de wijziging is dan wel gedaan. Beide schrijven een feit in de kroniek (`ondermandaat_verleend`, `ondermandaat_ingetrokken`) en een auditregel.

**Een tijdelijk ondermandaat goedkeuren.** `POST /api/sub-mandates/{id}/approval` keurt een tijdelijk ondermandaat goed dat wacht, `POST /api/sub-mandates/{id}/refusal` met `reason` weigert het (`approve_sub_mandate`, alleen de leidinggevende van de gever, zie [goedkeuring van een tijdelijk ondermandaat](mandaten.md#goedkeuring)). Wacht het niet (meer), dan 409; een weigering zonder reden 422; kan de engine bij goedkeuren niet antwoorden, dan 503. Voor een onbekend id geldt eerst de regel, zoals bij intrekken. Beide schrijven een feit (`tijdelijk_ondermandaat_goedgekeurd`, `tijdelijk_ondermandaat_geweigerd`) zonder de reden, en een auditregel zonder de reden.

**Het mandaat van een persoon.** `GET /api/people/{person_id}/mandate` geeft de ketens van een persoon vandaag (`read_person_mandate`): voor de persoon zelf (`relation:self`), wie in een van zijn ketens staat (`mandate:in_chain`), zijn leidinggevende (`relation:line_manager`, ook als er nog geen keten is: zo kan die het eerste ondermandaat geven), de leidinggevende van de gever van een tijdelijk ondermandaat aan hem dat goedkeuring vraagt, zolang het loopt (`relation:sub_mandate_approver`), de eigenaar (`organisation:owner`) en de beheerder (`function:beheerder`). Elke keten heeft haar schakels, met `position`, `person_id`, `person_name`, `function_title`, `organisation_part`, `maximum_cents`, `may_pass_on`, `since`, `sub_mandate_id`, `may_withdraw` (of de lezer die schakel mag intrekken) en `approval` (`approved` bij een goedgekeurd tijdelijk ondermandaat, anders leeg), en het maximum van de keten. `outside_chains` noemt de ondermandaten van de persoon die niet zijn ingetrokken en waar vandaag geen keten doorheen loopt, met `sub_mandate_id`, `giver_name`, `giver_function`, `receiver_function`, `organisation_part`, `maximum_cents`, `effective_from`, `reason` (`upcoming` als het later ingaat, anders `broken`: de keten erboven houdt geen stand), `may_withdraw`, zoals bij een schakel beslist met `withdraw_sub_mandate`, `approval` (`awaiting`, `approved` of `refused`, leeg als geen goedkeuring nodig is), `refusal_reason` en `may_approve` (of de lezer het nu mag goedkeuren of weigeren). `may_grant` zegt of de lezer deze persoon zelf een ondermandaat mag geven, `may_choose_giver` of hij daarbij een andere gever mag noemen dan zichzelf: alleen de eigenaar. Kan de engine niet antwoorden, dan 503. Alle velden van een keten en van `outside_chains`, ook `maximum_cents`, horen bij het rosterbeeld (`STAFFING_ROSTER`, afgeleid van klasse C): een keten noemt personen met hun functie, en het maximum hoort bij de functie van een persoon, niet bij een opdracht. Daarom is het geen klasse B.

**De enige eigenaar vertrekt.** Zolang een actieve persoon de functie van het hoofd heeft, ook een die pas later ingaat, weigert `just eigenaar`. De eigenaar beëindigt de eigen functie niet. Vertrekt de enige eigenaar, dan maakt de beheerder die persoon inactief (Vertrekt of wordt inactief); een inactieve persoon telt niet als eigenaar. Daarna zet het platform de nieuwe eigenaar met `just eigenaar <e-mailadres> <functie>`.

**Kostprijs en marge (klasse E).** Deze gegevens hangen aan een persoon, niet aan een opdracht. Een eigenaar of manager ziet ze alleen van personen die in de getoonde periode een inzet hebben op de eigen opdracht.

**Inzet naar de moeder (klasse C).** De moederinstantie krijgt standaard aantallen: hoeveel mensen ingezet, beschikbaar en gezocht, per rol en per periode. Namen gaan alleen mee als de beheerder van de dochterinstantie dat aanzet.

**Kostenposten (klasse B).** Een kostenpost hoort niet bij een opdracht. De beheerder mag kostenposten aanmaken en wijzigen. Daarnaast wijzigt een kostenpost wie een opdracht beheert waarvan de begroting hem dekt; zolang nog niets hem dekt, is dat wie hem heeft aangemaakt. Een kostenpost die nog door niets wordt gedekt, zoekt een begroting: wie een opdracht beheert mag hem lezen en een eigen begrotingsregel laten dekken, en wijzigt verder niets. Zonder die regel kon een kostenpost van de beheerder door niemand worden gedekt: de beheerder wijzigt geen begroting, en geen manager wist dat de post bestond. Uitvoerder, de stand van een verwijzing, de factuurregels die bij de uitvoerder zijn opgehaald en "Gevraagd door" zijn ook klasse B: wie de kostenpost mag lezen, ziet ze (ADR 0052). Een uitvoerder kiezen kan wie een kostenpost mag aanmaken.

**Eigenaar en managers van een opdracht.** Wie eigenaar of manager is, wijzigt de eigenaar of een manager van die opdracht, en de beheerder op elke opdracht, want een eigenaar kan vertrokken zijn. Het is een eigen handeling: ze geeft de beheerder geen recht om de opdracht zelf te wijzigen. Een beheerder die zichzelf manager maakt, heeft daarna de rechten van een manager, en het auditlog vermeldt dat hij zichzelf heeft aangewezen. Een opdracht houdt altijd een eigenaar.

**Het dossier van een opdracht sluiten.** Wie eigenaar of manager is, sluit het dossier van een afgeronde, verantwoorde of geannuleerde opdracht en legt vast dat het open blijft (`close_dossier`). De beheerder kan dat op elke opdracht, want een eigenaar kan vertrokken zijn. Heropenen kan alleen de beheerder, op elke opdracht, en vraagt een reden (`reopen_dossier`), zoals het heropenen van een maand: eigenaar en managers maken het sluiten niet zelf ongedaan. Beide zijn een eigen handeling, zoals eigenaar en managers aanwijzen: de beheerder krijgt er geen recht door om de opdracht te wijzigen. Het antwoord over de opdracht draagt `permissions.close_dossier` en `permissions.reopen_dossier`. Een gesloten dossier weigert elke wijziging aan de opdracht, haar begroting, rollen, inzet, kostendekking, offertes, maanden en facturen, ook een bericht van een andere organisatie (ADR 0057). Het antwoord over de opdracht zet dan de rechten om te wijzigen uit (`edit_basic`, `edit_financial`, `edit_staffing`, `manage_roles`), en zo ook elk recht om te wijzigen dat een onderdeel van de opdracht krijgt: begroting, inzet, offerte en concept, goedkeuring, maanden, aanleveren, facturen en kostendekking. Alleen `may_manage` van de offertes blijft staan, want wie beheert downloadt er ook het bewijs mee; de offertekaart laat de handelingen weg zodra het dossier gesloten is. Drie dingen gaan wel door: het samenvoegen van twee rollen uit de catalogus herschrijft ook de regels van een gesloten dossier, het bewaren van het document van een oudere offerte bij het lezen, en een herstelfeit van de beheerder.

**Een tekst uit een moment halen.** Alleen de beheerder haalt een getypte tekst die er nooit in hoorde uit een moment van een opdracht (`restate_fact`, ADR 0057), op elke opdracht, ook met een gesloten dossier. Eigenaar en managers niet: het gaat om wat er over de zaak is vastgelegd, niet om het werk eraan. Het is een eigen handeling: de beheerder krijgt er geen recht door om de opdracht te wijzigen. De route vraagt eerst of de lezer de opdracht mag zien (anders 404) en dan deze handeling (anders 403). Welke teksten in een moment weg kunnen, staat alleen in de stand voor wie het mag (`removable_texts`); voor ieder ander is dat veld leeg.

**Een ontvangen offerte aanvaarden.** Heeft de instantie een mandaatregeling vastgesteld die vandaag geldt, dan beslist het mandaat (ADR 0063, 0065): een persoon aanvaardt een ontvangen offerte als de regeling zegt dat een van haar ketens `offerte_aanvaarden` dekt voor het totaal van de offerte. Een bedrag gelijk aan het maximum is gedekt, een cent erboven niet. De reden is `mandate:<regeling>@<geldig-vanaf>`, met het besluit en zijn versie. Het recht tekenbevoegde telt dan niet. Dekt geen keten het bedrag, of heeft de persoon geen keten, dan is de reden `mandate_insufficient`; zegt de regeling dat er een tweede handtekening nodig is, dan `mandate_joint_required`, want samen tekenen bestaat nog niet; kan de regeling niet worden uitgevoerd (de engine ontbreekt of antwoordt niet, of een bestand wijkt af van de vastgestelde hash), dan `mandate_unavailable`, nooit een toestemming. Een uitgenodigde ondertekenaar tekent in beide gevallen op de uitnodiging. Is er nooit een versie vastgesteld, dan beslist het recht tekenbevoegde zoals voorheen. Is er wel ooit een versie vastgesteld, maar geldt vandaag geen vastgestelde versie van het besluit (de vaststelling gaat later in, of een regeling waarnaar het verwijst is nooit vastgesteld), dan is de reden `mandate_unavailable` en beslist het recht tekenbevoegde niet meer. Wie een mandaat heeft dat enig bedrag dekt, leest een ontvangen offerte zoals een tekenbevoegde: dezelfde klassen, alleen de offertes van opdrachten waarvan deze instantie opdrachtgever is, om te aanvaarden of te zien waarom niet; een mandaat dat niet te controleren is, geeft geen inzage. Zegt het mandaat bij het vastleggen van het besluit geen ja meer, dan weigert het besluit (`mandate_insufficient`, `mandate_joint_required` of `mandate_unavailable`) en valt het niet terug op het recht. Afwijzen volgt dezelfde beslissing, en wie het akkoord mag geven, mag daarbij zeggen waar de factuur heen gaat. Het antwoord over een ontvangen offerte zegt in `accept_denied` waarom het akkoord niet mag en in `mandate_maximum_cents` tot welk bedrag het mandaat reikt. Beide zijn klasse B: met het maximum verraden ze hoe groot de offerte is. Een mandaat dat geen bedrag dekt, wordt niet genoemd.

**Geen akkoord zonder offerte bij de opdrachtgever.** Werkt de opdrachtnemer van een opdracht in een andere grip-instantie, dan zet niemand hier met de hand een stap die van de opdrachtnemer komt of uit het besluit over haar offerte volgt: offerte gemaakt, mondeling akkoord, akkoord, afgewezen, in uitvoering, afgerond en verantwoord. De eigenaar mag de opdracht wijzigen, maar `POST /api/assignments/{id}/transition` weigert die stappen met 409 (`NotByHandError`), en `allowed_transitions` in het antwoord over de opdracht biedt ze niet aan. Een offerte komt binnen via de federatie, en akkoord of afwijzen gaat via de ontvangen offerte, waar het mandaat of het recht tekenbevoegde beslist. Aangevraagd, terug naar concept en geannuleerd blijven stappen van de eigenaar. Een opdrachtnemer zonder grip-instantie, met de hand vastgelegd, en het werk als opdrachtnemer houden hun stappen. Een opdracht met een andere organisatie als opdrachtgever of opdrachtnemer is nooit intern, zodat de korte weg van een interne opdracht naar akkoord er niet omheen voert: aanmaken en wijzigen weigeren dat met 422. Vanaf de offerte (offerte gemaakt tot en met verantwoord) liggen opdrachtgever en opdrachtnemer vast: wijzigen weigert met 422, zodat een opdracht die met de hand akkoord kreeg niet achteraf bij een opdrachtnemer in een andere grip-instantie belandt. Het adres van een grip-instantie staat bij een organisatie zonder spaties en zonder `/` aan het eind, en hoort bij één organisatie.

**Wie Aanvragen en de taak van een ontvangen offerte krijgt.** Het antwoord op `/api/auth/status` zegt in `decides_received_quotes` of de lezer over ontvangen offertes beslist (`decide_received_quotes`): met een regeling een mandaat dat enig bedrag dekt, zonder regeling het recht tekenbevoegde. `reads_mandate_regulation` zegt of de lezer de mandaatregeling mag lezen (`read_mandate_regulation`); Beheer, Mandaatregeling staat alleen in de navigatie voor wie dat mag. Aanvragen staat in de balk voor een aanvrager en voor wie zo beslist. De taak "Beoordeel en teken de ontvangen offerte" is met een vastgestelde regeling van ieder wiens mandaat die offerte dekt, en anders van de tekenbevoegden. Wie de offerte leest, ziet die taak met haar notities, ook zonder de opdracht zelf te mogen lezen: wie een offerte mag lezen, mag ook de notities erbij lezen. Dekt geen mandaat haar, dan zegt de taak dat.

**Scheiding van taken.** Een stap waar een ander moet beslissen, blijft bij die ander. Wie een offerte maakte of om goedkeuring vroeg, keurt haar niet goed. Wie de offerte maakte, tekent er niet voor als opdrachtgever. De aanvrager van een vacature legt geen eigen advies of akkoord vast. De schrijver van een tekst is niet de enige beoordelaar. De server weigert de handeling zelf, welke rechten iemand ook heeft. Zie ADR 0048.

**Een stap overnemen.** Wie een zaak leidt en niet aan zet is, kan een stap van een ander overnemen. Dat geeft nooit een recht: het kan alleen wie de handeling van die stap zelf al mag doen, en nooit bij een stap uit de vorige regel. Het overnemen is zichtbaar op de taak en terug te draaien.

**Een datum is de dag van de instantie.** Of een recht vandaag geldt, of een tekenlink is verlopen, of een taak te laat is: het antwoord volgt de kalenderdag van de instantie, niet de UTC-dag (ADR 0046).

**Offerte uitgeven en maand afsluiten.** Dat doet alleen de eigenaar of manager van de opdracht, ook de beheerder niet. Een afgesloten maand heropenen kan alleen de beheerder.

**Gast-ondertekenaar zonder account.** Wie is uitgenodigd om een offerte te tekenen en geen persoon is in de instantie, krijgt na het inloggen een gastsessie. Dat gebeurt alleen als de identiteitsprovider het e-mailadres heeft bevestigd en er voor dat adres een uitnodiging openstaat die niet is verlopen. Een gastsessie bereikt alleen de tekenpagina's; elk ander deel van de API weigert haar.

**Niets te tellen.** Een lijst waarvan de lezer de inhoud niet mag zien ontbreekt in het antwoord, ook als ze leeg is. Een regel waarvan geen enkel veld overblijft wordt weggelaten. Zo verraadt een antwoord niet hoeveel schaalperiodes, offerteregels of kostenposten er zijn.

**Een tekst van een vacature beoordelen.** Wie gevraagd is een tekst te beoordelen, mag dat oordeel geven en opmerkingen plaatsen, en leest daarvoor de vacature zonder namen (de tekstversies horen daarbij). Het is een eigen handeling (`review_text`) en een relatie die uit de gegevens volgt: zolang de ronde loopt of is afgerond, niet meer als de schrijver haar terugneemt. Bewerken, vaststellen of een advies vastleggen volgt er niet uit. Zie [vacatureteksten](vacatureteksten.md).
