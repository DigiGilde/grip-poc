# Documentatie van grip

Grip legt vast hoe een organisatie binnen de Rijksoverheid een opdracht uitvoert: van de begroting en de offerte tot de inzet van mensen, de maandafsluiting en wat er gefactureerd moet worden. Elke organisatie draait een eigen instantie; instanties wisselen aanvragen, offertes en akkoorden met elkaar uit. Een opdracht verwijst naar de plek in een beleidscorpus waar ze uit voortkomt, zodat zichtbaar blijft waarom het werk gebeurt.

## Hoe de documentatie is opgebouwd

| Soort | Waar | Wat je er vindt |
|---|---|---|
| Het geheel | [Architectuur](architectuur.md), [domein](domein.md), [toegang](toegang.md) | Hoe grip in elkaar zit, de begrippen en rekenregels, en wie wat mag |
| Hoe het samen werkt | [Scenario's](scenarios.md) | Scenario's met voorbeeldpersonen: een stuk werk stap voor stap, ook over meer organisaties |
| De voorbeeldinstanties | [Instantieboek](instanties.md) | Het instantieboek: de zeven instanties van de demo, elk met haar rol in het stelsel, haar koppelingen en wie er werkt |
| De stand | [Plan](plan.md), [wat op iemand wacht](openstaand.md), [rondgang door de interface](rondgang.md) | Wat er gebouwd is, wat op iemand wacht, en wat een rondgang door de schermen opleverde |
| Per onderwerp | de overige pagina's in deze map | Een onderwerp per pagina: taken, werkstromen, bewijs, aanmelden, meldingen, teksten |
| Besluiten | [Besluiten](adr/README.md) | Elk besluit dat anderen bindt, met context, besluit en gevolgen |
| Schermen | [Ontwerp van de schermen](ontwerp.md), [het merk van grip](merk.md), [visuele hiërarchie](hierarchie/), [toegankelijkheid](toegankelijkheid.md) | De regels voor een scherm, het merk, de doorloop op visuele hiërarchie met beelden voor en na, en wat er aan toegankelijkheid is getest met het concept van de verklaring |
| Snelheid | [Snelheid op ware grootte](snelheid.md) | Meten op een database van ware grootte (`just seed-scale`, `just check-speed`), het budget en wat er nog boven zit |

De code is Engels, de schermen en deze documentatie zijn Nederlands. Welke codenaam bij welk woord op het scherm hoort staat in de begrippenlijst van [domein](domein.md).

Dezelfde pagina's, de besluiten en het personaboek staan ook opgemaakt en doorzoekbaar in het ontwikkelportaal, met een link naar de instanties van de demo. Hoe je het lokaal draait staat bij [lokale omgeving](lokaal.md#ontwikkelportaal), de startpagina op ZAD bij [uitrollen op ZAD](uitrol-zad.md#startpagina-het-ontwikkelportaal).

## Waar begin je

**Je wilt het lokaal draaien**

1. [Lokaal starten](../README.md#lokaal-starten): grip draaien in een paar opdrachten.
2. [Lokale omgeving](lokaal.md): de omgeving zoals die op het platform draait, met een echte login en met FSC tussen twee instanties.
3. [Import uit Grist](import-grist.md): als je de gegevens uit het Grist-document wilt overnemen.

**Je beslist erover**

1. [Plan](plan.md): wat er staat, wat niet, en wat niet is aangetoond.
2. [Wat op iemand wacht](openstaand.md): de beslissingen en vragen die op iemand wachten, per persoon of partij.
3. [Rondgang door de interface](rondgang.md): wat het zelf gebruiken van grip opleverde.
4. [Werkstromen](werkstromen.md): de praktijkgevallen en hoe grip ze ondersteunt.
5. [Scenario's](scenarios.md): hoe grip een stuk werk tussen organisaties draagt, met voorbeeldpersonen.

**Je bouwt eraan**

1. [Werken in deze repo](../AGENTS.md): de regels, kort.
2. [Architectuur](architectuur.md) en [domein](domein.md).
3. [Toegang](toegang.md): de beslisfunctie en de gegevensklassen.
4. [Taken](taken.md) en [werkstromen](werkstromen.md): feiten, taken en het verloop van een zaak.
5. [Gebeurtenissen](gebeurtenissen.md): de stroom waar alles in landt, en de [kroniek van een opdracht](kroniek.md): de feiten op het pad naar een opdracht, waar de tabellen en elke eerdere stand uit volgen.
6. [Ontwerp van de schermen](ontwerp.md): hoe een scherm wordt opgebouwd en wanneer het af is.
7. [Besluiten](adr/README.md): waarom het zo is.

**Je gaat over beveiliging of privacy**

1. [Beveiliging](beveiliging.md): wat een doorlichting als aanvaller vond, wat is hersteld, wat open staat en wat de organisatie en het platform zelf moeten regelen.
2. [Toegang](toegang.md): gegevensklassen, de matrix en hoe ze wordt afgedwongen en getest.
3. [Gebeurtenissen](gebeurtenissen.md): het logboek, de keten tegen ongemerkt wijzigen, inzage, bewaren en wissen, en de verhouding tot Logboek Dataverwerkingen.
4. [Inloggen met SSO Rijk](sso-rijk.md): aanmelden, wat grip uit een aanmelding leest en wanneer het weigert.
5. [Bewijs van een besluit](bewijs.md): wat een bewijs van een akkoord aantoont en wat niet.
6. [Passkeys en grip installeren](passkeys-en-installeren.md) en [meldingen](meldingen.md): wat op een apparaat wordt bewaard en wat er over de lijn gaat.
7. [De offerte als document](offerte-document.md) en [vacatureteksten](vacatureteksten.md): wat naar een taalmodel gaat en wat nooit.

**Je bent van het platform**

1. [Lokale omgeving](lokaal.md): de processen van een instantie en wat lokaal is aangetoond.
2. [Wat op iemand wacht](openstaand.md#het-platformteam), het deel voor het platformteam: FSC, mail, meldingen en de instellingen van de identiteitsprovider.
3. [Inloggen met SSO Rijk](sso-rijk.md): de verzoeken voor de eigen client van grip.

**Je bent jurist**

1. [Bewijs van een besluit](bewijs.md), met onderaan de vragen.
2. De besluiten [bewijs van een akkoord](adr/0029-bewijs-van-een-akkoord.md) (ADR 0029), [het bestand van een offerte ligt vast](adr/0030-het-bestand-van-een-offerte-ligt-vast.md) (ADR 0030) en [een stap overnemen geeft geen recht](adr/0048-een-stap-overnemen-geeft-geen-recht.md) (ADR 0048).
3. [Toegang](toegang.md): welke persoonsgegevens er zijn en wie ze ziet.

**Je bent van de financiële administratie**

1. [ADR 0039](adr/0039-afsluiten-per-maand-aanleveren-per-periode.md): afsluiten per maand, aanleveren per factuurperiode, en de vragen aan jullie.
2. [ADR 0047](adr/0047-een-naverrekening-is-een-opgeslagen-verschil-per-factuurperiode.md): wat er gebeurt als een prijs achteraf verandert.
3. [Domein](domein.md), de woorden aangeleverd, gefactureerd, factuurverzoek en naverrekening.

## Alle pagina's

| Pagina | Onderwerp |
|---|---|
| [Architectuur](architectuur.md) | Domeinen, identiteit, opdrachtverkeer, context uit het corpus, tekenen, en hoe de delen van grip samenhangen |
| [Bouwstenen](bouwstenen.md) | Welke standaarden en bouwstenen grip toepast, waar, en de bron: FSC, FTV, API Design Rules, CloudEvents, Logboek Dataverwerkingen en meer |
| [Domein](domein.md) | Begrippen, datamodel, rekenregels R1 t/m R15, tarieven in de tijd, migratie vanuit Grist |
| [Toegang](toegang.md) | Rechten, relaties, gegevensklassen, de matrix, scheiding van taken, wat het scherm zegt als iets niet mag |
| [Plan](plan.md) | De stand per stap van het plan, en wat er buiten het plan is gebouwd |
| [Wat op iemand wacht](openstaand.md) | Wat op een beslissing of antwoord wacht, per persoon of partij |
| [Rondgang door de interface](rondgang.md) | Bevindingen uit het zelf doorlopen van grip, en hun stand |
| [Ontwerp van de schermen](ontwerp.md) | Wanneer een scherm af is, de bouwstenen, vaste woorden, navigatie, iconen, meten |
| [Het merk van grip](merk.md) | Het productmerk naast de organisatie, naam, zin en toon |
| [Evaluatie van het hoofdmenu](navigatie-evaluatie.md) | Wat in het menu hoort, met bewijs en varianten; de keuze is herzien in ADR 0055 |
| [Visuele hiërarchie](hierarchie/) | De doorloop op visuele hiërarchie, per gebied, met beelden |
| [Taken](taken.md) | Feiten, taken en het plan; wat een taak vertelt |
| [Werkstromen](werkstromen.md) | Praktijkgevallen, het verloop van een zaak, stappen en taken, wat nog niet kan |
| [Gebeurtenissen](gebeurtenissen.md) | De stroom van gebeurtenissen, geschiedenis, "wat is er gebeurd", logboek |
| [Bewijs van een besluit](bewijs.md) | Het bewijs van een akkoord en hoe je het controleert |
| [Mandaten en RegelRecht](mandaten.md) | Wie een ontvangen offerte mag aanvaarden: het mandaatbesluit, de keten van ondermandaat, de bronnen, het scherm en RegelRecht |
| [Inloggen met SSO Rijk](sso-rijk.md) | Aanmelden via het platform en SSO Rijk |
| [Passkeys en grip installeren](passkeys-en-installeren.md) | Passkeys en grip als installeerbare applicatie |
| [Meldingen](meldingen.md) | Meldingen op het eigen apparaat |
| [De offerte als document](offerte-document.md) | De offerte als document en als brief, afzender, standaardteksten |
| [Vacatureteksten](vacatureteksten.md) | Standaardteksten per rol en de tekst als werk |
| [Rollen](rollen.md) | De lijst van rollen en waar ze vandaan komt |
| [Organisaties](organisaties.md) | Het register van overheidsorganisaties |
| [Koppeling met Wies](wies.md) | De koppeling met Wies |
| [Lokale omgeving](lokaal.md) | De lokale omgeving en wat ermee is aangetoond |
| [Uitrollen op ZAD](uitrol-zad.md) | Uitrollen op ZAD: eerst een voorbeeldinstantie, dan een echte |
| [Import uit Grist](import-grist.md) | De import uit het Grist-document |
| [Personaboek](personas/README.md) | Het personaboek: wie met grip werkt, met een vaste code per persona |
