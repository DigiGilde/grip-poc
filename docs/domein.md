# Domein

Deze specificatie is overgenomen uit de [basisbeschrijving](basisbeschrijving.md) van het Grist-document dat grip vervangt, aangevuld met wat het plan voor federatie, tekenen en verrekening toevoegt. Alle opdrachtnamen, bedragen en tarieven in de voorbeelden zijn fictief.

## Wat Grist deed en waar het knelde

Het Grist-document plant en volgt opdrachten: de begroting per opdracht, wie erop werkt tegen welk tarief, externe kosten en welke begroting die dekt, en een declarabiliteits-KPI per persoon. De tabellen heten Opdracht, Begroting, Inzet, Team, Tarievenleaflet, Kosten, Factuur, Kostendekking en KPI per persoon. Het dashboard "Stand van zaken" toont per opdracht Begroot, Uitputting en Beschikbaar.

Vier knelpunten:

1. **Delen is alles of niets.** Alles staat in een document, terwijl opdrachteigenaren, teamleden en managers elk een ander beeld nodig hebben.
2. **Schaal is geen data.** De schaal van iemand staat in vrije tekst ("Schaal 11, maar rekent met 12"). Begrotingsregels verstoppen rol, FTE, schaal en startdatum in hun omschrijving ("Developer #2 (vanaf Q2, schaal 10/11)").
3. **Maar een jaar.** Er is een tarieventabel en opdrachten zijn per jaar geknipt ("Opdracht Alfa 2026"). Inzet die over 31 december loopt is niet te prijzen.
4. **De offerte is handwerk.** De begroting is de basis, maar de offerte ontstaat buiten de tool.

## Begrippen

UI-termen zijn Nederlands; code en schema gebruiken de Engelse naam.

