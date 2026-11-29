Feature: Maximum per functie uit het Mandaatbesluit BZK 2025
  Als organisatie onder het ministerie van BZK
  Wil ik weten wie rechtstreeks uit het besluit mandaat heeft, en tot welk bedrag
  Zodat een verplichting nooit boven Bijlage 1 uitkomt

  # Bedragen in eurocent. Functie en organisatieonderdeel in kleine letters,
  # zoals grip ze aan de engine geeft.

  Scenario: De directeur van ODI heeft mandaat tot 5 miljoen euro
    Given the calculation date is "2026-03-01"
    Given parameter "functie" is "directeur"
    Given parameter "organisatieonderdeel" is "odi"
    When I evaluate outputs "mandaat_uit_besluit,maximum_uit_besluit" of "mandaatbesluit_bzk_2025"
    Then output "mandaat_uit_besluit" is true
    And output "maximum_uit_besluit" equals 500000000

  Scenario: Een directeur in het BZK Kerndepartement heeft mandaat tot 2 miljoen euro
    Given the calculation date is "2026-03-01"
    Given parameter "functie" is "directeur"
    Given parameter "organisatieonderdeel" is "bzk kerndepartement en abd"
    When I evaluate outputs "mandaat_uit_besluit,maximum_uit_besluit" of "mandaatbesluit_bzk_2025"
    Then output "mandaat_uit_besluit" is true
    And output "maximum_uit_besluit" equals 200000000

  Scenario: De secretaris-generaal heeft mandaat zonder maximum uit het besluit
    Given the calculation date is "2026-03-01"
    Given parameter "functie" is "secretaris-generaal"
    Given parameter "organisatieonderdeel" is "bzk kerndepartement en abd"
    When I evaluate outputs "mandaat_uit_besluit,maximum_uit_besluit" of "mandaatbesluit_bzk_2025"
    Then output "mandaat_uit_besluit" is true
    And output "maximum_uit_besluit" is absent

  Scenario: Een manager organisatie-eenheid heeft geen mandaat uit het besluit zelf
    Given the calculation date is "2026-03-01"
    Given parameter "functie" is "manager organisatie-eenheid"
    Given parameter "organisatieonderdeel" is "odi"
    When I evaluate outputs "mandaat_uit_besluit,maximum_uit_besluit" of "mandaatbesluit_bzk_2025"
    Then output "mandaat_uit_besluit" is false
    And output "maximum_uit_besluit" equals 0

  Scenario: De directeur van de Dienst van de Huurcommissie staat pas vanaf 23 februari 2026 in Bijlage 1
    Given the calculation date is "2025-10-01"
    Given parameter "functie" is "directeur"
    Given parameter "organisatieonderdeel" is "dienst van de huurcommissie"
    When I evaluate outputs "mandaat_uit_besluit,maximum_uit_besluit" of "mandaatbesluit_bzk_2025"
    Then output "mandaat_uit_besluit" is false
    And output "maximum_uit_besluit" equals 0

  Scenario: De directeur van de Dienst van de Huurcommissie heeft mandaat tot 5 miljoen euro
    Given the calculation date is "2026-03-01"
    Given parameter "functie" is "directeur"
    Given parameter "organisatieonderdeel" is "dienst van de huurcommissie"
    When I evaluate outputs "mandaat_uit_besluit,maximum_uit_besluit" of "mandaatbesluit_bzk_2025"
    Then output "mandaat_uit_besluit" is true
    And output "maximum_uit_besluit" equals 500000000

  Scenario: De COO van SSC-ICT tot 2,5 miljoen euro voor 23 februari 2026
    Given the calculation date is "2025-10-01"
    Given parameter "bedrag" is 1
    Given parameter "handeling" is "offerte_aanvaarden"
    Given parameter "keten" is the collection:
      | positie | functie                         | organisatieonderdeel | maximum_in_besluit | mag_verder_ondermandateren | rechtstreeks_ondergeschikt | instemming_vastgelegd |
      | 0       | directeur                       | ssc-ict              | null               | true                       | true                       | true                  |
      | 1       | chief operations officer (coo)  | ssc-ict              | null               | false                      | true                       | true                  |
    When I evaluate outputs "keten_toegestaan,maximum_via_keten" of "mandaatbesluit_bzk_2025"
    Then output "keten_toegestaan" is true
    And output "maximum_via_keten" equals 250000000

  Scenario: De COO van SSC-ICT tot 5 miljoen euro vanaf 23 februari 2026
    Given the calculation date is "2026-03-01"
    Given parameter "bedrag" is 1
    Given parameter "handeling" is "offerte_aanvaarden"
    Given parameter "keten" is the collection:
      | positie | functie                         | organisatieonderdeel | maximum_in_besluit | mag_verder_ondermandateren | rechtstreeks_ondergeschikt | instemming_vastgelegd |
      | 0       | directeur                       | ssc-ict              | null               | true                       | true                       | true                  |
      | 1       | chief operations officer (coo)  | ssc-ict              | null               | false                      | true                       | true                  |
    When I evaluate outputs "keten_toegestaan,maximum_via_keten" of "mandaatbesluit_bzk_2025"
    Then output "keten_toegestaan" is true
    And output "maximum_via_keten" equals 500000000
