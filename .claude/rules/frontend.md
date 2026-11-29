---
paths:
  - "frontend/**"
---

# Frontend

- Het designsysteem is `@nldd/design-system`. Zoek een component, attribuut of icoon op met de skill `nldd-design`; bouw met `nldd-design-build`; verhoog een versie met `nldd-design-upgrade`.
- Drie valkuilen van het designsysteem, uitgelegd in `docs/ontwerp.md`:
  - Zet de velden van een `nldd-form` in één vast element (`FormFields`); het formulier verplaatst zijn directe kinderen.
  - Luister bij een `select` in een `nldd-dropdown` met `onChange` op de `select`, niet ook op de dropdown.
  - Luister in het menu van een knop of icoonknop met `useMenuSelect` als een keuze een paneel of dialoog opent; dan krijgt de knop de focus terug.
- Controleer `nldd-*`-markup met `npx nldd lint` (skill `nldd-design-validate`); de controle bij een commit doet dat ook.
- Verhoog `@nldd/design-system` in `frontend/package-lock.json` en `ontwikkelportaal/package-lock.json` samen: `backend/tests/test_deploy_files.py` eist dezelfde versie.
- Na `npm install` van een nieuwe versie serveert een draaiende Vite de oude nog uit `frontend/node_modules/.vite`. Herstart met `--force`.
- De waarschuwingen `[nldd]` verschijnen alleen in een ontwikkelbuild, niet in een productiebuild en niet in de unittests.
- De meetscripts (`just check-spacing`, `just check-access`, `just check-a11y`, `just check-speed`) hebben draaiende servers en een browser nodig. Zet `CHROME_PATH` op een geïnstalleerde Chrome als de browser uit de Playwright-cache niet start.
