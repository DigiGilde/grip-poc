Feature: Mandaat uit het Besluit mandaat, volmacht en machtiging EZK
  Als organisatie onder het ministerie van EZK
  Wil ik weten wie mandaat heeft uit het besluit zelf
  Zodat een keten van ondermandaat bij de juiste functie begint

  # The hoofden van dienst of artikel 1, onder d, have mandate on their werkterrein
  # (artikel 6); the secretaris-generaal (artikel 4, eerste lid, onder e) and the
  # plaatsvervangend secretaris-generaal (artikel 5) for what is not the werkterrein of
  # a hoofd van dienst, read as the algemene leiding. None has a maximum in the decree.
  # A part the decree does not know gives no mandate. From 23 February 2026 the
  # tijdelijke besluit digitale zaken gives the directeur-generaal of the DG Digitale
  # Samenleving en Overheid the mandate and the amount of a directeur-generaal of the
  # BZK kerndepartement. Amounts in eurocent.

  Scenario: De secretaris-generaal heeft in de algemene leiding geen maximum in het besluit
    Given the calculation date is "2026-03-01"
    Given parameter "functie" is "secretaris-generaal"
    Given parameter "organisatieonderdeel" is "algemene leiding"
    When I evaluate outputs "mandaat_uit_besluit,maximum_uit_besluit" of "besluit_mandaat_volmacht_machtiging_ezk"
    Then output "mandaat_uit_besluit" is true
    And output "maximum_uit_besluit" is absent

  Scenario: De secretaris-generaal heeft geen mandaat op het werkterrein van een hoofd van dienst
    Given the calculation date is "2026-03-01"
    Given parameter "functie" is "secretaris-generaal"
    Given parameter "organisatieonderdeel" is "dg economie en digitalisering"
    When I evaluate outputs "mandaat_uit_besluit,maximum_uit_besluit" of "besluit_mandaat_volmacht_machtiging_ezk"
    Then output "mandaat_uit_besluit" is false
    And output "maximum_uit_besluit" equals 0

  Scenario: De plaatsvervangend secretaris-generaal van EZK heeft geen mandaat uit het tijdelijke besluit
    Given the calculation date is "2026-03-01"
    Given parameter "functie" is "plaatsvervangend secretaris-generaal"
    Given parameter "organisatieonderdeel" is "dg digitale samenleving en overheid"
    When I evaluate outputs "mandaat_uit_besluit,maximum_uit_besluit" of "besluit_mandaat_volmacht_machtiging_ezk"
    Then output "mandaat_uit_besluit" is false
    And output "maximum_uit_besluit" equals 0

  Scenario: Een onderdeel dat het besluit niet kent geeft geen mandaat
    Given the calculation date is "2026-03-01"
    Given parameter "functie" is "secretaris-generaal"
    Given parameter "organisatieonderdeel" is "onbekend onderdeel"
    When I evaluate outputs "mandaat_uit_besluit,maximum_uit_besluit" of "besluit_mandaat_volmacht_machtiging_ezk"
    Then output "mandaat_uit_besluit" is false
    And output "maximum_uit_besluit" equals 0

  Scenario: De directeur-generaal Economie en Digitalisering is hoofd van dienst
    Given the calculation date is "2025-10-01"
    Given parameter "functie" is "directeur-generaal"
    Given parameter "organisatieonderdeel" is "dg economie en digitalisering"
    When I evaluate outputs "mandaat_uit_besluit,maximum_uit_besluit" of "besluit_mandaat_volmacht_machtiging_ezk"
    Then output "mandaat_uit_besluit" is true
    And output "maximum_uit_besluit" is absent

  Scenario: Een directeur onder de DG heeft ondermandaat, geen mandaat uit het besluit
    Given the calculation date is "2026-03-01"
    Given parameter "functie" is "directeur"
    Given parameter "organisatieonderdeel" is "dg economie en digitalisering"
    When I evaluate outputs "mandaat_uit_besluit,maximum_uit_besluit" of "besluit_mandaat_volmacht_machtiging_ezk"
    Then output "mandaat_uit_besluit" is false
    And output "maximum_uit_besluit" equals 0

  Scenario: De secretaris-directeur van de Productiviteitsraad is nog geen hoofd van dienst op 1 februari 2026
    Given the calculation date is "2026-02-01"
    Given parameter "functie" is "secretaris-directeur"
    Given parameter "organisatieonderdeel" is "secretariaat van de productiviteitsraad"
    When I evaluate outputs "mandaat_uit_besluit" of "besluit_mandaat_volmacht_machtiging_ezk"
    Then output "mandaat_uit_besluit" is false

  Scenario: De secretaris-directeur van de Productiviteitsraad is hoofd van dienst vanaf 2 februari 2026
    Given the calculation date is "2026-02-02"
    Given parameter "functie" is "secretaris-directeur"
    Given parameter "organisatieonderdeel" is "secretariaat van de productiviteitsraad"
    When I evaluate outputs "mandaat_uit_besluit,maximum_uit_besluit" of "besluit_mandaat_volmacht_machtiging_ezk"
    Then output "mandaat_uit_besluit" is true
    And output "maximum_uit_besluit" is absent

  Scenario: De directeur-generaal Digitale Samenleving en Overheid heeft het bedrag van BZK
    Given the calculation date is "2026-03-01"
    Given parameter "functie" is "directeur-generaal"
    Given parameter "organisatieonderdeel" is "dg digitale samenleving en overheid"
    When I evaluate outputs "mandaat_uit_besluit,maximum_uit_besluit" of "besluit_mandaat_volmacht_machtiging_ezk"
    Then output "mandaat_uit_besluit" is true
    And output "maximum_uit_besluit" equals 1000000000

  Scenario: Voor 23 februari 2026 heeft de DG Digitale Samenleving en Overheid geen mandaat uit het besluit
    Given the calculation date is "2026-02-10"
    Given parameter "functie" is "directeur-generaal"
    Given parameter "organisatieonderdeel" is "dg digitale samenleving en overheid"
    When I evaluate outputs "mandaat_uit_besluit,maximum_uit_besluit" of "besluit_mandaat_volmacht_machtiging_ezk"
    Then output "mandaat_uit_besluit" is false
    And output "maximum_uit_besluit" equals 0
