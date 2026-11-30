# Inkoopfacturen langs de keten: ontwerp

Stap 2 van vier. De richting staat in [ADR 0065](../../adr/0065-een-mandaat-volgt-uit-het-mandaatbesluit-en-de-keten.md); stap 1 staat in [het ontwerp van de mandaatbesluiten en de keten](2026-11-29-mandaatbesluiten-en-keten-design.md). Deze spec beschrijft wat stap 2 bouwt.

## Waarom

Een kostenpost in grip heeft nu alleen bedragen: wat werkelijk is uitgegeven en wat verwacht wordt. Een inkoopfactuur moet bij het Rijk eerst door twee handen: iemand verklaart dat geleverd is wat gefactureerd wordt (de prestatieverklaring), en iemand met mandaat voor het bedrag geeft akkoord. Pas dan wordt betaald. De opdrachtgever wil dat grip die stroom draagt, langs de keten van ondermandaat uit stap 1, met de kroniek als bewijs van wie wat deed. Grip keurt nooit zelf iets goed.

## Doelen

- De administratie voert een inkoopfactuur op op een kostenpost, met de pdf erbij.
- De collega die verantwoordelijk is voor de kostenpost krijgt automatisch de taak voor de prestatieverklaring.
- Daarna krijgt de laagste in de lijn boven die collega wiens mandaat het bedrag dekt de taak om akkoord te geven. Wie daartussen staat ziet de factuur, maar zijn akkoord is niet nodig (optie B uit ADR 0065).
- Dekt het mandaat van de collega zelf het bedrag, dan zijn prestatieverklaring en akkoord één handeling: één akkoord is genoeg.
- De goedkeurder mag eerder akkoord geven, zonder taak; de administratie kan zijn taak eerder aanvragen.
- Afkeuren vraagt een reden en een vervolgactie. Een goedkeurder kan een afkeuring van de collega overrulen, met een verplichte argumentatie in de kroniek; de collega krijgt daar bericht van.
- Na een correctie door de leverancier voert de administratie de factuur opnieuw op, en begint het proces opnieuw.
- Vervalt een ondermandaat terwijl een factuur wacht, dan krijgt de volgende in de lijn met dekkend mandaat de taak en een seintje.
- Een goedgekeurde factuur is het werkelijke bedrag van de kostenpost, of een deel van de optelsom als er meer facturen zijn (opdrachtgever, 29 november 2026). Prognose, uitputting en eindrapport rekenen ermee.
- De administratie zet een goedgekeurde factuur op betaald.
- Afwezigheid met een vervanger: in die periode gaan de taken van bedrijfsvoering, ook van HR, naar de vervanger. Een akkoord binnen een mandaat gaat naar wie een tijdelijk ondermandaat van de afwezige heeft, of naar de vervanger uit het besluit. Zo kan iemand zijn mandaat over twee collega's verdelen.

## Geen doel (latere stappen of later)

- Stap 3: gezamenlijke bevoegdheid in deze stroom. Vraagt het besluit een tweede handtekening (bij BZK: ICT boven € 10 miljoen bij de SG), dan blijft de factuur in stap 2 staan met die reden; niemand kan haar dan goedkeuren.
- Stap 4: een offerte uitgeven binnen het mandaat.
- Een koppeling met het boekhoudsysteem. Betaald zetten gaat met de hand.
- Facturen op een kostenpost die een andere organisatie uitvoert (ADR 0052, 0053): die komen daar binnen. Alleen eigen kostenposten.
- Een eigen pagina per factuur. Een factuur hoort bij een kostenpost en staat daar (opdrachtgever, 28 november 2026).

## Anti-doelen

- Grip keurt nooit automatisch goed, ook niet als een factuur precies past (opdrachtgever, 29 november 2026).
- Grip rekent geen mandaat en geen vervanging uit eigen code uit: wat het besluit zegt, komt uit de engine.
- Een keten die niet te controleren is, geeft geen akkoord (fail closed, zoals in stap 1).
- Een overrule gaat nooit stil: zonder argumentatie geen overrule, en de collega hoort ervan.
- Wie een factuur opvoert of betaald zet, geeft er geen prestatieverklaring of akkoord op (functiescheiding).

## Aanpak

