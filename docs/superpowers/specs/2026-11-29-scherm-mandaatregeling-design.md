# Scherm Mandaatregeling: ontwerp

## Waarom

Sinds ADR 0063 beslist een mandaatregeling, uitgevoerd door de engine van RegelRecht, wie een ontvangen offerte mag aanvaarden. Op een scherm is daar niets van te zien: welke regeling geldt, wat ze per functie toestaat en hoe de engine tot een uitkomst komt. Vaststellen kan alleen via de API. De opdrachtgever van grip wil het mechanisme kunnen laten zien: eigen regeling, engine van RegelRecht, een uitkomst die je kunt nalopen.

## Doelen

- Eén scherm onder Beheer, Mensen en rollen: "Mandaatregeling".
- Zien welke regeling gekozen is, welke versies er zijn, welke is vastgesteld en sinds wanneer.
- Lezen wat de regeling zegt: de tekst van haar artikelen.
- Per functie zien tot welk bedrag het mandaat reikt en of de functie mag vaststellen, uitgerekend door de engine.
- Proberen: een functie en een bedrag kiezen en de uitkomst zien, met artikel, vingerafdruk van de regeling, versie van de engine en de volledige receipt.
- De eigenaar stelt een versie vast; de beheerder (voor een vaststelling) of de eigenaar (erna) kiest de regeling.
- Een eigen pagina in de documentatie, ook in het ontwikkelportaal.

## Geen doel

- Regelingen schrijven of wijzigen in grip. Dat gebeurt in de editor van RegelRecht, in een traject op de repo van grip (keuze A van de opdrachtgever, 29 november 2026); dat traject wacht op contact met het team van RegelRecht.
- Een vaststelling intrekken. HR intrekken via dit scherm.

## Anti-doel

- Het scherm beslist niets. Een proef laat geen feit, auditregel of toestemming na, en `decide` leest nooit een proef.
- Geen uitkomst zonder engine: kan de engine niet draaien, dan zegt het scherm dat, en toont het geen bedragen.

## Aanpak

Gekozen: de engine die in het image van grip zit, via nieuwe leesroutes onder `/api/instance-settings/mandate-regulation`. Overwogen en niet gekozen:

- De engine in de browser (WASM, zoals de editor van RegelRecht): dan rekent het scherm met iets anders dan `decide`, en is de uitkomst niet die van grip.
- Alleen een link naar de editor van RegelRecht: die rekent pas in een traject met login, en toont dan niet wat grip met de uitkomst doet.

## Wie

- Lezen en proberen: wie `read_mandate_regulation` heeft, de eigenaar van de organisatie en de beheerder.
- Vaststellen: `adopt_mandate_regulation`, de eigenaar.
- Kiezen: `choose_mandate_regulation`, zoals de instelling nu al afdwingt. Het antwoord krijgt `may_choose`, zodat het scherm alleen aanbiedt wat mag.

## Het scherm

```
Mandaatregeling                                        [Stel vast]
Mandaatregeling voorbeeld · geldt sinds 1 jan 2026, vastgesteld door directeur-generaal
                                                       [Kies regeling] (menu)

Versies
  Geldig vanaf   Vingerafdruk   Vastgesteld
  1 jan 2026     a45deb5e       vanaf 1 jan 2026

Wat de regeling zegt                 (versie die geldt, anders de nieuwste)
  Artikel 1  <tekst>

Mandaat per functie
  Functie              Tot          Mag vaststellen
  Directeur-generaal   € 10.000.000 ja
  Teamleider           € 15.000     nee
  Projectleider        geen mandaat           (functie in de organisatie, niet in de regeling)

Proberen
  Functie [combobox]  Bedrag [€]  Versie [select]  [Reken uit]
  -> Dekt het mandaat: nee. Tot € 15.000. Artikel 1 van mandaatregeling_voorbeeld, versie 1 jan 2026.
     Vingerafdruk a45deb5e…, engine RegelRecht 0.3.0.   [Technische details] (receipt in een paneel)
```

Zonder gekozen regeling toont het scherm alleen de keuze. Kan de engine niet draaien, dan staat op de plek van de bedragen en de uitkomst een waarschuwing.

## Backend

- `GET /api/instance-settings/mandate-regulation` krijgt erbij: `available` (de regelingen die er zijn), `may_choose`, en `in_force` (de versie die vandaag geldt, of leeg).
- `GET /api/instance-settings/mandate-regulation/versions/{valid_from}`: de artikelen (nummer en tekst) en per functie het maximum en `mag_vaststellen`. De functies zijn die de regeling noemt (de waarden waarmee een voorwaarde `$functie` vergelijkt) en de functies die mensen vandaag hebben maar die de regeling niet noemt. Weigert met 503 als de engine niet draait.
- `POST /api/instance-settings/mandate-regulation/trials` met versie, functie en bedrag in centen: `mandaat_dekt`, `maximum`, `mag_vaststellen`, het artikel, de versie, de SHA-256 van grip, de versie van de engine en de receipt. Geen feit, geen auditregel.
- Alle velden in klasse MASTER_DATA, met een lektest per nieuw veld.

## Documentatie

- Nieuwe pagina `docs/mandaten.md`, in het hoofdstuk Techniek van het ontwikkelportaal: hoe een mandaat werkt (regeling, functie, vaststellen, `decide`, receipt), hoe de engine in het image komt, het scherm, en RegelRecht in de keten (de editor, het traject op de repo van grip, wat daarvoor nodig is).
- `toegang.md`: de nieuwe routes en velden. `openstaand.md`: het punt "Een scherm om een mandaatregeling vast te stellen" vervalt; een punt voor het traject bij RegelRecht komt erbij.

## Aan de bouwer

De indeling binnen de bouwstenen van `docs/ontwerp.md`, de woorden op het scherm, hoe de receipt wordt getoond, en de route naar het scherm (`/beheer/mandaatregeling`, mijn keuze).
