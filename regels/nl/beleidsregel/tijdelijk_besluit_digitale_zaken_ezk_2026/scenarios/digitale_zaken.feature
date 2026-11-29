Feature: Het tijdelijke besluit digitale zaken neemt het mandaat van BZK over
  Als organisatie onder het DG Digitale Samenleving en Overheid
  Wil ik weten welk mandaat het tijdelijke besluit mij geeft
  Zodat ik werk met de bedragen en regels van BZK tot er een eigen besluit is

  # Artikel 1, onder c en f: the mandate of the directeur-generaal Digitalisering en
  # Overheidsorganisatie and what was granted on his behalf, as on 22 February 2026.
  # Grip reads it for the directeur-generaal of the part `dg digitale samenleving en
  # overheid`, with the rows of BZK Kerndepartement en ABD in Bijlage 1 and the chain
  # rules of the Mandaatbesluit BZK 2025. Amounts in eurocent.

  Background:
    Given the calculation date is "2026-03-01"
    Given parameter "handeling" is "offerte_aanvaarden"

  Scenario: De directeur-generaal heeft het bedrag van een directeur-generaal van het kerndepartement
    Given parameter "functie" is "directeur-generaal"
    Given parameter "organisatieonderdeel" is "dg digitale samenleving en overheid"
    When I evaluate outputs "mandaat_uit_besluit,maximum_uit_besluit" of "tijdelijk_besluit_digitale_zaken_ezk_2026"
    Then output "mandaat_uit_besluit" is true
    And output "maximum_uit_besluit" equals 1000000000

  Scenario: Een directeur heeft geen mandaat uit het tijdelijke besluit zelf
    Given parameter "functie" is "directeur"
    Given parameter "organisatieonderdeel" is "dg digitale samenleving en overheid"
    When I evaluate outputs "mandaat_uit_besluit,maximum_uit_besluit" of "tijdelijk_besluit_digitale_zaken_ezk_2026"
    Then output "mandaat_uit_besluit" is false
    And output "maximum_uit_besluit" equals 0

  Scenario: Een afdelingshoofd onder de DG tot precies € 50.000 zonder instemming
    Given parameter "bedrag" is 5000000
    Given parameter "keten" is the collection:
      | positie | functie            | organisatieonderdeel                | maximum_in_besluit | mag_verder_ondermandateren | rechtstreeks_ondergeschikt | instemming_vastgelegd |
      | 0       | directeur-generaal | dg digitale samenleving en overheid | null               | true                       | true                       | false                 |
      | 1       | afdelingshoofd     | dg digitale samenleving en overheid | null               | false                      | true                       | false                 |
    When I evaluate outputs "keten_toegestaan,maximum_via_keten,bedrag_binnen_mandaat" of "tijdelijk_besluit_digitale_zaken_ezk_2026"
    Then output "keten_toegestaan" is true
    And output "maximum_via_keten" equals 5000000
    And output "bedrag_binnen_mandaat" is true

  Scenario: Positie 0 is de directeur-generaal van het DG
    Given parameter "bedrag" is 1
    Given parameter "keten" is the collection:
      | positie | functie   | organisatieonderdeel                | maximum_in_besluit | mag_verder_ondermandateren | rechtstreeks_ondergeschikt | instemming_vastgelegd |
      | 0       | directeur | dg digitale samenleving en overheid | null               | true                       | true                       | false                 |
    When I evaluate outputs "keten_toegestaan,maximum_via_keten" of "tijdelijk_besluit_digitale_zaken_ezk_2026"
    Then output "keten_toegestaan" is false
    And output "maximum_via_keten" equals 0

  Scenario: Een functie zonder rij bij het kerndepartement krijgt geen ondermandaat
    Given parameter "bedrag" is 1
    Given parameter "keten" is the collection:
      | positie | functie                     | organisatieonderdeel                | maximum_in_besluit | mag_verder_ondermandateren | rechtstreeks_ondergeschikt | instemming_vastgelegd |
      | 0       | directeur-generaal          | dg digitale samenleving en overheid | null               | true                       | true                       | false                 |
      | 1       | manager organisatie-eenheid | dg digitale samenleving en overheid | null               | false                      | true                       | true                  |
    When I evaluate outputs "keten_toegestaan" of "tijdelijk_besluit_digitale_zaken_ezk_2026"
    Then output "keten_toegestaan" is false

  Scenario: De gezamenlijke volmacht van BZK geldt hier niet
    Given parameter "functie" is "directeur-generaal"
    Given parameter "organisatieonderdeel" is "dg digitale samenleving en overheid"
    Given parameter "soort_verplichting" is "ict"
    Given parameter "bedrag" is 1000000001
    When I evaluate outputs "medeondertekening_vereist,aantal_medeondertekenaars,medeondertekenaar_functies" of "tijdelijk_besluit_digitale_zaken_ezk_2026"
    Then output "medeondertekening_vereist" is false
    And output "aantal_medeondertekenaars" equals 0
    And output "medeondertekenaar_functies" equals '[]'
