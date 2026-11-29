Feature: Geen gezamenlijke bevoegdheid onder het Besluit mandaat, volmacht en machtiging EZK
  Als organisatie onder het ministerie van EZK
  Wil ik weten of iemand mee moet tekenen
  Zodat een grote ICT-verplichting niet ten onrechte op een tweede handtekening wacht

  # The hoofden van dienst have mandate "ieder voor zich" (artikel 6, eerste lid); the
  # decree knows no power held together with another, also not for the part under the
  # tijdelijke besluit digitale zaken (3.3, tweede lid, of the BZK decree binds the
  # secretaris-generaal of BZK only). Amounts in eurocent.

  Background:
    Given the calculation date is "2026-03-01"
    Given parameter "soort_verplichting" is "ict"
    Given parameter "bedrag" is 1000000001

  Scenario: De secretaris-generaal tekent ook boven 10 miljoen euro voor ICT alleen
    Given parameter "functie" is "secretaris-generaal"
    Given parameter "organisatieonderdeel" is "dg economie en digitalisering"
    When I evaluate outputs "medeondertekening_vereist,aantal_medeondertekenaars,medeondertekenaar_functies" of "besluit_mandaat_volmacht_machtiging_ezk"
    Then output "medeondertekening_vereist" is false
    And output "aantal_medeondertekenaars" equals 0
    And output "medeondertekenaar_functies" equals '[]'

  Scenario: De DG Digitale Samenleving en Overheid tekent alleen
    Given parameter "functie" is "directeur-generaal"
    Given parameter "organisatieonderdeel" is "dg digitale samenleving en overheid"
    When I evaluate outputs "medeondertekening_vereist,aantal_medeondertekenaars,medeondertekenaar_functies" of "besluit_mandaat_volmacht_machtiging_ezk"
    Then output "medeondertekening_vereist" is false
    And output "aantal_medeondertekenaars" equals 0
    And output "medeondertekenaar_functies" equals '[]'
