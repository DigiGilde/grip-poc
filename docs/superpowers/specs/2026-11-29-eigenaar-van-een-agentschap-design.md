# De eigenaar van een agentschap leest mee

*Ontwerp, 29 november 2026. De kern is goedgekeurd door de eigenaar van grip; keuzes van de ontwerper staan in hoofdstuk 6.*

## 1. Waarom

Het Ministerie van BZK is de eigenaar van het agentschap ODI. De Regeling agentschappen 2024 noemt die rol continuïteitsverantwoordelijke (vroeger: eigenaar). Dat is de SG of diens plaatsvervanger. Bij ODI treedt met mandaat de plaatsvervangend DG Vastgoed en Bedrijfsvoering Rijk op (Organisatiebesluit BZK 2025, art. 14). De continuïteitsverantwoordelijke keurt de begroting, de tarieven, het jaarplan en de jaarrekening van het agentschap goed (Regeling agentschappen 2024, art. 6 lid 4).

Om dat te doen, wil hij zien wat het agentschap doet. Maar ongeveer 54% van de omzet van ODI komt van andere ministeries (BZK-begroting 2026, par. 5.4). Die ministeries zijn zelf de opdrachtgever van hun opdrachten. De Regeling schrijft rapportage per opdracht nergens voor, en ze wil de rollen gescheiden houden om belangenverstrengeling te voorkomen (toelichting art. 6). De begroting van een agentschap toont de baten per productgroep en naar herkomst: moederdepartement, overige departementen, derden (Rijksbegrotingsvoorschriften 2026, model 1.35).

Besluit van de eigenaar van grip (29 november 2026): BZK wordt de eigenaar van ODI in grip. Alleen de continuïteitsverantwoordelijke leest mee. Per opdracht ziet hij alleen de opdrachten waarvan BZK zelf de opdrachtgever is; de rest ziet hij samengeteld, per opdrachtgever en per merk. Hij hoeft niet alle opdrachten te zien. Dat later instelbaar maken kan, maar hoeft nu niet.

## 2. Doelen

- Een nieuwe verhouding tussen twee instanties: eigenaar en agentschap. Ze staat naast moeder en dochter (ADR 0016, ADR 0064), en vervangt die niet.
- Het agentschap geeft zijn eigenaar:
  - per opdracht de klassen A en B, alleen van opdrachten waarvan de eigenaar de opdrachtgever is;
  - van alle andere opdrachten alleen totalen, per groep opdrachtgevers en per merk.
- Bij de eigenaar leest alleen de continuïteitsverantwoordelijke dat, onder Geld, Onderdelen.
- In de voorbeelddata: BZK is eigenaar van ODI, met een persoon in de rol van continuïteitsverantwoordelijke, en ODI heeft opdrachten van meer dan één opdrachtgever en voor meer dan één merk.

## 3. Geen doelen

- Geen instelling om de eigenaar meer of minder te laten zien. Dat kan later.
- Geen goedkeuring van begroting, tarieven, jaarplan of jaarrekening in grip. Alleen meelezen.
- Geen kleindochters: wat DigiGilde aan ODI doorgeeft, gaat niet door naar BZK.
- Moeder en dochter veranderen niet. MOZa blijft aan BZK alles geven wat het nu geeft, en DigiGilde blijft dat aan ODI geven.

**Mislukt, ook als het technisch werkt:** als de eigenaar een opdracht van een ander ministerie herkent, met naam, bedragen of periode. Dat kan ook via een groep met maar één opdracht.

## 4. Hoe het werkt

### 4.1 De verhouding in het register

- Er komt een nieuwe rol voor een peer. Bij het agentschap heet de peer van de eigenaar `owner`, en bij de eigenaar heet de peer van het agentschap `agency`. In de UI heten ze "Eigenaar" en "Agentschap".
- Een peer heeft één rol. Net als moeder en dochter geldt een eigenaar of agentschap ook als tegenpartij: opdrachten, offertes en akkoorden tussen BZK en ODI blijven gaan zoals nu. Waar de code letterlijk op `counterpart` test, moeten `owner` en `agency` meetellen. De bouwer controleert elke plek.
- De peer van het agentschap bij de eigenaar krijgt een veld: de functie die er continuïteitsverantwoordelijke is (`continuity_function`, vrije tekst, bijvoorbeeld "plaatsvervangend directeur-generaal Vastgoed en Bedrijfsvoering Rijk"). Dat is geen instelling van wat je ziet, maar wie het mag zien. Dat volgt uit het organisatiebesluit, en dat verschilt per agentschap.
- Dat veld vult niet de beheerder in, maar wie de organisatie leidt: dezelfde persoon die een mandaatregeling vaststelt (`is_organisation_owner`, ADR 0063). Anders kan een beheerder zijn eigen functie invullen en zichzelf zo lezer maken. Elke wijziging komt in het auditlog, met wie het wijzigde.

