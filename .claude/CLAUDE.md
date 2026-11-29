@../AGENTS.md

## Claude Code

De regels hierboven gelden voor elke assistent. Dit deel gaat alleen over Claude Code.

- Plugins: `.claude/settings.json` zet de plugins aan die bij dit project horen. Installeer ze eenmalig, zie [bijdragen met Claude Code](../README.md#bijdragen-met-claude-code).
- Regels per pad staan in `.claude/rules/`: ze laden pas als je een bestand in dat pad leest of schrijft.
- Skills van dit project staan in `.claude/skills/`: `/grip-starten` en `/adr`.
- Een scherm bouw je met de skill `nldd-design-build` van de plugin `nldd-design-system`, binnen de regels van `docs/ontwerp.md`.
- Een groter stuk werk: ontwerp en bouwplan met de plugin `superpowers`, in `docs/superpowers/specs/` en `docs/superpowers/plans/`. Het ontwikkelportaal toont ze, dus schrijf ze zoals de rest van `docs/`.
