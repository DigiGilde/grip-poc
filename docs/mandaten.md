# Mandaten en RegelRecht

Wie een ontvangen offerte mag aanvaarden, volgt uit het echte mandaatbesluit van het ministerie en uit de keten van ondermandaat die daaronder is gegeven. Grip voert het besluit uit als regeling in het formaat van RegelRecht, met de engine van RegelRecht. Het besluit daarover staat in [ADR 0065](adr/0065-een-mandaat-volgt-uit-het-mandaatbesluit-en-de-keten.md), dat [ADR 0063](adr/0063-een-mandaat-volgt-uit-regeling-en-functie.md) op een punt herziet, en het ontwerp in de [spec](superpowers/specs/2026-11-29-mandaatbesluiten-en-keten-design.md). Hier staat hoe het werkt, waar het vandaan komt en waar je het ziet. De woorden staan uitgelegd in de [begrippen](domein.md#begrippen).

## Wat een mandaat is

Een minister mag niet alles zelf doen. Met een **mandaat** laat hij een ander besluiten in zijn naam (Awb, art. 10:1). Voor het sluiten van een overeenkomst, zoals het aanvaarden van een offerte, heet dat een **volmacht**, en voor een handeling die geen besluit en geen overeenkomst is een **machtiging**; voor beide gelden dezelfde regels (Awb, art. 10:12). Grip zegt kortweg mandaat.

Een ministerie legt zijn mandaten vast in een **mandaatbesluit**, gepubliceerd in de Staatscourant. Daarin staat:

- welke functie mandaat krijgt, nooit welke persoon: wie de functie heeft, heeft het mandaat;
- per **organisatieonderdeel** tot welk bedrag een functie een verplichting aangaat (het **maximum per verplichting**, inclusief btw);
- of wie mandaat heeft een deel mag doorgeven aan wie onder hem werkt (**ondermandaat**, Awb, art. 10:9), aan wie, en of dat verder mag;
- wanneer twee functies samen moeten tekenen (**gezamenlijke bevoegdheid**).

Van het besluit tot de persoon die tekent loopt zo een **keten**: de functie met mandaat uit het besluit, dan elk ondermandaat. Een schakel komt nooit boven het bedrag van de schakel erboven.

## Hoe grip het uitvoert

- **Het echte besluit is de regeling.** Het Mandaatbesluit BZK 2025 en het Besluit mandaat, volmacht en machtiging EZK 2026 staan als regeling in `regels/nl/` in de root van de repository, met de artikeltekst letterlijk. Uitvoerbaar is het financiële deel: het aangaan van verplichtingen en het doen van uitgaven, het ondermandaat en de gezamenlijke bevoegdheid. De rest van het besluit staat er als tekst (optie B).
- **Een instantie is een organisatieonderdeel.** Drie instellingen zeggen wat het besluit voor de instantie is: `mandate.regulations` (eerst het besluit, dan de regelingen waarnaar het verwijst), `mandate.organisation_part` (het onderdeel zoals het besluit het noemt, bijvoorbeeld ODI of BZK Kerndepartement en ABD; grip bewaart en toont de schrijfwijze van het platform en vergelijkt en vraagt in kleine letters) en `mandate.head_function` (de functie van het hoofd van dat onderdeel).
- **Het platform richt in en stelt vast.** Niemand in de instantie wijzigt die drie instellingen, ook de beheerder niet. Het platform zet ze, en het platform stelt elke versie van een regeling vast, met een datum en de SHA-256 van het bestand. Wijkt het bestand later af van de hash, dan rekent grip er niet mee. Later moet een persoon met het juiste mandaat vaststellen; dat staat in [wat op iemand wacht](openstaand.md).
- **De eigenaar van de organisatie** is wie vandaag de functie van het hoofd heeft. Die geeft het recht HR, en legt de functie van het hoofd en elke functie met mandaat uit het besluit vast. Andere functies legt HR vast. Zolang het platform niet heeft ingericht, legt niemand een functie vast.
- **Grip kent de feiten, de regeling de regels.** Wie welke functie heeft en wie wie ondermandaat gaf, legt grip vast. De engine krijgt een keten als functies, onderdelen en bedragen, nooit als namen, en zegt of de keten mag, tot welk bedrag ze reikt en of er een tweede handtekening nodig is.
- **Een keten per vraag.** Grip stelt de ketens van een persoon samen: van de persoon omhoog via elk ondermandaat dat vandaag geldt, tot een functie met mandaat uit het besluit in het onderdeel van de instantie. Elke schakel moet vandaag gelden: gever en ontvanger zijn actief en hebben de functie die het ondermandaat noemt, en het ondermandaat is ingegaan en niet ingetrokken. Heeft iemand meer ketens, dan vraagt grip de engine per keten en telt de beste. Alle schakels liggen in één instantie; wie hoger in de keten staat maar elders werkt, staat ook hier als persoon.
- **Fail closed.** Kan de engine niet draaien, antwoordt ze niet, wijkt een bestand af van zijn vaststelling of geldt er vandaag geen vastgestelde versie, dan heeft niemand mandaat. Grip valt dan niet terug op het recht tekenbevoegde. Wie de eigenaar is, hangt niet van de engine af: dat volgt uit de functie van het hoofd.

## Ondermandaat

Een ondermandaat is een feit in de kroniek: `ondermandaat_verleend` en `ondermandaat_ingetrokken`, met de rij in de tabel `sub_mandate`. Het feit noemt de gever en de functie waarop hij geeft, de ontvanger en zijn functie, het organisatieonderdeel, een eigen maximum als dat lager is dan wat het besluit en de gever toestaan (`maximum_cents`), of de ontvanger verder mag doorgeven, de ingangsdatum, en of er is ingestemd en door welke functie op welke dag. Het kenmerk van het schriftelijke besluit en van de instemming staan alleen in de rij, niet in het feit.

- **Gever en vastlegger zijn twee dingen.** De gever geeft het mandaat en is een schakel in de keten. Wie het in grip vastlegt, staat er apart bij: de gever zelf, of de eigenaar van de organisatie die een besluit op papier overneemt. De eigenaar wordt daarmee geen schakel.
- **Wie mag geven.** De gever, als een van zijn ketens vandaag toestaat dat hij doorgeeft, met ingang van vandaag of later. De eigenaar, voor elke gever, ook met een ingangsdatum in het verleden. De ontvanger moet op de ingangsdatum de functie hebben die het ondermandaat noemt, en de nieuwe keten moet volgens het besluit mogen; anders weigert grip met het artikel erbij.
- **Wie mag intrekken.** De gever, wie boven hem in een van zijn ketens staat, en de eigenaar. Intrekken gaat per vandaag of later, niet voor de ingangsdatum, en één keer.
- **Rechtstreeks ondergeschikt** volgt uit de leidinggevende in grip: de ontvanger is het als zijn leidinggevende de gever is.
- **De instemming** legt de gever vast zoals hij haar kreeg. De functie die instemde, zoals de directeur-generaal bij ODI, is vaak geen persoon in de instantie. Of de instemming nodig is, zegt de engine.

Een ondermandaat dat in de Staatscourant staat, zoals het ondermandaatbesluit van de DG Economie en Digitalisering, is zelf een regeling en geen feit in grip.

## Een ontvangen offerte aanvaarden

Heeft de instantie ooit een versie vastgesteld, dan beslist het mandaat over een ontvangen offerte, met de handeling `offerte_aanvaarden` en het totaal van de offerte als bedrag. Een persoon aanvaardt als een van zijn ketens het bedrag dekt. Een bedrag gelijk aan het maximum is gedekt, een cent erboven niet. Een offerte kent nog geen soort verplichting, dus grip vraagt als `overig`; zegt de engine toch dat er een tweede handtekening nodig is, dan weigert grip, omdat samen tekenen nog niet bestaat. De reden van een toestemming is `mandate:<regeling>@<geldig-vanaf>`, en het [bewijs](bewijs.md#een-besluit-op-een-mandaat) noemt de keten. De regels voor toegang staan in [toegang](toegang.md).

## Een inkoopfactuur goedkeuren

Een inkoopfactuur volgt dezelfde ketens, met handeling `uitgave_doen` en de soort van de factuur (`ict` of `overig`). Het besluit staat in [ADR 0067](adr/0067-een-inkoopfactuur-volgt-de-lijn-en-het-mandaat.md), het ontwerp in de [spec](superpowers/specs/2026-11-29-inkoopfacturen-design.md).

- **De prestatieverklaring** geeft de verantwoordelijke collega van de kostenpost. Daarna volgt het akkoord.
- **De goedkeurder** is de laagste in de lijn van de collega (`manager_id`, de collega zelf eerst) van wie een keten het bedrag dekt. Wie daaronder staat ziet de factuur, maar tekent niet (optie B uit ADR 0065). Wie hoger staat en dekt, mag ook akkoord geven. Dekt het mandaat van de collega het bedrag zelf, dan is zijn prestatieverklaring ook het akkoord.
- **Het bedrag** is het totaal van de factuur, inclusief btw, zoals in het besluit; het mandaat geldt per factuur. Grip controleert niet of een verplichting over meer facturen is verdeeld.
- **Geen akkoord.** Dekt niemand in de lijn het bedrag, dan blijft de factuur staan met de reden "boven het mandaat van de organisatie" en krijgt de administratie een taak. Vraagt het besluit een tweede handtekening, dan blijft ze staan tot samen tekenen bestaat. Kan de engine niet antwoorden, dan is er geen goedkeurder en zegt de taak dat.
- **Bewijs.** Het feit `inkoopfactuur_goedgekeurd` legt de keten vast zoals het bewijs van een aanvaarde offerte: de functies, de data, het kenmerk van elk ondermandaat en de regeling met haar versie. De grondslag is `line`, `temporary_sub_mandate`, `decree` of `absence`.
- **Overrulen.** Een goedkeurder strikt hoger in de lijn dan wie afkeurde, met dekkend mandaat, overrult de afkeuring met een verplichte argumentatie. De afkeurder krijgt een taak om het te lezen. Keurde een vervanger af, dan telt de plaats in de lijn van wie hij verving; die mag de afkeuring na zijn terugkeer ook terugnemen.
- **Functiescheiding in de lijn.** Wie de factuur opvoerde of betaald zette, slaat grip over als goedkeurder, als ontvanger van een tijdelijk ondermandaat en als vervanger volgens het besluit: de taak gaat naar de volgende.
- **Vervalt een ondermandaat** terwijl een factuur wacht, dan is de volgende in de lijn de goedkeurder; hij krijgt de taak en een taak om te lezen dat het mandaat van zijn voorganger is vervallen.

## Vervanging uit het besluit

Bij afwezigheid kiest grip wie de taak krijgt, in deze volgorde: de ontvanger van een geldig tijdelijk ondermandaat van de afwezige (bij meer, die met het laagste dekkende maximum, en de anderen mogen ook akkoord geven), dan de vervanger volgens het besluit, dan de volgende in de lijn.

Het besluit zegt wie vervangt. De regelingen hebben daarvoor twee uitvoer: `vervangende_functies` (per functie en organisatieonderdeel, op volgorde, met het artikel) en `vervangende_functies_in_besluit` (de titels die een besluit als vervanger noemt). De bronnen zijn het Mandaatbesluit BZK 2025 (BWBR0051453, art. 3.6, 4.7, 5.10, 6.7 en 7.10) en het Besluit mandaat, volmacht en machtiging EZK 2026 (BWBR0052019, art. 16). De engine rekent; grip zoekt de persoon, en doet dat strikt:

- een vervanger volgens het besluit is verbonden aan de afwezige: een directe medewerker, iemand met dezelfde leidinggevende of de leidinggevende van de afwezige. Is er niet precies één, dan is er geen vervanger;
- hij oefent de taken van de afwezige uit met diens ketens en bedrag, en het feit noemt dat hij vervangt, en volgens welk artikel;
- een vervanger geeft nooit ondermandaat, ook niet als het besluit (EZK art. 16 lid 1 en 2) het de plaatsvervangend SG zou toestaan;
- een titel die een besluit als vervanger noemt, legt alleen de eigenaar van de organisatie vast, omdat ze de bevoegdheid van de afwezige geeft;
- kan de engine niet antwoorden, dan is er geen vervanger.

Grip leest het besluit op deze punten smal. Ze liggen bij de opdrachtgever in [wat op iemand wacht](openstaand.md#de-opdrachtgever-van-grip):

1. BZK art. 5.10 heette in eerdere versies 5.9; de versie van 23 februari 2026 (Stcrt. 2026, 24207) heeft het als 5.10.
2. BZK art. 3.6, tweede zin (een directeur-generaal naar aanstelling) en EZK art. 16 lid 1 en 2, tweede zin (een directeur-generaal die de SG aanwijst): grip kan niet weten wie, dus alleen de eerste vervanger staat erin.
3. BZK art. 4.7 noemt de clusterdirecteur Mensen en Middelen of Bestuursondersteuning zonder voorkeur; grip volgt de volgorde van de tekst. Lid 1 tweede zin en lid 2 (andere regelingen) staan er niet in.
4. BZK art. 6.7 lid 4 en 7.10 lid 4 (een aangewezen functionaris bij een agentschap) staan er niet in.
5. BZK art. 7.10 geldt alleen voor de functie directeur, niet voor een clusterdirecteur, de directeur SSO-CN of de directeur RBL.
6. EZK art. 16 lid 3 ("hun plaatsvervanger") is gelezen als "plaatsvervangend" met de titel, per titel van artikel 1 onder d. Lid 4 geeft de directeur FEZ geen vervanger: zijn vervanger werkt bij KGG of hangt af van of de zaak de begroting raakt.
7. Een functie in de volgorde die niemand heeft, stopt het zoeken: grip ziet geen verschil tussen een lege functie en een houder die het niet kent. De leidinggevende van een directeur vervangt dus alleen als er een plaatsvervangend directeur is die ook afwezig is. Van meer houders van één functie gaat de langstzittende voor.
8. De verbinding met de afwezige: een directe medewerker, iemand met dezelfde leidinggevende, of de leidinggevende zelf (nodig voor de SG die een DG of AD vervangt, BZK art. 5.10 en 6.7, en de SG die de pSG vervangt, EZK art. 16 lid 2).
9. De vervanger uit de afwezigheid die zelf een dekkende keten heeft, mag akkoord geven in de lijn van de afwezige (grondslag `absence`), alleen als het mandaat van de afwezige zelf het bedrag dekt. De vervanger van een collega zonder dekkend mandaat verklaart de prestatie, maar geeft geen akkoord op die grond.
10. De verklaring bij een offerte noemt de afwezige met zijn id (`vervangt`), niet met zijn naam.

## Een tijdelijk ondermandaat

Wie zijn mandaat voor een afwezigheid wil verdelen, geeft een ondermandaat met een einddatum (`effective_until`): per collega een maximum, het organisatieonderdeel en de periode. Zo kan collega A tot € 25.000 akkoord geven en collega B tot het volle bedrag. Bij het vastleggen van de afwezigheid biedt het scherm dat aan, voor dezelfde periode. Het is het gewone ondermandaat uit stap 1: of de afwezige mag doorgeven zegt de engine, en de einddatum mag niet voor de ingangsdatum liggen. Na de periode geldt het niet meer en gaat het werk terug naar de afwezige.

### Goedkeuring

Een tijdelijk ondermandaat telt pas als de leidinggevende van de gever het in grip heeft goedgekeurd (opdrachtgever, 30 november 2026). Dat is beleid van de organisatie, geen eis van de besluiten.

- Of goedkeuring nodig is, legt grip vast bij het geven (`needs_approval`): ja als de gever een leidinggevende heeft. Een latere wijziging van de leidinggevende verandert het niet. Een gever zonder leidinggevende in grip, het hoofd van de organisatie, heeft geen goedkeuring nodig. Een gewoon ondermandaat zonder einddatum volgt alleen wat het besluit vraagt.
- Zolang de goedkeuring er niet is, telt het ondermandaat in geen keten: het dekt geen bedrag, en de ontvanger is geen ontvanger van een tijdelijk ondermandaat bij afwezigheid. Facturen en offertes gaan dan via de vervanging uit het besluit en de lijn. Een geweigerd ondermandaat telt nooit.
- De leidinggevende krijgt de taak "Keur het tijdelijke ondermandaat goed", met een link naar de pagina van de ontvanger. Hij keurt goed, of weigert met een reden. Bij goedkeuren toetst de engine de keten opnieuw; kan zij niet antwoorden, dan blijft het ondermandaat wachten. De ontvanger keurt nooit zelf goed. De gever kan het ondermandaat intrekken zolang het wacht; de taak vervalt dan.
- Goedkeuren en weigeren zijn feiten in de kroniek: `tijdelijk_ondermandaat_goedgekeurd` en `tijdelijk_ondermandaat_geweigerd`, met wie besliste. De reden van een weigering staat alleen in de rij. Het feit `ondermandaat_verleend` zegt sinds deze aanvulling of goedkeuring nodig is.
- De pagina van de ontvanger toont een wachtend ondermandaat onder "Nog niet of niet meer in een keten" met "Wacht op goedkeuring", een geweigerd met "Geweigerd" en de reden.

**De goedkeuring als instemming.** Vraagt het besluit instemming, dan kan de gever van een tijdelijk ondermandaat dat goedkeuring vraagt alleen de functie noemen die moet instemmen, zonder datum en kenmerk. De engine toetst de keten dan bij het geven met instemming; het ondermandaat telt pas na de goedkeuring.

- Heeft de leidinggevende die functie op de dag dat hij goedkeurt, dan is zijn goedkeuring de instemming: grip vult de datum van de instemming en een kenmerk dat de goedkeuring van dit ondermandaat in grip noemt. Het feit `tijdelijk_ondermandaat_goedgekeurd` noemt dan ook de functie en de datum van de instemming.
- Heeft hij die functie niet, dan toetst de engine de keten zonder instemming. Vraagt de keten geen instemming, dan gaat de goedkeuring door, zonder instemming. Vraagt ze die wel, dan weigert grip de goedkeuring met de functie van wie de instemming moet komen; de gever legt de instemming dan zelf vast bij een nieuw ondermandaat, of trekt dit in.
- Een ondermandaat zonder einddatum, of van een gever zonder leidinggevende, vraagt de instemming bij het geven, met datum en kenmerk, zoals voorheen.

Grip beslist niet zelf welke functie moet instemmen: dat noemt de gever. Of instemming nodig is, zegt de engine.

In het voorbeeld van DigiGilde is Arjan Agentschap het hoofd van de organisatie: zijn tijdelijke ondermandaten aan Lotte Leiding en Pim Planner hebben geen goedkeuring nodig. Dana Directie is de week na Arjans terugkeer afwezig en geeft Lotte voor die week een tijdelijk ondermandaat van € 20.000; ze noemt de directeur als functie die moet instemmen (BZK art. 7.8 lid 2). Het wacht op Arjan, haar leidinggevende, die in die week aanwezig is; als directeur is zijn goedkeuring ook de instemming.

## De bronnen

| Bron | Vindplaats | Wat grip ervan gebruikt |
|---|---|---|
| Algemene wet bestuursrecht, afdeling 10.1.1 | [BWBR0005537](https://wetten.overheid.nl/BWBR0005537), art. 10:1 tot en met 10:12 | De grondslag: mandaat (10:1), mandaat verlenen (10:3), ondermandaat (10:9), volmacht en machtiging (10:12) |
| Mandaatbesluit BZK 2025 | [BWBR0051453](https://wetten.overheid.nl/BWBR0051453); [Stcrt. 2025, 29696](https://zoek.officielebekendmakingen.nl/stcrt-2025-29696.html) | Hoofdstuk 3 tot en met 7 (wie mandaat heeft, ondermandaat, instemming, gezamenlijke bevoegdheid) en Bijlage 1 (de bedragen) |
| Wijziging van Bijlage 1 | [Stcrt. 2026, 8144](https://zoek.officielebekendmakingen.nl/stcrt-2026-8144.html), terugwerkend tot 1 juli 2025 | Bijlage 1 in de versie van 1 juli 2025 |
| Wijziging van het Mandaatbesluit BZK 2025 | [Stcrt. 2026, 24207](https://zoek.officielebekendmakingen.nl/stcrt-2026-24207.html), terugwerkend tot 23 februari 2026 | De vernummering in hoofdstuk 5 en Bijlage 1, in de versie van 23 februari 2026 |
| Besluit mandaat, volmacht en machtiging EZ 2025, sinds 2026 EZK 2026 | [BWBR0052019](https://wetten.overheid.nl/BWBR0052019); [Stcrt. 2025, 40897](https://zoek.officielebekendmakingen.nl/stcrt-2025-40897.html) | Art. 1 (wie hoofd van dienst is), 6 (hun mandaat), 13 tot en met 16 (ondermandaat en vervanging) |
| Wijzigingen van het EZ-besluit | [Stcrt. 2026, 11188](https://zoek.officielebekendmakingen.nl/stcrt-2026-11188.html) (de naam EZK 2026), [Stcrt. 2026, 24094](https://zoek.officielebekendmakingen.nl/stcrt-2026-24094.html), [Stcrt. 2026, 25183](https://zoek.officielebekendmakingen.nl/stcrt-2026-25183.html) | De versies van 2 februari, 23 februari en 8 juli 2026. 25183 wijzigt alleen de bijlage over de organisatie |
| Ondermandaatbesluit DG Economie en Digitalisering 2026 | [Stcrt. 2026, 35850](https://zoek.officielebekendmakingen.nl/stcrt-2026-35850.html) | De bedragen onder die DG: directeur € 2.000.000, lid van het MT van een directie € 100.000, hoofd stafbureau € 30.000 |
| Tijdelijk besluit mandaat, volmacht en machtiging digitale zaken EZK 2026 | [Stcrt. 2026, 24099](https://zoek.officielebekendmakingen.nl/stcrt-2026-24099.html) | Wie op 22 februari 2026 voor digitale zaken mandaat van BZK had, houdt dat als mandaat van de Minister van EZK (art. 1); grip leest het voor het DG Digitale Samenleving en Overheid |
| Regeling financieel beheer van het Rijk 2026, sinds 1 januari 2026 | [BWBR0051547](https://wetten.overheid.nl/BWBR0051547); [Stcrt. 2025, 32902](https://zoek.officielebekendmakingen.nl/stcrt-2025-32902.html), art. 5 lid 2 en 10 | Nog niets: de functiescheiding (5 lid 2) en de prestatieverklaring bij het betalen (10) zijn voor inkoopfacturen |
| RFC-042 van RegelRecht, "Bevoegdheid als resolvebare graaf" | [De RFC](https://github.com/NederlandseDigitaleDienst/regelrecht/blob/main/docs/src/content/rfcs/rfc-042.md) in de repository van RegelRecht, `docs/src/content/rfcs/rfc-042.md` | De begrippen: mandaat aan een functie, ondermandaat als keten, bevoegd, onbevoegd of onbepaald |

Elke regeling noemt haar vindplaats bovenaan (`url`, `bwb_id` of `stcrt_id`) en per artikel de url van het artikel. Het scherm toont de bronnen als links.

## Hoe een regeling is opgebouwd

RegelRecht heeft nog geen constructie voor mandaat. RFC-042 stelt er een voor (voorgesteld, niet gebouwd): een mandaatbesluit is zelf een regeling, mandaat gaat naar een functie en nooit naar een persoon, ondermandaat is een keten met de vlag `submandate_allowed`, en de uitkomst is bevoegd, onbevoegd of onbepaald. Grip neemt die begrippen over. Omdat schema v0.8.24 geen blok voor mandaat kent, staat het uitvoerbare deel in gewone artikelen:

- **Bijlage 1 als tabel.** Artikel `B1` heeft de rijen van de bijlage in `definitions`: organisatieonderdeel, functie en maximum in eurocent. Een rij die meer functies noemt ("Middenmanager, programmamanager, afdelingshoofd en bureauhoofd") wordt een rij per functie. Grip geeft functie en onderdeel in kleine letters en zonder spaties eromheen.
- **Mandaat uit het besluit zelf.** Per functie en onderdeel of het besluit zelf mandaat geeft (`mandaat_uit_besluit`), bij BZK uit art. 4.4, 5.7, 6.4 en 7.6, bij EZ uit art. 6.
- **Drie soorten maximum.** Een functie met mandaat uit het besluit en een rij in de bijlage heeft dat bedrag. Een functie met mandaat maar zonder rij, zoals de secretaris-generaal, heeft geen maximum in het besluit: alleen het budget begrenst haar, en dat kent grip niet. Het scherm zegt dan "Geen maximum in het besluit". Een functie zonder mandaat heeft 0.
- **De keten.** Het artikel over ondermandaat (BZK 7.7, EZ 14) krijgt de keten als parameter `keten`: per schakel `positie`, `functie`, `organisatieonderdeel`, `maximum_in_besluit`, `mag_verder_ondermandateren`, `rechtstreeks_ondergeschikt` en `instemming_vastgelegd`. Het geeft `keten_toegestaan`, `maximum_via_keten` (het laagste bedrag over de schakels) en `bedrag_binnen_mandaat`.
- **Gezamenlijke bevoegdheid.** Art. 3.3 lid 2 van het BZK-besluit: voor ICT boven € 10 miljoen heeft de secretaris-generaal volmacht samen met de plaatsvervangend secretaris-generaal of de betreffende DG. De engine krijgt `soort_verplichting` (`ict` of `overig`) en geeft `medeondertekening_vereist`, `aantal_medeondertekenaars` en `medeondertekenaar_functies`. Het EZ-besluit kent dit niet.
- **Grondslag.** Bovenaan staat `legal_basis` naar Awb 10:3, 10:9 en 10:12. Een blok `grip_mandaat` zet de lezing van het besluit in de woorden van RFC-042 (`mandans`, `mandatarissen`, `submandate_allowed`), met wat grip toevoegt. De engine leest dat blok niet; een test legt het naast de artikelen, zodat ze niet uiteenlopen.

Wat grip aan RFC-042 toevoegt, en wat een echt besluit nodig heeft:

| Toevoeging | Bij BZK | Bij EZ |
|---|---|---|
| Een maximum per verplichting, per functie en organisatieonderdeel | Bijlage 1 | Uit een gepubliceerd ondermandaatbesluit per hoofd van dienst |
| De lengte van de keten | Hoogstens drie schakels: het besluit, een ondermandaat, en een schakel verder als het eerste ondermandaat dat toestond, aan een rechtstreeks ondergeschikte (7.7 lid 3) | Hoogstens twee: het hoofd van dienst en een gepubliceerd ondermandaat; verder doorgeven staat het besluit niet toe (Awb 10:9) |
| Wie ondermandaat krijgt | Financieel ondermandaat alleen aan een functie uit Bijlage 1 (7.7 lid 5) | Een functie uit het ondermandaatbesluit van het hoofd van dienst |
| Instemming | Een eerste ondermandaat boven € 50.000 vraagt instemming van de functie boven de gever (4.6, 5.9, 6.6 en 7.8), niet onder de secretaris-generaal (3.5); een schakel verder onder een directeur of algemeen directeur altijd, van die directeur (6.6 lid 2, 7.8 lid 2) | Niet |
| Gezamenlijke bevoegdheid | De secretaris-generaal bij ICT boven € 10 miljoen (3.3 lid 2) | Niet |
| Nooit boven de gever | Het laagste bedrag over de keten | Idem |

De artikelnummers zijn die van de versie van 23 februari 2026; in de versie van 1 juli 2025 heeft hoofdstuk 5 andere nummers. Voor het DG Digitale Samenleving en Overheid gelden via het tijdelijke besluit de regels van BZK, dus daar kan een keten drie schakels hebben.

Zo verwijzen de regelingen naar elkaar: het EZ-besluit leest de bedragen van het ondermandaatbesluit van de DG Economie en Digitalisering, en voor het DG Digitale Samenleving en Overheid het tijdelijke besluit, dat op zijn beurt het Mandaatbesluit BZK 2025 leest (rij BZK Kerndepartement en ABD). Grip geeft de engine alleen de versies die volgens de vaststellingen op die dag gelden (in `extra_laws`), zodat de engine nooit een andere versie kiest.

### De bestanden

| Regeling | Laag | Versies | Scenario's |
|---|---|---|---|
| `mandaatbesluit_bzk_2025` | `ministeriele_regeling` | `2025-07-01`, `2026-02-23` | `maximum_per_functie`, `ondermandaat_keten`, `samen_met` |
| `besluit_mandaat_volmacht_machtiging_ezk` | `ministeriele_regeling` | `2025-08-01`, `2026-02-02`, `2026-02-23`, `2026-07-08` | `mandaat_uit_besluit`, `ondermandaat_keten`, `digitale_zaken`, `samen_met` |
| `ondermandaatbesluit_dg_economie_en_digitalisering_2026` | `beleidsregel` | `2025-08-01` | `maximumbedragen` |
| `tijdelijk_besluit_digitale_zaken_ezk_2026` | `beleidsregel` | `2026-02-23` | `digitale_zaken` |

Een versie staat in `regels/nl/<laag>/<regeling>/<geldig-vanaf>.yaml`, de scenario's in `regels/nl/<laag>/<regeling>/scenarios/<naam>.feature`. Dat is de indeling van RegelRecht, zodat hun testloper en hun editor de bestanden vinden. Een nieuwe versie van een besluit, door een wijziging in de Staatscourant, is een nieuw bestand en een nieuwe vaststelling. De twee besluiten zonder BWB-nummer staan in de laag `beleidsregel`, omdat het schema bij `ministeriele_regeling` een BWB-nummer vraagt.

## De engine en de scenario's

De engine is de `evaluate`-CLI van RegelRecht. Er is geen uitgave die het huidige schema leest, dus `backend/Dockerfile` bouwt haar uit de broncode, op de commit die `backend/regelrecht.toml` vastlegt (met de versie van de toolchain en van het schema). Een test houdt die twee gelijk. Lokaal bouw je haar met `just regelrecht`, of je wijst met `REGELRECHT_EVALUATE` naar een gebouwde.

De regelingen staan buiten de map `backend`, dus het backend-image heeft ze als tweede bouwbron nodig: `--build-context regels=./regels`. Compose, `just local-build` en de workflow geven die mee; in het image staan ze in `/app/regels` (`REGULATIONS_DIR`).

`just regels-scenarios` draait de scenario's met de testloper van RegelRecht, op dezelfde commit, met de bron uit `just regelrecht` of uit `REGELRECHT_SRC`. CI doet hetzelfde.

## Inrichten

Het platform richt een instantie in, buiten de applicatie, met drie opdrachten:

```
just mandaat-inrichten "<onderdeel>" "<functie-hoofd>" <regeling> [<regeling> ...]
just vaststellen <regeling> <geldig-vanaf> <ingangsdatum>
just eigenaar <e-mailadres> <functie-hoofd>
```

De eerste regeling is het besluit, de andere zijn regelingen waarnaar het verwijst. Een vaststelling gaat niet in voor de datum waarop de versie geldt. De voorbeelden doen dit zelf bij het laden van de voorbeeldgegevens. Hoe je het lokaal en op het platform doet, staat in [de lokale omgeving](lokaal.md#de-eerste-eigenaar) en [uitrol op ZAD](uitrol-zad.md).

## Het scherm

**Beheer, Mandaatregeling** (`/beheer/mandaatregeling`), voor de eigenaar van de organisatie en de beheerder:

- bovenaan het besluit, het organisatieonderdeel, de functie van het hoofd en sinds wanneer het geldt;
- de bronnen per regeling: de bekendmaking in de Staatscourant, elke wijziging die de nieuwste versie verwerkt (uit de lijst `amended_by` bovenin het bestand, die de engine niet leest) en de geconsolideerde tekst op wetten.overheid.nl;
- de versies, met het bestandskenmerk en "Vastgesteld door het platform"; een versie waarvan het bestand afwijkt, krijgt een waarschuwing;
- wat de regeling zegt, per artikel dichtgeklapt, en de machineleesbare regeling;
- het mandaat per functie: de functies die de bijlage voor het onderdeel noemt, met hun maximum, en de functies die mensen nu hebben;
- Proberen: kies een functie of een persoon, een soort verplichting, een bedrag en een versie. Met een functie rekent de proef met die functie als begin van een keten; alleen een functie met mandaat uit het besluit zelf krijgt dan een bedrag. Met een persoon rekent ze met de ketens van die persoon en toont ze de schakels. Een oudere versie rekent op haar laatste dag, de dag voordat een latere vaststelling inging, met de functies en ketens van die dag. Een nieuwer bestand dat nog niet is vastgesteld, verandert daar niets aan. De proef beslist niets en legt niets vast; onder Technische details staat de receipt.
- Agentschappen, als de instantie de eigenaar van een agentschap is ([ADR 0066](adr/0066-de-eigenaar-van-een-agentschap-leest-eigen-opdrachten-en-totalen.md)): per agentschap de continuïteitsfunctie en wie haar vandaag heeft, of "Niemand". Alleen de eigenaar van de organisatie wijzigt de functie, door de rij te openen; leeg maken mag.

**Persoon, onderdeel Mandaat**: de ketens van een persoon, van het besluit tot hem, met per schakel de persoon, de functie, tot welk bedrag en sinds wanneer. Wie mag, geeft hier een ondermandaat ("Ondermandaat geven") of trekt een schakel in ("Trek in"), in een paneel dat pas bij opslaan controleert. Alleen de eigenaar kiest daarbij de gever; ieder ander geeft zelf. Een ondermandaat dat later ingaat of waarvan de keten erboven niet meer bestaat, staat eronder in een eigen tabel ("Nog niet of niet meer in een keten"), ook met "Trek in". Hetzelfde ondermandaat twee keer geven weigert grip. Het onderdeel staat er alleen als er een keten of zo'n ondermandaat is, of als de lezer mag geven.

## De voorbeelden

Elke voorbeeldinstantie heeft een echt besluit, een organisatieonderdeel, een hoofd en een keten. De personen bootsen de echte functies na; hun namen zijn verzonnen ([personaboek](personas/README.md)). Kies in het accountmenu de eigenaar en ga naar Beheer, Mandaatregeling; onder Proberen kies je "Een persoon".

| Instantie | Besluit, onderdeel | Hoofd en eigenaar | Een keten om te proberen |
|---|---|---|---|
| DigiGilde voorbeeld | BZK, ODI (DigiGilde is een merk van ODI) | directeur: Arjan Agentschap, de directeur van ODI | Dana Directie, manager organisatie-eenheid, met ondermandaat van Arjan Agentschap: € 500.000 is gedekt, € 500.000,01 niet. Pim Planner (teamleider) en Lotte Leiding (afdelingshoofd) hebben een functie maar geen ondermandaat, dus geen mandaat |
| ODI voorbeeld | BZK, ODI | directeur: Arjan Agentschap | Dilara Digitaal (€ 500.000, met instemming van de DG, mag doorgeven) met daaronder Teun Team (teamleider, € 15.000); Bas Bedrijfsvoering (een eigen maximum van € 50.000, mag doorgeven) met daaronder Aafke Afdeling (afdelingshoofd, € 30.000) |
| Ministerie van BZK voorbeeld | BZK, BZK Kerndepartement en ABD | secretaris-generaal: Sanne Secretaris | Tess Teken, directeur (€ 2 miljoen), met daaronder Anouk Aanvraag, afdelingshoofd (€ 50.000). Gezamenlijke bevoegdheid: Sanne Secretaris, soort ICT, € 10.000.000,01 |
| MOZa voorbeeld | BZK, BZK Kerndepartement en ABD | secretaris-generaal: Dora Directie | Mila Programma, directeur (€ 2 miljoen), met daaronder Merel Mijlpaal, programmamanager (€ 50.000) |
| GDI voorbeeld | BZK, BZK Kerndepartement en ABD | secretaris-generaal: Gijs Generaal | Petra Programmering, directeur (€ 2 miljoen), met daaronder Stef Stelsel, programmamanager (€ 50.000) |
| Ministerie van EZK voorbeeld | EZK met het tijdelijke besluit, DG Digitale Samenleving en Overheid | directeur-generaal: Sabine Samenleving | Sabine Samenleving (€ 10 miljoen, uit het tijdelijke besluit), met daaronder Ruud Richting, directeur (€ 2 miljoen, met instemming van de SG). Sjoerd Staf is secretaris-generaal en heeft in dit onderdeel geen mandaat |
| NLDD voorbeeld | EZK met het tijdelijke besluit, DG Digitale Samenleving en Overheid | directeur-generaal: Nina Directie | Daphne Dienst, directeur (€ 2 miljoen, mag doorgeven), met daaronder Hanna Hoofd, afdelingshoofd (€ 50.000) |

Bij BZK staan ook Pieter Plaatsvervanger (plaatsvervangend secretaris-generaal, € 10 miljoen), Dorien Digitalisering (directeur-generaal, € 10 miljoen) en Vera Vastgoed. Zij is plaatsvervangend directeur-generaal; die functie staat niet in Bijlage 1, dus zij heeft geen financieel mandaat. De ondermandaten bij BZK gelden vanaf 1 juli 2025, die bij EZK en NLDD vanaf 23 februari 2026, de dag van het tijdelijke besluit.

## Wat nog niet kan

- **Samen tekenen** (stap 3): ook een inkoopfactuur die een tweede handtekening vraagt blijft staan met die reden. De engine rekent de gezamenlijke bevoegdheid uit, maar grip vraagt nog geen tweede handtekening. Een offerte die er een nodig heeft, weigert grip (`mandate_joint_required`). Te zien is het alleen in Proberen en in de scenario's.
- **Een offerte uitgeven binnen het mandaat** (stap 4).
- **De personele en overige bevoegdheden** uit het besluit, zoals mensen aannemen. Ze staan als tekst in de regeling (optie A, in [wat op iemand wacht](openstaand.md)).
- **Vaststellen door een persoon** met het juiste mandaat. Nu doet het platform dat.
- **Een overzicht van alle ondermandaten** van een instantie, en een keten over twee instanties heen.

## RegelRecht in de keten

- De editor van RegelRecht staat op `https://editor.regelrecht.rijks.app`, de documentatie op `https://docs.regelrecht.rijks.app`.
- De keuze (29 november 2026): de gehoste editor gebruiken, met een traject op de repository van grip, zodat een taalmodel regelingen kan schrijven en collega's ze nalezen en aanpassen. Het contact met het team van RegelRecht moet nog worden gelegd; tot dan bewerk je de bestanden in de repository.
- Een traject werkt op een GitHub-repository met een subpad. Voor grip is dat `regels`: daaronder staan de bestanden in de indeling die de editor verwacht, `nl/<laag>/<regeling>/<datum>.yaml`. Notities van een traject staan in `annotations/` in de root. Schrijven vraagt een token met schrijfrecht: een servicetoken van de beheerder van RegelRecht, of een persoonlijke koppeling met GitHub als hun omgeving die aanzet. De basisbranch moet bestaan. Dit komt uit hun code en is niet beproefd.
- Zelf een editor draaien is niet gebouwd. Een proef met het image `ghcr.io/minbzk/regelrecht-editor` (alleen amd64) liet zien dat de editor zonder aanmelding en zonder database start en een regeling uit een lokale bron toont; scenario's en bewerken kunnen alleen in een traject, en dat vraagt een aanmelding.

Open punten, ook wat we RegelRecht willen teruggeven, staan in [wat op iemand wacht](openstaand.md#de-makers-van-regelrecht-en-van-wallets).
