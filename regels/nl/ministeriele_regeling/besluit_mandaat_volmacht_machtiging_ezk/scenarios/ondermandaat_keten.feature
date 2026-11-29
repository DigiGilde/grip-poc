Feature: Ondermandaat in een keten volgens het Besluit mandaat, volmacht en machtiging EZK
  Als organisatie onder het ministerie van EZK
  Wil ik weten of een keten van ondermandaten in het besluit past
  Zodat niemand verder gaat dan het gepubliceerde ondermandaatbesluit

  # Position 0 has mandate from the decree, position 1 a sub-mandate from a published
  # decision of a hoofd van dienst under artikel 14, in his own part. The decree does
  # not allow a further sub-mandate (Awb 10:9), so a chain has at most two links.
  # Grip reads the decision of the DG Economie en Digitalisering (Stcrt. 2026, 35850).
  # Artikel 15 asks agreement on the wording only: no consent rule. Amounts in eurocent.

  Background:
    Given the calculation date is "2026-03-01"
    Given parameter "handeling" is "offerte_aanvaarden"

  Scenario: Een directeur onder de DG Economie en Digitalisering tot precies € 2.000.000
    Given parameter "bedrag" is 200000000
    Given parameter "keten" is the collection:
      | positie | functie            | organisatieonderdeel          | maximum_in_besluit | mag_verder_ondermandateren | rechtstreeks_ondergeschikt | instemming_vastgelegd |
      | 0       | directeur-generaal | dg economie en digitalisering | null               | true                       | true                       | false                 |
      | 1       | directeur          | dg economie en digitalisering | null               | false                      | true                       | false                 |
    When I evaluate outputs "keten_toegestaan,maximum_via_keten,bedrag_binnen_mandaat" of "besluit_mandaat_volmacht_machtiging_ezk"
    Then output "keten_toegestaan" is true
    And output "maximum_via_keten" equals 200000000
    And output "bedrag_binnen_mandaat" is true

  Scenario: Een cent boven het maximum van de directeur valt buiten het mandaat
    Given parameter "bedrag" is 200000001
    Given parameter "keten" is the collection:
      | positie | functie            | organisatieonderdeel          | maximum_in_besluit | mag_verder_ondermandateren | rechtstreeks_ondergeschikt | instemming_vastgelegd |
      | 0       | directeur-generaal | dg economie en digitalisering | null               | true                       | true                       | false                 |
      | 1       | directeur          | dg economie en digitalisering | null               | false                      | true                       | false                 |
    When I evaluate outputs "keten_toegestaan,bedrag_binnen_mandaat" of "besluit_mandaat_volmacht_machtiging_ezk"
    Then output "keten_toegestaan" is true
    And output "bedrag_binnen_mandaat" is false

  Scenario: Een MT-lid van een directie tot € 100.000
    Given parameter "bedrag" is 10000000
    Given parameter "keten" is the collection:
      | positie | functie                 | organisatieonderdeel          | maximum_in_besluit | mag_verder_ondermandateren | rechtstreeks_ondergeschikt | instemming_vastgelegd |
      | 0       | directeur-generaal      | dg economie en digitalisering | null               | true                       | true                       | false                 |
      | 1       | mt-lid van een directie | dg economie en digitalisering | null               | false                      | true                       | false                 |
    When I evaluate outputs "keten_toegestaan,maximum_via_keten,bedrag_binnen_mandaat" of "besluit_mandaat_volmacht_machtiging_ezk"
    Then output "keten_toegestaan" is true
    And output "maximum_via_keten" equals 10000000
    And output "bedrag_binnen_mandaat" is true

  Scenario: Het hoofd stafbureau tot € 30.000
    Given parameter "bedrag" is 3000001
    Given parameter "keten" is the collection:
      | positie | functie            | organisatieonderdeel          | maximum_in_besluit | mag_verder_ondermandateren | rechtstreeks_ondergeschikt | instemming_vastgelegd |
      | 0       | directeur-generaal | dg economie en digitalisering | null               | true                       | true                       | false                 |
      | 1       | hoofd stafbureau   | dg economie en digitalisering | null               | false                      | true                       | false                 |
    When I evaluate outputs "keten_toegestaan,maximum_via_keten,bedrag_binnen_mandaat" of "besluit_mandaat_volmacht_machtiging_ezk"
    Then output "keten_toegestaan" is true
    And output "maximum_via_keten" equals 3000000
    And output "bedrag_binnen_mandaat" is false

  Scenario: Een lager bedrag in het ondermandaat wint
    Given parameter "bedrag" is 1
    Given parameter "keten" is the collection:
      | positie | functie            | organisatieonderdeel          | maximum_in_besluit | mag_verder_ondermandateren | rechtstreeks_ondergeschikt | instemming_vastgelegd |
      | 0       | directeur-generaal | dg economie en digitalisering | null               | true                       | true                       | false                 |
      | 1       | directeur          | dg economie en digitalisering | 1000000            | false                      | true                       | false                 |
    When I evaluate outputs "keten_toegestaan,maximum_via_keten" of "besluit_mandaat_volmacht_machtiging_ezk"
    Then output "keten_toegestaan" is true
    And output "maximum_via_keten" equals 1000000

  Scenario: Wie ondermandaat uit het gepubliceerde besluit heeft, geeft het niet door
    Given parameter "bedrag" is 1
    Given parameter "keten" is the collection:
      | positie | functie                 | organisatieonderdeel          | maximum_in_besluit | mag_verder_ondermandateren | rechtstreeks_ondergeschikt | instemming_vastgelegd |
      | 0       | directeur-generaal      | dg economie en digitalisering | null               | true                       | true                       | false                 |
      | 1       | directeur               | dg economie en digitalisering | null               | false                      | true                       | false                 |
      | 2       | mt-lid van een directie | dg economie en digitalisering | null               | false                      | true                       | false                 |
    When I evaluate outputs "keten_toegestaan,maximum_via_keten,bedrag_binnen_mandaat" of "besluit_mandaat_volmacht_machtiging_ezk"
    Then output "keten_toegestaan" is false
    And output "maximum_via_keten" equals 0
    And output "bedrag_binnen_mandaat" is false

  Scenario: Een functie die het ondermandaatbesluit niet noemt
    Given parameter "bedrag" is 1
    Given parameter "keten" is the collection:
      | positie | functie            | organisatieonderdeel          | maximum_in_besluit | mag_verder_ondermandateren | rechtstreeks_ondergeschikt | instemming_vastgelegd |
      | 0       | directeur-generaal | dg economie en digitalisering | null               | true                       | true                       | false                 |
      | 1       | afdelingshoofd     | dg economie en digitalisering | null               | false                      | true                       | false                 |
    When I evaluate outputs "keten_toegestaan,bedrag_binnen_mandaat" of "besluit_mandaat_volmacht_machtiging_ezk"
    Then output "keten_toegestaan" is false
    And output "bedrag_binnen_mandaat" is false

  Scenario: Een ondermandaat buiten het onderdeel van de gever mag niet
    Given parameter "bedrag" is 1
    Given parameter "keten" is the collection:
      | positie | functie            | organisatieonderdeel          | maximum_in_besluit | mag_verder_ondermandateren | rechtstreeks_ondergeschikt | instemming_vastgelegd |
      | 0       | directeur-generaal | dg klimaat en energie         | null               | true                       | true                       | false                 |
      | 1       | directeur          | dg economie en digitalisering | null               | false                      | true                       | false                 |
    When I evaluate outputs "keten_toegestaan,bedrag_binnen_mandaat" of "besluit_mandaat_volmacht_machtiging_ezk"
    Then output "keten_toegestaan" is false
    And output "bedrag_binnen_mandaat" is false

  Scenario: Het ondermandaatbesluit is van de DG, niet van de secretaris-generaal
    Given parameter "bedrag" is 1
    Given parameter "keten" is the collection:
      | positie | functie             | organisatieonderdeel          | maximum_in_besluit | mag_verder_ondermandateren | rechtstreeks_ondergeschikt | instemming_vastgelegd |
      | 0       | secretaris-generaal | dg economie en digitalisering | null               | true                       | true                       | false                 |
      | 1       | directeur           | dg economie en digitalisering | null               | false                      | true                       | false                 |
    When I evaluate outputs "keten_toegestaan,bedrag_binnen_mandaat" of "besluit_mandaat_volmacht_machtiging_ezk"
    Then output "keten_toegestaan" is false
    And output "bedrag_binnen_mandaat" is false

  Scenario: Een hoofd van dienst alleen handelt zonder maximum uit het besluit
    Given parameter "bedrag" is 900000000
    Given parameter "keten" is the collection:
      | positie | functie   | organisatieonderdeel           | maximum_in_besluit | mag_verder_ondermandateren | rechtstreeks_ondergeschikt | instemming_vastgelegd |
      | 0       | directeur | directie informatievoorziening | null               | true                       | true                       | false                 |
    When I evaluate outputs "keten_toegestaan,maximum_via_keten,bedrag_binnen_mandaat" of "besluit_mandaat_volmacht_machtiging_ezk"
    Then output "keten_toegestaan" is true
    And output "maximum_via_keten" is absent
    And output "bedrag_binnen_mandaat" is true

  Scenario: Positie 0 heeft mandaat uit het besluit zelf nodig
    Given parameter "bedrag" is 1
    Given parameter "keten" is the collection:
      | positie | functie   | organisatieonderdeel          | maximum_in_besluit | mag_verder_ondermandateren | rechtstreeks_ondergeschikt | instemming_vastgelegd |
      | 0       | directeur | dg economie en digitalisering | null               | false                      | true                       | false                 |
    When I evaluate outputs "keten_toegestaan,bedrag_binnen_mandaat" of "besluit_mandaat_volmacht_machtiging_ezk"
    Then output "keten_toegestaan" is false
    And output "bedrag_binnen_mandaat" is false

  Scenario: De secretaris-generaal op het werkterrein van een hoofd van dienst is geen positie 0
    Given parameter "bedrag" is 1
    Given parameter "keten" is the collection:
      | positie | functie             | organisatieonderdeel  | maximum_in_besluit | mag_verder_ondermandateren | rechtstreeks_ondergeschikt | instemming_vastgelegd |
      | 0       | secretaris-generaal | directie communicatie | null               | false                      | true                       | false                 |
    When I evaluate outputs "keten_toegestaan,maximum_via_keten,bedrag_binnen_mandaat" of "besluit_mandaat_volmacht_machtiging_ezk"
    Then output "keten_toegestaan" is false
    And output "maximum_via_keten" equals 0
    And output "bedrag_binnen_mandaat" is false

  Scenario: Een keten in een onderdeel dat het besluit niet kent mag niet
    Given parameter "bedrag" is 1
    Given parameter "keten" is the collection:
      | positie | functie            | organisatieonderdeel | maximum_in_besluit | mag_verder_ondermandateren | rechtstreeks_ondergeschikt | instemming_vastgelegd |
      | 0       | directeur-generaal | onbekend onderdeel   | null               | false                      | true                       | false                 |
    When I evaluate outputs "keten_toegestaan,maximum_via_keten" of "besluit_mandaat_volmacht_machtiging_ezk"
    Then output "keten_toegestaan" is false
    And output "maximum_via_keten" equals 0
