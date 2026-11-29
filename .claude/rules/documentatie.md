---
paths:
  - "docs/**/*.md"
  - "README.md"
  - "AGENTS.md"
---

# Documentatie

Het ontwikkelportaal (`ontwikkelportaal/`) toont `docs/`, `README.md` en `AGENTS.md` als website. Schrijf voor die lezer.

- Een link toont de titel van de pagina waar hij heen gaat, nooit de bestandsnaam: `[lokale omgeving](lokaal.md)`, niet `[lokaal.md](lokaal.md)`.
- Hoofdletters volgen de spelling: een hoofdletter aan het begin van een zin, lijstitem of tabelcel, verder klein. Namen houden hun hoofdletters (RegelRecht, SSO Rijk, ZAD).
- Verwijs naar een kop met een link naar die kop, niet met de kopnaam tussen aanhalingstekens: `[de naad tussen de twee sporen](architectuur.md#de-naad-tussen-de-twee-sporen) in architectuur`. Aanhalingstekens rond een tekst op het scherm blijven.
- Een nieuwe pagina in `docs/` hoort in een hoofdstuk in `ontwikkelportaal/src/lib/chapters.mjs`, anders faalt de build.
- Een besluit schrijf je met de skill `/adr`.
- Personen in voorbeelden zijn fictief: gebruik de persona's uit `docs/personas/`. Een echte organisatie in een voorbeeld krijgt "voorbeeld" achter de naam. Citeer geen echte personen.
- Controleer voor het pushen met `just ontwikkelportaal`: dat bouwt de site en faalt op een dode link, een ontbrekend anker, een bestandsnaam als linktekst, een en- of em-dash en een lokaal pad.
