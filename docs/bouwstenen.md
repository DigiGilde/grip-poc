# Bouwstenen

Welke standaarden en bouwstenen van de overheid en daarbuiten grip toepast, waar dat gebeurt en waar de bron staat. Grip neemt de bron als basis; waar grip afwijkt of iets nog niet bouwt, staat dat erbij.

De kolom Forum geeft de status bij Forum Standaardisatie: **verplicht** (pas toe of leg uit), **in behandeling**, of leeg als de standaard niet op de lijsten staat. Stand van 28 november 2026.

| Status | Betekenis |
|---|---|
| In gebruik | Gebouwd en in gebruik |
| Deels | Een deel is gebouwd; wat ontbreekt staat erbij |
| Voorbereid | De vorm is gebouwd, zodat de bouwsteen later kan aansluiten |
| Gepland | Besloten of ontworpen, nog niet gebouwd |
| Denkmodel | Grip volgt het begrippenkader, zonder een technische koppeling |
| Niet gebruikt | Bewust niet, of nog niet aan de orde |

## Tussen organisaties

| Bouwsteen | Status | Waar in grip | Forum | Bron |
|---|---|---|---|---|
| FSC (Federated Service Connectivity) | In gebruik, in een testgroep | ADR 0007, 0016, 0054, 0062; [architectuur](architectuur.md); `federation/outway.py`, `federation/peers.py`, `deploy/zad/fsc/` | Verplicht, als REST-profiel van Digikoppeling | [FSC Core](https://gitdocumentatie.logius.nl/publicatie/fsc/core/), [FSC Logging 1.1.0](https://gitdocumentatie.logius.nl/publicatie/fsc/logging/1.1.0/) (Logius) |
| Digikoppeling | Via FSC | Grip gebruikt alleen het REST-profiel met FSC | [Verplicht](https://www.forumstandaardisatie.nl/open-standaarden/digikoppeling) | [Digikoppeling](https://www.logius.nl/standaarden/digikoppeling/architectuur-en-koppelvlakstandaarden/) (Logius) |
| NL GOV REST API Design Rules | In gebruik | ADR 0006, 0019, 0060; `federation/contract/spectral/adr-linter.yaml`; `just contract-check` | [Verplicht](https://www.forumstandaardisatie.nl/open-standaarden/rest-api-design-rules) | [API Design Rules 2.2.2](https://gitdocumentatie.logius.nl/publicatie/api/adr/2.2.2/) (Logius) |
| OpenAPI 3.1 | In gebruik | `federation/contract/*/v1/openapi.yaml` | [Verplicht](https://www.forumstandaardisatie.nl/open-standaarden/openapi-specification) | [OpenAPI 3.1.1](https://spec.openapis.org/oas/v3.1.1.html) |
| JSON Schema 2020-12 | In gebruik | `federation/contract/schemas/` | | [JSON Schema 2020-12](https://json-schema.org/draft/2020-12) |
| JSON-LD 1.1 | In gebruik | ADR 0004, 0005; `federation/contract/context.jsonld`, `federation/contract/vocabulaire/` | | [JSON-LD 1.1](https://www.w3.org/TR/json-ld11/) (W3C) |
| Problem Details (RFC 9457) | In gebruik | `core/problem.py`, `federation/problems.py`, `contract/schemas/problem.schema.json` | | [RFC 9457](https://www.rfc-editor.org/info/rfc9457) |
| RFC 3339 (tijdstippen) | In gebruik | Alle tijdstippen in het contract | | [RFC 3339](https://www.rfc-editor.org/info/rfc3339) |
| TOOI | In gebruik | Organisaties op TOOI-URI; `models/organisation.py`, `integrations/organisations/`; [organisaties](organisaties.md) | [Verplicht](https://www.forumstandaardisatie.nl/open-standaarden/tooi) | [TOOI](https://standaarden.overheid.nl/tooi) (KOOP), [Register van Overheidsorganisaties](https://organisaties.overheid.nl/) |
| OIN | Deels | `INSTANCE_OIN` in `core/config.py`, als bron van een CloudEvent; ADR 0016 (open: OIN of FSC-peer) | Onderdeel van Digikoppeling | [OIN](https://www.logius.nl/diensten/oin), [OIN-register](https://oinregister.logius.nl) (Logius) |

## Toegang en identiteit

| Bouwsteen | Status | Waar in grip | Forum | Bron |
|---|---|---|---|---|
| FTV (Federatieve Toegangsverlening) | Voorbereid | ADR 0008 ("een beslisfunctie, FTV later"); [toegang](toegang.md). Elke beslissing loopt via `decide()` in `access/decider.py` | | [FTV](https://vng-realisatie.github.io/ftv/) |
| AuthZEN, NLGov-profiel | Voorbereid | `access/types.py` bouwt een AuthZEN-verzoek en leest een AuthZEN-antwoord; een extern beslispunt is niet aangesloten | In behandeling | [NLGov AuthZEN](https://gitdocumentatie.logius.nl/publicatie/ftv/authzen/) (Logius), [OpenID AuthZEN Authorization API 1.0](https://openid.net/specs/authorization-api-1_0.html) |
| Authorization Decision Log (FTV) | Niet gebouwd | Toegangsbeslissingen worden niet in deze vorm gelogd | | [ADL 1.0.0](https://gitdocumentatie.logius.nl/publicatie/ftv/adl/1.0.0/) (Logius) |
| OpenID Connect, NL GOV | Deels | Inloggen met de code flow en PKCE (S256) via Keycloak; `core/auth.py`; [inloggen met SSO Rijk](sso-rijk.md). Het profiel wordt niet als geheel nagelopen | [Verplicht](https://www.forumstandaardisatie.nl/open-standaarden/authenticatie-standaarden) | [OpenID NLGov](https://gitdocumentatie.logius.nl/publicatie/api/oidc/) (Logius) |
| SSO Rijk | In gebruik | Via de realm van het platform; [inloggen met SSO Rijk](sso-rijk.md) | | Geen openbare specificatie gevonden |
| PKIoverheid | Niet gebruikt | FSC draait op een eigen test-CA (`deploy/zad/fsc/pki.sh`); [bewijs van een besluit](bewijs.md) beschrijft wat grip met een certificaat zou kunnen | | [PKIoverheid](https://www.logius.nl/diensten/pkioverheid) (Logius) |
| RegelRecht | In gebruik | De engine voert de vastgestelde mandaatbesluiten uit (`regels/nl/`, `integrations/regelrecht.py`); `decide()` laat een akkoord op een ontvangen offerte toe op een keten van mandaat en ondermandaat, en de verklaring noemt regeling, hash, engine en keten (ADR 0063, 0065; [mandaten en RegelRecht](mandaten.md), [toegang](toegang.md), [bewijs van een besluit](bewijs.md)). Alleen de handeling `offerte_aanvaarden`; gezamenlijk tekenen nog niet | | [RegelRecht](https://regelrecht.rijks.app), [documentatie](https://docs.regelrecht.rijks.app) |

## Bewijs en vastleggen

| Bouwsteen | Status | Waar in grip | Forum | Bron |
|---|---|---|---|---|
| JWS en JWK (RFC 7515, 7517) | In gebruik | Het akkoord tussen instanties en de verklaring van een besluit; `federation/signing.py`, `proof/jose.py` | | [RFC 7515](https://www.rfc-editor.org/info/rfc7515), [RFC 7517](https://www.rfc-editor.org/info/rfc7517) |
| JSON Canonicalization Scheme (RFC 8785) | In gebruik | Hash van een offerte, verklaring, nonce, keten van gebeurtenissen; ADR 0020, 0028, 0029 | | [RFC 8785](https://www.rfc-editor.org/info/rfc8785) |
| Tijdstempel (RFC 3161) | Deels | Optioneel per instantie; `proof/timestamp.py`; ADR 0029 | | [RFC 3161](https://www.rfc-editor.org/info/rfc3161) |
| WebAuthn (passkeys) | In gebruik | Opnieuw inloggen en een besluit bevestigen; `proof/passkey.py`; ADR 0037; [passkeys en grip installeren](passkeys-en-installeren.md) | | [WebAuthn Level 3](https://www.w3.org/TR/webauthn-3/) (W3C) |
| eIDAS | Denkmodel | ADR 0029 zegt welke eigenschappen het bewijs heeft, niet welk niveau van handtekening het haalt | | [Verordening (EU) 2024/1183](https://eur-lex.europa.eu/eli/reg/2024/1183/oj) |
| Chronolexografie | Denkmodel | De kroniek: een feit legt vast wie wat vaststelde, de stand wordt afgeleid; ADR 0056; [kroniek van een opdracht](kroniek.md); `chronicle/` | | [Position paper](https://chronolexografie-3e7a8b.gitlab.io/position-paper/PositionPaperChronolexografie.pdf) (denktank Achterkant van de Overheid) |
| Archiefwet en selectielijsten | In gebruik | Bewaren en vernietigen per zaak; ADR 0057 | | [Archiefwet 1995](https://wetten.overheid.nl/BWBR0007376/) |

## Gebeurtenissen en logging

| Bouwsteen | Status | Waar in grip | Forum | Bron |
|---|---|---|---|---|
| CloudEvents, NL GOV-profiel | Deels | De stroom `/gebeurtenissen`; `events/cloudevents.py`; ADR 0028; [gebeurtenissen](gebeurtenissen.md). Abonneren en afleveren zijn niet gebouwd | [Verplicht](https://www.forumstandaardisatie.nl/open-standaarden/nl-gov-profile-cloudevents) | [NL GOV profile for CloudEvents](https://gitdocumentatie.logius.nl/publicatie/notificatieservices/cloudevents-nl/1.0/) (Logius), [CloudEvents](https://cloudevents.io/) (CNCF) |
| Logboek Dataverwerkingen | Deels | Wie gegevens van de klassen D, E en F leest, wordt vastgelegd; een gebeurtenis wordt een logregel met `dpl.core`-attributen; `events/logboek.py`; [gebeurtenissen](gebeurtenissen.md). Versturen naar een Logboek is niet gebouwd | In behandeling | [Logboek dataverwerkingen 1.0.0](https://gitdocumentatie.logius.nl/publicatie/logboek/dataverwerkingen/1.0.0/) (Logius) |
| OpenTelemetry | Deels | De vorm van een logregel voor het Logboek | | [OpenTelemetry](https://opentelemetry.io/docs/specs/otel/) (CNCF) |
| W3C Trace Context | Deels | `traceparent` wordt gelezen (`middleware/event_context.py`); meesturen bij uitgaande berichten is niet gebouwd | | [Trace Context](https://www.w3.org/TR/trace-context/) (W3C) |
| Web Push (RFC 8030, 8291, 8292) | In gebruik | Meldingen op het eigen apparaat; `integrations/push/`; ADR 0040 | | [RFC 8030](https://www.rfc-editor.org/info/rfc8030), [RFC 8291](https://www.rfc-editor.org/info/rfc8291), [RFC 8292](https://www.rfc-editor.org/info/rfc8292) |

## Schermen

| Bouwsteen | Status | Waar in grip | Forum | Bron |
|---|---|---|---|---|
| NLDD Designsysteem | In gebruik | Alle schermen, `@nldd/design-system` in `frontend/package.json`; [ontwerp van de schermen](ontwerp.md); gemelde punten in [wat op iemand wacht](openstaand.md) | | [NLDD Designsysteem](https://design.digitaledienst.overheid.nl/) (Nederlandse Digitale Dienst) |
| Digitoegankelijk (EN 301 549 met WCAG 2.1) | Deels | Gecontroleerd met axe; een onderzoek volgens WCAG-EM en een toegankelijkheidsverklaring ontbreken; [toegankelijkheid](toegankelijkheid.md) | [Verplicht](https://www.forumstandaardisatie.nl/open-standaarden/digitoegankelijk-en-301-549-met-wcag-21) | [WCAG 2.2](https://www.w3.org/TR/WCAG22/), [WCAG-EM](https://www.w3.org/TR/wcag-em-2/) (W3C) |

## Beveiliging en beheer

| Bouwsteen | Status | Waar in grip | Forum | Bron |
|---|---|---|---|---|
| BIO2 | Niet geregeld | Een risicoanalyse is niet gedaan; [beveiliging](beveiliging.md) | | [BIO2](https://www.bio-overheid.nl/) |
| security.txt (RFC 9116) | Deels | De verwijzing is gebouwd; het adres levert de organisatie; [beveiliging](beveiliging.md) | [Verplicht](https://www.forumstandaardisatie.nl/open-standaarden/securitytxt) | [RFC 9116](https://www.rfc-editor.org/info/rfc9116) |
| ZAD | In gebruik | Elke instantie is een eigen project; [uitrollen op ZAD](uitrol-zad.md) | | |

## Onderzocht of gepland

| Bouwsteen | Status | Wat | Bron |
|---|---|---|---|
| European Business Wallet | Onderzocht | Mandaten als attestaties die een andere organisatie kan narekenen; een eigen organisatiewallet naast elke instantie als stand-in. Volgt op issue #24 | [COM(2025) 838](https://eur-lex.europa.eu/legal-content/EN/TXT/?uri=celex:52025PC0838), [EUDI ARF](https://eu-digital-identity-wallet.github.io/eudi-doc-architecture-and-reference-framework/), [WE BUILD](https://www.webuildconsortium.eu/) |
| Standaard voor Publieke Code, publiccode.yml | Niet gebruikt | | [Standaard voor Publieke Code](https://standard.publiccode.net/); publiccode.yml is bij Forum in behandeling |
| Common Ground, Haven | Niet gebruikt | Grip draait op ZAD | [Common Ground](https://commonground.nl/), [Haven](https://haven.commonground.nl/) |
| NL Design System | Niet gebruikt | Grip gebruikt het NLDD Designsysteem | [NL Design System](https://nldesignsystem.nl/) |

De status bij Forum Standaardisatie van standaarden die nog op de lijst moeten komen, staat op [standaarden in behandeling](https://www.forumstandaardisatie.nl/standaarden-in-behandeling).
