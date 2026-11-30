Feature: Vervanging bij afwezigheid
  Als organisatie onder het ministerie van BZK
  Wil ik weten wie een afwezige functionaris vervangt, en in welke volgorde
  Zodat een akkoord niet blijft liggen en niemand vervangt die het besluit niet noemt

  # Artikel 3.6, 4.7, 5.10, 6.7 en 7.10. Grip neemt de eerste in de volgorde die niet
  # afwezig is; een volgende alleen als iedereen ervoor afwezig is. "Leidinggevende" is
  # een relatie, geen functie: grip zoekt de persoon. Het artikel per functie toetst
  # tests/mandates/test_mandaatbesluit_bzk.py: de runner leest "7.10" als getal.

  Background:
    Given the calculation date is "2026-03-01"
    Given parameter "organisatieonderdeel" is "odi"

  Scenario: De plaatsvervangend directeur vervangt de directeur, daarna de leidinggevende
    # 7.10 lid 1 en lid 3: de leidinggevende pas als ook de plaatsvervangend directeur
    # afwezig is.
    Given parameter "functie" is "directeur"
    When I evaluate outputs "vervangende_functies,vervangingsartikel" of "mandaatbesluit_bzk_2025"
    Then output "vervangende_functies" equals '["plaatsvervangend directeur", "leidinggevende"]'

  Scenario: De plaatsvervangend secretaris-generaal vervangt de secretaris-generaal
    # 3.6: een directeur-generaal naar anciënniteit kent grip niet.
    Given parameter "functie" is "secretaris-generaal"
    Given parameter "organisatieonderdeel" is "bzk kerndepartement en abd"
    When I evaluate outputs "vervangende_functies,vervangingsartikel" of "mandaatbesluit_bzk_2025"
    Then output "vervangende_functies" equals '["plaatsvervangend secretaris-generaal"]'

  Scenario: Een clusterdirecteur vervangt de plaatsvervangend secretaris-generaal
    Given parameter "functie" is "plaatsvervangend secretaris-generaal"
    Given parameter "organisatieonderdeel" is "bzk kerndepartement en abd"
    When I evaluate outputs "vervangende_functies,vervangingsartikel" of "mandaatbesluit_bzk_2025"
    Then output "vervangende_functies" equals '["clusterdirecteur mensen & middelen", "clusterdirecteur bestuursondersteuning"]'

  Scenario: De plaatsvervangend directeur-generaal, daarna de secretaris-generaal
    Given parameter "functie" is "directeur-generaal"
    Given parameter "organisatieonderdeel" is "aivd"
    When I evaluate outputs "vervangende_functies,vervangingsartikel" of "mandaatbesluit_bzk_2025"
    Then output "vervangende_functies" equals '["plaatsvervangend directeur-generaal", "secretaris-generaal"]'

  Scenario: De plaatsvervangend algemeen directeur, daarna de secretaris-generaal
    Given parameter "functie" is "algemeen directeur"
    Given parameter "organisatieonderdeel" is "logius"
    When I evaluate outputs "vervangende_functies,vervangingsartikel" of "mandaatbesluit_bzk_2025"
    Then output "vervangende_functies" equals '["plaatsvervangend algemeen directeur", "secretaris-generaal"]'

  Scenario: Bij NCG vervangt de secretaris-generaal de algemeen directeur niet
    # 6.7 lid 3, laatste zin.
    Given parameter "functie" is "algemeen directeur"
    Given parameter "organisatieonderdeel" is "ncg"
    When I evaluate outputs "vervangende_functies,vervangingsartikel" of "mandaatbesluit_bzk_2025"
    Then output "vervangende_functies" equals '["plaatsvervangend algemeen directeur"]'

  Scenario: Een functie waarvoor het besluit geen vervanger noemt
    Given parameter "functie" is "teamleider"
    When I evaluate outputs "vervangende_functies,vervangingsartikel" of "mandaatbesluit_bzk_2025"
    Then output "vervangende_functies" equals '[]'
    And output "vervangingsartikel" is absent

  Scenario: Elke functie die het besluit als vervanger noemt
    # Wie zo'n functie krijgt, oefent het mandaat van een afwezige uit: alleen de
    # eigenaar van de organisatie legt haar vast.
    Given parameter "functie" is "teamleider"
    When I evaluate outputs "vervangende_functies_in_besluit" of "mandaatbesluit_bzk_2025"
    Then output "vervangende_functies_in_besluit" equals '["plaatsvervangend secretaris-generaal", "clusterdirecteur mensen & middelen", "clusterdirecteur bestuursondersteuning", "plaatsvervangend directeur-generaal", "secretaris-generaal", "plaatsvervangend algemeen directeur", "plaatsvervangend directeur"]'
