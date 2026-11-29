---
name: grip-starten
description: Start grip lokaal (database, backend en frontend) met fictieve voorbeeldgegevens, en bekijk een scherm als een andere persoon. Gebruik bij "start grip", "draai het lokaal", "laat het scherm zien", of om een wijziging in de echte app te controleren.
---

# Grip lokaal starten

Nodig: een containerengine met compose (Podman of Docker), `just`, en voor werk buiten de containers `uv` en `npm`.

## Starten

```
just dev      # database, backend en frontend, in de voorgrond
just seed     # fictieve voorbeeldgegevens, alleen in een lege database
```

Of in de achtergrond: `just up`, stoppen met `just down`. Alleen de database (genoeg voor tests en migraties): `just db`, daarna `just migrate`.

| Service | Adres |
|---|---|
| Frontend | http://localhost:5183 |
| Backend | http://localhost:8010 |
| Postgres | poort 5434 |

Lokaal is er geen login: `DEV_NO_AUTH` staat aan en je bent de eerste beheerder uit de voorbeeldgegevens.

## Als een andere persoon kijken

- In de app: rechtsboven, onder je naam, "Bekijk als".
- Vanuit een script of browser: de cookie `grip_dev_person` met het id van een persoon (`just seed` toont de ids). Gebruik een eigen hostnaam zoals `onderzoek.localhost`, zodat de cookie niet op de localhost komt waarin je werkt.

## Controleren

- `just test`, `just lint`, `just typecheck`.
- Een scherm meet je in een zichtbaar browservenster voordat je het af noemt (`docs/ontwerp.md`). Met draaiende servers: `just check-spacing`, `just check-access`.

## Meer

- De omgeving zoals op het platform, met een echte login en FSC tussen twee instanties: `just local-up`, zie `docs/lokaal.md`.
- Grip als Rijksorganisatie met het Rijkslint op documenten: `just preview`.