Gekozen: **de factuur als reeks feiten in de kroniek**, met een leesmodel en taken die uit de feiten volgen, zoals bij een offerte. Overwogen en afgevallen:

- Een gewone tabel met een status en een auditregel: het overrulen en het akkoord moeten als bewijs in de kroniek staan (opdrachtgever), en dat kan een auditregel niet dragen.
- Een losse workflow-engine: grip leidt taken al af uit feiten (`grip.tasks`), met een controle op functiescheiding. Een tweede mechanisme voor taken is dubbel werk.

Voor de vervanger gekozen: **afwezigheid vastleggen, met een vervanger** (opdrachtgever, 29 november 2026). Afgevallen: iedereen hoger in de keten mag altijd akkoord geven en zegt erbij dat hij vervangt; dan krijgt niemand vanzelf een taak en blijft een factuur liggen.

Volgorde van bouwen: eerst de factuurstroom, dan afwezigheid en vervanging. Afwezigheid geldt ook voor andere taken van bedrijfsvoering, zoals het akkoord op een offerte en op een vacature.

## Bronnen

| Bron | Vindplaats | Wat grip ermee doet |
|---|---|---|
| Regeling financieel beheer van het Rijk 2026 | [BWBR0051547](https://wetten.overheid.nl/BWBR0051547); Stcrt. 2025, 32902, art. 5 lid 2 | Functiescheiding: wie opvoert of betaalt, keurt niet goed |
| idem | art. 10 | De prestatieverklaring, vóór betalen |
| Mandaatbesluit BZK 2025 | BWBR0051453, art. 3.6, 4.7, 5.9, 6.7, 7.10 | Vervanging van de SG, de pSG, een DG, een algemeen directeur en een directeur bij afwezigheid |
| Besluit mandaat, volmacht en machtiging EZK 2026 | BWBR0052019, art. 16 | Vervanging van de SG, de pSG, de hoofden van dienst en de directeur FEZ; lid 3 zonder de bevoegdheid om ondermandaat te geven |
| Awb | art. 10:1 tot en met 10:12 | Mandaat en ondermandaat (ongewijzigd uit stap 1) |

De handeling voor het mandaat is `uitgave_doen`: een factuur goedkeuren is een uitgave doen, en de regelingen uit stap 1 kennen die handeling al. De regelingen hoeven daarvoor niet te veranderen.

## De stroom

```
opgevoerd ──> wacht op prestatieverklaring ──> wacht op akkoord ──> goedgekeurd ──> betaald
                  │            │                     │
                  │            └─ (collega dekt zelf: één handeling) ─┘
                  └─ afgekeurd ──> vervolgactie
                        └─ overruled door een goedkeurder ──> goedgekeurd
```

1. **Opvoeren.** De administratie kiest een eigen kostenpost met een verantwoordelijke collega en legt vast: leverancier, factuurnummer, factuurdatum, bedrag in centen, soort verplichting (`ict` of `overig`, voor stap 3) en de pdf. Grip toont of de factuur past bij het begrote bedrag van de kostenpost; daar hangt geen beslissing aan.
2. **Prestatieverklaring.** De verantwoordelijke collega krijgt de taak. Hij verklaart dat geleverd is wat gefactureerd wordt, of keurt af.
3. **Akkoord.** Grip zoekt de goedkeurder (zie [De goedkeurder](#de-goedkeurder)). Die krijgt de taak zodra de prestatie verklaard is, of eerder als de administratie het vraagt. Hij geeft akkoord of keurt af.
4. **Eén akkoord.** Dekt het mandaat van de collega zelf het bedrag, dan is zijn prestatieverklaring ook het akkoord: één feit, één taak.
5. **Eerder akkoord.** Een goedkeurder mag akkoord geven voordat de prestatie verklaard is. De factuur is pas goedgekeurd als beide er zijn. Geeft de goedkeurder zelf ook de prestatieverklaring, dan is dat één handeling, zoals bij punt 4.
6. **Afkeuren.** Wie afkeurt, geeft een reden en kiest een vervolgactie:
   - een taak voor de administratie;
   - een taak voor een collega die hij kiest (bijvoorbeeld managementondersteuning);
   - "ik neem contact op met de leverancier": een taak voor hemzelf.
7. **Overrulen.** Een goedkeurder (iemand in de lijn boven de collega wiens mandaat het bedrag dekt) kan een afkeuring door de collega overrulen. De argumentatie is verplicht. Het overrulen geldt ook als zijn akkoord en, als dat nog ontbrak, als de prestatieverklaring; de factuur is dan goedgekeurd. De collega krijgt een taak om het overrulen te lezen.
8. **Correctie.** Stuurt de leverancier een gecorrigeerde factuur, dan voert de administratie die op als nieuwe factuur die de oude vervangt. Het proces begint opnieuw; de oude blijft met haar verloop zichtbaar.
9. **Betaald.** De administratie zet een goedgekeurde factuur op betaald, met de betaaldatum. Wie de factuur goedkeurde of de prestatie verklaarde, kan dat niet.
10. **Intrekken.** Een factuur die niet betaald gaat worden (de leverancier stuurt een creditnota, of de factuur was dubbel), trekt de administratie in, met een reden. Een ingetrokken factuur blijft met haar verloop zichtbaar.
11. **Afkeuring terugnemen.** Wie afkeurde, mag zijn afkeuring terugnemen zolang de factuur niet vervangen of ingetrokken is, bijvoorbeeld omdat de levering toch in orde bleek. De factuur staat dan weer waar ze voor de afkeuring stond.

Het bedrag is het totaal van de factuur, inclusief btw: de bedragen in de besluiten zijn inclusief btw (BZK art. 3.3 lid 2 zegt het met zoveel woorden). Het mandaat geldt per factuur. Grip controleert niet of een verplichting over meer facturen is verdeeld; de kostenpost toont wel het totaal.

## De factuur als werkelijk bedrag

- **Wanneer.** Zodra een factuur goedgekeurd is (ook door een overrule), is ze een werkelijk bedrag op de kostenpost. Niet pas bij betaling: de uitputting moet de verplichting tonen zodra die vaststaat.
- **Welke periode.** De maand van de factuurdatum.
- **Meer facturen.** Elke goedgekeurde factuur is een eigen werkelijke regel; het werkelijke bedrag van de kostenpost is hun optelsom, per periode en over de looptijd.
- **Hoe.** Het effect van het feit van goedkeuring schrijft een regel `invoice_line` met soort `actual`, het bedrag, de factuurdatum als periode en het factuurnummer als kenmerk, met een verwijzing naar de factuur. Zo rekenen prognose (R6), dekking, uitputting en eindrapport zonder wijziging door. Wordt een goedgekeurde factuur ingetrokken, dan verdwijnt haar regel met het feit van intrekken; een vervangen factuur was nooit goedgekeurd, of haar regel verdwijnt op dezelfde manier.
- **Met de hand.** Op een kostenpost met een verantwoordelijke collega voert niemand meer een werkelijk bedrag met de hand in; een verwacht bedrag wel. Een werkelijke regel die uit een factuur komt, is niet met de hand te wijzigen of te verwijderen. Bestaande handmatige regels blijven staan.

## De goedkeurder

- Grip loopt de lijn op vanaf de verantwoordelijke collega: de collega zelf, zijn leidinggevende, diens leidinggevende, tot het hoofd van de organisatie. De lijn is die van de personen (`manager_id`), zoals bij de lijnregel van ADR 0064.
- Per persoon vraagt grip de engine of een van zijn ketens (stap 1) het bedrag dekt, met handeling `uitgave_doen` en de soort van de factuur. De eerste die het dekt, is de goedkeurder. Wie daaronder staat ziet de factuur; zijn akkoord is niet nodig.
- Een persoon hoger in de lijn met dekkend mandaat mag ook akkoord geven of overrulen; de taak staat bij de laagste.
- De goedkeurder wordt bij het lezen afgeleid, niet opgeslagen. Vervalt een ondermandaat (ingetrokken, of de keten erboven houdt geen stand), dan is de volgende in de lijn de goedkeurder. Hij krijgt de taak en een seintje dat het mandaat van zijn voorganger voor deze factuur is vervallen.
- Dekt niemand in de lijn het bedrag, ook het hoofd niet, dan blijft de factuur staan met de reden "boven het mandaat van de organisatie", en krijgt de administratie een taak.
- Vraagt het besluit een tweede handtekening, dan blijft de factuur staan met die reden, tot stap 3.
- Kan de engine niet antwoorden, dan is er geen goedkeurder en zegt de taak dat (fail closed).
- Het akkoord legt de keten vast in het feit, zoals het bewijs van een aanvaarde offerte in stap 1: de functies, de data, het kenmerk van elk ondermandaat, en de regeling met haar versie.

## Afwezigheid en vervanging

Bij afwezigheid gaan twee soorten werk elk hun eigen weg: werk dat een mandaat vraagt, en de overige taken van bedrijfsvoering.

- **Vastleggen.** Iemand legt zijn afwezigheid vast met een begin, een eind en een vervanger. Zijn leidinggevende kan dat ook voor hem doen. Het is een feit in de kroniek, net als wijzigen of inkorten.
- **Welke taken meegaan.** Alleen taken van bedrijfsvoering en taken waarvoor mandaat nodig is (opdrachtgever, 29 november 2026):
  - de prestatieverklaring en het akkoord op een inkoopfactuur;
  - het akkoord op een ontvangen offerte;
  - HR: het advies en het akkoord op een vacature, zoals het akkoord op het openstellen, waar de afwezige voor genoemd staat;
  - de maandafsluiting, de facturatieperiode en een periodecorrectie.

  Andere taken, zoals een tekst nakijken of een rol bezetten, blijven bij de afwezige. Een taak die meegaat, gaat ook mee als hij er al lag, en noemt dat de vervanger vervangt.
- **Taken zonder mandaat.** De vervanger uit de afwezigheid mag ze doen in plaats van de afwezige: de prestatieverklaring, een beslissing op een vacature, de maandafsluiting. Het feit noemt dat hij vervangt. Voor de rest krijgt hij geen rechten.
- **Akkoord binnen een mandaat: het tijdelijke ondermandaat.** Wie zijn mandaat wil verdelen, geeft voor zijn afwezigheid een tijdelijk ondermandaat, met het instrument uit stap 1: per collega een maximum, een organisatieonderdeel en een periode, met het kenmerk van het besluit en de toestemming die het besluit vraagt (opdrachtgever, 29 november 2026). Zo kan collega A tot € 25.000 akkoord geven en collega B tot het volle bedrag. Bij het vastleggen van de afwezigheid biedt grip aan zo'n ondermandaat te geven voor dezelfde periode. Of de afwezige ondermandaat mag geven, zegt de engine, zoals in stap 1.
- **Wie de taak krijgt.** Is de goedkeurder afwezig, dan kiest grip in deze volgorde:
  1. een ontvanger van een geldig ondermandaat van de afwezige dat het bedrag dekt; dekken er meer, dan krijgt die met het laagste dekkende maximum de taak en mogen de anderen ook akkoord geven;
  2. de vervanger volgens het besluit (zie hieronder);
  3. de volgende in de lijn met dekkend mandaat.

  De vervanger uit de afwezigheid geeft akkoord als hij langs een van deze wegen mandaat heeft, of als zijn eigen keten het bedrag dekt. Anders ziet hij de taak met de reden dat hij geen mandaat heeft.
- **Volgorde in het besluit.** Die is streng: de leidinggevende van een directeur vervangt alleen als de directeur en de plaatsvervangend directeur allebei afwezig zijn (BZK art. 7.10 lid 3). Grip kiest de eerste in de volgorde van de engine die niet afwezig is. Een vervanger volgens het besluit oefent de taken van de afwezige volledig uit (art. 7.10 lid 1): hij geeft akkoord met de ketens en het bedrag van de afwezige. Het feit noemt dat hij vervangt en volgens welk artikel.
- **Vervanging in de regeling.** De artikelen over vervanging worden uitvoerbaar: een nieuwe uitvoer, bijvoorbeeld `vervangende_functies`, geeft per functie en organisatieonderdeel wie vervangt, op volgorde. Bijvoorbeeld bij BZK: directeur, dan plaatsvervangend directeur, dan de leidinggevende van de directeur (art. 7.10). "De leidinggevende" is geen functie maar een relatie; de engine zegt dat, grip zoekt de persoon. Elke regel krijgt scenario's. Een nieuwe versie van een regeling vraagt een nieuwe vaststelling, zoals in stap 1.
- **Geen ondermandaat door een vervanger.** Een vervanger geeft geen ondermandaat (EZK art. 16 lid 3). De afwezige geeft het tijdelijke ondermandaat zelf, voordat hij weggaat.
- **Bewijs.** Het akkoord van een ontvanger van een tijdelijk ondermandaat legt de keten vast zoals elk akkoord: met het kenmerk van dat ondermandaat.

## Kroniek en gegevens

- Nieuwe feiten. De namen zijn een voorstel, de bouwer mag ze verbeteren voordat ze bestaan, want daarna nooit meer:
  - `inkoopfactuur_opgevoerd`
  - `prestatie_verklaard`
  - `inkoopfactuur_goedgekeurd`
  - `inkoopfactuur_afgekeurd`
  - `afkeuring_overruled`
  - `akkoord_gevraagd`
  - `inkoopfactuur_vervangen`
  - `inkoopfactuur_betaald`
  - `inkoopfactuur_ingetrokken`
  - `afkeuring_teruggenomen`
  - `afwezigheid_vastgelegd`
  - `afwezigheid_gewijzigd`
- Een feit bevat geen naam, geen adres en geen getypte tekst die eenmalig wordt geschreven (`ROW_ONLY_COLUMNS`): de reden, de argumentatie, de naam van de leverancier en het factuurnummer staan alleen in de rij.
- Een leesmodel per factuur (status, bedragen, wie wat deed) en een tabel voor afwezigheid. De pdf in de bestaande documentopslag (`stored_document`).
- De regel `invoice_line` krijgt een verwijzing naar de factuur waar hij uit komt; leeg bij een regel die met de hand is ingevoerd.
- Een kostenpost krijgt een verantwoordelijke collega. Zonder die collega kan er geen factuur op. Wie de kostenpost mag wijzigen, zet of wijzigt de collega; de kostenpost is geen tabel van de kroniek, dus het is een kolom met een auditregel, zoals de rest van de kostenpost. Wijzigt de collega terwijl een factuur wacht, dan gaan de open taken mee, want ze worden bij het lezen afgeleid. De voorbeelddata geeft elke kostenpost een collega.
- Migraties vanaf 0057 (0055 is van PR #67, 0056 van stap 1).
- Geld in hele centen; de soort `ict` of `overig`.

## Toegang

Elke beslissing loopt via `decide`. Nieuwe acties, met wie ze mag:

| Actie | Wie |
|---|---|
| Factuur opvoeren, vervangen, akkoord vragen, betaald zetten | De functie administratie (nieuw, toegekend door de beheerder, zoals HR) |
| Prestatie verklaren | De verantwoordelijke collega, zijn vervanger uit een afwezigheid, of een goedkeurder |
| Akkoord geven, afkeuren | De goedkeurder, iemand hoger in de lijn met dekkend mandaat, de ontvanger van een dekkend tijdelijk ondermandaat van de afwezige goedkeurder, of de vervanger volgens het besluit |
| Overrulen | Als akkoord geven, alleen op een afkeuring door de collega |
| Factuur lezen | De administratie, de collega, iedereen in de lijn tot en met de goedkeurder, de eigenaar van de organisatie, de beheerder |
| Afwezigheid vastleggen | De persoon zelf, zijn leidinggevende |
| Advies of akkoord op een vacature, maandafsluiting | Naast wie het nu mag: de vervanger uit de afwezigheid van die persoon, in die periode |

Functiescheiding: wie opvoert of betaald zet, geeft geen prestatieverklaring en geen akkoord op dezelfde factuur. De bedragen van een factuur horen bij dezelfde gegevensklasse als de bedragen van een kostenpost; de bouwer controleert welke dat is. Elk nieuw veld krijgt een lektest op API-niveau.

## Schermen

Volgens `docs/ontwerp.md`; een scherm is pas af als het gemeten is in een zichtbaar browservenster.

- **Kostenpost:** een onderdeel "Facturen" met per factuur leverancier, nummer, datum, bedrag, of ze past bij de begroting, en de stand. Een factuur opent in een paneel met haar verloop: wie wat deed, met datum, reden en argumentatie. "Factuur opvoeren" is een `FormSheet` voor de administratie. De verantwoordelijke collega staat bij de kostenpost.
- **Taken:** de nieuwe taken staan in Taken en linken naar de factuur op haar kostenpost.
- **Persoon:** een onderdeel "Afwezigheid" met de periodes en de vervanger. Vastleggen gaat in een `FormSheet`.

## De voorbeelden

In DigiGilde voorbeeld en ODI voorbeeld, met persona's uit `docs/personas/`:

- een factuur die wacht op de prestatieverklaring;
- een factuur die wacht op het akkoord van een DT-lid;
- een factuur onder het mandaat van de collega zelf, met één akkoord;
- een afgekeurde factuur met een taak voor de leverancier;
- een overrule met argumentatie;
- een vervangen factuur;
- een betaalde factuur;
- een afwezigheid met een mandaat verdeeld over twee collega's met een tijdelijk ondermandaat;
- een vacature die wacht op het akkoord van een afwezige, bij zijn vervanger.

## Documentatie

- ADR 0067 met het besluit over deze stroom.
- `docs/mandaten.md` (stap 2 en vervanging), `docs/taken.md` (de nieuwe taken), `docs/toegang.md` (de nieuwe acties), `docs/kroniek.md` (de feiten).
- `docs/domein.md`, Begrippen: inkoopfactuur, prestatieverklaring, goedkeurder, overrulen, afwezigheid, vervanger.
- Bronverwijzingen naar de Staatscourant en het BWB, zoals in stap 1.

## Keuzes van de ontwerper (na te lopen door de opdrachtgever)

Na de controle door een bouwer erbij gekomen:

- Een afgekeurde factuur eindigt met vervangen of intrekken door de administratie; wie afkeurde mag zijn afkeuring terugnemen.
- Het bedrag is inclusief btw, het mandaat geldt per factuur, en grip controleert niet op een verdeelde verplichting.
- De volgorde van vervanging in het besluit is streng; een vervanger volgens het besluit geeft akkoord met het mandaat van de afwezige.
- De verantwoordelijke collega van een kostenpost is een kolom met een auditregel; wie de kostenpost mag wijzigen, zet hem.
- "Past bij de begroting" wordt een rekenregel in `grip.calc` met een rekenvoorbeeld in `docs/domein.md`: het werkelijke bedrag van de kostenpost plus deze factuur, tegen het begrote bedrag, over haar hele looptijd.

Na de antwoorden van de opdrachtgever op de laatste twee vragen:

- Een factuur telt als werkelijk bedrag vanaf het akkoord, niet vanaf de betaling, in de maand van de factuurdatum.
- Het werkelijke bedrag ontstaat als regel `invoice_line` met een verwijzing naar de factuur, zodat de rekenregels niet veranderen. Een werkelijk bedrag met de hand kan niet meer op een kostenpost met een verantwoordelijke collega.
- Naar de vervanger gaan alleen de taken van bedrijfsvoering (factuur, offerte, vacature, maandafsluiting, facturatieperiode, periodecorrectie); de rest blijft bij de afwezige.
- De vervanger uit de afwezigheid beslist taken zonder mandaat in plaats van de afwezige, ook het akkoord op een vacature.
- Een mandaat verdelen gaat met een tijdelijk ondermandaat uit stap 1 (opdrachtgever). Dekken er meer, dan krijgt die met het laagste dekkende maximum de taak. Daarna de vervanger uit het besluit, daarna de lijn.

Uit het eerste ontwerp:

1. Administratie wordt een functie in grip, zoals HR.
2. Een kostenpost krijgt een verantwoordelijke collega.
3. De lijn van de personen bepaalt de volgorde. Het mandaat komt uit de ketens van stap 1, met handeling `uitgave_doen`.
4. Eerder akkoord: de factuur is pas goedgekeurd met prestatieverklaring en akkoord. Een goedkeurder mag beide in één handeling geven.
5. Overrulen gaat alleen over een afkeuring door de collega. Een afkeuring door de goedkeurder overrult alleen iemand hoger in de lijn met dekkend mandaat, op dezelfde manier.
6. Een afwezigheid als eigen feit; een lopende taak van bedrijfsvoering gaat ook mee.
7. Vervanging in de regeling als nieuwe uitvoer van de engine, met een nieuwe versie en vaststelling.
8. Betaald zetten met de hand door de administratie.

## Aanvulling na de bouw (opdrachtgever, 30 november 2026)

**Een vacature bij afwezigheid.** Het akkoord op een vacature valt niet onder een mandaatregeling. Een vrij gekozen vervanger beslist daarom niet in plaats van de afwezige. De taak gaat wel naar hem, met de reden dat hij niet kan beslissen. Beslissen mag:

- de vervanger volgens het besluit, met dezelfde volgorde en dezelfde koppeling aan de afwezige als bij een factuur;
- iemand boven de afwezige in de lijn. De taak gaat in de periode van afwezigheid ook naar de leidinggevende van de afwezige.

Het akkoord op een vacature via een P&O-mandaat is een latere stap.

**Goedkeuring van een tijdelijk ondermandaat.** Een tijdelijk ondermandaat (met een einddatum) telt pas als de leidinggevende van de gever het in grip heeft goedgekeurd. Dit is beleid van de organisatie, geen eis van de besluiten.

- De leidinggevende krijgt een taak om goed te keuren of te weigeren; weigeren vraagt een reden.
- Beide zijn een feit in de kroniek, met wie en wanneer. De reden staat alleen in de rij.
- Zolang er geen goedkeuring is, telt het ondermandaat niet. Facturen en offertes gaan dan via de vervanging uit het besluit en de lijn.
- Heeft de leidinggevende de functie waarvan het besluit instemming vraagt, dan geldt zijn goedkeuring ook als die instemming.
- Een gever zonder leidinggevende in grip, het hoofd van de organisatie, heeft geen goedkeuring nodig.
- Een gewoon ondermandaat, zonder einddatum, volgt alleen wat het besluit vraagt.

## Wat de bouwer zelf beslist

- De precieze namen van feiten, tabellen en acties, voordat ze bestaan.
- Of een factuur een eigen soort zaak wordt in `grip.tasks` of onder de kostenpost valt.
- Hoe het seintje bij een vervallen ondermandaat eruitziet: een taak om te lezen, zoals bij het overrulen, ligt het meest voor de hand.
- De opbouw van de nieuwe uitvoer voor vervanging in de YAML.

## Te toetsen

- Een factuur van € 12.000 bij ODI op een kostenpost van een medewerker zonder mandaat: de taak voor de prestatieverklaring gaat naar hem, het akkoord naar de laagste in zijn lijn die € 12.000 dekt.
- Dekt de collega het bedrag zelf: één taak, één feit, goedgekeurd.
- Afkeuren zonder reden of zonder vervolgactie: geweigerd.
- Overrulen zonder argumentatie: geweigerd. Met argumentatie: goedgekeurd, en de collega heeft een taak.
- Het ondermandaat van de goedkeurder wordt ingetrokken terwijl de factuur wacht: de volgende in de lijn krijgt de taak en het seintje.
- De administratie zet een factuur betaald die ze zelf goedkeurde: geweigerd.
- ICT boven € 10 miljoen bij BZK: blijft staan met de reden "tweede handtekening nodig".
- De engine is niet bereikbaar: geen akkoord mogelijk, de taak zegt waarom.
- De directeur is afwezig met de plaatsvervangend directeur als vervanger: de vervanger geeft akkoord binnen het mandaat van de directeur. Met een vervanger die het besluit niet noemt en zonder eigen mandaat: geen akkoord, de taak gaat ook naar de volgende in de lijn.
- Een correctie: de nieuwe factuur vervangt de oude, beide staan bij de kostenpost.
- Twee goedgekeurde facturen van € 3.000 en € 4.500 in maart: de kostenpost heeft € 7.500 werkelijk in maart, en prognose en uitputting rekenen ermee. Een factuur die nog wacht, telt niet mee.
- Een goedgekeurde factuur wordt ingetrokken: haar werkelijke regel verdwijnt.
- Een werkelijk bedrag met de hand invoeren op een kostenpost met een verantwoordelijke collega: geweigerd. Een verwacht bedrag: toegestaan.
- Een afwezige directeur geeft collega A een tijdelijk ondermandaat tot € 25.000 en collega B tot zijn volle bedrag. Een factuur van € 12.000 gaat naar A, een van € 60.000 naar B. Na de periode gaan beide weer naar de directeur.
- De goedkeurder van een vacature is afwezig: zijn vervanger krijgt de taak en geeft akkoord; het feit noemt dat hij vervangt. Een tekst nakijken van de afwezige gaat niet naar de vervanger.
- Een tijdelijk ondermandaat van iemand wiens mandaat geen doorgeven toestaat: geweigerd, zoals in stap 1.
