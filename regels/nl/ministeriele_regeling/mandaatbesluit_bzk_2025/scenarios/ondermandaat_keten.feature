Feature: Ondermandaat in een keten volgens het Mandaatbesluit BZK 2025
  Als organisatie onder het ministerie van BZK
  Wil ik weten of een keten van ondermandaten in het besluit past
  Zodat niemand verder gaat dan het besluit en zijn gever toestaan

  # Positie 0 heeft mandaat uit het besluit, 1 ondermandaat daarvan (7.7 lid 1),
  # 2 verder ondermandaat als 1 dat mocht, aan een rechtstreeks ondergeschikte
  # (7.7 lid 3). Elke ondermandataris staat in Bijlage 1 (7.7 lid 5). Boven
  # € 50.000 vraagt het ondermandaat overeenstemming (7.8 lid 1 en 3).
  # Bedragen in eurocent.

  Background:
    Given the calculation date is "2026-03-01"
    Given parameter "handeling" is "offerte_aanvaarden"

  Scenario: Een teamleider van ODI via de manager organisatie-eenheid tot precies € 15.000
    Given parameter "bedrag" is 1500000
    Given parameter "keten" is the collection:
      | positie | functie                     | organisatieonderdeel | maximum_in_besluit | mag_verder_ondermandateren | rechtstreeks_ondergeschikt | instemming_vastgelegd |
      | 0       | directeur                   | odi                  | null               | true                       | true                       | true                  |
      | 1       | manager organisatie-eenheid | odi                  | null               | true                       | true                       | true                  |
      | 2       | teamleider                  | odi                  | null               | false                      | true                       | true                  |
    When I evaluate outputs "keten_toegestaan,maximum_via_keten,bedrag_binnen_mandaat" of "mandaatbesluit_bzk_2025"
    Then output "keten_toegestaan" is true
    And output "maximum_via_keten" equals 1500000
    And output "bedrag_binnen_mandaat" is true

  Scenario: Een cent boven het maximum van de teamleider valt buiten het mandaat
    Given parameter "bedrag" is 1500001
    Given parameter "keten" is the collection:
      | positie | functie                     | organisatieonderdeel | maximum_in_besluit | mag_verder_ondermandateren | rechtstreeks_ondergeschikt | instemming_vastgelegd |
      | 0       | directeur                   | odi                  | null               | true                       | true                       | true                  |
      | 1       | manager organisatie-eenheid | odi                  | null               | true                       | true                       | true                  |
      | 2       | teamleider                  | odi                  | null               | false                      | true                       | true                  |
    When I evaluate outputs "keten_toegestaan,bedrag_binnen_mandaat" of "mandaatbesluit_bzk_2025"
    Then output "keten_toegestaan" is true
    And output "bedrag_binnen_mandaat" is false

  Scenario: Een keten van vier schakels is te lang
    Given parameter "bedrag" is 1
    Given parameter "keten" is the collection:
      | positie | functie                     | organisatieonderdeel | maximum_in_besluit | mag_verder_ondermandateren | rechtstreeks_ondergeschikt | instemming_vastgelegd |
      | 0       | directeur                   | odi                  | null               | true                       | true                       | true                  |
      | 1       | manager organisatie-eenheid | odi                  | null               | true                       | true                       | true                  |
      | 2       | afdelingshoofd              | odi                  | null               | true                       | true                       | true                  |
      | 3       | teamleider                  | odi                  | null               | false                      | true                       | true                  |
    When I evaluate outputs "keten_toegestaan,maximum_via_keten,bedrag_binnen_mandaat" of "mandaatbesluit_bzk_2025"
    Then output "keten_toegestaan" is false
    And output "maximum_via_keten" equals 0
    And output "bedrag_binnen_mandaat" is false

  Scenario: Verder ondermandaat zonder toestemming van de eerste gever mag niet
    Given parameter "bedrag" is 1
    Given parameter "keten" is the collection:
      | positie | functie                     | organisatieonderdeel | maximum_in_besluit | mag_verder_ondermandateren | rechtstreeks_ondergeschikt | instemming_vastgelegd |
      | 0       | directeur                   | odi                  | null               | true                       | true                       | true                  |
      | 1       | manager organisatie-eenheid | odi                  | null               | false                      | true                       | true                  |
      | 2       | afdelingshoofd              | odi                  | null               | false                      | true                       | true                  |
    When I evaluate outputs "keten_toegestaan,bedrag_binnen_mandaat" of "mandaatbesluit_bzk_2025"
    Then output "keten_toegestaan" is false
    And output "bedrag_binnen_mandaat" is false

  Scenario: Verder ondermandaat aan iemand die niet rechtstreeks ondergeschikt is mag niet
    Given parameter "bedrag" is 1
    Given parameter "keten" is the collection:
      | positie | functie                     | organisatieonderdeel | maximum_in_besluit | mag_verder_ondermandateren | rechtstreeks_ondergeschikt | instemming_vastgelegd |
      | 0       | directeur                   | odi                  | null               | true                       | true                       | true                  |
      | 1       | manager organisatie-eenheid | odi                  | null               | true                       | true                       | true                  |
      | 2       | afdelingshoofd              | odi                  | null               | false                      | false                      | true                  |
    When I evaluate outputs "keten_toegestaan,bedrag_binnen_mandaat" of "mandaatbesluit_bzk_2025"
    Then output "keten_toegestaan" is false
    And output "bedrag_binnen_mandaat" is false

  Scenario: Ondermandaat aan een functie die Bijlage 1 niet noemt mag niet
    Given parameter "bedrag" is 1
    Given parameter "keten" is the collection:
      | positie | functie                     | organisatieonderdeel | maximum_in_besluit | mag_verder_ondermandateren | rechtstreeks_ondergeschikt | instemming_vastgelegd |
      | 0       | directeur                   | odi                  | null               | true                       | true                       | true                  |
      | 1       | productmanager              | odi                  | null               | false                      | true                       | true                  |
    When I evaluate outputs "keten_toegestaan,bedrag_binnen_mandaat" of "mandaatbesluit_bzk_2025"
    Then output "keten_toegestaan" is false
    And output "bedrag_binnen_mandaat" is false

  Scenario: Een keten begint bij een functie met mandaat uit het besluit
    Given parameter "bedrag" is 1
    Given parameter "keten" is the collection:
      | positie | functie                     | organisatieonderdeel | maximum_in_besluit | mag_verder_ondermandateren | rechtstreeks_ondergeschikt | instemming_vastgelegd |
      | 0       | manager organisatie-eenheid | odi                  | null               | true                       | true                       | true                  |
    When I evaluate outputs "keten_toegestaan,bedrag_binnen_mandaat" of "mandaatbesluit_bzk_2025"
    Then output "keten_toegestaan" is false
    And output "bedrag_binnen_mandaat" is false

  Scenario: Een ondermandaat noemt meer dan Bijlage 1, het bedrag uit de bijlage wint
    Given parameter "bedrag" is 1
    Given parameter "keten" is the collection:
      | positie | functie                     | organisatieonderdeel | maximum_in_besluit | mag_verder_ondermandateren | rechtstreeks_ondergeschikt | instemming_vastgelegd |
      | 0       | directeur                   | odi                  | null               | true                       | true                       | true                  |
      | 1       | manager organisatie-eenheid | odi                  | 90000000           | false                      | true                       | true                  |
    When I evaluate outputs "keten_toegestaan,maximum_via_keten" of "mandaatbesluit_bzk_2025"
    Then output "keten_toegestaan" is true
    And output "maximum_via_keten" equals 50000000

  Scenario: Verder ondermandaat komt nooit boven het bedrag van de gever, het laagste wint
    Given parameter "bedrag" is 2000001
    Given parameter "keten" is the collection:
      | positie | functie                     | organisatieonderdeel | maximum_in_besluit | mag_verder_ondermandateren | rechtstreeks_ondergeschikt | instemming_vastgelegd |
      | 0       | directeur                   | odi                  | null               | true                       | true                       | true                  |
      | 1       | manager organisatie-eenheid | odi                  | 2000000            | true                       | true                       | false                 |
      | 2       | afdelingshoofd              | odi                  | null               | false                      | true                       | false                 |
    When I evaluate outputs "keten_toegestaan,maximum_via_keten,bedrag_binnen_mandaat" of "mandaatbesluit_bzk_2025"
    Then output "keten_toegestaan" is true
    And output "maximum_via_keten" equals 2000000
    And output "bedrag_binnen_mandaat" is false

  Scenario: Ondermandaat van precies € 50.000 zonder instemming mag
    Given parameter "bedrag" is 5000000
    Given parameter "keten" is the collection:
      | positie | functie                     | organisatieonderdeel | maximum_in_besluit | mag_verder_ondermandateren | rechtstreeks_ondergeschikt | instemming_vastgelegd |
      | 0       | directeur                   | odi                  | null               | true                       | true                       | true                  |
      | 1       | manager organisatie-eenheid | odi                  | 5000000            | false                      | true                       | false                 |
    When I evaluate outputs "keten_toegestaan,maximum_via_keten,bedrag_binnen_mandaat" of "mandaatbesluit_bzk_2025"
    Then output "keten_toegestaan" is true
    And output "maximum_via_keten" equals 5000000
    And output "bedrag_binnen_mandaat" is true

  Scenario: Ondermandaat van een cent boven € 50.000 zonder instemming mag niet
    Given parameter "bedrag" is 1
    Given parameter "keten" is the collection:
      | positie | functie                     | organisatieonderdeel | maximum_in_besluit | mag_verder_ondermandateren | rechtstreeks_ondergeschikt | instemming_vastgelegd |
      | 0       | directeur                   | odi                  | null               | true                       | true                       | true                  |
      | 1       | manager organisatie-eenheid | odi                  | 5000001            | false                      | true                       | false                 |
    When I evaluate outputs "keten_toegestaan,bedrag_binnen_mandaat" of "mandaatbesluit_bzk_2025"
    Then output "keten_toegestaan" is false
    And output "bedrag_binnen_mandaat" is false

  Scenario: Wie mandaat heeft van de secretaris-generaal zelf heeft geen maximum uit het besluit
    Given parameter "bedrag" is 2000000000
    Given parameter "keten" is the collection:
      | positie | functie             | organisatieonderdeel       | maximum_in_besluit | mag_verder_ondermandateren | rechtstreeks_ondergeschikt | instemming_vastgelegd |
      | 0       | secretaris-generaal | bzk kerndepartement en abd | null               | true                       | true                       | true                  |
    When I evaluate outputs "keten_toegestaan,maximum_via_keten,bedrag_binnen_mandaat" of "mandaatbesluit_bzk_2025"
    Then output "keten_toegestaan" is true
    And output "maximum_via_keten" is absent
    And output "bedrag_binnen_mandaat" is true
