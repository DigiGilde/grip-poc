# Wat op iemand wacht

Deze pagina verzamelt wat niet verder kan zonder een beslissing of een antwoord. Elk punt staat een keer, bij wie het kan beantwoorden, met een verwijzing naar de plek waar het is uitgewerkt. Wat technisch nog niet af is staat hier niet: dat staat in [plan](plan.md) en [rondgang door de interface](rondgang.md).

Stand: 9 oktober 2026, voor wat de herinrichting van de interface openliet 28 november 2026, en voor mandaten en inkoopfacturen 30 november 2026.

## De opdrachtgever van grip

Beslissingen over wat grip moet doen.

| Punt | De keuze | Waar |
|---|---|---|
| Gegevens in een geschreven onderdeel van een offerte | Een standaardtekst van de offerte die niemand aanpaste volgt de tariefjaren, het factuurritme en de afzender. Een onderdeel dat iemand herschreef houdt die waarden als gewone tekst vast en zegt niet dat ze verouderd zijn. Moet de offerte gegevens bij sleutel bewaren, zoals de vacaturetekst? | [Gegevens en open plekken](vacatureteksten.md#gegevens-en-open-plekken) in vacatureteksten |
| Tarieven en een getekende opdracht | Na het vaststellen van een tarievenkaart volgt de begroting van een opdracht met een getekende offerte de nieuwe tarieven; het verschil met de offerte wordt getoond. Klopt dat, of houdt een getekende opdracht haar prijs? | [Rondgang](rondgang.md), A612 |
| Maanden op volgorde | Een maand kan worden afgesloten terwijl een eerdere nog open is. Mag dat? | [Rondgang](rondgang.md), B611 |
| Dekking van een kostenpost | De keuzelijst biedt ook personeelsregels aan als dekking. Hoort een kostenpost alleen door een vast bedrag gedekt te worden? | [Rondgang](rondgang.md), A608 |
| Een begroting in de keten | De offerte van een opdrachtnemer is een subbegroting van een regel van de opdrachtgever. Grip verbindt een opdracht nog niet met een begrotingsregel, telt de uitputting niet op naar boven en ziet niet als de delen samen te groot worden. Wanneer komt dat? | [Een begroting in de keten](domein.md#een-begroting-in-de-keten) |
| Open rollen bij de eigenaar | Een rol invullen is nu ook de stap van de eigenaar of manager; haar teller en meldingen tellen open rollen op eigen opdrachten mee | [Werkstromen](werkstromen.md) |
| Het merk | Richting a (greep) of b (letter), of geen van de vier. Nu staat a erin, voorlopig | [Het merk van grip](merk.md), het vel in `docs/merk/richtingen.png` |
| Na het akkoord | De begroting kan na een getekende offerte nog worden gewijzigd; grip laat het verschil zien en blokkeert niets. Het voorstel is een aanvullende offerte op dezelfde opdracht, terwijl ze in uitvoering blijft. Dat is ontworpen, niet gebouwd | [Verlengen of groeien na akkoord](werkstromen.md#ontwerp-verlengen-of-groeien-na-akkoord) in werkstromen |
| Een nieuw factuuradres van een gast | Een opdrachtgever zonder eigen grip, die met een tekenlink tekende, kan het factuuradres daarna niet zelf wijzigen; de opdrachtmanager doet het met de hand. Een nieuwe link per mail kan dat oplossen. Niet gebouwd | ADR 0058 |
| Een bevestigingscode per mail bij het tekenen | Alleen nodig als SSO Rijk opnieuw aanmelden niet afdwingt en de juristen het tijdstip van belang vinden. Niet gebouwd | [Bewijs van een besluit](bewijs.md), [inloggen met SSO Rijk](sso-rijk.md) |
| Advies van iemand zonder account | Nu legt alleen een beheerder het advies vast van een adviseur die niet in grip zit; de aanvrager wacht. Mag de aanvrager het zelf vastleggen? Let op de scheiding van taken: de aanvrager legt dan vast wat een ander besloot, niet een eigen oordeel | [Taken](taken.md), ADR 0048 |
| Een of twee soorten opmaak | Een vacaturetekst kent cursief en opsommingen; een offerte ook vet en genummerde lijsten. Gelijktrekken kan | [Vacatureteksten](vacatureteksten.md), [de offerte als document](offerte-document.md) |
| Namen in een offerte | Grip weigert namen van medewerkers in een offerte. Een van de voorbeeldoffertes noemde ze wel, met een tarief per persoon. Blijft de regel? | ADR 0032 |
| Een heropende maand | Een maand die na het aanleveren is heropend wordt opnieuw volledig aangeleverd en vervangt het eerdere verzoek, ook als dat al gefactureerd was. Past dat, of moet het dan een verschil zijn? | ADR 0047, en de vraag aan de financiële administratie hieronder |
| De definitie van investeerruimte | Er staan twee voorlopige lezingen, in geld en in tijd | [Begrippen](domein.md#begrippen) in domein |
| Deeltijd | Iedereen telt als voltijds. Een factor per persoon ontbreekt | [Domein](domein.md) |
| Het menu | De inrichting met vijf plekken en een smalle wisselbalk is gekozen en gebouwd, met Taken er sinds ADR 0059 weer bij. De aannames erachter zijn niet bij gebruikers getoetst | [ADR 0055](adr/0055-vijf-plekken-en-een-rustig-geopend-ding.md), en [gebruikers](#gebruikers) hieronder |
| Een hoofd op Start | Een hoofd zonder rechten op personen of op het geld van alle opdrachten krijgt op Start geen bezetting en geen "Hoe staan we ervoor", en dus ook geen tegel die 0% zegt. Krijgt een hoofd de bezetting als totaal zonder namen, en de cijfers over alle opdrachten, of niet? | ADR 0055 |
| De blokken van Start | Welk blok iemand krijgt volgt uit rechten en relaties: een planner Planning, een eigenaar of manager Mijn opdrachten, een leidinggevende Mijn mensen, wie het geld van alle opdrachten leest Hoe staan we ervoor. "Binnenkort" is deze maand en de drie maanden erna, het venster van Bezetting: daarbinnen waarschuwt Je werkt aan voor inzet die stopt, en telt Planning wie leeg valt, ook wie nu al geen inzet heeft. Kloppen de blokken per lezer, en is vier maanden de goede grens? | [Start](ontwerp.md#start) in het ontwerp van de schermen |
| Vervullen zonder het recht om te wijzigen | De taak "Leg vast wie is aangenomen" is van de aanvrager, maar een aanvrager mag een vacature als zodanig niet wijzigen. Zonder dat recht staat de taak er zonder weg erheen en zonder rij Vervullen, tot iemand die het wel mag haar overneemt. Hoort de taak dan bij een ander, of mag de aanvrager de aanname vastleggen? | [Taken](taken.md), [toegang](toegang.md) |
| Twee zoekvelden | Op Opdrachten en Kosten staan twee zoekvelden: dat in de balk zoekt overal op naam, dat op de pagina filtert de lijst, en op Opdrachten ook de tellingen van de weergaven. Blijft dat zo, of krijgt het filter van de lijst een andere vorm? | [Navigatie](ontwerp.md#navigatie) in het ontwerp van de schermen |
| Lopende opdrachten | De lijst die eerst op de startpagina stond, toonde ook afgesloten opdrachten met een subtotaal, een subtotaal "Als alles doorgaat" voor het potentieel, en kon sorteren op aandacht of op naam. Op Lopende opdrachten onder Geld is dat bewust weggevallen: afgesloten opdrachten staan op Jaarverantwoording, het potentieel op Potentieel, en een keuze van de volgorde is er niet. Is dat genoeg? | ADR 0055 |
| Plan op het bord | Op de pagina van een persoon staat "Plan op het bord" alleen voor wie mag plannen. Een beheerder zonder dat recht en een leidinggevende missen zo de link naar de rij van die persoon op het bord. Hoort die link er voor hen ook? | ADR 0055 |
| Start zonder taken, en het nieuws op gezien | Heb je niets te doen, dan zegt Start "Niets te doen" en niet meer hoeveel taken op anderen wachten; dat staat op Taken. Start zet het nieuws ook niet meer op gezien: dat doet alleen Wat is er gebeurd. Moet Start een van beide weer doen? | ADR 0055, ADR 0059 |
| De uitleg bij Afsluiten en factureren | Staat de stap in de kop, dan valt de werkkaart weg, en daarmee haar uitleg: "Gepland was € X", en bij een naverrekening de eerdere factuur en de oorzaak. Hoort die uitleg in het paneel van de stap? | ADR 0055 |
| Twee signalen minder | Hoe staan we ervoor op Start heeft geen vlag "Boven de begroting", en Lopende opdrachten geen stand per rij, zoals "Akkoord". Beide staan nog op Omzet en op Opdrachten. Horen ze terug? | ADR 0055 |
| Begroting voor het akkoord | De csv gaat alleen over de hele looptijd, niet per jaar, en de melding "Je kunt deze begroting bekijken" staat er alleen voor het akkoord. Is dat genoeg? | ADR 0055 |
| Kleine verschillen met main | De lijst Vacatures noemt het type alleen als het niet Regulier is. De csv van de begroting heet `begroting-...` in plaats van `financieel-...`. Bewust zo laten? | ADR 0055 |
| De eigen knop van een onderdeel | Leidt de volgende stap naar een onderdeel met een adres dat iets opent, dan staat de stap in de kop en valt de eigen hoofdknop van het onderdeel weg, zoals "Nieuwe begrotingsregel" of "Nieuwe taak", in plaats van terug te stappen naar een gewone knop. Nu gebeurt dat alleen bij een maand op Afsluiten, dat geen eigen knop heeft; het sluimert. Moet de eigen knop dan als gewone knop blijven staan? | [Regels](ontwerp.md#regels) in het ontwerp van de schermen |
| Een begroting na afronden | Op een afgeronde opdracht is "Nieuwe begrotingsregel" nog de hoofdknop van Begroting: de server staat het wijzigen toe. Dat was al zo, maar het valt nu meer op in de kop. Mag een begroting na afronden nog wijzigen? | [Werkstromen](werkstromen.md) |
| Wijzigingen in Bouwmeester en Wies | De wijzigingen staan op lokale branches. Mogen ze worden voorgelegd? | [Wijzigingen buiten grip](plan.md#wijzigingen-buiten-grip) in het plan |
| Leesgebeurtenissen na het antwoord | Een inzage wordt nu vastgelegd voordat het antwoord vertrekt, achter hetzelfde slot als elke wijziging. Na het antwoord vastleggen laat een lezer nooit wachten, maar een inzage kan dan ontbreken als het proces op dat moment stopt. Blijft het zo? | [Snelheid op ware grootte](snelheid.md), [bewijs van een besluit](bewijs.md) |
| Een lege omschrijving van de organisatie | Het taalmodel krijgt "Over de organisatie" uit het gedeelde onderdeel "Hier kom je te werken" van de standaardteksten. Is dat leeg, dan krijgt het model niets en meldt geen scherm dat | [Vacatureteksten](vacatureteksten.md) |
| Het Grist-document | De import wacht op een download van het document | [Import uit Grist](import-grist.md) |
| Keuzes voor Wies | Of de privacyverklaring van Wies de uitwisseling met grip noemt, welk merk collega's uit grip krijgen, wie als actief telt, en hoe vaak er wordt gesynchroniseerd | [Koppeling met Wies](wies.md) |
| Bestaande interne opdrachten | Een interne opdracht krijgt nu taken ("Maak de begroting", "Start de opdracht"). Bestaande concepten tonen die vanaf de volgende beoordeling | [Werkstromen](werkstromen.md) |
| Een offerte van nul euro | Zodra een mandaatregeling geldt, kan niemand een ontvangen offerte van € 0 aanvaarden: het mandaat geldt dan als niet te controleren, en het scherm zegt dat het mandaat nu niet te controleren is. Dat misleidt. Hoe hoort zo'n offerte te lopen? | ADR 0063 |
| Functies als vrije tekst | HR typt de functie van een persoon. Alleen een functie die zo in het mandaatbesluit staat, op hoofdletters en spaties na, geeft een mandaat. De functies uit de regeling aanbieden is een latere verbetering | ADR 0063, 0065 |
| De rest van het mandaatbesluit (optie A) | Grip voert alleen het financiële deel van het besluit uit. De personele bevoegdheden, zoals mensen aannemen, en de overige bevoegdheden staan als tekst in de regeling. Moeten ze uitvoerbaar worden, bijvoorbeeld bij een vacature? | [ADR 0065](adr/0065-een-mandaat-volgt-uit-het-mandaatbesluit-en-de-keten.md), [mandaten en RegelRecht](mandaten.md) |
| Vaststellen door een persoon | Nu stelt het platform elke versie van een regeling vast, buiten de applicatie. Later hoort dat een persoon in de instantie te doen, met het juiste mandaat. Wie is dat, en volgens welk artikel? | ADR 0065 |
| De vrijstelling in art. 7.7 lid 5 | Financieel ondermandaat gaat alleen naar een functie uit Bijlage 1, behalve bij "een directeur die leiding geeft aan een agentschap". Of zo'n directeur daarmee ook aan een functie buiten de bijlage ondermandaat mag geven, is onduidelijk. Grip leest het niet als vrijstelling: ook bij ODI gaat financieel ondermandaat alleen naar een functie uit de bijlage. Klopt dat? | `mandaatbesluit_bzk_2025`, art. 7.7 |
| De eigen besluiten van het DG DSO | Het DG Digitale Samenleving en Overheid is er nu als kwartiermaker en wordt op 1 januari 2027 een volwaardig DG. Tot het als hoofd van dienst in het EZ-besluit staat en een eigen ondermandaatbesluit heeft, rekent grip voor EZK en NLDD met het tijdelijke besluit voor digitale zaken en de bedragen van BZK. Zodra die besluiten in de Staatscourant staan, worden ze nieuwe versies met een nieuwe vaststelling | [Mandaten en RegelRecht](mandaten.md), `tijdelijk_besluit_digitale_zaken_ezk_2026` |
| Lezingen van de besluiten | Waar de tekst ruimte laat, koos grip een lezing. Na te lopen: de directeur van de Dienst van de Huurcommissie heeft mandaat uit het besluit zelf (art. 7.6); de directeur SSO-CN heeft zijn bedrag zonder de beperking "voor zover het de salarisbetalingen betreft", die grip niet kan zien; een plaatsvervangend directeur-generaal staat niet in Bijlage 1 en heeft dus geen financieel mandaat; de secretaris-generaal en de plaatsvervangend secretaris-generaal van EZK hebben mandaat in het onderdeel algemene leiding en niet in dat van een hoofd van dienst; in het DG Digitale Samenleving en Overheid heeft alleen de DG mandaat uit het besluit, een directeur alleen via ondermandaat | De commentaarregels in de regelingen onder `regels/nl/` |
| Lezingen van de vervanging | Waar de besluiten over vervanging (BZK art. 3.6, 4.7, 5.10, 6.7 en 7.10, EZK art. 16) ruimte laten, koos grip een smalle lezing: een functie die niemand heeft stopt het zoeken, een vervanger volgens het besluit hoort bij de afwezige (een directe medewerker, dezelfde leidinggevende of de leidinggevende), een vervanger geeft nooit ondermandaat. Klopt dat? | [Vervanging uit het besluit](mandaten.md#vervanging-uit-het-besluit) in mandaten |
| De leidinggevende bepaalt de vervanger | De beheerder kan de leidinggevende (`manager_id`) van iedereen wijzigen, en die bepaalt nu wie volgens het besluit vervangt en wie de leidinggevende is. Moet een wijziging bij iemand met mandaat, of bij een titel die een besluit als vervanger noemt, door de eigenaar van de organisatie? | [Vervanging uit het besluit](mandaten.md#vervanging-uit-het-besluit) in mandaten |
| Wie een kostenpost leest | Naast de bestaande lezers leest de verantwoordelijke collega, de administratie (eigen kostenposten), de eigenaar van de organisatie (een kostenpost met een factuur) en iedereen in de lijn tot en met de goedkeurder van een factuur de hele kostenpost (klasse B) met haar factuurregels. Elke inkoopfactuur erop ziet alleen wie die factuur zelf mag lezen. De vervolgpersoon van een afkeuring leest zolang ze openstaat. Is dat ruim genoeg, of te ruim? | [Wie een factuur ziet](toegang.md#inkoopfacturen-en-afwezigheid) in toegang |
| Wat een vervanger leest | Tijdens een afwezigheid leest de vervanger de klassen A, B en C van de opdrachten waarvan de afwezige eigenaar of manager is (niet de tarieven), de vacature waarvoor de afwezige is genoemd, en de open facturen van de afwezige collega met hun kostenpost. De spec zegt "voor de rest geen rechten"; lezen is nodig om de taken bruikbaar te maken. Akkoord? | [Wie een factuur ziet](toegang.md#inkoopfacturen-en-afwezigheid) in toegang |
| Een factuurperiode door een vervanger | Een vervanger mag de factuur over een factuurperiode vastleggen voor een afwezige eigenaar of manager. In de spec staan als voorbeelden van taken zonder mandaat de prestatieverklaring, een beslissing op een vacature en de maandafsluiting; de facturatieperiode stond wel in de lijst van taken die meegaan. Akkoord? | [Taken bij afwezigheid](taken.md#taken-bij-afwezigheid) in taken |
| Een collega kiezen | Wie een afwezigheid vastlegt of een factuur afkeurt, ziet een lijst van alle actieve interne collega's (alleen de naam) om een vervanger of vervolgpersoon te kiezen. Aanvaardbaar? | [Taken bij afwezigheid](taken.md#taken-bij-afwezigheid) in taken |
| Vaststellen na de wijziging van de regelingen | De regelingen kregen een uitvoer voor vervanging, dus elke omgeving moet `just vaststellen` draaien. Tot de nieuwste versies zijn vastgesteld kan HR geen functietitel vastleggen (fail closed) en werkt vervanging uit het besluit niet | [Inrichten](mandaten.md#inrichten) in mandaten |
| Een lijst-inzage en de persoon zelf | Het bekijken van een lijst met mensen wordt als een gebeurtenis vastgelegd en is alleen voor de beheerder zichtbaar. Een persoon ziet het niet onder "wie las mijn gegevens" | [Gebeurtenissen](gebeurtenissen.md) |

## HR

| Punt | Vraag | Waar |
|---|---|---|
| Gerede en beoogde kandidaat | Wat is het verschil? Het aanvraagformulier legt het niet uit en verwijst naar HR. Grip behandelt de twee gelijk, op een vakje op het formulier na | [Vacatureteksten](vacatureteksten.md), ADR 0018 |
| Wie beoordeelt een vacaturetekst | Nu kiest de schrijver per tekst een of meer personen. Is er een vaste beoordelaar? | [Een tekst is werk](vacatureteksten.md#een-tekst-is-werk) in vacatureteksten |
| De afgeleide standaardteksten | Vier teksten zijn afgeleid en niet nagelezen: Frontend developer, Productmanager, Adviseur, Lab manager | [De rollen](vacatureteksten.md#de-rollen) in vacatureteksten |
| Keuzes in de teksten | Bedragen of alleen de schaal, de formulering van het contract, de toon, de naam van de eenheid | [Analyse van de voorbeelden](vacatureteksten.md#analyse-van-de-voorbeelden) in vacatureteksten |
| De sluitingsdatum | Een vacature heeft geen veld voor de datum tot wanneer reageren kan | [Vacatureteksten](vacatureteksten.md) |
| De volle werkweek | Een vacaturetekst rekent de uren uit met 36 uur per week, vast in de code. Moet dat een instelling zijn? | [Gegevens en open plekken](vacatureteksten.md#gegevens-en-open-plekken) in vacatureteksten |
| De motivatie | Een aanvraag vraagt nu een vastgestelde aanleiding en motivatie. Klopt dat met de procedure? | [Taken](taken.md) |

## De juristen

De zeven vragen staan uitgeschreven onderaan [bewijs van een besluit](bewijs.md). Kort:

1. Welk niveau van elektronische handtekening is nodig, binnen het Rijk en daarbuiten?
2. Hoe kwalificeert het bewijs dat grip maakt?
3. Volstaat de verklaring van de ondertekenaar dat hij bevoegd is?
4. Hoe lang mag het bewijs van de aanmelding worden bewaard?
5. Is een gekwalificeerde tijdstempel nodig?
6. Wat is de status van een offerte waarvan het bestand pas na het maken is vastgelegd?
7. Is een akkoord tussen twee onderdelen van de Staat een overeenkomst of een interne afspraak, en waar rust het mandaat dan op?

Daarnaast: grip bewaart het aanvraagformulier van een vacature met namen van collega's, en ruimt het op na een termijn die de instantie instelt. Die termijn staat op nul dagen (direct na het sluiten van de vacature), maar het opruimen gebeurt alleen als iemand de opdracht daarvoor draait; een vast ritme is er niet ([ADR 0018](adr/0018-vacatureformulier-en-vacaturetekst.md)). En: hoe lang blijven gebeurtenissen met persoonsgegevens bewaard ([bewaren en wissen](gebeurtenissen.md#bewaren-en-wissen) in gebeurtenissen).

## De ondernemingsraad

| Punt | Vraag | Waar |
|---|---|---|
| Het filter op persoon in Wat is er gebeurd | Met dat filter toont de tijdlijn alles wat één collega deed, aan ieder die die gebeurtenissen mag zien. Zo'n voorziening is geschikt voor controle op gedrag of prestaties, ook als dat het doel niet is. Daarvoor is instemming van de ondernemingsraad nodig (artikel 27 lid 1 onder l van de Wet op de ondernemingsraden), en onder de AVG moet het noodzakelijk en in verhouding zijn. In deze fase, waarin we ontdekken wat grip moet doen, staat het filter erin; voordat grip voor echt werk wordt gebruikt, wordt het afgestemd. Zonder instemming gaat het filter op persoon eruit; dat op opdracht heeft dit bezwaar niet | ADR 0059, [toegang](toegang.md) |

## De financiële administratie

De zes vragen staan in [ADR 0039](adr/0039-afsluiten-per-maand-aanleveren-per-periode.md). Kort:

1. Verrekenen onderdelen van het Rijk onderling met een factuur, of met een interne doorbelasting?
2. Welke gegevens heeft een factuurverzoek nodig?
3. In welk formaat wil een systeem de regels?
4. Mag de specificatie rollen noemen, of vraagt de opdrachtgever namen?
5. Aan wie en naar welk adres wordt aangeleverd?
6. Hoe komt het factuurnummer terug bij grip?

En een zevende, uit het werk daarna: als een maand na het aanleveren wordt heropend, is een nieuw volledig verzoek dat het eerdere vervangt dan werkbaar, ook als het eerdere al is gefactureerd? Zie [ADR 0047](adr/0047-een-naverrekening-is-een-opgeslagen-verschil-per-factuurperiode.md).

## Het platformteam

| Onderwerp | Wat nodig is | Waar |
|---|---|---|
| FSC | Staan de TLS-modus waarbij de pod het verkeer afhandelt, het koppelen van certificaten en het openzetten van poorten tussen projecten aan op productie? Een vaste hostnaam per component. De limiet op componenten en databases per project. Waar de directory van de groep draait. Of het register van de FSC-images is toegestaan | [Risico's en open punten](plan.md#risicos-en-open-punten) in plan |
| Aanmelden | Voor de eigen client van grip: de adressen waarnaar wordt teruggekeerd, de scopes, het kenmerk van SSO Rijk in het token, en of het verzoek om opnieuw aan te melden wordt doorgegeven. Voor de eerste proef: het geheim van de ontwikkelclient, dat de opdrachtgever zelf in `deploy/local/.env.sso` zet | [Inloggen met SSO Rijk](sso-rijk.md) |
| Mail | De dienst voor uitgaande mail voor het project. Is de verbinding versleuteld? Mag de afzendernaam die van de organisatie zijn? Komt er terugkoppeling als een bericht niet aankomt? Is het dagmaximum per project in te stellen? | [ADR 0031](adr/0031-tekenlink-per-mail.md), [mail](lokaal.md#mail) in de lokale omgeving |
| Meldingen | Een geheim voor de sleutel, een proces dat de wachtrij verstuurt, en uitgaand verkeer naar de meldingsdiensten van de browsermakers | [Wat het platform moet leveren](meldingen.md#wat-het-platform-moet-leveren) in meldingen |
| Taalmodel | De sleutel en de naam van het model bij VLAM. Welk model er achter zit is niet bevestigd | ADR 0018 |
| Processen | Een instantie draait een webproces, een proces voor verkeer van andere organisaties en een proces voor de wachtrijen. Kan het platform dat per instantie geven? | [Een instantie](lokaal.md#een-instantie) in de lokale omgeving |
| Duurzame adressen | Een vast domein per instantie en per corpus, dat een verhuizing overleeft | [Context uit het corpus](architectuur.md#context-uit-het-corpus) in de architectuur |

## De huisstijlcoördinator van het departement

Mag een product van het Rijk een eigen, ingetogen productmerk voeren naast de identiteit van de organisatie? De richtlijn zelf staat achter een login en is niet gelezen. Vast staat alleen dat het Rijkslogo, de huisstijl en het lettertype zijn voorbehouden aan het Rijk en wie in opdracht werkt. Zie [wat mag van de Rijkshuisstijl](merk.md#wat-mag-van-de-rijkshuisstijl) in het merk van grip.

Daarbij: een organisatie buiten de Rijksoverheid die grip draait, krijgt nu nog steeds het lettertype en de kleuren van het Rijk. Dat is niet opgelost.

## Het bouwteam

Wat de herinrichting van november 2026 liet staan, gemeten of gelezen bij de eindcontrole. Elk punt is technisch, maar het kost tijd of verandert een regel, dus het staat hier.

| Punt | Wat er is | Waar |
|---|---|---|
| Oudere verzoeken boven het budget | Op een database van ware grootte blijven drie oudere verzoeken boven 300 ms: `/api/reports/steering` 316 tot 538 ms op Geld, Lopende opdrachten, Omzet, Potentieel, Kosten en Factureren (12 meetpunten, het hoogste Factureren voor de beheerder); `/api/allocations/board` 565 ms op het bord voor een eigenaar, en 308 en 310 ms op Persoon; `/api/kpi` 798 tot 831 ms op Declarabiliteit, waar de pagina voor de beheerder daardoor boven 1000 ms komt. Eén keer boven 300 ms: `/api/vacancies/filled-roles`, `/api/vacancies` en `/api/reports/investment`. De oorzaak is niet nagezocht, en het aantal statements is niet gemeten | [Snelheid op ware grootte](snelheid.md) |
| Rekenwerk in de frontend dat al bestond | Het open bedrag per periode (aangeleverd min gefactureerd) wordt uitgerekend in `month-close/BillingSheets.tsx`, het vrije deel (100 min inzet) in `allocations/board/model.ts` en `reports/occupancy/model.ts`. Dat hoort in `calc`. De server zou per factuurperiode het open bedrag moeten meegeven, en per persoon en maand het vrije percentage | [Rekenen](../AGENTS.md#rekenen) in werken in deze repo |
| Pagina's zonder `Page kind` | `PersonPage`, `ClientAssignmentPage` en `RequestQuotePage` bouwen met `PageHeading` en `nldd-simple-section` in plaats van `Page`, terwijl [ontwerp van de schermen](ontwerp.md) ze een Stuk noemt. Of: ze uit die tabel halen | [Soorten scherm](ontwerp.md#soorten-scherm) in het ontwerp van de schermen |
| De hoofdknop op drie pagina's | Op `ClientPage`, `BillingPage` en `SecurityPage` staat de hoofdknop niet in de kop en niet in de balk. De regels van [werken in deze repo](../AGENTS.md) en [ontwerp van de schermen](ontwerp.md) zeggen niet hetzelfde over waar de hoofdknop hoort; zolang dat open staat is niet te zeggen of deze drie afwijken | [Regels](ontwerp.md#regels) in het ontwerp van de schermen |
| Het bord vult op breed zijn kader niet | De tabel is 1104 breed in een kader van 1168 (op 1280) en 1328 (op 1440): rechts blijft 63 en 223 px leeg. De breedte staat vast in `ui/timeline/timeline.css`. Team vult zijn kader wel. Bestond al op main | `ui/timeline/timeline.css` |
| Het groepslabel "Open rollen" op 390 | Het label staat links -199 px over een tabelbreedte van 1016: `position: sticky` werkt niet omdat de cel de hele rij beslaat. Bestond al op main | `ui/timeline/timeline.css` |

## De makers van het designsysteem

Voorstellen en fouten die uit het bouwen kwamen. Waar grip eromheen werkt, doet het dat op een plek. Alle punten zijn in 0.29.3 nagespeeld en op 28 november 2026 gemeld, behalve de twee hints van `nldd lint` (dat is advies van het designsysteem zelf) en de ruimte tussen de cellen van een rij, die later wordt gemeld. Eerder opgelost: in 0.23.0 de focus na een keuze in het menu Meer van een werkbalk, in 0.28.0 de tabstop van de tabbalk als de huidige plek verschuift.

| Voorstel | Waarom | Waar | Issue |
|---|---|---|---|
| Het huidige item van de menubalk blijft in beeld | `TabNav` is een `nldd-menu-bar`. Past de rij niet, dan zet de menubalk ook het item met `current` achter de overloopknop, en zie je niet meer waar je bent; de tabbalk houdt het huidige tabblad wel in de balk. Niet omzeild | `ui/layout/TabNav.tsx` | [#524](https://github.com/NederlandseDigitaleDienst/design-system/issues/524) |
| Een plek voor een getal en een eigen naam in een onderdeel van de tabbalk | Het aantal taken bij Start. Breed staat het in de tekst ("Start (10)"), smal als badge op de hoek van het icoon; een schermlezer hoort het daar alleen in de naam van de balk | ADR 0055 | [#525](https://github.com/NederlandseDigitaleDienst/design-system/issues/525) |
| De werkbalk meet opnieuw als de tekst van een tab verandert | Het aantal taken komt na de eerste meting binnen, en dan kapte de balk woorden af. Grip zet het label van het onderdeel daarom opnieuw als attribuut | ADR 0055 | [#515](https://github.com/NederlandseDigitaleDienst/design-system/issues/515) |
| De knop "Meer tabs" in de balk onderin toont zijn woord | In een balk met `size="lg"` tonen de plekken een icoon met hun woord, maar "Meer tabs" alleen een chevron; de knop kijkt naar `variant` op de balk, niet naar de vorm van de plekken. Met `variant="icon-and-text"` op de balk krijgt hij zijn woord. Niet omzeild | `layout/MainNavigation.tsx` | [#526](https://github.com/NederlandseDigitaleDienst/design-system/issues/526) |
| Enter in een combobox waarvan de opties net zijn bijgewerkt | `nldd-combo-box` markeert de eerste optie. Vervangt de pagina daarna de opties door wat de server vond, dan kiest Enter niets en wist het veld; pijl omlaag kiest de tweede. Grip ziet het bij het kiezen van een opdrachtgever | `features/organisations/OrganisationPicker.tsx` | [#516](https://github.com/NederlandseDigitaleDienst/design-system/issues/516) |
| Geen melding van Lit bij `collapse-anchor` | Elke `nldd-top-title-bar` met `collapse-anchor`, zoals in elk paneel van `FormSheet`, geeft bij het laden een waarschuwing in de console dat er na een update meteen een tweede komt. Geen gevolg gezien | `ui/layout/FormSheet.tsx` | [#522](https://github.com/NederlandseDigitaleDienst/design-system/issues/522) |
| `validity` op `nldd-date-field` | De eigenschap ontbreekt in 0.15.0 tot en met 0.29.3, al noemt de documentatie haar. Grip leest `ownValidity()` om een datum die niet bestaat te herkennen | `ui/layout/FormSheet.tsx` | [#517](https://github.com/NederlandseDigitaleDienst/design-system/issues/517) |
| Een eerste kolom die blijft staan als een tabel zijwaarts schuift | Op een telefoon schuift een werkblad zijwaarts en verdwijnt de naam van de rij uit beeld. Afsluiten toont op een smal scherm daarom alleen Periode, Stand en Bedrag | ADR 0055 | [#527](https://github.com/NederlandseDigitaleDienst/design-system/issues/527) |
| Keuzelijsten met drie opties | `nldd lint` geeft `dropdown-needs-six-options` vijf keer: twee op het bord (Per persoon, Iedereen), twee op Begroting en een op Afsluiten. Het designsysteem wil bij een paar opties een segmentbesturing of radioknoppen. Grip laat ze staan; niet nagezocht welke de twee op Begroting en de ene op Afsluiten zijn | `ui/layout/FilterSelect.tsx` | Niet gemeld |
| De schil van een pagina zonder sectie | `page-content-goes-in-section` komt op elke pagina, omdat de wrapper `div#inhoud` direct in `nldd-page` staat en de sectie bevat. Het is de schil, niet een pagina. Hint, geen fout; niet omzeild | `layout/AppShell.tsx` | Niet gemeld |
| De annotatie in de teksteditor zonder teller | Elke gemarkeerde plek krijgt een klein cijfer dat niet uit kan. Grip gebruikt de annotaties daarom niet meer en tekent open plekken en gegevens met een eigen uitbreiding op de editor | [Gegevens en open plekken](vacatureteksten.md#gegevens-en-open-plekken) in vacatureteksten | [#528](https://github.com/NederlandseDigitaleDienst/design-system/issues/528) |
| Een vast, niet te bewerken stukje in de teksteditor met een eigen sleutel | De editor kent dit alleen voor een vermelding van een persoon. Grip tekent een gegeven (`{schaal}`) zelf als waarde | [Gegevens en open plekken](vacatureteksten.md#gegevens-en-open-plekken) in vacatureteksten | [#529](https://github.com/NederlandseDigitaleDienst/design-system/issues/529) |
| `color` op `nldd-icon-cell` kleurt ook het icoon | Van 0.23.0 tot en met 0.29.3 tekent de cel het icoon uit `icon` in de tekstkleur, wat `color` ook zegt: de cel zet `color` maar niet `--context-content-color`, en `nldd-icon` leest sinds 0.23.0 alleen die. Een waarschuwing en het pijltje van een rij verloren zo hun kleur. Grip zet het icoon daarom zelf in de cel, met de kleur erop | `ui/Icon.tsx` | [#518](https://github.com/NederlandseDigitaleDienst/design-system/issues/518) |
| Een eigenschap die `undefined` wordt, haalt het attribuut weg | Laat React een eigenschap weg, dan zet het die op `undefined`, en veel componenten schrijven dan het attribuut `"undefined"`. Sinds 0.23.0 doet `icon` op `nldd-tab-bar-item` dat ook; met het icoon in het slot gaf dat op elke pagina `slot-attribute-no-effect`. Grip geeft Start in de balk onderin daarom een leeg icoon in plaats van geen | `layout/MainNavigation.tsx` | [#519](https://github.com/NederlandseDigitaleDienst/design-system/issues/519) |
| Een paneel dat opent vanuit een menu geeft de focus terug aan de knop van het menu | Sinds 0.24.0 knippert een gekozen item voordat het menu sluit, en `select` komt meteen. Een paneel of dialoog die bij `select` opent, onthoudt het item als plek voor de focus; als het sluit, is het menu dicht en valt de focus op de pagina. Het menu Meer van een werkbalk geeft de focus sinds 0.26.2 zelf terug; een menu onder een knop of icoonknop doet dat in 0.29.0 nog niet. Grip voert een keuze in zo'n menu daarom pas uit als het menu dicht is, ongeveer 0,3 s later | `components/nldd/events.ts` (`useMenuSelect`) | [#503](https://github.com/NederlandseDigitaleDienst/design-system/issues/503) |
| `only` op een balk van `nldd-bar-split-view` onder een naam zonder "on" vooraan | Sinds 0.28.0 staat wat in een paneel stond direct in de split view, met `above`, `below` of `only` op het element zelf. React schrijft op een gewoon element geen attribuut dat met "on" begint; het houdt het voor een event. Grip zet op de balk onderin daarom `below="sm"`, dat hetzelfde zegt | `layout/AppShell.tsx` | [#523](https://github.com/NederlandseDigitaleDienst/design-system/issues/523) |
| De plek van `nldd-status-bar` in een applicatie met `nldd-bar-split-view`, en `status-bar-goes-above-top-bar` ook voor een werkbalk in die split view | De documentatie en de controle noemen alleen `nldd-top-navigation-bar` en `nldd-top-title-bar`, en het patroon voor de opbouw van een pagina (`page-structure`) alleen de vorm van een website, in het slot `header` van `nldd-page`. Dat de balk in een applicatie als eerste kind van de split view een eigen slot krijgt, zoals `slot="status-bar"`, volgt alleen uit een voorbeeld in de beschrijving van `nldd-bar-split-view`. In 0.29.3 zoekt de controle in een dev-build nog alleen naar die twee titelbalken: een statusbalk onder een `nldd-toolbar` krijgt geen waarschuwing | `layout/AppShell.tsx` | [#530](https://github.com/NederlandseDigitaleDienst/design-system/issues/530) |
| Een lange `details` op `nldd-menu-item` laat de tekst ruimte | De tekst groeit vanaf nul (`flex: 1 1 0`), `details` begint op zijn volle breedte (`flex: 0 1 auto`) en breekt pas als de tekst geen breedte meer heeft. In 0.29.3 gemeten met een korte tekst en een functie van drie woorden als `details`: in een item van 300 px breed krijgt de tekst 0 px en staat ze letter voor letter onder elkaar; op 358 px krijgt ze 41 px. Grip zet de functie daarom achter de naam in `text`, dat gewoon afbreekt, en houdt `details` kort | `layout/ExampleMode.tsx` | [#520](https://github.com/NederlandseDigitaleDienst/design-system/issues/520) |
| De kopieerknop van `nldd-code-viewer` laat een lange eerste regel leesbaar | De knop staat vast op het kader en de ruimte die hij vrijhoudt, zit aan het eind van de regel; op 390 staat hij over de tekst van een lange eerste regel. Gezien in het ontwikkelportaal, op Lokale omgeving; niet omzeild | `ontwikkelportaal/src/lib/rehype-code-viewer.mjs` | [#521](https://github.com/NederlandseDigitaleDienst/design-system/issues/521) |
| Ruimte tussen de cellen van een rij in `nldd-list-item` | In 0.29.x staan twee cellen naast elkaar zonder ruimte, bijvoorbeeld een `nldd-cell` met een badge en daarna een rechts uitgelijnde `nldd-cell` met een bedrag. Er is geen cel voor een badge of een waarde aan het eind, en `nldd-cell` heeft geen attribuut voor ruimte. Het enige middel is een extra `nldd-spacer-cell` tussen elk paar. Voorstel: een standaardruimte tussen de cellen van een rij, of een cel voor een badge of waarde aan het eind. Grip zet een `nldd-spacer-cell size="8"` tussen label en bedrag (29 november 2026) | `ui/LinkRows.tsx` | Nog te melden |

## De makers van RegelRecht en van wallets

Punten uit het bouwen van mandaten (ADR 0063 en 0065) en het onderzoek ernaar. Ze zijn nog niet gemeld: de opdrachtgever van grip wil ze eerst hier verzamelen en later melden.

| Voorstel | Waarom | Waar | Issue |
|---|---|---|---|
| Een uitgave van de engine van RegelRecht die het huidige schema kent | Er is geen uitgave die schema v0.8.24 leest. Grip bouwt de `evaluate`-CLI daarom zelf uit de broncode, op een vaste commit, in een eigen stap van het image en in CI. Met een uitgave kan die stap weg | `backend/regelrecht.toml`, `backend/Dockerfile` | Niet gemeld |
| Een mandaat met een bedrag en een soort handeling in `yivi-businesswallet` | Het ontwerp van Privacy by Design kent ketens van mandaten, een periode en intrekken dat doorwerkt, maar geen bedrag, geen soort handeling, geen gezamenlijke bevoegdheid en geen bewijs dat een andere partij kan nalopen. Grip controleert het bedrag nu zelf, met de regeling en de functie; nodig zodra het mandaat met het akkoord meegaat naar een andere instantie | ADR 0063, [bouwstenen](bouwstenen.md) | Niet gemeld |
| Een veld voor een bedrag in de rulebooks van WE BUILD | Het schema voor de EU-volmacht heeft een reikwijdte uit een vaste lijst, doorgeven, geldigheid en status, maar geen bedrag en geen soort handeling. Een inkoopbevoegdheid tot een bedrag is daar een Power of Employee, met een betekenis die partijen vooraf afspreken. Grip zou bedrag en soort handeling in een eigen rulebook zetten, vastgelegd in het contract tussen instanties | [Bouwstenen](bouwstenen.md) | Niet gemeld |
| Een traject op de repository van grip in de editor van RegelRecht | Een taalmodel schrijft de regelingen en collega's lezen ze na en passen ze aan, in de gehoste editor. Nodig: contact met het team, een account en schrijfrecht op de repository. Het subpad is `regels`: daaronder staan de bestanden in de indeling van RegelRecht, `nl/<laag>/<regeling>/<datum>.yaml`, dus de editor vindt ze (uit hun code, niet beproefd) | [Mandaten en RegelRecht](mandaten.md#regelrecht-in-de-keten) | Niet gevraagd |
| Ons model van een mandaatbesluit als voorbeeld voor RFC-042 | RFC-042 ("Bevoegdheid als resolvebare graaf") is voorgesteld en niet gebouwd. Een echt besluit vraagt meer dan de RFC kent: een maximum per verplichting per functie en organisatieonderdeel, de lengte van de keten, instemming boven een bedrag, gezamenlijke bevoegdheid, en een ondermandaat dat nooit boven de gever uitkomt. Grip schreef dat in gewone artikelen van schema v0.8.24, met de lezing in de woorden van de RFC in een blok `grip_mandaat`. Dat kunnen we teruggeven als voorbeeld | [Hoe een regeling is opgebouwd](mandaten.md#hoe-een-regeling-is-opgebouwd) in mandaten en RegelRecht, `regels/nl/` | Niet gemeld |
| Een laag voor een mandaatbesluit | Het schema kent geen laag voor een mandaatbesluit (RFC-042 stelt `MANDAATBESLUIT` voor). Grip zet een besluit met een BWB-nummer in `MINISTERIELE_REGELING`, en een besluit zonder, zoals een gepubliceerd ondermandaatbesluit, in `BELEIDSREGEL`, omdat de eerste laag een BWB-nummer vraagt | `regels/nl/beleidsregel/` | Niet gemeld |
| Een trace uit `evaluate` | De CLI geeft een receipt maar geen trace: alleen de getraceerde ingangen van de engine vullen die, en de CLI heeft geen vlag ervoor. Grip kan daarom het artikel per uitkomst noemen, maar niet de redenering. Een vlag `--trace` zou volstaan | `backend/grip/integrations/regelrecht.py` | Niet gemeld |
| Een bijlage zonder artikelen in de harvester | De harvester leest alleen `<artikel>`-elementen. Een bijlage die alleen een tabel is, zoals Bijlage 1 met de bedragen van het Mandaatbesluit BZK, komt daardoor niet in hun corpus. Grip zet die bijlage in een artikel `B1`, naar de nummering die de harvester voor een artikel in een bijlage gebruikt | `mandaatbesluit_bzk_2025`, artikel `B1` | Niet gemeld |
| Het Mandaatbesluit BZK 2025 en het EZ-besluit in hun corpus | Het corpus van RegelRecht heeft als nieuwste het Mandaatbesluit BZK 2023, als tekst, zonder Bijlage 1 en met de laag `WET` waar de BWB een ministeriele regeling noemt. Het Mandaatbesluit BZK 2025 en het Besluit mandaat, volmacht en machtiging EZK 2026 ontbreken | [De bronnen](mandaten.md#de-bronnen) in mandaten en RegelRecht | Niet gemeld |
| Drie dingen in de engine die we tegenkwamen | Een parameter van een aanroep naar een andere regeling vindt parameters, definities en invoer, maar geen uitvoer van hetzelfde artikel ("Variable not found"); grip leest die uitvoer via een eigen invoer. `MIN` weigert een element dat leeg (`null`) is; grip filtert de lege bedragen eerst weg. De testloper voor scenario's laat een lege cel in een tabel weg, waarna de engine de kolom niet vindt; de scenario's schrijven daarom `null` | `tijdelijk_besluit_digitale_zaken_ezk_2026`, artikel 7.7 van `mandaatbesluit_bzk_2025`, de scenario's | Niet gemeld |

## Gebruikers

Niemand die het werk doet heeft grip gebruikt. De inrichting met vijf plekken rust op persona's die zijn verzonnen en op frequenties die zijn afgeleid uit het domein en de taken ([ADR 0055](adr/0055-vijf-plekken-en-een-rustig-geopend-ding.md)). Vragen voor drie tot vijf mensen per rol:

- Landt iemand vaker op een opdracht dan dat hij tussen haar onderdelen wisselt? Dat beslist of de wisselbalk nodig blijft.
- Welke pagina opent iemand als eerste, en zegt Start dan genoeg?
- Zoekt een planner het bord onder Mensen?
- Vinden eigenaren en wie het geld leest het geld over opdrachten heen onder Geld, nu het niet meer op Start staat? Mist iemand de tabel per opdracht op Start?
- Klopt de invoer van Begroting bij een mondeling akkoord, als er al werk loopt en er bedragen zijn?
- Vindt wie alleen het toetsenbord gebruikt de andere plekken met de pijlen? De balk heeft één tabstop.

En breder: is de zin op de landing van een opdracht ("Jij: ...", "Wacht op ...") genoeg om te weten wat je moet doen, zonder uitleg?

## Wat alleen in het echt te beproeven is

Dit is geen vraag aan iemand, maar het staat hier omdat het niets zegt over hoe goed het werkt tot het is gedaan.

| Wat | Waarom lokaal niet |
|---|---|
| Een aanmelding via SSO Rijk, en opnieuw aanmelden bij een besluit | Er is een geheim van het platform voor nodig |
| Een melding op een echte telefoon | Een browser zonder venster heeft geen meldingsdienst |
| Mail in een echte postbus, en wat spamfilters ermee doen | Lokaal vangt een mailvanger alles op |
| Een passkey op een echt apparaat, in Safari en Firefox | Beproefd met een nagebootste sleutel in een browser |
| Twee instanties van twee organisaties | Lokaal draaien beide op een machine |
| VLAM | Er is geen sleutel |
| Het echte corpus | Lokaal staat er een Bouwmeester met fictieve nodes |
