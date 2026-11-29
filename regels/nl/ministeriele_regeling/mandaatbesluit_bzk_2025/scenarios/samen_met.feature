Feature: Gezamenlijke volmacht voor ICT boven 10 miljoen euro
  Als organisatie onder het ministerie van BZK
  Wil ik weten wanneer de secretaris-generaal niet alleen tekent
  Zodat een grote ICT-verplichting door twee functionarissen wordt aangegaan

  # Artikel 3.3, tweede lid: "Voor het aangaan van (meerjarige) verplichtingen op
  # het terrein van ICT boven de 10 miljoen euro inclusief BTW per (meerjarige)
  # verplichting heeft de secretaris-generaal volmacht samen met de plaatsvervangend
  # secretaris-generaal respectievelijk de betreffende directeur-generaal."
  # "Respectievelijk": een van beide tekent mee. Bedragen in eurocent.

  Background:
    Given the calculation date is "2026-03-01"
    Given parameter "functie" is "secretaris-generaal"

  Scenario: Precies 10 miljoen euro voor ICT tekent de secretaris-generaal alleen
    Given parameter "soort_verplichting" is "ict"
    Given parameter "bedrag" is 1000000000
    When I evaluate outputs "medeondertekening_vereist,aantal_medeondertekenaars,medeondertekenaar_functies" of "mandaatbesluit_bzk_2025"
    Then output "medeondertekening_vereist" is false
    And output "aantal_medeondertekenaars" equals 0
    And output "medeondertekenaar_functies" equals '[]'

  Scenario: Een cent boven 10 miljoen euro voor ICT tekent een tweede functionaris mee
    Given parameter "soort_verplichting" is "ict"
    Given parameter "bedrag" is 1000000001
    When I evaluate outputs "medeondertekening_vereist,aantal_medeondertekenaars,medeondertekenaar_functies" of "mandaatbesluit_bzk_2025"
    Then output "medeondertekening_vereist" is true
    And output "aantal_medeondertekenaars" equals 1
    And output "medeondertekenaar_functies" equals '["plaatsvervangend secretaris-generaal", "directeur-generaal"]'

  Scenario: Boven 10 miljoen euro buiten ICT tekent de secretaris-generaal alleen
    Given parameter "soort_verplichting" is "overig"
    Given parameter "bedrag" is 1000000001
    When I evaluate outputs "medeondertekening_vereist,aantal_medeondertekenaars" of "mandaatbesluit_bzk_2025"
    Then output "medeondertekening_vereist" is false
    And output "aantal_medeondertekenaars" equals 0

  Scenario: De regel geldt alleen voor de secretaris-generaal
    Given parameter "functie" is "directeur-generaal"
    Given parameter "soort_verplichting" is "ict"
    Given parameter "bedrag" is 1000000001
    When I evaluate outputs "medeondertekening_vereist,aantal_medeondertekenaars" of "mandaatbesluit_bzk_2025"
    Then output "medeondertekening_vereist" is false
    And output "aantal_medeondertekenaars" equals 0

  Scenario: Voor 23 februari 2026 geldt dezelfde grens
    Given the calculation date is "2025-10-01"
    Given parameter "soort_verplichting" is "ict"
    Given parameter "bedrag" is 1000000001
    When I evaluate outputs "medeondertekening_vereist,aantal_medeondertekenaars" of "mandaatbesluit_bzk_2025"
    Then output "medeondertekening_vereist" is true
    And output "aantal_medeondertekenaars" equals 1