### 4.2 Wat het agentschap geeft

- Een nieuwe operatie in `grip-opdrachtverkeer`: `getOwnerOverview`, `GET /doorgifte/eigenaar`, `x-grip-caller: owner`, klassen A en B. Het contract gaat naar 1.3.0, met een nieuw schema `doorgifte-eigenaar`, een voorbeeld, en de termen in `docs/termen.md`.
- **Welke opdrachten tellen:** alleen opdrachten waarvan het agentschap de opdrachtnemer is, zelf of via een merk zonder eigen grip (zie hieronder). Een opdracht die het agentschap zelf aan een ander geeft, en een interne opdracht, zijn geen werk voor een opdrachtgever en tellen niet.
- **Een merk** is een eenheid onder het agentschap zonder eigen grip: een organisatie met `parent_id` naar het agentschap en zonder `instance_uri`, zoals de Rijksconsultants bij de echte ODI. Een eenheid met een eigen grip, zoals Voorbeeldgilde, is een dochter. Haar werk staat in haar eigen grip en telt niet mee (geen kleindochters).
- Het antwoord heeft een `peilmoment` en drie delen:
  - `eigen`: de opdrachten waarvan de eigenaar de opdrachtgever is, in dezelfde vorm als een resultaat van `getHandoverAssignments` (opdracht, offertebedrag, begroot, uitputting, beschikbaar). "De eigenaar is de opdrachtgever" betekent dat het `instance_uri` van de opdrachtgever gelijk is aan het basisadres van de peer van de eigenaar, zoals `peer_is_client_of`.
  - `per_opdrachtgever`: de andere opdrachten, in twee groepen:
    - `overheid`: opdrachtgevers die in het register van overheidsorganisaties staan (de organisatie heeft een TOOI-URI);
    - `derden`: de rest.
  - `per_merk`: dezelfde andere opdrachten, per opdrachtnemer: het agentschap zelf of een merk, met naam en `unit_key`.
- De eigen opdrachten staan dus niet in de totalen; ze staan per stuk onder `eigen`. Zo kan de eigenaar niet een bekende opdracht van een groep aftrekken.
- Per groep staan het aantal lopende opdrachten (aanvaard en in uitvoering) met begroot en uitgeput, en het aantal potentiële (aanvraag en offerte) en afgeronde opdrachten, zonder bedragen.
- **Bedragen alleen per merk:** `per_opdrachtgever` toont alleen aantallen. Twee indelingen met bedragen over dezelfde opdrachten laten een kleine groep terugrekenen uit het verschil tussen de indelingen, ook na onderdrukking (bevinding van de beveiligingscontrole, 29 november 2026). Per merk zegt meer over het agentschap, dus daar staan de bedragen.
- **Kleine groepen:** een merk met één of twee lopende opdrachten met een bedrag toont alleen het aantal, zonder bedragen. De grens telt de opdrachten met een bedrag, niet alle lopende: anders staat één opdracht met een bedrag tussen twee zonder. Zolang de verborgen merken samen één of twee opdrachten met een bedrag hebben, verliest ook het kleinste andere merk zijn bedragen. Zo isoleert ook wie het totaal van elders kent geen enkele opdracht.
- Een opdracht die niet te prijzen is, telt mee in het aantal en niet in de bedragen. De groep zegt hoeveel dat er zijn (`zonder_bedrag`), zodat een te laag totaal niet stil blijft.
- De beslissing aan de kant van het agentschap loopt via `decide()`. Een peer met rol `owner` leest A en B van een opdracht alleen als hij de opdrachtgever is. Net als bij `parent` geldt de schakelaar voor financiële inzage (`financial_inspection`) dan niet: de Regeling agentschappen geeft de eigenaar het recht. De totalen zijn een eigen resource (`agency_totals`, klasse B) die alleen `owner` leest. `getHandoverAssignments` blijft alleen voor `parent`.

### 4.3 Wie bij de eigenaar leest

- Op Geld, Onderdelen staat het agentschap als eigen blok, naast de dochters.
- Lezen mag alleen wie op de dag van lezen de functie heeft die de peer van het agentschap als `continuity_function` noemt. De vergelijking negeert hoofdletters en dubbele spaties, net als bij "directeur" (ADR 0064). De reden in de beslissing is `relation:continuity`.
- De lezers van alle cijfers en de lijn van de opdrachtgever (ADR 0064) lezen een agentschap niet. De eigenaar van een opdracht aan ODI volgt die al als opdrachtgever.
- In de sessie geeft dezelfde vlag `reads_children` Geld in de balk, als die persoon een agentschap leest.

### 4.4 Het scherm

