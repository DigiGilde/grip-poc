# Documentatie van grip

Grip legt vast hoe een organisatie binnen de Rijksoverheid een opdracht uitvoert: van de begroting en de offerte tot de inzet van mensen, de maandafsluiting en wat er gefactureerd moet worden. Elke organisatie draait een eigen instantie; instanties wisselen aanvragen, offertes en akkoorden met elkaar uit. Een opdracht verwijst naar de plek in een beleidscorpus waar ze uit voortkomt, zodat zichtbaar blijft waarom het werk gebeurt.

## Hoe de documentatie is opgebouwd

| Soort | Waar | Wat je er vindt |
|---|---|---|
| Het geheel | [architectuur](architectuur.md), [domein](domein.md), [toegang](toegang.md) | Hoe grip in elkaar zit, de begrippen en rekenregels, en wie wat mag |
| Hoe het samen werkt | [scenario's](scenarios.md) | Scenario's met voorbeeldpersonen: een stuk werk stap voor stap, ook over meer organisaties |
| De voorbeeldinstanties | [instantieboek](instanties.md) | Het instantieboek: de zeven instanties van de demo, elk met haar rol in het stelsel, haar koppelingen en wie er werkt |
| De stand | [plan](plan.md), [wat op iemand wacht](openstaand.md), [rondgang door de interface](rondgang.md) | Wat er gebouwd is, wat op iemand wacht, en wat een rondgang door de schermen opleverde |
| Per onderwerp | de overige pagina's in deze map | Een onderwerp per pagina: taken, werkstromen, bewijs, aanmelden, meldingen, teksten |
| Besluiten | [besluiten](adr/README.md) | Elk besluit dat anderen bindt, met context, besluit en gevolgen |
| Schermen | [ontwerp van de schermen](ontwerp.md), [het merk van grip](merk.md), [visuele hiërarchie](hierarchie/), [toegankelijkheid](toegankelijkheid.md) | De regels voor een scherm, het merk, de doorloop op visuele hiërarchie met beelden voor en na, en wat er aan toegankelijkheid is getest met het concept van de verklaring |
| Snelheid | [snelheid op ware grootte](snelheid.md) | Meten op een database van ware grootte (`just seed-scale`, `just check-speed`), het budget en wat er nog boven zit |

De code is Engels, de schermen en deze documentatie zijn Nederlands. Welke codenaam bij welk woord op het scherm hoort staat in de begrippenlijst van [domein](domein.md).

Dezelfde pagina's, de besluiten en het personaboek staan ook opgemaakt en doorzoekbaar in het ontwikkelportaal, met een link naar de instanties van de demo. Hoe je het lokaal draait staat bij [lokale omgeving](lokaal.md#ontwikkelportaal), de startpagina op ZAD bij [uitrollen op ZAD](uitrol-zad.md#startpagina-het-ontwikkelportaal).

## Waar begin je

**Je wilt het lokaal draaien**

1. [lokaal starten](../README.md#lokaal-starten): grip draaien in een paar opdrachten.
2. [lokale omgeving](lokaal.md): de omgeving zoals die op het platform draait, met een echte login en met FSC tussen twee instanties.
3. [import uit Grist](import-grist.md): als je de gegevens uit het Grist-document wilt overnemen.

**Je beslist erover**

1. [plan](plan.md): wat er staat, wat niet, en wat niet is aangetoond.
2. [wat op iemand wacht](openstaand.md): de beslissingen en vragen die op iemand wachten, per persoon of partij.
3. [rondgang door de interface](rondgang.md): wat het zelf gebruiken van grip opleverde.
4. [werkstromen](werkstromen.md): de praktijkgevallen en hoe grip ze ondersteunt.
5. [scenario's](scenarios.md): hoe grip een stuk werk tussen organisaties draagt, met voorbeeldpersonen.

**Je bouwt eraan**

1. [werken in deze repo](../CLAUDE.md): de regels, kort.
2. [architectuur](architectuur.md) en [domein](domein.md).
3. [toegang](toegang.md): de beslisfunctie en de gegevensklassen.
4. [taken](taken.md) en [werkstromen](werkstromen.md): feiten, taken en het verloop van een zaak.
5. [gebeurtenissen](gebeurtenissen.md): de stroom waar alles in landt, en de [kroniek van een opdracht](kroniek.md): de feiten op het pad naar een opdracht, waar de tabellen en elke eerdere stand uit volgen.
6. [ontwerp van de schermen](ontwerp.md): hoe een scherm wordt opgebouwd en wanneer het af is.
7. [besluiten](adr/README.md): waarom het zo is.

**Je gaat over beveiliging of privacy**

1. [beveiliging](beveiliging.md): wat een doorlichting als aanvaller vond, wat is hersteld, wat open staat en wat de organisatie en het platform zelf moeten regelen.
2. [toegang](toegang.md): gegevensklassen, de matrix en hoe ze wordt afgedwongen en getest.
3. [gebeurtenissen](gebeurtenissen.md): het logboek, de keten tegen ongemerkt wijzigen, inzage, bewaren en wissen, en de verhouding tot Logboek Dataverwerkingen.
4. [inloggen met SSO Rijk](sso-rijk.md): aanmelden, wat grip uit een aanmelding leest en wanneer het weigert.
5. [bewijs van een besluit](bewijs.md): wat een bewijs van een akkoord aantoont en wat niet.
6. [passkeys en grip installeren](passkeys-en-installeren.md) en [meldingen](meldingen.md): wat op een apparaat wordt bewaard en wat er over de lijn gaat.
7. [de offerte als document](offerte-document.md) en [vacatureteksten](vacatureteksten.md): wat naar een taalmodel gaat en wat nooit.

**Je bent van het platform**

1. [lokale omgeving](lokaal.md): de processen van een instantie en wat lokaal is aangetoond.
2. [wat op iemand wacht](openstaand.md#het-platformteam), het deel voor het platformteam: FSC, mail, meldingen en de instellingen van de identiteitsprovider.
3. [inloggen met SSO Rijk](sso-rijk.md): de verzoeken voor de eigen client van grip.

**Je bent jurist**

1. [bewijs van een besluit](bewijs.md), met onderaan de vragen.
2. De besluiten [bewijs van een akkoord](adr/0029-bewijs-van-een-akkoord.md) (ADR 0029), [het bestand van een offerte ligt vast](adr/0030-het-bestand-van-een-offerte-ligt-vast.md) (ADR 0030) en [een stap overnemen geeft geen recht](adr/0048-een-stap-overnemen-geeft-geen-recht.md) (ADR 0048).
3. [toegang](toegang.md): welke persoonsgegevens er zijn en wie ze ziet.

**Je bent van de financiële administratie**

1. [ADR 0039](adr/0039-afsluiten-per-maand-aanleveren-per-periode.md): afsluiten per maand, aanleveren per factuurperiode, en de vragen aan jullie.
2. [ADR 0047](adr/0047-een-naverrekening-is-een-opgeslagen-verschil-per-factuurperiode.md): wat er gebeurt als een prijs achteraf verandert.
3. [domein](domein.md), de woorden aangeleverd, gefactureerd, factuurverzoek en naverrekening.

## Alle pagina's

| Pagina | Onderwerp |
|---|---|
| [architectuur](architectuur.md) | Domeinen, identiteit, opdrachtverkeer, context uit het corpus, tekenen, en hoe de delen van grip samenhangen |
| [bouwstenen](bouwstenen.md) | Welke standaarden en bouwstenen grip toepast, waar, en de bron: FSC, FTV, API Design Rules, CloudEvents, Logboek Dataverwerkingen en meer |
| [domein](domein.md) | Begrippen, datamodel, rekenregels R1 t/m R14, tarieven in de tijd, migratie vanuit Grist |
| [toegang](toegang.md) | Rechten, relaties, gegevensklassen, de matrix, scheiding van taken, wat het scherm zegt als iets niet mag |
| [plan](plan.md) | De stand per stap van het plan, en wat er buiten het plan is gebouwd |
| [wat op iemand wacht](openstaand.md) | Wat op een beslissing of antwoord wacht, per persoon of partij |
| [rondgang door de interface](rondgang.md) | Bevindingen uit het zelf doorlopen van grip, en hun stand |
| [ontwerp van de schermen](ontwerp.md) | Wanneer een scherm af is, de bouwstenen, vaste woorden, navigatie, iconen, meten |
| [het merk van grip](merk.md) | Het productmerk naast de organisatie, naam, zin en toon |
| [evaluatie van het hoofdmenu](navigatie-evaluatie.md) | Wat in het menu hoort, met bewijs en varianten; de keuze is herzien in ADR 0055 |
| [visuele hiërarchie](hierarchie/) | De doorloop op visuele hiërarchie, per gebied, met beelden |
| [taken](taken.md) | Feiten, taken en het plan; wat een taak vertelt |
| [werkstromen](werkstromen.md) | Praktijkgevallen, het verloop van een zaak, stappen en taken, wat nog niet kan |
| [gebeurtenissen](gebeurtenissen.md) | De stroom van gebeurtenissen, geschiedenis, "wat is er gebeurd", logboek |
| [bewijs van een besluit](bewijs.md) | Het bewijs van een akkoord en hoe je het controleert |
| [mandaten en RegelRecht](mandaten.md) | Wie een ontvangen offerte mag aanvaarden: mandaatregeling, het scherm, de proef en RegelRecht |
| [inloggen met SSO Rijk](sso-rijk.md) | Aanmelden via het platform en SSO Rijk |
| [passkeys en grip installeren](passkeys-en-installeren.md) | Passkeys en grip als installeerbare applicatie |
| [meldingen](meldingen.md) | Meldingen op het eigen apparaat |
| [de offerte als document](offerte-document.md) | De offerte als document en als brief, afzender, standaardteksten |
| [vacatureteksten](vacatureteksten.md) | Standaardteksten per rol en de tekst als werk |
| [rollen](rollen.md) | De lijst van rollen en waar ze vandaan komt |
| [organisaties](organisaties.md) | Het register van overheidsorganisaties |
| [koppeling met Wies](wies.md) | De koppeling met Wies |
| [lokale omgeving](lokaal.md) | De lokale omgeving en wat ermee is aangetoond |
| [uitrollen op ZAD](uitrol-zad.md) | Uitrollen op ZAD: eerst een voorbeeldinstantie, dan een echte |
| [import uit Grist](import-grist.md) | De import uit het Grist-document |
| [personaboek](personas/README.md) | Het personaboek: wie met grip werkt, met een vaste code per persona |
