# 0066 De eigenaar van een agentschap leest de eigen opdrachten en totalen

Status: voorgesteld (2026-11-29)

## Context

Het Ministerie van BZK is de eigenaar van het agentschap ODI. De Regeling agentschappen 2024 noemt die rol continuïteitsverantwoordelijke; vroeger heette dat eigenaar. Dat is de SG of diens plaatsvervanger. Bij ODI treedt met mandaat de plaatsvervangend DG Vastgoed en Bedrijfsvoering Rijk op (Organisatiebesluit BZK 2025, art. 14). De continuïteitsverantwoordelijke keurt de begroting, de tarieven, het jaarplan en de jaarrekening van het agentschap goed (Regeling agentschappen 2024, art. 6 lid 4). Om dat te doen, wil hij zien wat het agentschap doet.

Ongeveer 54% van de omzet van ODI komt van andere ministeries (BZK-begroting 2026, par. 5.4). Die zijn zelf de opdrachtgever van hun opdrachten. De Regeling schrijft rapportage per opdracht nergens voor en houdt de rollen gescheiden om belangenverstrengeling te voorkomen (toelichting bij art. 6). De begroting van een agentschap toont de baten per productgroep en naar herkomst: moederdepartement, overige departementen en derden (Rijksbegrotingsvoorschriften 2026, model 1.35).

In grip kende een instantie een andere als tegenpartij, moeder of dochter (ADR 0016). Een moeder leest alle opdrachten van een dochter (ADR 0064). BZK was voor ODI alleen opdrachtgever: als moeder zou BZK de opdrachten van andere ministeries per stuk zien.

De eigenaar van grip besloot op 29 november 2026: BZK wordt in grip de eigenaar van ODI. Alleen de continuïteitsverantwoordelijke leest mee. Per opdracht ziet hij alleen de opdrachten waarvan BZK de opdrachtgever is; de rest ziet hij samengeteld. Dat later instelbaar maken kan, maar hoeft nu niet. De keuzes hieronder maakte de ontwerper; de eigenaar valideert ze.

## Besluit

**Een eigen verhouding.** Naast moeder en dochter komt een verhouding tussen eigenaar en agentschap. Bij het agentschap heeft de peer van de eigenaar de rol `owner`, bij de eigenaar heeft de peer van het agentschap de rol `agency`; in de UI heten ze Eigenaar en Agentschap. Moeder en dochter veranderen niet. Een eigenaar en een agentschap gelden ook als tegenpartij: opdrachten, offertes en akkoorden tussen hen gaan zoals tussen andere instanties.

**Wie leest bij de eigenaar.** De peer van het agentschap noemt de functie van de continuïteitsverantwoordelijke (`continuity_function`). Dat volgt uit het organisatiebesluit en verschilt per agentschap. De functie vult de eigenaar van de organisatie in (ADR 0063), niet de beheerder: anders kan een beheerder zijn eigen functie invullen en zichzelf lezer maken. Elke wijziging komt in het auditlog. De bootstrap van de voorbeeldgroep (ADR 0062) vult alleen een lege functie. Lezen mag alleen wie op de dag van lezen die functie heeft; hoofdletters en witruimte tellen niet mee, zoals bij "directeur" (ADR 0064). De reden in de beslissing is `relation:continuity`. De lezers van alle cijfers en de opdrachtgeverslijn van ADR 0064 lezen een agentschap niet. Het agentschap staat onder Geld, Onderdelen als eigen blok, naast de dochters, en dezelfde vlag `reads_children` zet Geld in de balk.

**Wat het agentschap geeft.** De operatie `getOwnerOverview` (`GET /doorgifte/eigenaar`, contract 1.3.0, schema `doorgifte-eigenaar`) geeft alleen aan een peer met rol `owner`, met de klassen A en B. Het antwoord heeft een peilmoment en drie delen:

- `eigen`: de opdrachten waarvan de eigenaar de opdrachtgever is, per stuk, in dezelfde vorm als `getHandoverAssignments`. De eigenaar is de opdrachtgever als het instantie-adres van de opdrachtgever het basisadres van zijn peer is. Net als bij een moeder geldt de financiële inzage dan niet: de Regeling geeft de eigenaar het recht.
- `per_opdrachtgever`: de andere opdrachten in twee groepen, `overheid` (de organisatie heeft een TOOI-URI) en `derden`, met alleen aantallen.
- `per_merk`: dezelfde andere opdrachten per opdrachtnemer, het agentschap zelf of een merk, met aantallen en de bedragen van de lopende opdrachten.