- Het blok voor het agentschap heeft als titel de naam van het agentschap, met "Stand van {datum}".
- Onder **Van ons** staan de eigen opdrachten, zoals bij een dochter: Lopend, Potentieel en Afgerond.
- Onder **Andere opdrachtgevers** staat per groep een rij met het aantal. Onder **Per merk** staat per merk een rij met het aantal, en `KeyFigures` met Begroot en Uitgeput als die er zijn. Een merk zonder bedragen toont alleen het aantal, zonder uitleg waarom.
- Als het agentschap niet te bereiken is: dezelfde melding als bij een dochter.

### 4.5 Voorbeelddata en uitrol

- **BZK:** Vera Vastgoed (`vera.vastgoed`), met de functie "plaatsvervangend directeur-generaal Vastgoed en Bedrijfsvoering Rijk" en de SG als leidinggevende. De peer ODI krijgt rol `agency` en die functie als `continuity_function`.
- **ODI:** de peer BZK krijgt rol `owner`.
- **Extra opdrachten bij ODI:**
  - opdrachten van EZK voorbeeld (overheid) en van een stichting zonder TOOI-URI (derden);
  - twee merken zonder eigen grip onder ODI, bijvoorbeeld "Rijksconsultants voorbeeld" en "Intercoach voorbeeld", met opdrachten waarvan zij de opdrachtnemer zijn;
  - genoeg lopende opdrachten dat één groep boven de grens van drie komt en één eronder blijft, zodat ook de tweede onderdrukking te zien is.
- **Uitrol:** `deploy/local/fsc-bootstrap.sh` en `deploy/zad/fsc/bootstrap.sh` (`b o agency`, `o b owner`), met de documentatie in `docs/uitrol-zad.md`.
- **Afstemming:** de sessie van de mandaatbesluiten (issue-24) zet Vera Vastgoed, de SG (Sanne Secretaris) en de plaatsvervangend SG (Pieter Plaatsvervanger) in `datasets/bzk.py`. De bouw raakt dat bestand niet aan, behalve de peer, en begint aan de voorbeelddata van BZK pas als die PR op main staat.

### 4.6 Documentatie

- Een nieuwe ADR: "De eigenaar van een agentschap leest de eigen opdrachten en totalen".
- ADR 0064 zegt nu dat ODI bij BZK geen dochter is. Die zin blijft waar, maar krijgt een verwijzing naar de nieuwe ADR.
- `docs/toegang.md`: de rij Eigenaar in de matrix, en de nieuwe resource.
- `docs/instanties/bzk.md`, `odi.md`, `docs/instanties.md`: de koppeling en wat de demo nu volgt.
- De personas die het raakt, plus een persona voor de plaatsvervangend DG.

## 5. Wat de bouwer zelf kiest

- De namen in de code, binnen de regels van `docs/domein.md`.
- Of de groepen in één query of per opdracht worden opgeteld, zolang de rekenregels uit `grip.calc` komen.
- De volgorde van de groepen en de merken op het scherm.
- De tests met twee instanties, volgens `tests/federation/test_two_instances.py`.

## 6. Keuzes van de ontwerper (te valideren door de eigenaar)

1. Een eigen rol (`owner` en `agency`) in plaats van een moeder met beperkingen. Dan blijven moeder en dochter zoals ze zijn, en is "geen instelling" waar.
2. Wie continuïteitsverantwoordelijke is, staat bij de peer van het agentschap als functie. Het organisatiebesluit bepaalt het, en per agentschap kan het anders zijn. Wie de organisatie leidt vult het in, niet de beheerder, en het auditlog houdt bij wie het wijzigde.
3. Alleen de continuïteitsverantwoordelijke leest. De lezers van alle cijfers bij BZK lezen een agentschap niet.
4. De groepen van andere opdrachtgevers zijn overheid (in het register) en derden. De Rijksbegrotingsvoorschriften spreken van overige departementen en derden. Grip kan een departement niet betrouwbaar herkennen, dus overheid staat voor overige departementen.
5. De eigen opdrachten staan alleen per stuk, niet in de totalen. Bedragen staan alleen per merk; per opdrachtgever staan alleen aantallen (gewijzigd na de beveiligingscontrole, 29 november 2026). Een merk met één of twee lopende opdrachten met een bedrag toont geen bedragen, en zolang de verborgen merken samen één of twee opdrachten met een bedrag hebben, verliest ook het kleinste andere merk zijn bedragen.
6. Alleen opdrachten waarvan het agentschap opdrachtnemer is tellen mee. Een merk is een eenheid zonder eigen grip; een eenheid met een eigen grip, zoals Voorbeeldgilde, is een dochter en telt niet mee.
7. De eigenaar krijgt klasse B van zijn eigen opdrachten ook als de financiële inzage bij de peer uit staat, net als een moeder.
