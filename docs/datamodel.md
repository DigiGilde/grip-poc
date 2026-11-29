# Datamodel

De tabellen van grip in diagrammen, per cluster. De diagrammen komen uit de SQLAlchemy-modellen in `backend/grip/models`, dus ze tonen wat de code nu heeft.

## Zo lees je een diagram

- Een vak is een tabel met de primaire sleutel (PK) en de kolommen die naar een andere tabel verwijzen (FK). Onderaan staat hoeveel kolommen er verder zijn.
- Een lijn loopt van een verwijzende kolom naar de tabel waar die naar wijst. Een kraaienpoot staat aan de kant van de vele rijen, een streep aan de kant van hoogstens één. Een rondje bij de tabel waar de lijn heen gaat: de kolom mag leeg zijn.
- Een gestippeld vak is een tabel uit een ander cluster.
- Bijna elke tabel legt met een verwijzing naar `person` vast wie iets deed: de kolommen op `_by_id`, zoals `created_by_id` en `decided_by_id`, en `author_id`, `reviewer_id` en `requester_id`. Zo'n kolom staat grijs in het vak en krijgt geen lijn, dus een lijn naar `person` betekent dat de rij over die persoon gaat.

## Bijwerken

`just datamodel` maakt de diagrammen opnieuw. `just datamodel-check` faalt als ze niet meer kloppen met de modellen; dat draait ook in CI. Een nieuwe tabel krijgt een cluster in `backend/grip/dev/datamodel.py`; zonder cluster stopt het maken van de diagrammen.

## Overzicht

Welke clusters naar elkaar verwijzen, zonder de kolommen die vastleggen wie iets deed.

![De clusters en hun verwijzingen](datamodel/overzicht.svg)

## Tarieven

![De tabellen van Tarieven](datamodel/tarieven.svg)

## Mensen

![De tabellen van Mensen](datamodel/mensen.svg)

## Organisaties en rollencatalogus

![De tabellen van Organisaties en rollencatalogus](datamodel/organisaties.svg)

## Opdracht en begroting

![De tabellen van Opdracht en begroting](datamodel/opdracht.svg)

## Offerte

![De tabellen van Offerte](datamodel/offerte.svg)

## Afrekenen

![De tabellen van Afrekenen](datamodel/afrekenen.svg)

## Kosten

![De tabellen van Kosten](datamodel/kosten.svg)

## Vacatures

![De tabellen van Vacatures](datamodel/vacatures.svg)

## Vacatureteksten

![De tabellen van Vacatureteksten](datamodel/vacatureteksten.svg)

## Federatie

![De tabellen van Federatie](datamodel/federatie.svg)

## Kroniek en stroom

`stream_event` verwijst bewust naar geen enkele tabel. De stroom is de bron; de tabellen op het pad naar een opdracht zijn leesmodellen die uit de feiten volgen (zie [kroniek van een opdracht](kroniek.md) en [ADR 0056](adr/0056-de-kroniek-van-een-opdracht-als-bron.md)).

![De tabel van Kroniek en stroom](datamodel/kroniek.svg)

## Taken en meldingen

![De tabellen van Taken en meldingen](datamodel/taken.svg)

## Platform

![De tabellen van Platform](datamodel/platform.svg)
