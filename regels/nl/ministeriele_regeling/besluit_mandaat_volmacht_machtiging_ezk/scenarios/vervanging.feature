Feature: Vervanging bij afwezigheid
  Als organisatie onder het ministerie van EZK
  Wil ik weten wie een afwezige functionaris vervangt
  Zodat een akkoord niet blijft liggen en een vervanger geen ondermandaat geeft

  # Artikel 16. Een directeur-generaal die de secretaris-generaal aanwijst (lid 1 en 2)
  # kent grip niet. Voor de directeur Financieel-Economische Zaken (lid 4) noemt grip
  # geen vervanger. Het artikel toetst tests/mandates/test_besluiten_ezk.py: de runner
  # leest "16" als getal.

  Background:
    Given the calculation date is "2026-08-01"

  Scenario: De plaatsvervangend secretaris-generaal vervangt de secretaris-generaal
    Given parameter "functie" is "secretaris-generaal"
    Given parameter "organisatieonderdeel" is "algemene leiding"
    When I evaluate outputs "vervangende_functies,vervanger_mag_ondermandaat_verlenen" of "besluit_mandaat_volmacht_machtiging_ezk"
    Then output "vervangende_functies" equals '["plaatsvervangend secretaris-generaal"]'
    And output "vervanger_mag_ondermandaat_verlenen" is true

  Scenario: De secretaris-generaal vervangt de plaatsvervangend secretaris-generaal
    Given parameter "functie" is "plaatsvervangend secretaris-generaal"
    Given parameter "organisatieonderdeel" is "algemene leiding"
    When I evaluate outputs "vervangende_functies,vervanger_mag_ondermandaat_verlenen" of "besluit_mandaat_volmacht_machtiging_ezk"
    Then output "vervangende_functies" equals '["secretaris-generaal"]'
    And output "vervanger_mag_ondermandaat_verlenen" is true

  Scenario: Een hoofd van dienst wordt vervangen zonder de bevoegdheid tot ondermandaat
    # Lid 3: "met uitzondering van de bevoegdheid tot het verlenen van ondermandaat,
    # volmacht en machtiging".
    Given parameter "functie" is "directeur-generaal"
    Given parameter "organisatieonderdeel" is "dg economie en digitalisering"
    When I evaluate outputs "vervangende_functies,vervanger_mag_ondermandaat_verlenen" of "besluit_mandaat_volmacht_machtiging_ezk"
    Then output "vervangende_functies" equals '["plaatsvervangend directeur-generaal"]'
    And output "vervanger_mag_ondermandaat_verlenen" is false

  Scenario: Een directeur die geen hoofd van dienst is
    Given parameter "functie" is "directeur"
    Given parameter "organisatieonderdeel" is "dg economie en digitalisering"
    When I evaluate outputs "vervangende_functies,vervangingsartikel,vervanger_mag_ondermandaat_verlenen" of "besluit_mandaat_volmacht_machtiging_ezk"
    Then output "vervangende_functies" equals '[]'
    And output "vervangingsartikel" is absent
    And output "vervanger_mag_ondermandaat_verlenen" is false

  Scenario: De directeur Financieel-Economische Zaken krijgt geen vervanger uit lid 3
    Given parameter "functie" is "directeur"
    Given parameter "organisatieonderdeel" is "directie financieel-economische zaken"
    When I evaluate outputs "vervangende_functies,vervangingsartikel" of "besluit_mandaat_volmacht_machtiging_ezk"
    Then output "vervangende_functies" equals '[]'
    And output "vervangingsartikel" is absent

  Scenario: Elke functie die het besluit als vervanger noemt
    # Wie zo'n functie krijgt, oefent het mandaat van een afwezige uit: alleen de
    # eigenaar van de organisatie legt haar vast.
    Given parameter "functie" is "directeur"
    Given parameter "organisatieonderdeel" is "dg economie en digitalisering"
    When I evaluate outputs "vervangende_functies_in_besluit" of "besluit_mandaat_volmacht_machtiging_ezk"
    Then output "vervangende_functies_in_besluit" equals '["plaatsvervangend secretaris-generaal", "secretaris-generaal", "plaatsvervangend directeur-generaal", "plaatsvervangend directeur", "plaatsvervangend programmadirecteur", "plaatsvervangend secretaris-directeur", "plaatsvervangend algemeen directeur", "plaatsvervangend inspecteur-generaal der mijnen", "plaatsvervangend inspecteur-generaal"]'
