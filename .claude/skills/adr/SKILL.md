---
name: adr
description: Schrijf een nieuw besluit (ADR) in docs/adr/ of stel een bestaand bij. Gebruik bij "leg dit vast als besluit", "schrijf een ADR", een keuze die anderen bindt, of een besluit dat een eerder besluit herziet.
---

# Een besluit vastleggen

Een keuze die anderen bindt wordt een ADR in `docs/adr/`. Een besluit wordt niet herschreven: wie het herziet, schrijft een nieuw besluit.

## Een nieuw besluit

1. Neem het volgende nummer: het hoogste `NNNN` in `docs/adr/` plus een.
2. Bestandsnaam: `NNNN-de-titel-in-kleine-letters.md`. De titel is een bewering, geen onderwerp: "Een mandaat volgt uit regeling en functie".
3. Opbouw:

   ```
   # NNNN Titel

   Status: voorgesteld (JJJJ-MM-DD)

   ## Context

   ## Besluit

   ## Gevolgen
   ```

   De status is `voorgesteld`, `aanvaard`, `vervangen` of `afgewezen`, met een datum tussen haakjes en eventueel een punt en een korte toelichting. Een andere vorm laat de build van het ontwikkelportaal falen.
4. Herziet het besluit een eerder besluit op een punt, zet dan onder de status: `Herziet op een punt: [NNNN titel](NNNN-....md)`.
5. Voeg een rij toe aan de tabel in `docs/adr/README.md`: `| [NNNN](bestand.md) | Titel | voorgesteld |`.

## Een eerder besluit herzien

- Vervangt het nieuwe besluit het oude helemaal: het oude krijgt de status `vervangen`.
- Verandert het een deel: het oude blijft staan. Zet onderaan het oude een gedateerde alinea "Later gewijzigd" die naar het nieuwe verwijst, en vul de tabel "Welke besluiten later zijn bijgesteld" in `docs/adr/README.md` aan.

## Controleren

`just ontwikkelportaal` bouwt de site met elk besluit als pagina en faalt op een verkeerde statusregel, een nummer in de kop dat niet bij de bestandsnaam past, of een dode link.
