Feature: Het DG Digitale Samenleving en Overheid onder het Besluit mandaat, volmacht en machtiging EZK
  Als organisatie onder het DG Digitale Samenleving en Overheid
  Wil ik dat het besluit mijn keten aan het tijdelijke besluit digitale zaken voorlegt
  Zodat de bedragen en regels van BZK gelden tot er een eigen besluit is

  # From 23 February 2026 the decree passes a chain whose position 0 is in this part
  # to the Tijdelijk besluit mandaat, volmacht en machtiging digitale zaken EZK 2026,
  # which applies Bijlage 1 (rows of BZK Kerndepartement en ABD) and the chain rules
  # of the Mandaatbesluit BZK 2025 with the directeur-generaal at position 0.
  # Amounts in eurocent.

  Background:
    Given parameter "handeling" is "offerte_aanvaarden"
    Given parameter "bedrag" is 200000000

  Scenario: Een directeur onder de DG met vastgelegde instemming tot € 2.000.000
    Given the calculation date is "2026-03-01"
    Given parameter "keten" is the collection:
      | positie | functie            | organisatieonderdeel                | maximum_in_besluit | mag_verder_ondermandateren | rechtstreeks_ondergeschikt | instemming_vastgelegd |
      | 0       | directeur-generaal | dg digitale samenleving en overheid | null               | true                       | true                       | false                 |
      | 1       | directeur          | dg digitale samenleving en overheid | null               | false                      | true                       | true                  |
    When I evaluate outputs "keten_toegestaan,maximum_via_keten,bedrag_binnen_mandaat" of "besluit_mandaat_volmacht_machtiging_ezk"
    Then output "keten_toegestaan" is true
    And output "maximum_via_keten" equals 200000000
    And output "bedrag_binnen_mandaat" is true

  Scenario: Zonder instemming boven € 50.000 mag het ondermandaat niet
    Given the calculation date is "2026-03-01"
    Given parameter "keten" is the collection:
      | positie | functie            | organisatieonderdeel                | maximum_in_besluit | mag_verder_ondermandateren | rechtstreeks_ondergeschikt | instemming_vastgelegd |
      | 0       | directeur-generaal | dg digitale samenleving en overheid | null               | true                       | true                       | false                 |
      | 1       | directeur          | dg digitale samenleving en overheid | null               | false                      | true                       | false                 |
    When I evaluate outputs "keten_toegestaan,maximum_via_keten" of "besluit_mandaat_volmacht_machtiging_ezk"
    Then output "keten_toegestaan" is false
    And output "maximum_via_keten" equals 0

  Scenario: Verder ondermandaat onder de DG volgt de regels van BZK
    Given the calculation date is "2026-03-01"
    Given parameter "keten" is the collection:
      | positie | functie            | organisatieonderdeel                | maximum_in_besluit | mag_verder_ondermandateren | rechtstreeks_ondergeschikt | instemming_vastgelegd |
      | 0       | directeur-generaal | dg digitale samenleving en overheid | null               | true                       | true                       | false                 |
      | 1       | directeur          | dg digitale samenleving en overheid | null               | true                       | true                       | true                  |
      | 2       | afdelingshoofd     | dg digitale samenleving en overheid | null               | false                      | true                       | false                 |
    When I evaluate outputs "keten_toegestaan,maximum_via_keten" of "besluit_mandaat_volmacht_machtiging_ezk"
    Then output "keten_toegestaan" is true
    And output "maximum_via_keten" equals 5000000

  Scenario: Een schakel buiten het DG valt niet onder het tijdelijke besluit
    Given the calculation date is "2026-03-01"
    Given parameter "keten" is the collection:
      | positie | functie                     | organisatieonderdeel                | maximum_in_besluit | mag_verder_ondermandateren | rechtstreeks_ondergeschikt | instemming_vastgelegd |
      | 0       | directeur-generaal          | dg digitale samenleving en overheid | null               | true                       | true                       | false                 |
      | 1       | manager organisatie-eenheid | odi                                 | null               | false                      | true                       | true                  |
    When I evaluate outputs "keten_toegestaan,maximum_via_keten" of "besluit_mandaat_volmacht_machtiging_ezk"
    Then output "keten_toegestaan" is false
    And output "maximum_via_keten" equals 0

  Scenario: Voor 23 februari 2026 geldt het tijdelijke besluit nog niet
    Given the calculation date is "2026-02-10"
    Given parameter "keten" is the collection:
      | positie | functie            | organisatieonderdeel                | maximum_in_besluit | mag_verder_ondermandateren | rechtstreeks_ondergeschikt | instemming_vastgelegd |
      | 0       | directeur-generaal | dg digitale samenleving en overheid | null               | true                       | true                       | false                 |
      | 1       | directeur          | dg digitale samenleving en overheid | null               | false                      | true                       | true                  |
    When I evaluate outputs "keten_toegestaan,maximum_via_keten" of "besluit_mandaat_volmacht_machtiging_ezk"
    Then output "keten_toegestaan" is false
    And output "maximum_via_keten" equals 0
