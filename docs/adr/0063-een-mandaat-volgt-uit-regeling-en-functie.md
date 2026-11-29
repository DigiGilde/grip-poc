# 0063 Een mandaat volgt uit regeling en functie

Status: voorgesteld (2026-11-28)

Herziet op een punt: [0009 relaties en gegevensklassen in plaats van vaste rollen](0009-relaties-en-gegevensklassen.md), [0010 tekenen in drie vormen](0010-tekenen-in-drie-vormen.md), [0029 bewijs van een akkoord](0029-bewijs-van-een-akkoord.md)

## Context

Wie een offerte namens de opdrachtgever aanvaardt, heeft in grip het recht tekenbevoegde. De beheerder kent dat recht toe, en het kent geen bedrag. Daarmee geeft technisch beheer bestuurlijk gezag, en mag een tekenbevoegde elke offerte aanvaarden, ongeacht de omvang.

Bij het Rijk gaat een mandaat naar een functie, niet naar een persoon, en het heeft een grens. Het Mandaatbesluit BZK 2020 geeft in bijlage 1 per functie een "maximumbedrag voor het aangaan van financiële verplichtingen en het doen van uitgaven", per verplichting; een directeur van een agentschap tot € 5.000.000, een afdelingshoofd tot € 30.000. Sommige verplichtingen gaan alleen samen met een ander.

Mandaten zijn beslisregels. RegelRecht voert regels uit die een machine kan lezen. Het voorstel voor bevoegdheid in RegelRecht (RFC-042, "Bevoegdheid als resolvebare graaf") is nog niet gebouwd, en de engine heeft geen uitgave die het huidige schema kent.

## Besluit

1. **Een functie per persoon.** Een persoon heeft in een periode een functie (`function_title`), zoals "afdelingshoofd". Dat is iets anders dan een recht in grip. Wie het nieuwe recht HR heeft, legt de functie vast, met begin en eind, maar niet bij zichzelf. De beheerder legt geen functie vast. Overlappende perioden voor één persoon kunnen niet.
2. **Een mandaatregeling is een regel in RegelRecht-formaat.** Ze staat in `backend/regels/<regeling>/<geldig-vanaf>.yaml`, op een vaste versie van het schema. Per functie zegt ze welke handelingen de functie mag (in deze stap alleen `offerte_aanvaarden`) en tot welk bedrag per verplichting, in centen. Waar het kan volgen de namen RFC-042 (`functie`, `mandans`); omdat RFC-042 niet is gebouwd, staat de regeling onder een bestaande `regulatory_layer`. Ze noemt ook de functie die haar vaststelt.
3. **Een instantie stelt een regeling vast.** In de instellingen staat welke regeling geldt. Een versie geldt pas als iemand met de functie die de regeling als vaststeller noemt haar vaststelt, met de datum vanaf wanneer. Grip legt vast wie, wanneer, welke versie en de hash van het bestand. Op een dag geldt de laatst vastgestelde versie met een datum op of voor die dag.
4. **De engine van RegelRecht voert de regel uit.** Grip bouwt het programma `evaluate` uit de broncode op een vaste commit, in het image en in CI, en roept het aan met de regel, de functie, de handeling en het bedrag. De uitkomst draagt de versie van de engine en de hash van de regel. Grip rekent de regel niet zelf na.
5. **`decide` laat een akkoord toe op het mandaat.** Heeft de instantie een vastgestelde regeling, dan mag een persoon een ontvangen offerte aanvaarden als de regeling van vandaag zegt dat haar functie `offerte_aanvaarden` dekt voor het totaal van de offerte. De reden is `mandate:<regeling>@<geldig-vanaf>`. Afwijzen volgt dezelfde beslissing, en wie een mandaat heeft dat enig bedrag dekt, leest een ontvangen offerte zoals een tekenbevoegde, om te aanvaarden of te zien waarom niet. Heeft de instantie nog nooit een regeling vastgesteld, dan geldt het recht tekenbevoegde zoals voorheen. Is er ooit een regeling vastgesteld, dan beslist het recht niet meer: is er vandaag geen vastgestelde versie van de gekozen regeling in werking, dan is het mandaat niet te controleren en wordt geweigerd. Een eerste vaststelling met een datum in de toekomst zet het recht dus meteen buiten werking; tot die datum aanvaardt niemand. Een uitgenodigde ondertekenaar blijft tekenen op de uitnodiging.
6. **De eigenaar van de organisatie geeft HR.** De eigenaar is wie de functie heeft die de vastgestelde of gekozen regeling als vaststeller noemt. Alleen de eigenaar kent het recht HR toe of trekt het in; de beheerder niet, ook niet bij zichzelf. Een functie die de regeling als vaststeller noemt, legt alleen de eigenaar vast, niet HR, zodat HR met een ander samen geen nieuwe eigenaar kan maken. De eerste eigenaar zet het platform met een opdracht buiten de applicatie (`just eigenaar`), zoals de eerste beheerder; die vastlegging heeft het systeem als bron.
7. **De verklaring noemt het mandaat.** Bij een akkoord op grond van een mandaat is de grondslag in de verklaring `mandaat`, met de functie, sinds wanneer en wie haar vastlegde, de regeling, haar versie en hash, en de versie van de engine.

## Gevolgen

- Het recht tekenbevoegde blijft bestaan voor wat er verder op leunt (factuurinformatie bij een opdracht, het eindrapport), en voor een instantie zonder regeling.
- Er is een zevende recht in grip: HR. Het geeft geen toegang tot opdrachten, wel tot de roosterweergave van een persoon, om de functie vast te leggen.
- Een functie die volgens enige beschikbare regeling mag vaststellen, legt alleen de eigenaar vast, ook voordat er een regeling is gekozen. Na een vaststelling blijft er een regeling gekozen; alleen de eigenaar kiest een andere.
- Het bedrag is het totaal van de offerte. Grip kent geen btw; het mandaatbesluit rekent inclusief btw. Dat staat als vraag bij de juristen.
- Het image en CI bouwen een Rust-programma. De eerste build duurt lang; CI bewaart het programma per commit. Een nieuwe commit van RegelRecht kies je bewust, en de vaste testgevallen van de regeling moeten dan blijven slagen.
- Lokaal zonder het programma slaan de tests van de regeling over; in CI is het verplicht.
- Een vaststelling mag ingaan op een datum in het verleden, niet vóór de datum waarop de versie geldt. Zo legt een instantie vast dat een regeling al gold voordat zij in grip werd vastgesteld; de vaststelling zelf draagt de dag waarop het gebeurde.
- Het besluit over de ontvangen offerte is de enige weg naar akkoord bij een opdrachtnemer in een andere grip-instantie: de eigenaar van de opdracht zet akkoord niet met de hand, en maakt haar ook niet intern om de korte weg te nemen (zie `docs/toegang.md`, "Geen akkoord zonder offerte bij de opdrachtgever").
- Gezamenlijk tekenen, het mandaat meesturen in het akkoord en de keten die een andere partij kan narekenen, zijn latere stappen.

## Later gewijzigd (2026-11-29)

[ADR 0065](0065-een-mandaat-volgt-uit-het-mandaatbesluit-en-de-keten.md) vervangt de verzonnen regeling door het echte mandaatbesluit en de keten van ondermandaat. De eigenaar van de organisatie is niet meer wie een functie heeft die de regeling laat vaststellen, maar wie de functie van het hoofd van het organisatieonderdeel heeft. Het platform kiest de regelingen en stelt elke versie vast, niet de beheerder of de eigenaar.