Alleen opdrachten waarvan het agentschap opdrachtnemer is tellen, zelf of via een merk. Een merk is een eenheid onder het agentschap zonder eigen grip: een organisatie met `parent_id` naar het agentschap en zonder instantie-adres. Een eenheid met een eigen grip, zoals Voorbeeldgilde, is een dochter; haar werk staat in haar eigen grip en telt niet. Een opdracht die het agentschap aan een ander geeft, en een interne opdracht, tellen niet. De eigen opdrachten van de eigenaar staan niet in de totalen. Een opdracht van een andere opdrachtgever aan de kant van de eigenaar staat nergens: niet onder `eigen` en niet in een groep. Dat is de organisatie met het instantie-adres van de eigenaar, elke organisatie die daaronder is vastgelegd (een eenheid of een dochter, via `parent_id`), en een organisatie zonder instantie-adres met de TOOI-URI van de peer van de eigenaar. Zo trekt de eigenaar die opdrachten niet van een groep af. Een opdracht die hij langs een andere weg kent, telt wel mee (zie de bekende grenzen). De totalen zijn een eigen resource (`agency_totals`, klasse B) die alleen een eigenaar leest; `getHandoverAssignments` blijft alleen voor een moeder.

Per groep staan het aantal lopende opdrachten (aanvaard en in uitvoering), potentiële (aanvraag en offerte) en afgeronde (afgerond en verantwoord). Een opdracht die niet te prijzen is, telt mee in het aantal en niet in de bedragen; de groep zegt hoeveel dat er zijn (`zonder_bedrag`).

**Bedragen alleen per merk.** De eerste versie gaf beide indelingen bedragen. De beveiligingscontrole van 29 november 2026 liet zien dat twee indelingen met bedragen over dezelfde opdrachten een kleine groep laten terugrekenen uit het verschil tussen de indelingen, ook na onderdrukking. Daarom heeft alleen de indeling per merk bedragen: die zegt meer over het agentschap.

**Kleine merken.** Een merk met één of twee lopende opdrachten met een bedrag toont alleen aantallen. De grens telt de opdrachten met een bedrag, niet alle lopende: anders staat één opdracht met een bedrag tussen twee zonder. Een merk zonder opdracht met een bedrag heeft geen bedragen en is niet klein. Zolang de verborgen merken samen één of twee opdrachten met een bedrag hebben, verliest ook het kleinste andere merk zijn bedragen, bij gelijke grootte het eerste op sleutel. Zo isoleert ook wie het totaal van elders kent geen enkele opdracht. Het scherm zegt niet waarom een merk geen bedragen heeft.

## Gevolgen

- De continuïteitsverantwoordelijke ziet wat het agentschap doet zonder dat hij een opdracht van een ander ministerie herkent, met naam, bedragen of periode.
- In de voorbeelddata is BZK de eigenaar van ODI: de bootstrap registreert ODI bij BZK als `agency` met de functie "plaatsvervangend directeur-generaal Vastgoed en Bedrijfsvoering Rijk", en BZK bij ODI als `owner`. ODI heeft opdrachten van het Ministerie van EZK voorbeeld en van een stichting zonder TOOI-URI, voor ODI zelf en voor twee merken, Rijksconsultants voorbeeld en Intercoach voorbeeld. Intercoach is klein, en ODI zelf verliest daardoor ook zijn bedragen.
- De eigenaar van de organisatie stelt de functie in op Beheer, Mandaatregeling, onder Agentschappen ([het scherm](../mandaten.md#het-scherm) in mandaten en RegelRecht). Daar ziet hij per agentschap ook wie de functie vandaag heeft; de beheerder ziet hetzelfde en wijzigt niets.
- Er is geen instelling om de eigenaar meer of minder te laten zien, en geen goedkeuring van begroting, tarieven, jaarplan of jaarrekening in grip. Wat DigiGilde aan ODI doorgeeft, gaat niet door naar BZK.
- Bekende grenzen:
  - Een eigenaar die op twee dagen ophaalt, kan de bedragen van één opdracht afleiden als het aantal opdrachten met een bedrag van een merk tussen de twee keer met één verandert. De eigenaar van grip accepteert dat voor nu (29 november 2026).
  - Een opdracht die de eigenaar langs een andere weg kent, telt mee in de totalen van het merk. Voor een eenheid of dochter die bij het agentschap onder de eigenaar is vastgelegd, of die de TOOI-URI van de eigenaar heeft zonder eigen instantie-adres, geldt dat niet meer: die opdrachten staan nergens. Een dochter van de eigenaar die het agentschap niet onder de eigenaar heeft vastgelegd, telt nog mee.