| UI-term | Codenaam | Betekenis |
|---|---|---|
| Opdracht | `assignment` | De eenheid waarvoor een offerte wordt gemaakt |
| Begrotingsregel | `budget_line` | Een regel van de begroting van een opdracht: een rol (personeel) of een vaste post |
| Begroot | `budgeted` | Gepland bedrag |
| Gerealiseerd | `realised_total` | Wat werkelijk is besteed: de gerealiseerde inzet plus de gerealiseerde kosten. Bij kosten alleen het deel dat op gerealiseerde factuurregels rust ("€ 3.000 gerealiseerd, € 1.500 ingeschat"); dat is hetzelfde begrip |
| Gerealiseerde inzet | `realised` | Inzet van afgesloten maanden, tegen de vastgestelde inzet. Zo heet de inzet waar de kolommen optellen tot het verwacht totaal |
| Nog gepland | `planned` | Inzet van open maanden, tegen de geplande inzet. De pagina's onder Geld gebruiken hetzelfde woord |
| Kosten | `costs` | Externe kosten die een begrotingsregel dekt (R7), gesplitst in gerealiseerd en ingeschat |
| Verwacht totaal | `expected_total` | Gerealiseerde inzet plus nog gepland plus kosten: wat de regel naar verwachting kost als alles loopt zoals gepland. Dit is het bedrag dat R9 `used` noemt |
| Afwijking | `variance` | Begroot min verwacht totaal, in euro en als percentage van begroot. Positief is ruimte, negatief is een overschrijding |
| Uitputting | `realised_pct` | Gerealiseerd als deel van de begroting, als percentage: inzet en kosten samen. Op een totaalrij staat het bedrag eronder. Grist gebruikte het woord voor het vastgelegde bedrag; dat heet in grip verwacht totaal |
| Investeerruimte in geld (voorlopig) | `room` | Wat de organisatie in een jaar verdient boven wat zij moet verdienen: de verwachte omzet van externe opdrachten met akkoord (gerealiseerd plus nog gepland, ook op mondeling akkoord), min de som van de declarabiliteitstargets, min ongedekte kosten, min wat interne opdrachten volgens hun begroting gebruiken. Negatief is een tekort. Potentiële opdrachten tellen niet mee en staan er apart bij. De definitie is nog niet bevestigd; het scherm zegt daarom wat er geteld is |
| Investeerruimte in tijd (voorlopig) | `free capacity` | De capaciteit die deze maand en de drie maanden erna niet is ingepland, in FTE en gewaardeerd tegen het inzettarief van elke persoon in die maand. Iedereen telt als voltijds, tot er een deeltijdfactor per persoon is |
| Peildatum van de stand | `reference_month` | De laatst afgesloten maand van een opdracht. Tot en met die maand zijn bedragen werkelijk, daarna planning |
| Aangeleverd | `delivered` | De factuurgegevens van een factuurperiode zijn als factuurverzoek aan de financiële administratie gegeven: per mail met een link, of door de opdrachtmanager zelf. Het is geen factuur |
| Factuurperiode | `billing period` | De periode waarover wordt gefactureerd: een maand of een kalenderkwartaal, volgens de factuurafspraken van de opdracht. Zie ADR 0039 |
| Factuurafspraken | `billing_terms` | Het ritme van factureren, het factuuradres en het kenmerk van de opdrachtgever |
| Factuurinformatie | `billing_details` | Waar de factuur heen gaat: het factuuradres, een kenmerk en een contactpersoon. De opdrachtgever geeft het bij het akkoord en kan het met een eigen grip later wijzigen (ADR 0058) |
| Aanlevering | `billing_delivery` | Wat voor één factuurperiode aan de financiële administratie is gegeven, met het factuurverzoek als bewaard document |
| Factuurverzoek | `factuurverzoek` | Het document van een aanlevering: bedrag, factuuradres, afspraak en specificatie per maand |
| Nog aan te leveren | `to_deliver` | De vastgestelde inzet van afgesloten maanden, geprijsd, min wat is aangeleverd |
| Moment | `Gram`, type `chronolexogram.<feit>` | Eén vastgelegd feit op het pad naar een opdracht: wie stelde wat vast, wanneer. Zie [kroniek van een opdracht](kroniek.md) |
| Stand op ... | `fold`, `Ledger` | Hoe opdracht, begroting, offerte en verloop er op een moment voorstonden, afgeleid uit de feiten tot en met dat moment |
| Besluit | `decretogram` | Een feit waarin wie het vaststelt hier zelf besluit. Een besluit dat elders is genomen en hier alleen wordt vastgelegd (een pdf, een binnenkomend akkoord, een afwijzing die iemand voor een ander noteert) is er geen. De andere soorten (`executogram`, `lexogram`, `general`) krijgen geen merkteken op het scherm |
| Gefactureerd | `invoiced` | Er is een factuur verstuurd. Grip weet dat alleen doordat iemand het heeft vastgelegd; tot dan heet geen bedrag gefactureerd |
| Nog te factureren | `to_invoice` | Aangeleverd min gefactureerd: aangeleverd, en in grip nog geen factuur vastgelegd |
| Potentiële opdracht | `phase: potential` | Een opdracht zonder akkoord van de opdrachtgever, ook als haar laatste offerte is afgewezen. Haar bedragen tellen nooit mee in het lopende werk en staan apart, onder "Potentieel" of "Potentiële opdrachten"; inzet erop is onder voorbehoud. In de code heet dat `pipeline`; op het scherm staat dat woord niet |
| Potentieel | `pipeline` | De potentiële opdrachten samen: de weergave van Opdrachten met de potentiële opdrachten, en de pagina onder Geld met de offertes die op een akkoord wachten, elk over de hele looptijd van haar opdracht. Een offerte die deze instantie als opdrachtgever ontving, telt niet mee: dat is geld dat zij zou betalen, niet verdienen. De Engelse namen in API en code (`pipeline_cents`, `Commitment.PIPELINE`) blijven; op het scherm, in adressen en in de namen van componenten heet het Potentieel |
| Persoon, medewerker | `person` | Iemand die kan worden ingezet. Samen staan ze onder Mensen, de plek in de balk |
| Team | `staffing` | Wie op een opdracht werkt, en welke rollen nog open zijn: het onderdeel Team van een opdracht. Niet de plek met alle mensen; die heet Mensen |
| Inzetschaal | `billing_scale` | De schaal waartegen iemand wordt gedeclareerd |
| Categorie | `rate_category` | Tariefband A t/m E, elk voor twee schalen |
| Maandtarief | `monthly_rate` | Tarief per FTE per maand voor een categorie in een jaar |
| Tarievenkaart (in Grist: Tarievenleaflet) | `rate_card` | De tarieven en de indeling van schalen in categorieen die gelden van een datum tot een datum. Vaak een kalenderjaar, maar een kaart kan op elke dag ingaan |
| Inzet | `allocation` | Een persoon op een begrotingsregel, voor een periode, tegen een FTE-percentage |
| Kostenpost | `cost_item` | Externe kosten, bijvoorbeeld een hostingcontract |
| Factuurregel op een kostenpost | `invoice_line` | Een bedrag op een kostenpost, gerealiseerd of ingeschat. Dit is de inkoopkant |
| Ontvangen, verwacht | `actual`, `estimate` | Soort factuurregel: de factuur is binnen, of wordt nog verwacht. Op een kostenpost heet de som van de ontvangen facturen "Ontvangen" (bij een opdracht: Gerealiseerd) en de som van de verwachte "Nog verwacht" (bij een opdracht: Nog gepland). Begroot, Verwacht totaal en Afwijking heten hetzelfde als bij een opdracht; een afwijking van nul heet "Precies begroot" |
| Ongedekt | `uncovered` | Het deel van het verwacht totaal van een kostenpost dat geen begrotingsregel dekt |
| Kostendekking | `cost_coverage` | Welke begrotingsregel welk deel van een kostenpost dekt |
| Uitgevoerd door | `executor_organisation_id` | De organisatie die de uitgave van een kostenpost doet en de kostenpost heeft, bijvoorbeeld een leverancier die een zaal boekt. Alleen een organisatie waarmee grip gekoppeld is (ADR 0052) |
| Verwijzing | `cost_item` met `executor_organisation_id` | Een kostenpost die een andere organisatie heeft (ADR 0053). Bewaart de eigen URI, de uitvoerder en de eigen dekking; omschrijving, bedrag en factuurregels worden bij de uitvoerder opgehaald |
| Gevraagd door | `requester_organisation_id`, `reference_uri` | Bij de uitvoerder: de organisatie die om de kostenpost vroeg, en de URI van haar verwijzing |
| Wacht op, Geweigerd door, Niet aangekomen bij, Niet op te halen bij | `request_status`, `ReferenceState` | Wat een verwijzing nu is: het verzoek wacht, de uitvoerder weigerde het, het kwam niet aan, of de uitvoerder is nu niet te lezen |
| Berichten die niet aankomen, Berichten komen niet aan | `delivery_trouble` | Berichten aan een koppeling die drie keer op rij mislukten of definitief niet zijn afgeleverd, zolang ze niet zijn aangekomen en de beheerder ze niet opzij zette met "Niet meer versturen" (ADR 0061) |
| Onvolledig | `incomplete_by` | Een totaal waarin een verwijzing hoort die niet meetelt omdat ze niet is op te halen of nog wacht |
| Target KPI % declarabel | `billability_target` | Deel van iemands jaar dat declarabel moet zijn |
| Offerte | `quote` | Document dat uit de begroting van een opdracht wordt gemaakt. Na het maken wijzigt het niet meer |
| Offerte maken | `issue_quote` | De begroting vastleggen als offerte. In de code heet dat uitgeven (`issued`); voor de gebruiker is het maken |
| Kenmerk | `reference` | Het nummer waarmee mensen een offerte aanduiden, zoals "DG-2026-0007": voorvoegsel van de organisatie, jaar en een volgnummer per jaar dat nooit opnieuw wordt gebruikt. Het staat in de vastgelegde inhoud en valt dus onder het echtheidskenmerk. De URI blijft het kenmerk voor systemen |
| Uw kenmerk | `client_reference` | Het eigen kenmerk van de opdrachtgever, zoals een zaak- of ordernummer. Optioneel, bij het maken van de offerte |
| Echtheidskenmerk | `snapshot_hash` | Een code die uit de inhoud van een offerte is berekend (de hash). Dezelfde code staat in het akkoord, zodat vaststaat dat er voor precies deze offerte is getekend. Op scherm en document heet het echtheidskenmerk, nooit hash |
| Bestandskenmerk | `document_sha256` | Een code die uit het pdf-bestand van een offerte is berekend. Hiermee is na te gaan dat een pdf precies het vastgelegde bestand is |
| Bewijs | `decision_evidence` | Het bestand bij een besluit (akkoord, afwijzing, interne goedkeuring, terugsturen) waarmee buiten grip is na te gaan wie wat besloot over welk document. Zie [bewijs van een besluit](bewijs.md). Een besluit van voor het bewijs heet "zonder bewijspakket vastgelegd" |
| Tekenlink | `quote_invitation` | De link waarmee één uitgenodigde persoon een offerte opent en tekent. Werkt 30 dagen, is in te trekken en te verlengen |
| Akkoord | `quote_acceptance` | De vastlegging dat de opdrachtgever een offerte heeft aanvaard |
| Interne goedkeuring | `quote_approval` | De goedkeuring van een gemaakte offerte binnen de eigen organisatie, voordat ze wordt aangeboden. Per instantie in te stellen: nooit, altijd of vanaf een bedrag. Gaat over precies de bytes van die offerte en blijft intern |
| Terugsturen | `sent_back` | De goedkeurder keurt een offerte niet goed en zegt waarom. De offerte verandert niet; de maker maakt een nieuwe |
| Instelling van de instantie | `instance_setting` | Een regel van de organisatie die de beheerder wijzigt, zoals wanneer interne goedkeuring nodig is |
| Maandafsluiting | `month_close` | De vastgestelde werkelijke inzet van een maand. Het onderdeel van de opdracht waar dat gebeurt heet "Afsluiten en factureren", of "Afsluiten" op een interne opdracht en voor wie het geld van de opdracht niet leest |
| Naverrekening | `billing_correction` | Het verschil dat ontstaat als de prijs van een al aangeleverde maand verandert, bijvoorbeeld door een promotie met terugwerkende kracht. Het wordt per factuurperiode opgeslagen, met de oorzaak, en apart aangeleverd. Zie ADR 0047 |
| Factuurgegevens, aanlevering | `billing_export` | Wat per afgesloten maand naar de financiële administratie gaat. Een export is een aanlevering |
| Factuur | `outgoing_invoice` | De vastlegging dat een factuur aan de opdrachtgever is verstuurd, voor een of meer aanleveringen: nummer, datum, bedrag, wie het vastlegde en de bron (met de hand of het financiële systeem) |
| Inhuur | `hire` | Kostprijs en marge van een ingehuurde persoon |
| Stel vast | `settle`, status `active` | Een concept definitief maken: een tarievenkaart, een maand, een tekst. Op het scherm nooit "activeer" |
| Recht in grip | `function` | Wat iemand in grip mag bovenop de eigen relaties: beheerder, planner, lezer, aanvrager, tekenbevoegde, interne goedkeurder van offertes, HR. De code zegt functie, het scherm zegt recht |
| Functie | `function_title` | De functie van iemand in de organisatie of op een vacature: de functietitel. Niet het recht in grip |
| Functiegroep | `function_group` | De groep uit het Functiegebouw Rijk waar een functie onder valt |
| Mandaat | `mandate` | Het recht van een functie om in naam van de minister te besluiten of een verplichting aan te gaan, uit een mandaatbesluit (Awb, art. 10:1). In grip: wie een ontvangen offerte mag aanvaarden. Zie [mandaten en RegelRecht](mandaten.md) |
| Mandaatbesluit, mandaatregeling | `mandate.regulations` | Het besluit waarin een minister mandaat verleent, gepubliceerd in de Staatscourant. In grip een machine-uitvoerbare regeling; het scherm onder Beheer heet Mandaatregeling |
| Ondermandaat | `sub_mandate`, feiten `ondermandaat_verleend` en `ondermandaat_ingetrokken` | Mandaat dat wie mandaat heeft doorgeeft aan wie onder hem werkt, als de mandaatgever dat toestaat (Awb, art. 10:9) |
| Volmacht | geen eigen codenaam | Mandaat voor een privaatrechtelijke handeling, zoals een overeenkomst sluiten (Awb, art. 10:12; BW, art. 3:60). Grip zegt mandaat |
| Machtiging | geen eigen codenaam | Mandaat voor een handeling die geen besluit en geen privaatrechtelijke handeling is (Awb, art. 10:12). Grip zegt mandaat |
| Mandaatgever, gever | `giver_id`, `giver_function` | Wie het mandaat of het ondermandaat geeft, op een functie. Bij een ondermandaat een schakel in de keten; wie het in grip vastlegde (`recorded_by_id`) staat er apart bij |
| Gemandateerde, ontvanger | `receiver_id`, `receiver_function` | Wie het mandaat krijgt. Mandaat gaat naar een functie: een persoon heeft het zolang hij die functie heeft |
| Hoofd, hoofd van dienst | `mandate.head_function` | De functie aan het hoofd van het organisatieonderdeel van de instantie, bijvoorbeeld directeur of secretaris-generaal. "Hoofd van dienst" is het woord van het EZ-besluit (art. 1) |
| Eigenaar van de organisatie | `is_organisation_owner` | Wie vandaag de functie van het hoofd heeft. Geeft het recht HR en legt de functies vast die mandaat uit het besluit geven. Geen recht in grip |
| Organisatieonderdeel | `organisation_part`, `mandate.organisation_part` | Het onderdeel van het ministerie zoals het mandaatbesluit het noemt, bijvoorbeeld ODI of BZK Kerndepartement en ABD. Een instantie is één onderdeel |
| Maximum per verplichting | `maximum_cents`, `maximum_via_keten` | Tot welk bedrag een functie een (meerjarige) verplichting aangaat, inclusief btw: uit de bijlage van het besluit, of lager in een ondermandaat. Zonder bedrag "Geen maximum in het besluit": dan begrenst alleen het budget |
| Keten | `chain`, `Link` | De schakels van de functie met mandaat uit het besluit tot wie handelt, via elk ondermandaat. De engine zegt of de keten mag en tot welk bedrag ze reikt; nooit boven de gever |
| Instemming | `consent_function`, `consent_on` | Het akkoord van een hogere functie met een ondermandaat, waar het besluit dat vraagt, zoals boven € 50.000 (Mandaatbesluit BZK 2025, art. 7.8) |
| Gezamenlijke bevoegdheid | `joint_required`, `co_signers` | Twee functies tekenen samen, zoals de secretaris-generaal met de plaatsvervangend secretaris-generaal of de betreffende DG bij ICT boven € 10 miljoen (Mandaatbesluit BZK 2025, art. 3.3 lid 2). Grip rekent het uit en vraagt nog geen tweede handtekening |
| Prestatieverklaring | nog geen | De verklaring dat geleverd is wat gefactureerd wordt, voordat er wordt betaald ([Regeling financieel beheer van het Rijk 2026](https://wetten.overheid.nl/BWBR0051547), art. 10). Nog niet in grip |
| Vaststellen (een regeling) | `adopt`, `mandate_adoption` | Een versie van een regeling in grip laten gelden vanaf een datum, met de SHA-256 van het bestand. Nu doet het platform dat. Iets anders dan Stel vast bij een concept |
| Staatscourant | `stcrt_id` | Het blad waarin een besluit van een minister wordt gepubliceerd, aangehaald als "Stcrt. 2025, 29696". Te vinden op zoek.officielebekendmakingen.nl |
| BWB-nummer | `bwb_id` | Het nummer van een regeling in het Basiswettenbestand, zoals BWBR0051453. Onder dat nummer staat de geldende tekst op wetten.overheid.nl |
| Machine-uitvoerbare regeling | `RegulationVersion` | Een regeling als YAML-bestand in het formaat van RegelRecht: de artikeltekst en wat de engine ervan uitvoert, een bestand per versie in `regels/nl/` |
| Receipt | `receipt` | Wat de engine bij een antwoord teruggeeft: de invoer, de regeling met versie en hash, en de uitkomst. Op het scherm onder Technische details |
| Bijlage | `stored_document` | Een bestand dat bij precies een object hoort, zoals de ontvangen factuur bij een factuurregel of de getekende offerte bij een akkoord |
| Vacature | `vacancy` | Een open rol op een begrotingsregel, met het soort vacature, het soort contract, de stappen van de procedure en een vacaturetekst. Een opengestelde vacature heet op het scherm vacature, geen open rol |
| Open rol | `open_role` | Een rol zonder persoon: het deel van een personeelsregel dat niemand vult, ook als er een vacature voor loopt. Een vacature zonder begrotingsregel is geen open rol. De FTE van een open rol is het open deel van de regel, ook als de vacature om iets anders vraagt. Het bord toont alle open rollen, met de stand van hun vacature |
| Standaardtekst | `vacancy_text_template` | De tekst per rol waarmee een vacaturetekst begint, met gedeelde onderdelen die een keer zijn opgeslagen. Zie [vacatureteksten](vacatureteksten.md) |
| Inkoopfactuur | `purchase_invoice` | Een factuur van een leverancier op een kostenpost, die door een prestatieverklaring en een akkoord moet voordat ze betaald wordt. Een goedgekeurde factuur is een werkelijk bedrag van de kostenpost. Zie [mandaten](mandaten.md#een-inkoopfactuur-goedkeuren) |
| Prestatieverklaring | `prestatie_verklaard` | De verklaring van de verantwoordelijke collega dat geleverd is wat gefactureerd wordt (RFB 2026, art. 10) |
| Verantwoordelijke collega | `responsible_id` | De collega die een kostenpost verantwoordt: hij verklaart de prestatie op haar facturen. Zonder hem kan er geen factuur op |
| Goedkeurder | `approver` | De laagste in de lijn van de collega wiens mandaat het bedrag van de factuur dekt. Wordt bij het lezen afgeleid en niet opgeslagen |
| Overrulen | `afkeuring_overruled` | Een goedkeurder hoger in de lijn dan wie afkeurde, doet de afkeuring teniet, met een verplichte argumentatie. Wie afkeurde krijgt daar bericht van |
| Afwezigheid | `absence` | Een periode waarin iemand weg is, met een vervanger. Leg je vast op de pagina van de persoon |
| Vervanger | `substitute_id` | Wie in een afwezigheid de taken van bedrijfsvoering van de afwezige doet. Iets anders dan een vervanger volgens het besluit, die de bevoegdheid van de afwezige uitoefent |
| Tijdelijk ondermandaat | `effective_until` | Een ondermandaat met een einddatum, dat iemand voor zijn afwezigheid geeft om zijn mandaat te verdelen |
| Taak | `task` | Wat iemand moet doen, ontstaan uit een feit en gesloten door een feit. Op het scherm in twee groepen: "Te doen" en "Wacht op anderen" |
| Stand | `course` | Waar een opdracht of vacature staat, wat de volgende stap is en wie aan zet is. De kolom in een lijst heet "Stand"; de zin begint met "Jij:" of "Wacht op" |
| Stap overnemen | `takeover` | Een stap van een ander doen als je de zaak leidt en de handeling zelf al mag. Zie ADR 0048 |
| Geschiedenis, Activiteit | `stream_event` | Wat er met een opdracht of vacature is gebeurd (Geschiedenis, een onderdeel) en wat er in de hele instantie is gebeurd (Activiteit, onder Beheer) |
| Wat is er gebeurd | `updates` | Het nieuws voor de lezer: een selectie uit de gebeurtenissen die hem aangaan. Zie ADR 0043 |
| Passkey | `passkey_credential` | Een sleutel op het eigen apparaat, om opnieuw in te loggen en om een besluit te bevestigen. Onder "Beveiliging" in het accountmenu |
| Afzender | `quote.sender` | De gegevens van de organisatie op een offerte: naam, waar ze deel van is, adressen, contactpersoon en ondertekenaar. Onder Beheer |
| Start | `start` | De startpagina: wat er voor de lezer te doen is, wat voor hem speelt en wat nieuw is. Zie ADR 0055 en [ontwerp van de schermen](ontwerp.md) |
| Dossier sluiten, Gesloten op | `dossier_closed`, `dossier_closed_on` | Het dossier van een afgeronde, verantwoorde of geannuleerde opdracht sluiten, op een dag tot en met vandaag en niet voor de laatste wijziging aan de opdracht. Vanaf die dag loopt de bewaartermijn, en de opdracht verandert niet meer. Niet te verwarren met de fase Afgesloten (de status) of een afgesloten maand. Zie ADR 0057 |
| Heropen dossier | `dossier_reopened` | Een gesloten dossier weer openen, zodat de opdracht kan veranderen. Er loopt dan geen bewaartermijn meer. Alleen de beheerder doet het, met een reden die in de kroniek komt |
| Houd dossier open | `dossier_kept_open` | Vastleggen dat een dossier open blijft, na het voorstel om het te sluiten. Het telt als activiteit: het volgende voorstel komt pas na een nieuwe periode zonder wijziging |
| Verwijder een tekst, Tekst verwijderd | `restate_fact`, `fact_restated` | Een getypte tekst die er nooit in hoorde uit een moment halen. Grip wist het feit en legt het opnieuw vast zonder die tekst: het herstelfeit. Alleen de beheerder. Zie ADR 0057 en [kroniek van een opdracht](kroniek.md) |
| Voorstel om het dossier te sluiten | `dossier_due`, taakfeit `dossier_due_for_closing` | Een afgesloten opdracht met een open dossier die een jaar (instelling `dossier.propose_close_after_days`) niet is gewijzigd door een persoon of een andere organisatie. De eigenaar krijgt de taak "Sluit het dossier"; na `dossier.close_after_proposal_days` dagen sluit grip het dossier zelf |

"Factuur" betekent in Grist een regel aan de inkoopkant, op een kostenpost. Het is geen verkoopfactuur. In grip heet die een factuurregel op een kostenpost. Wat grip richting de opdrachtgever oplevert heet factuurgegevens.

Grip verstuurt geen facturen. Het kent drie feiten met elk een eigen woord: aangeleverd (de export bestaat), gefactureerd (iemand heeft vastgelegd dat de factuur is verstuurd) en betaald (dat weet grip niet). Zie ADR 0023.

## Datamodel

De tabellen en hun verwijzingen staan als diagram in [datamodel](datamodel.md).

Afspraken:

- Geld in hele centen, nooit floating point.
- FTE en percentages als exacte decimalen, datums als datum.
- Een waarde die hieronder "afgeleid" heet wordt berekend met de rekenregels en niet opgeslagen, zodat ze niet kan afwijken.
- De uitzondering is een uitgegeven offerte. Haar inhoud wordt bij uitgifte in de canonieke vorm gezet (de termen van het contract, als canonieke JSON) en als bytes opgeslagen. De hash van de offerte is de SHA-256 over die bytes, en is overal dezelfde (ADR 0020).

### Tarieven

| Entiteit | Velden | Bron in Grist |
|---|---|---|
| `rate_card` | `name`, `valid_from`, `valid_to` (optioneel), `status` (`draft`, `active`, `closed`) | nieuw |
| `rate_band` | `rate_card_id`, `category` (A t/m E), `monthly_rate`; uniek op (kaart, `category`) | Tarievenleaflet |
| `scale_band` | `rate_card_id`, `scale` (int), `category`; uniek op (kaart, `scale`) | Tarievenleaflet |

Tarieven en de koppeling van schaal naar categorie horen allebei bij een kaart, dus met elke nieuwe kaart kan een van beide veranderen. Een kaart geldt van een datum tot een datum, elke datum ([ADR 0027](adr/0027-tarievenkaart-geldt-voor-een-periode.md)). Kaarten die prijzen overlappen niet; een gat tussen twee kaarten mag bestaan en wordt gemeld, niet overbrugd.

### Mensen

| Entiteit | Velden | Bron in Grist |
|---|---|---|
| `person` | `name`, `email` (optioneel: een aanstaande collega heeft nog geen adres), `uri`, `wies_public_id`, `identity_source` (`grip`, `wies`), `oidc_subject` (bij de eerste inlog gebonden), `manager_id` naar person, `is_active` | Team |
| `person_scale` | `person_id`, `valid_from`, `valid_to` (optioneel), `billing_scale` | Team.Notitie (vrije tekst) |
| `billability_target` | `person_id`, `year`, `target_pct` | Team, KPI per persoon |
| `hire` | `person_id`, `supplier`, `cost_monthly_rate_cents`, `valid_from`, `valid_to` (optioneel), `contract_reference`, `notes`; de marge is afgeleid | nieuw |
| `person_standing` | per persoon de stand bij de organisatie: `stage` (`prospective`, `colleague`, `left`), `start_date`, `end_date`, `source` (`grip`, `wies`, `recruitment`, `personnel`), `source_ref`, `source_url`, `recorded_by_id`, `remove_after`; de geschiedenis staat in het auditlog | nieuw |
| `person_function_title` | de functie van een persoon in de organisatie voor een periode: `person_id`, `title` (een sleutel: kleine letters, één spatie tussen woorden), `start_date`, `end_date` (optioneel, inclusief), `recorded_by_id`, `created_at`; perioden van één persoon overlappen niet; het recht HR legt vast, nooit bij de eigen persoon | nieuw |
| `colleague_proposal` | per persoon het voorstel aan Wies om haar als collega op te nemen: `suborganization`, `state` (`open`, `confirmed`, `declined`, `withdrawn`), `withdrawn_reason`, `decided_at` | nieuw |

De salarisschaal wordt niet opgeslagen. Een aanstaande collega bestaat al als persoon voordat er een account of adres is; tot dan kan ze niet inloggen.

### Organisaties en rollen

| Entiteit | Velden | Bron in Grist |
|---|---|---|
| `organisation` | `name`, `label`, `tooi_uri`, `unit_key`, `instance_uri` (de instantie van die organisatie, als ze er een heeft), `source` (`registry`, `manual`), `parent_id`, `abbreviations`, `organisation_types`, `main_type`, `related_ministry_tooi`, `registry_id`, `source_url`, `end_date`; uniek op (`tooi_uri`, `unit_key`) | nieuw |
| `organisation_sync_run` | een run van het ophalen uit het register: `started_at`, `finished_at`, `status`, `source_url`, `result`, `error`, `started_by_id` | nieuw |
| `role` | een functie in de instantie: `id` (`beheerder`, `planner`, `lezer`, `aanvrager`, `tekenbevoegde`, `offertegoedkeurder`, `hr`), `label`, `description`; door een migratie gevuld | nieuw |
| `person_role` | `person_id`, `role_id`, `start_date`, `end_date` (optioneel), `granted_by_id` | nieuw |
| `catalogue_role` | een rol uit de rollencatalogus waaruit een personeelsregel kiest: `name` (uniek op kleine letters), `description`, `source` (`wies`, `manual`), `wies_public_id`, `is_active`, `needs_review`, `created_by_id` | nieuw |
| `catalogue_role_sync_run` | een run van het vullen uit Wies: `finished_at`, `status`, `result`, `error`, `started_by_id` | nieuw |
| `person_catalogue_role` | `person_id`, `role_id` naar de catalogus, `source`; uniek op (persoon, rol) | nieuw |
| `function_family` | functiefamilie uit het Functiegebouw Rijk: `key`, `name`, `position`, `source` (`reference`, `manual`), `source_url`, `valid_from`, `valid_to` | nieuw |
| `function_group` | functiegroep: `family_id`, `name`, `scales` (de schalen die bij de groep horen), `position`, `source`, `source_id`, `source_url`, `valid_from`, `valid_to` | nieuw |

Een functie in de instantie (`role`) is iets anders dan de rol waarin iemand wordt ingezet (`catalogue_role`). De relaties met een opdracht of persoon volgen uit de gegevens en zijn geen functie. Een functiegroep die niet meer geldt krijgt een einddatum en wordt niet verwijderd.

### Opdrachten en begroting

| Entiteit | Velden | Bron in Grist |
|---|---|---|
| `assignment` | `name`, `status`, `quote_date`, `client_contact`, `quoted_amount`, `start_date`, `end_date`, `notes` | Opdracht |
| | `verbal_agreement_note`, `verbal_agreement_at` (wie waar mondeling akkoord ging, blijft na het akkoord staan), `dossier_closed_on` (vanaf deze dag loopt de bewaartermijn, ADR 0057) | nieuw |
| | `uri`, `kind` (`external`, `internal`), `client_organisation_id` en `contractor_organisation_id`, `parent_assignment_uri`, `context_refs` (node-URI's), en met welke instantie de opdracht is gedeeld (`shared_with_instance_uri`, `shared_at`; ontstaat uit een uitwisseling, wordt niet ingesteld) | nieuw |
| `assignment_role` | `assignment_id`, `person_id`, `role` (`owner`, `manager`); één eigenaar per opdracht, een persoon heeft één rol per opdracht | Opdracht (eigenaar) |
| `budget_line` | `assignment_id`, `description` (de toelichting die de regel onderscheidt, bij een gekozen rol optioneel), `kind` (`personnel`, `fixed`), `position` | Begroting |
| | personeel: `role_id` naar `catalogue_role` en `role` (de naam, altijd gelijk aan die van de catalogus), `fte`, `rate_category`, `period_source` (de periode van de opdracht of een eigen), `start_date`, `end_date`, `intended_person_id` (de collega voor wie de rol bedoeld is; komt nooit in een offerte); `budgeted` afgeleid | uit de omschrijving gehaald |
| | vast: `amount`, `year`; `budgeted` = `amount` | Begroot |
| `allocation` | `person_id`, `budget_line_id` (alleen personeelsregels), `period_source` (de periode van de regel of een eigen), `start_date`, `end_date`, `fte_pct`, `from_budget` (de reservering die het noemen van een beoogde persoon op de regel maakte) | Inzet |
| `quote` | `assignment_id`, `uri`, `reference` (bijvoorbeeld "DG-2026-0007"), `status` (`issued`, `accepted`, `rejected`, `superseded`), `request_id`, `issued_at`, `issued_by`, `canonical` (de canonieke vorm als bytes: regels, tarieven en totalen zoals uitgegeven), de hash daarover, `total`, de PDF als bewaard document (`document_ref`, `document_sha256`, `document_origin`), `prose_provenance` (waar elke tekst vandaan kwam; staat buiten de inhoud) | nieuw |
| `quote_reference_counter` | per `year` het laatst uitgegeven volgnummer voor offertereferenties; een nummer wordt niet hergebruikt | nieuw |
| `quote_invitation` | `quote_id`, `email`, `person_id` (gebonden bij de eerste inlog), `invited_by_id`, `expires_at`, `used_at`, `opened_at`, `withdrawn_at`, `withdrawn_by_id` | nieuw |
| `quote_approval` | `quote_id`, `quote_hash`, `status`, `requested_by_id`, `requested_at`, `request_note`, `decided_by_id`, `decided_at`, `decision_note`, `self_approved`, `withdrawn_at`, `withdrawn_by_id`, `evidence_id` | nieuw |
| `quote_offer` | offerte, kanaal (grip van de opdrachtgever, tekenlink, document), wanneer, door wie, aan wie | nieuw |
| `quote_acceptance` | `quote_id`, `quote_hash`, ondertekenaar (`signer_name`, `signer_email`, `signer_function`, `signer_person_id`), `organisation` (zoals getekend), `signed_at`, `form`, `jws` of `document_ref`, `recorded_by_id`, `evidence_id`, `verified_with_jwk` (bij een akkoord dat binnenkomt: de publieke sleutel waarmee de handtekening bij ontvangst klopte) | nieuw |
| `quote_rejection` | `quote_id`, `quote_hash`, `organisation`, `reason`, `rejected_at`, `recorded_by_id`, `evidence_id` | nieuw |
| `month_close` | `assignment_id`, `month` (eerste dag), `closed_by_id`, `closed_at`, bij heropenen `reopened_by_id`, `reopened_at`, `reopen_reason`; per opdracht en maand geldt één afsluiting | nieuw |
| `month_close_line` | `month_close_id`, `allocation_id`, `planned_fte_pct` (het geplande percentage bij het afsluiten) en `established_fte_pct` (vastgesteld) | nieuw |
| `billing_export` | `assignment_id`, `month`, `month_close_id`, `total`, `kind` (`original`, `correction`; een naverrekening bevat verschillen en kan negatief zijn, het origineel wordt nooit herschreven), `reason`, `exported_by_id`, `delivery_id` | nieuw |
| `billing_export_line` | `billing_export_id`, `budget_line_id`, `allocation_id`, `person_id`, `description` (de rol, het enige dat de grens over mag), `fte_pct`, `category`, `monthly_rate`, `amount` | nieuw |
| `billing_terms` | per opdracht: `rhythm` (`month`, `quarter`), `details` (de factuurgegevens van de opdrachtgever), `names_on_specification` (standaard uit), `details_given_at` | nieuw |
| `client_billing_details` | per opdracht, aan de kant van de opdrachtgever: de `details` die deze instantie de opdrachtnemer gaf voor de factuur (dezelfde sleutels als bij `billing_terms`), `given_at`, `given_by_id` | nieuw |
| `billing_delivery` | per factuurperiode (`period_key`, `period_start`, `period_end`, `rhythm`): de aanlevering met `reference`, `total`, `via` (`mail`, `self`), `recipient`, `note`, het factuurverzoek als bewaard document (`document_ref`), `delivered_by_id`, `delivered_at` | nieuw |
| `billing_correction` | per factuurperiode (`period_key`): een naverrekening met `amount` (positief of negatief), `months` (hetzelfde verschil per maand), `causes`, `follows_delivery_id` (de aanlevering waarop ze volgt), `arose_at`, `arose_by_id`, en zodra ze is meegegaan `delivered_delivery_id` en `delivered_at`; open zolang die leeg zijn | nieuw |
| `outgoing_invoice` | de vastlegging van een verstuurde factuur: `assignment_id`, `invoice_number`, `invoice_date`, `amount` (kan afwijken van de aanlevering; negatief bij een creditnota), `source` (standaard `manual`), `external_ref`, `note`, `recorded_by_id`, en bij intrekken `withdrawn_at`, `withdrawn_by_id`, `withdrawn_reason` | nieuw |
| `outgoing_invoice_delivery` | welke aanlevering (`billing_export_id`) een factuur dekt; een aanlevering staat op hooguit één factuur | nieuw |
| `quote_draft` | per opdracht: de offerte in wording als `content` (onderwerp, aanhef, secties met de herkomst van elke tekst), `updated_at`, `updated_by_id` | nieuw |

Statussen van een opdracht: concept, aangevraagd, offerte gemaakt, mondeling akkoord, akkoord, in uitvoering, afgerond, verantwoord. Daarnaast offerte afgewezen en geannuleerd. Een afgewezen offerte sluit de opdracht niet: ze blijft potentieel tot er een nieuwe offerte is of iemand haar afsluit zonder opdracht (ADR 0045).

### Vacatures

| Entiteit | Velden | Bron in Grist |
|---|---|---|
| `vacancy` | `budget_line_id` (optioneel), `function_title`, `fgr_function_name`, `function_group_id`, `scale`, `scale_deviation_reason` (nodig als de schaal buiten die van de functiegroep valt), `fte`, `declarable`, `vacancy_type` (`regulier`, `specialistisch`, `beoogd`, `gerede`), `contract_type`, `status` (`draft`, `requested`, `approved`, `rejected`, `open`, `filled`, `withdrawn`), `channels` (`internal`, `federated`, `recruitment`), `start_date`, `end_date`, `wants_text`, `requester_id`, `addressee_name`, `addressee_id`, `requested_on`, `published_at` | nieuw |
| `vacancy_step` | een stap van de werving: `vacancy_id`, `kind` (`request`, `hr_advice`, `control_advice`, `approval`, `internal_opening`, `priority_candidates`, `government_wide_opening`, `external_market`), `position`, `started_on`, `ended_on`, `note` | nieuw |
| `vacancy_decision` | een advies of de goedkeuring: `vacancy_id`, `kind` (`hr_advice`, `control_advice`, `approval`), `person_id`, `person_name`, `agreed` (leeg zolang er niet is besloten), `note`, `decided_at`, `recorded_by_id` | nieuw |
| `vacancy_text` | een versie van een tekst: `vacancy_id`, `kind` (`vacancy_text`, `motivation`), `body`, `keyed_body`, `facts`, `source` (`human`, `model`, `template`), `model_id`, `prompt_version`, `based_on_id`, `template_label`, `created_by_id`, `established_by_id`, `established_at`; een versie wordt niet gewijzigd, een wijziging is een nieuwe versie | nieuw |
| `vacancy_text_template` | de standaardtekst van een rol: `catalogue_role_id`, `role_name`, `aliases`, `scale_min`, `scale_max`, `function_group`, `origin` (`example`, `derived`, `manual`), `sections`, `reviewed_by_id`, `reviewed_at`, `shipped_version`, `is_active` | nieuw |
| `vacancy_text_shared_section` | een onderdeel dat elke standaardtekst deelt, zoals wat we bieden: `key`, `heading`, `body`, `position`, `shipped_version` | nieuw |
| `vacancy_text_review` | een toetsronde: `vacancy_id`, `kind`, `round`, `text_id`, `offered_by_id`, `offered_at`, `note`, `withdrawn_at` | nieuw |
| `vacancy_text_verdict` | wat een beoordelaar in een ronde zei: `review_id`, `reviewer_id`, `verdict`, `note`, `decided_at`; leeg tot die persoon antwoordt | nieuw |
| `vacancy_text_remark` | een opmerking bij een onderdeel van een tekst, met antwoorden: `vacancy_id`, `kind`, `text_id`, `section`, `body`, `author_id`, `parent_id`, `resolved_by_id`, `resolved_at` | nieuw |
| `vacancy_publication` | waar een gepubliceerde vacature te lezen is: `vacancy_id`, `place`, `url`, `published_on`, `recorded_by_id` | nieuw |
| `vacancy_recruitment_ref` | waar de vacature in het wervingssysteem staat, met de hand ingevuld: `vacancy_id`, `system`, `reference`, `url` | nieuw |
| `vacancy_hire` | wie de vacature vervulde, vanaf de aanstelling: `vacancy_id`, `person_id`, `start_date`, `recorded_by_id`, `recorded_at` | nieuw |
| `form_template` | het lege aanvraagformulier van deze instantie met de toewijzing van velden: `kind`, `name`, `file_name`, `content`, `mapping`, `uploaded_by_id`, `is_active` | nieuw |

### Kosten

| Entiteit | Velden | Bron in Grist |
|---|---|---|
| `cost_item` | `description`, `budgeted`; bij een verwijzing `executor_organisation_id`, `request_sequence`, `request_status`, `request_period`, `executor_has_item`; bij de uitvoerder `requester_organisation_id`, `reference_uri`, `reference_sequence`; `forecast` en `covered` afgeleid | Kosten; uitvoerder en vrager zijn nieuw |
| `invoice_line` | `reference` (bijvoorbeeld "HOST-26-01"), `description`, `kind` (`actual`, `estimate`), `amount`, `cost_item_id`, `period` | Factuur; `period` is nieuw |
| `cost_coverage` | `cost_item_id`, `budget_line_id`, `pct`; `amount` afgeleid | Kostendekking |

Een kostenpost hoort niet bij een opdracht. De dekking kan over begrotingsregels van meerdere opdrachten verdeeld zijn.

Een kostenpost kan worden uitgevoerd door een andere organisatie (ADR 0052, 0053). Die organisatie is eigenaar: zij heeft omschrijving, bedrag, factuurregels en bijlagen. Hier staat een verwijzing met de eigen dekking. Bij het opslaan vraagt grip de uitvoerder om de kostenpost aan te maken; een wijziging van omschrijving of bedrag is een nieuw verzoek, dat de uitvoerder uitvoert. Tot de uitvoerder het verzoek heeft uitgevoerd, bewaart de verwijzing wat is gevraagd; daarna niets van de uitvoerder.

Grip leest omschrijving, bedrag en factuurregels bij de uitvoerder, met één verzoek per uitvoerder. Wat is opgehaald telt als gewone factuurregels in R6 tot en met R10; er komt geen rekenregel bij. Een verwijzing die niet is op te halen of nog wacht, telt niet mee, en elk totaal waar ze in hoort, heet onvolledig. Elke administratie telt de uitgave een keer: de uitvoerder in de begroting die haar dekt, het programma in de eigen.

### Federatie en controle

| Entiteit | Inhoud |
|---|---|
| `peer` | Een andere instantie of een corpus: peer-id, organisatie, contract |
| `federation_outbox` | Uitgaande berichten, verstuurd door een worker. Een bericht dat niet aankomt, wordt zeven dagen opnieuw geprobeerd; de reden staat erbij als code (ADR 0061) |
| `delivery_trouble` | Berichten die niet aankomen, per peer: sinds wanneer, hoeveel, of er een definitief is, en waarom. Een rij zolang er iets niet aankomt; de taak van de beheerder leest hieruit (ADR 0061) |
| `federation_inbox` | Inkomende berichten, idempotent op bericht-UUID, met de parameters uit het pad. Een bericht dat in de inhaalronde onverwacht faalt, blijft staan; de berichten erna gaan door |
| `stream_event` | De stroom van gebeurtenissen: wie, wanneer, oude en nieuwe waarde, de gegevensklasse per veld en de keten van hashes. Het auditlog is een weergave hiervan (ADR 0028) |
| `task`, `task_case` | Taken en de zaken waar ze bij horen: een opdracht, een vacature of de instantie zelf (ADR 0024, 0061) |
| `task_note` | Een opmerking bij een taak: `task_id`, `body`, `created_by_id` |
| `task_engine_run` | Eén rij: wanneer de taakmotor het laatst alle open zaken bekeek (`last_run_at`) |
| `signing_intent`, `decision_evidence` | Het voornemen tot een besluit en het bewijs erbij (ADR 0029) |
| `passkey_credential`, `push_subscription`, `notification_preference` | Sleutels en apparaten van een persoon, en wat die persoon gemeld wil krijgen |
| `push_notice` | Dat een persoon over een taak is bericht (`kind`, `notified`), zodat dat één keer gebeurt |
| `push_cursor` | Hoe ver een lezer van de gebeurtenissenstroom is (`name`, `seq`) |
| `update_feed_marker` | Per persoon tot waar in de stroom ze de updates heeft gezien (`seen_seq`, `seen_at`) |
| `http_session` | Een sessie aan de serverkant: `session_id`, versleutelde `data`, `expires_at`; de cookie bevat alleen het getekende id |
| `grist_import_ref` | Waar een rij uit Grist in grip terechtkwam: `document_key`, `grist_table`, `grist_row_id`, `entity`, `entity_id`; een nieuwe run vindt de rij terug en werkt die bij |
| `mail_outbox`, `push_outbox` | De wachtrijen voor mail en meldingen |
| `instance_setting` | Een regel van de organisatie die de beheerder wijzigt |

## Een begroting in de keten

Een opdrachtgever heeft ook een begroting. In de keten van de GDI gaat het zo, in de woorden van de praktijk (de eigenaar van grip, 29 november 2026):

1. **Een voorstel met een begroting.** BZK dient een voorstel in, en daar hoort een begroting bij.
2. **Toegekend.** Het bedrag wordt toegekend. Dat is de begroting van BZK als opdrachtgever.
3. **Een stuk invullen met een offerte.** Een opdrachtnemer krijgt de vraag om met een offerte een stuk daarvan in te vullen. De offerteregels zijn eigenlijk een subbegroting: een deel van de begroting van de opdrachtgever, uitgewerkt door de opdrachtnemer. Zo wordt het vaak niet gezien.
4. **Twee keer zichtbaar, één keer geteld.** Wat de opdrachtnemer uitgeeft, is uitputting van zijn begroting, de offerteregels. Het is ook een deel van de uitputting van de begroting van BZK. Elke administratie telt het één keer, zoals bij een kostenpost: de opdrachtnemer tegen de eigen regels, BZK tegen de regel waar de opdracht onder valt.

De praktijk zegt "uitnutting"; grip zegt uitputting (R9) en beschikbaar (R10).

**In de voorbeelddata**

- GDI geeft BZK de opdracht Gedelegeerd opdrachtgeverschap MOZa voorbeeld 2026, met twee regels: Programmabudget MOZa voorbeeld 2026 (€ 1.580.000) en Uitvoering via ODI voorbeeld 2026 (€ 300.000). Dat is de begroting van BZK.
- BZK geeft MOZa de opdracht MOZa voorbeeld 2026. De offerte van MOZa, € 1.580.000 in zeven regels, is de subbegroting van de regel Programmabudget.
- BZK geeft ODI de opdracht Uitvoering MOZa voorbeeld 2026. De offerte, € 300.000, is de subbegroting van de regel Uitvoering via ODI.

**Wat grip al kan**

- De opdrachtnemer maakt een begroting, en de offerte komt daaruit. Uitputting en beschikbaar rekent hij op zijn eigen opdracht (R9, R10).
- De opdrachtgever haalt de uitputting op als iemand erom vraagt en de financiële inzage aanstaat (`getBudgetUsage`). Een moeder leest de opdrachten van haar dochters mee onder Geld, Onderdelen (ADR 0064).
- Een opdracht verwijst naar de opdracht erboven (`parent_assignment_uri`, ADR 0016). Zo hangt MOZa voorbeeld 2026 onder het opdrachtgeverschap van GDI.
- Een lopende opdracht zonder begroting krijgt een taak bij de opdrachtnemer, en de moeder houdt dan het offertebedrag aan. Dat is de subbegroting uit stap 3.

**Wat grip nog niet kan**

- **Een opdracht onder een begrotingsregel.** Een opdracht verwijst naar een opdracht, niet naar een regel. Grip weet dus niet dat de offerte van MOZa de regel Programmabudget invult.
- **Optellen naar boven.** De uitputting van een opdracht eronder telt niet mee in de regel van de opdrachtgever. Grip toont ze naast elkaar, niet tegen elkaar.
- **Een signaal als de delen te groot worden.** Samen meer offertes dan de regel waaronder ze vallen, ziet niemand.
- **Een begroting aan de kant van de opdrachtgever** op een opdracht die hij geeft. Grip kent alleen de begroting van de opdrachtnemer. Een jaarbudget van een programma bestaat ook nog niet (ADR 0052).
- **GDI via BZK.** GDI ziet niet hoe de delen bij MOZa en ODI ervoor staan (ADR 0064).

**Kan het in de praktijk zo?**

De top van de keten staat zo in de openbare stukken:
- De Programmeringsraad GDI stelt elk jaar het GDI-programmeringsplan op "met bijbehorende begroting". De staatssecretaris van BZK besluit, na advies van het OBDO, in het gewone begrotingsproces ([Besluit sturing digitale overheid 2022](https://zoek.officielebekendmakingen.nl/stcrt-2022-18861.pdf), artikel 8 en de toelichting bij artikel 4).
- Het geld komt uit de Centrale Financiering GDI op de begroting van BZK. Het plan verantwoordt de besteding, en de opdrachtnemers verantwoorden via hun rapportages aan de opdrachtgever ([GDI-programmeringsplan 2026](https://zoek.officielebekendmakingen.nl/blg-1229236.pdf)).

Niet in de stukken gevonden:
- De offerte als stap en het woord subbegroting staan er niet in. De stukken noemen het opdrachtverlening: de afspraken vertaald naar opdrachten aan de opdrachtnemer. Dat het met een offerte gaat, is praktijk.
- Een voorstel komt in het echt van onderop, uit de programmeringstafels, en BZK besluit. De demo laat BZK het voorstel doen.

Het model past dus op wat de stukken zeggen over verdelen en verantwoorden. De optelling naar boven is wat grip mist om het te laten zien.

## Rekenregels

Een maand is een kalendermaand. Het tarief volgt de dag: `card(day)` is de tarievenkaart die op die dag geldt, `scale(person, day)` de inzetschaal van die dag. De voorbeelden gebruiken fictieve bedragen; bij de import worden ze vervangen door gevallen uit de echte Grist-export, en die worden de unittests.

| # | Regel |
|---|---|
| R1 | `rate(person, day)` = het maandtarief op `card(day)` van de categorie waarin `card(day)` de schaal `scale(person, day)` indeelt |
| R2 | Inzet per maand = som over de stukken van de maand van `fte_pct × rate(person, stuk) × aandeel(stuk)`. Een stuk is een aaneengesloten reeks dagen waarin kaart en schaal gelijk blijven; zijn aandeel is zijn aantal dagen gedeeld door de dagen van de maand. Een maand zonder wijziging is een stuk en geeft `fte_pct × rate × month_fraction`, met `month_fraction` 1 voor een hele maand. De maand wordt een keer afgerond |
| R3 | Inzetbedrag = som van R2 over de maanden in [`start_date`, `end_date`] |
| R4 | `budgeted` van een personeelsregel = som over de maanden van `fte ×` het maandtarief van `rate_category`, per stuk van de maand op de kaart die dan geldt. De regel houdt een categorie; alleen het tarief erachter verandert met de kaart |
| R5 | `budgeted` van een vaste regel = `amount` |
| R6 | `forecast` (prognose realisatie) van een kostenpost = som van de factuurregels, realisatie en inschatting |
| R7 | Dekkingsbedrag `amount` = `pct × cost_item.forecast` |
| R8 | `covered` (dekking) van een kostenpost = som van de dekkingsbedragen. De som van `pct` per kostenpost mag niet boven 100% uitkomen; toon het ongedekte restant |
| R9 | `used` van een begrotingsregel = som van de inzetbedragen + som van de dekkingsbedragen |
| R10 | `available` = `budgeted - used`. Negatief betekent overschrijding en moet opvallen |
| R11 | Totalen per opdracht = som over de begrotingsregels |
| R12 | KPI-realisatie(persoon, jaar) = som van de inzetbedragen van die persoon in de maanden van dat jaar |
| R13 | KPI-target(persoon, jaar) = `target_pct ×` som over de maanden van het kalenderjaar van `rate(person, ...)`, binnen een maand met een wijziging per dag. Het target blijft een afspraak per jaar; het bedrag kan uit meer kaarten komen |
| R14 | Signaleer inzet van iemand die in een andere categorie declareert dan de begrotingsregel aanneemt: die regel gaat onder- of overschrijden. Het signaal noemt de dag vanaf wanneer en de oorzaak: een promotie, een nieuwe tarievenkaart, of iemand die van begin af aan anders declareert |
| R15 | Een inkoopfactuur past bij de begroting als de som van de werkelijke regels van de kostenpost, over alle perioden, plus het factuurbedrag niet boven `budgeted` van de kostenpost uitkomt. Inschattingen tellen niet mee; een bedrag van nul of minder is ongeldig |

Reken in exacte decimalen en rond pas af op centen bij het tonen of vastleggen van een totaal.

### Rekenvoorbeelden

Alle voorbeelden gaan uit van categorie D met een maandtarief van € 18.000 in 2026.

| Regel | Geval | Uitkomst |
|---|---|---|
| R4 | Productmanager, 0,8 FTE, categorie D, heel 2026: 0,8 × 12 × € 18.000 | € 172.800 |
| R7 | 30% van een hostingcontract met een prognose van € 15.000 | € 4.500 |
| R12 | 12 maanden 100% inzet, categorie D | € 216.000 |
| R13 | Target 90%: 90% × 12 × € 18.000 | € 194.400 |
| R15 | Kostenpost begroot € 15.000, werkelijk € 3.000 en € 4.500, ingeschat € 6.000: een factuur van € 7.500 past, van € 7.501 niet | € 7.500 ruimte |

### Maandafsluiting

De regels hierboven rekenen met geplande inzet. Verrekening gaat per maand op werkelijke inzet. De geplande inzet staat klaar als voorstel; de manager van de opdracht past afwijkingen aan en sluit de maand af. De vastgestelde inzet in `month_close` voedt de uitputting en de factuurgegevens.

Voor uitputting (R9) en KPI-realisatie (R12) geldt:

- Een afgesloten maand telt met de vastgestelde inzet. Het vastgestelde percentage geldt voor de hele maand, zonder verdere verrekening naar kalenderdagen; een latere start of een eerder einde zit in het percentage dat de manager vaststelt. Verandert de tarievenkaart of de inzetschaal binnen die maand, dan geldt het vastgestelde percentage voor elk stuk van de maand.
- Een afsluiting bewaart het percentage, nooit een bedrag. Het bedrag van een afgesloten maand wordt berekend, ook later.
- Een open maand telt met de geplande inzet, geprijsd volgens R2.
- Overzichten tonen de twee delen apart: gerealiseerd (afgesloten maanden) en prognose (open maanden).

## Tarieven in de tijd

- Een tarievenkaart geldt van een datum tot een datum; een einddatum is optioneel. Een nieuwe kaart begint als conceptkopie van de kaart die vlak daarvoor geldt, met een verhoging en een afronding. Vaststellen beeindigt de vorige kaart op de dag ervoor.
- Voor het vaststellen toont grip wat het doet: hoeveel begrotingsregels en hoeveel inzet vanaf de begindatum een ander bedrag krijgen, en met hoeveel in totaal.
- Een gesloten kaart vergrendelt haar eigen periode. Wijzigen daarin vraagt het recht beheerder en laat een auditregel achter.
- Opdrachten, begrotingsregels en inzet hebben datums en mogen over elke wisseling van kaart lopen, ook over 31 december. Bedragen worden per maand gesplitst en binnen de maand per dag geprijsd (R1 t/m R4).
- Een dag zonder actieve tarievenkaart is een validatiefout, nooit stilletjes nul.
- De schaalhistorie per persoon (`person_scale`, van datum tot datum) zorgt dat een promotie goed geprijsd wordt, op welke dag ze ook ingaat.
- Elk overzicht heeft een jaarfilter plus een optie "hele looptijd". Standaard staat het huidige jaar. Subtotalen per kalenderjaar zijn een manier van tonen, niet van prijzen.
- Een vaste begrotingsregel geldt voor een jaar. Loopt een vaste post over meerdere jaren, dan is er een regel per jaar.

### De prijs van een voorbije maand is veranderd

Wij factureren wat het ons kost, altijd tegen het juiste tarief. De prijs van een maand kan achteraf veranderen: een promotie waarover in september wordt besloten met ingang van 1 juli, of een tarievenkaart die in het verleden ingaat. Beide mogen worden vastgelegd. Er geldt een regel, wat de oorzaak ook is:

| De maand is | Wat er gebeurt |
|---|---|
| Open | Prijst vanaf dat moment goed |
| Afgesloten, niet aangeleverd | Prijst vanaf dat moment goed; alleen het percentage is vastgelegd |
| Aangeleverd | De aanlevering blijft zoals ze was. Het verschil wordt een naverrekening om aan te leveren |
| Gefactureerd | Hetzelfde; de naverrekening telt daarna als nog te factureren tot er een factuur op is vastgelegd |

Een naverrekening wordt per factuurperiode opgeslagen op het moment dat ze ontstaat, met het bedrag, de oorzaak in woorden en de aanlevering waarop ze volgt (ADR 0047). Twee wijzigingen voor het aanleveren worden een naverrekening met beide oorzaken; een wijziging die wordt teruggedraaid, haalt haar weg. Ze wordt apart aangeleverd. Haar regels verwijzen naar de maand ("Naverrekening juli 2026: Productmanager") en bevatten het verschil per inzet; een verschil kan negatief zijn. Wie aanlevert krijgt er een taak voor.

Een maand die na het aanleveren wordt heropend, is iets anders: zij wordt opnieuw volledig aangeleverd, en dat verzoek vervangt het eerdere voor die maand. Het scherm, het document en het totaal tellen de maand dan een keer.

Voor het opslaan toont grip per opdracht welke afgesloten, aangeleverde en gefactureerde maanden worden geraakt en het verschil in euro. Ontstaat er een naverrekening, dan hoort de takenlaag dat (`billing_correction.arose`).

Een begrotingsregel houdt de categorie waarop ze is begroot. Na een promotie loopt de regel over; het overzicht noemt de oorzaak en blokkeert niets.

## Schermen

Zes plekken: Start, Taken, Opdrachten, Vacatures, Mensen en Geld, met Aanvragen voor wie aanvraagt of tekent en Beheer apart (ADR 0055 en 0059). Hoe een scherm is opgebouwd staat in [ontwerp van de schermen](ontwerp.md).

- **Start**: wat er voor de lezer te doen is, per zaak; wat voor hem speelt, per recht en relatie; en wat nieuw is. Wie het geld van alle opdrachten leest, ziet er drie cijfers: verwacht totaal, investeerruimte en potentieel.
- **Opdrachten**, met de weergaven Potentieel, Lopend en Afgesloten. Een opdracht opent op wat nu moet, met haar onderdelen als rijen. Begroting is tot het akkoord de invoer, en daarna per begrotingsregel Begroot, Gerealiseerde inzet, Nog gepland, Kosten, Verwacht totaal, Afwijking en Uitputting, met een totaalrij over de hele looptijd, de peildatum van de stand, de aandachtspunten en het verloop per maand. Team toont wie op de opdracht werkt, zonder bedragen.
- **Vacatures**, met de weergaven Alle vacatures en Opengesteld. Een vacature opent op haar stappen als rijen.
- **Mensen**: de lijst, het bord (inzet per persoon, per team of per opdracht, met de waarschuwingen van R14 en alle open rollen), Bezetting met de investeerruimte in tijd, en Declarabiliteit met de KPI per persoon, afgeschermd volgens [toegang](toegang.md).
- **Geld**: Lopende opdrachten, Omzet, Investeerruimte, Potentieel, Kosten (met de dekking per kostenpost), Factureren over alle opdrachten, en Jaarverantwoording. De keuze van het jaar staat op de pagina die erop reageert.
- **Tarieven**: een tijdlijn van tarievenkaarten, elk met een geldigheid.
- **Offerte**: een brief. De kosten komen uit de begrotingsregels (per regel omschrijving, FTE, periode, categorie, maandtarief en bedrag; subtotalen per jaar; totaal); de tekst van de onderdelen schrijft een mens, met standaardteksten van de organisatie.
- **Afsluiten en factureren** per opdracht, en **Factureren** over alle opdrachten.
- **Taken**, bereikbaar vanaf Start, en op elke opdracht en vacature: waar ze staat, wie aan zet is en de ene volgende stap.

## Migratie vanuit Grist

1. Bevries een bron: download het document als SQLite (`GET /api/docs/{docId}/download`) en bewaar het bij de importrun.
2. Lees de kolom-metadata (`GET /api/docs/{docId}/tables/{tableId}/columns`) en controleer de formules achter R2, R6 en R7 voordat de rekenmodule definitief is.
3. Haal de records op (`GET /api/docs/{docId}/tables/{tableId}/records`) en zet ze om volgens de kolom "Bron in Grist" hierboven.
4. Zet vrije tekst om naar velden: schalen uit Team.Notitie, en rol, FTE, schaal en start uit de omschrijvingen van begrotingsregels. Lever elke omzetting als lijst die een mens bevestigt. De import gokt niet.
5. Laad de Tarievenleaflet als tarievenkaart van een jaar. Welk jaar wordt bij de import bevestigd; de basisbeschrijving gaat uit van 2026.
6. Sluit aan: elk totaal per opdracht, begrotingsregel, kostenpost en KPI is tot op de euro gelijk aan de Grist-waarde uit dezelfde momentopname.
7. De import is herhaalbaar tot de overstap. Daarna wordt het Grist-document alleen-lezen.

Vorm van het aansluitrapport, met fictieve cijfers:

| Opdracht | Begroot | Uitputting | Beschikbaar |
|---|---:|---:|---:|
| Opdracht Alfa 2026 | € 1.250.000 | € 1.100.000 | € 150.000 |
| Opdracht Beta 2026 | € 480.000 | € 452.500 | € 27.500 |

Opdrachten die in Grist per jaar zijn geknipt blijven bij de import zoals ze zijn. Nieuwe opdrachten mogen meerdere jaren beslaan.

## Acceptatiecriteria

- Een import van een Grist-momentopname reproduceert elk totaal per opdracht, begrotingsregel, kostenpost en KPI tot op de euro.
- Inzet van 2026-07-01 tot 2027-06-30 wordt voor de maanden in 2026 tegen de tarieven van 2026 geprijsd en voor de maanden in 2027 tegen die van 2027.
- Een maand prijzen zonder actieve tarievenkaart geeft een duidelijke foutmelding.
- De manager van een opdracht kan de KPI van een ander niet opvragen, niet via de UI en niet via de API. Tests op API-niveau dekken dat af.
- Een gegenereerde offerte telt op tot de begroting van de opdracht. Een uitgegeven offerte verandert niet als tarieven worden aangepast.
- Een offerte heeft een hash: op het document, in een akkoord van elke vorm en in het bericht tussen instanties staat dezelfde waarde, de SHA-256 over de opgeslagen canonieke vorm.
- Een offerte die instantie B uitgeeft en instantie A ontvangt heeft aan beide kanten dezelfde bytes en dezelfde hash.
- Na het uitgeven van een offerte is er niets verstuurd. Een offerte gaat naar de opdrachtgever wanneer ze wordt aangeboden, via het kanaal dat dan wordt gekozen.
- Unittests dekken R1 t/m R15, inclusief de rekenvoorbeelden.

## Open vragen die de import beantwoordt

Elke vraag heeft een voorlopige keuze. De bouwer houdt die aan tot de Grist-formules anders uitwijzen.

| Vraag | Voorlopige keuze | Raakt |
|---|---|---|
| Hoe worden gedeeltelijke maanden geprijsd? | Naar rato van kalenderdagen | R2 |
| Gaat het dekkingspercentage over de prognose of over het begrote bedrag? | Prognose | R7 |
| Telt de prognose van een kostenpost realisatie en inschatting bij elkaar op? | Ja | R6 |
| Is Begroot op personeelsregels in Grist ingevoerd of berekend, en wijken regels af van FTE × tarief? | Berekend; afwijkingen opsommen tijdens de import | R4 |
| Is het bedrag op een opdracht het afgesproken offertebedrag of afgeleid uit de begroting? | Afgesproken bedrag, ingevoerd; toon het verschil met de begroting | `quoted_amount` |
| Voor welk jaar geldt de huidige Tarievenleaflet? | 2026 | `rate_card` |

## Open vragen die de import niet beantwoordt

- Welke vorm heeft de export van factuurgegevens? Het financiële systeem en zijn formaat zijn niet bekend.
- Hoe verrekenen onderdelen van het Rijk onderling: met een factuur of met een interne doorbelasting? Zie [wat op iemand wacht](openstaand.md).
