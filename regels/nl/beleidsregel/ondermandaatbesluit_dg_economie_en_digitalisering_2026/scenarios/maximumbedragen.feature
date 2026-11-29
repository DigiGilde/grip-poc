Feature: De bedragen van het ondermandaatbesluit van de DG Economie en Digitalisering
  Als organisatie onder het DG Economie en Digitalisering
  Wil ik de bedragen per functie uit het gepubliceerde ondermandaatbesluit
  Zodat het Besluit mandaat, volmacht en machtiging EZK een keten kan toetsen

  # Artikel 3, 4 and 5 of Stcrt. 2026, 35850: per verplichting, inclusive btw
  # (artikel 1). In force from 1 August 2025 (artikel 8). Amounts in eurocent.

  Scenario: Directeuren, MT-leden van een directie en het hoofd stafbureau
    Given the calculation date is "2025-08-01"
    When I evaluate outputs "maximumbedragen_bijlage" of "ondermandaatbesluit_dg_economie_en_digitalisering_2026"
    Then output "maximumbedragen_bijlage" equals '[{"organisatieonderdeel": "dg economie en digitalisering", "functie": "directeur", "maximum": 200000000}, {"organisatieonderdeel": "dg economie en digitalisering", "functie": "mt-lid van een directie", "maximum": 10000000}, {"organisatieonderdeel": "dg economie en digitalisering", "functie": "hoofd stafbureau", "maximum": 3000000}]'

  Scenario: Het directoraat-generaal heeft geen ondermandaatbesluit voor 1 augustus 2025
    Given the calculation date is "2025-07-31"
    When I evaluate outputs "maximumbedragen_bijlage" of "ondermandaatbesluit_dg_economie_en_digitalisering_2026"
    Then the execution fails
