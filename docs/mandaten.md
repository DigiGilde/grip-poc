# Mandaten en RegelRecht

Wie een ontvangen offerte mag aanvaarden, volgt uit een mandaatregeling in het formaat van RegelRecht, uitgevoerd door de engine van RegelRecht in grip. Het besluit staat in [ADR 0063](adr/0063-een-mandaat-volgt-uit-regeling-en-functie.md) en het ontwerp van het scherm in de [spec](superpowers/specs/2026-11-29-scherm-mandaatregeling-design.md); hier staat hoe het werkt en waar je het ziet.

## Wat een mandaat in grip is

- Een **regeling** is een YAML-bestand per versie, `backend/regels/<regeling>/<geldig-vanaf>.yaml`. Ze zegt per functie tot welk bedrag een persoon een ontvangen offerte aanvaardt (`maximum`, `mandaat_dekt`) en welke functies een versie mogen vaststellen (`mag_vaststellen`).
- Een **functie** legt HR vast bij een persoon. Alleen een functie die precies zo in de regeling staat, geeft een mandaat.
- **Vaststellen** is de handeling van de eigenaar van de organisatie: een versie gaat in vanaf een datum, met de SHA-256 van het bestand. Wijkt het bestand later af, dan rekent grip er niet mee.
- Elke toegangsbeslissing loopt via `decide`. Voor een ontvangen offerte vraagt `decide` de engine, en de reden is `mandate:<regeling>@<geldig-vanaf>`. De regels staan in [toegang](toegang.md).
- Bij een besluit op een mandaat zegt het [bewijs](bewijs.md) onder `bevoegdheid` welke regeling en versie golden.

## De engine in het image

De engine is de `evaluate`-CLI van RegelRecht. Er is geen uitgave die het huidige schema leest, dus `backend/Dockerfile` bouwt haar uit de broncode, op de commit die `backend/regels/engine.toml` vastlegt (met de versie van de toolchain en van het schema). Een test houdt die twee gelijk. Kan de engine niet draaien, dan is er geen eigenaar en geen mandaat: grip weigert (fail closed).

## Het scherm

Beheer, Mandaatregeling (`/beheer/mandaatregeling`), voor de eigenaar van de organisatie en de beheerder. Het scherm toont:

- de gekozen regeling en welke versie vandaag geldt;
- de versies, met het bestandskenmerk (de SHA-256) en vanaf wanneer ze zijn vastgesteld;
- wat de regeling zegt, per artikel;
- de machineleesbare regeling van die versie, uitklapbaar, zoals de server het bestand leest;
- het mandaat per functie, ook voor een functie die mensen nu hebben maar de regeling niet noemt.

De eigenaar stelt een versie vast (`Stel vast`); de beheerder kiest de eerste regeling. Een versie waarvan het bestand afwijkt van wat is vastgesteld, krijgt een waarschuwing. De routes staan in [toegang](toegang.md).

## Proberen

Onderaan het scherm kies je een functie, een bedrag en een versie, en de engine antwoordt of het mandaat dat bedrag dekt, tot welk bedrag, of de functie mag vaststellen en volgens welk artikel. De proef beslist niets en laat niets achter: er wordt niets vastgesteld of vastgelegd. Daarom mag dit veld openstaan (zie [ontwerp van de schermen](ontwerp.md)).

Onder Technische details staat de receipt: wat de engine teruggaf, met de invoer, de regeling met haar versie en de uitkomst.

## Het voorbeeld

De voorbeeldregeling is [`backend/regels/mandaatregeling_voorbeeld/2026-01-01.yaml`](https://github.com/DigiGilde/grip-poc/blob/main/backend/regels/mandaatregeling_voorbeeld/2026-01-01.yaml). Voor de handeling `offerte_aanvaarden` geeft ze per functie een maximum; een functie die ze niet noemt krijgt 0.

| Functie | Maximum |
|---|---|
| directeur-generaal | € 10.000.000 |
| directeur agentschap | € 5.000.000 |
| directeur | € 2.000.000 |
| manager organisatie-eenheid | € 500.000 |
| productmanager | € 145.000 |
| programmadirecteur | € 50.000 |
| afdelingshoofd | € 30.000 |
| teamleider | € 15.000 |

Alleen de directeur-generaal en de directeur agentschap mogen de regeling vaststellen.

Kijk op DigiGilde voorbeeld: kies in het accountmenu de voorbeeldpersoon Gwen Generaal (directeur-generaal, eigenaar van de organisatie) en ga naar Beheer, Mandaatregeling. Drie proeven:

| Functie | Bedrag | Uitkomst |
|---|---|---|
| teamleider | € 15.000 | gedekt: het bedrag is gelijk aan het maximum (`LESS_THAN_OR_EQUAL`) |
| teamleider | € 15.000,01 | niet gedekt: boven het maximum |
| beleidsmedewerker | elk bedrag | niet gedekt: de regeling noemt de functie niet, het maximum is 0 en het scherm toont Geen mandaat |

## RegelRecht in de keten

- De editor van RegelRecht staat op `https://editor.regelrecht.rijks.app`, de documentatie op `https://docs.regelrecht.rijks.app`.
- De keuze (29 november 2026): de gehoste editor gebruiken, met een traject op de repository van grip, zodat een taalmodel regelingen kan schrijven en collega's ze nalezen en aanpassen. Het contact met het team van RegelRecht moet nog worden gelegd; tot dan is er geen traject en bewerk je de bestanden in de repository.
- Zelf een editor draaien is niet gebouwd. Een proef met het image `ghcr.io/minbzk/regelrecht-editor` (alleen amd64) liet zien:
  - zonder aanmelding en zonder database start de editor en toont hij een regeling uit een lokale bron, met artikel 1 en het label Machine; de API noemt de uitkomsten `maximum`, `mandaat_dekt` en `mag_vaststellen`;
  - scenario's (Gherkin in `<regeling>/scenarios/`, stappen uit `bdd/grammar.yaml` van RegelRecht) en bewerken kunnen alleen in een traject, en dat vraagt een aanmelding; dat is niet beproefd.
- Uit de code van RegelRecht (niet beproefd tegen GitHub): een traject werkt op een eigen GitHub-repository met een subpad. Onder dat subpad moet een bestand minstens drie mappen diep staan, `<laag>/<regeling>/<datum>.yaml`. Het `backend/regels/<regeling>/<datum>.yaml` van grip wordt dan waarschijnlijk zonder melding overgeslagen. Uitwegen zijn het subpad `backend` of een laagmap zoals `backend/regels/beleidsregel/`. Notities van een traject staan in `annotations/` in de root. Schrijven vraagt een token met schrijfrecht: een servicetoken van de beheerder van RegelRecht, of een persoonlijke koppeling met GitHub als hun omgeving die aanzet. De basisbranch moet bestaan.

Open punten staan in [wat op iemand wacht](openstaand.md).
