# 0068 Een onderdeel heeft geen wisselbalk

Status: aanvaard (2026-11-30)

Herziet op een punt: [0055 vijf plekken en een rustig geopend ding](0055-vijf-plekken-en-een-rustig-geopend-ding.md)

## Context

ADR 0055 maakte van elk onderdeel van een opdracht en een vacature een eigen pagina. Op een breed scherm stond onder de titel een wisselbalk met de andere onderdelen; op een smal scherm niet, daar wissel je via de landing. De opdrachtgever koos die wisselbalk op 4 november 2026. Of mensen vaker landen of vaker wisselen, was niet bekend.

Op 30 november 2026 kreeg Geschiedenis een toggle tussen Momenten en Wijzigingen. Daarmee stonden onder de titel twee rijen om te wisselen: de onderdelen en de weergave. De opdrachtgever vroeg of de wisselbalk logisch is, en of terug naar de vorige pagina niet meer rust geeft.

De wisselbalk herhaalt wat de landing al toont. Daar staan dezelfde onderdelen als rijen, met wat er per onderdeel speelt. In de balk staan ze zonder dat. Een breed en een smal scherm werkten verschillend.

## Besluit

**Een onderdeel heeft geen wisselbalk, op geen enkele breedte.** De pagina van een onderdeel toont de link terug naar het ding, de naam van het onderdeel als titel, de ene knop van het onderdeel en de inhoud. Naar een ander onderdeel ga je via de landing.

`TabNav` blijft voor de weergaven van een lijst, zoals Opdrachten (Potentieel, Lopend, Afgesloten), op elke breedte.

## Gevolgen

- Van het ene onderdeel naar het andere is een klik meer: terug naar de landing, dan de rij.
- Een breed en een smal scherm werken hetzelfde.
- `TabNav` heeft geen optie meer om op een smal scherm te verdwijnen; die bestond alleen voor de onderdelen.
- De vraag uit ADR 0055, of iemand vaker landt of vaker wisselt, blijft open. Blijkt wisselen vaak nodig, dan komt de balk terug met een nieuw besluit.
