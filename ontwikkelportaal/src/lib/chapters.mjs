// The chapters of Documentatie: which document belongs where, in reading
// order. The only place this lives; the Markdown in docs/ knows nothing of it.
// Plain JavaScript so that scripts/check-site.mjs can read it too.
import { ROUTES } from './docs.mjs';

/**
 * @typedef {{ title?: string, docs: string[] }} ChapterGroup
 * @typedef {{ slug: string, title: string, description: string, groups: ChapterGroup[] }} Chapter
 */

/** A chapter's slug shares /documentatie/ with the document ids, so it may not equal one. @type {Chapter[]} */
export const CHAPTERS = [
  {
    slug: 'functioneel-ontwerp',
    title: 'Functioneel ontwerp',
    description: "Wat grip doet: begrippen en rekenregels, rollen en toegang, taken, werkstromen, gebeurtenissen en meldingen, en scenario's.",
    groups: [
      {
        docs: ['domein', 'rollen', 'toegang', 'taken', 'werkstromen', 'gebeurtenissen', 'meldingen', 'organisaties'],
      },
      {
        title: "Scenario's",
        docs: ['scenarios', 'scenarios/fundament-offerte', 'scenarios/moza-kostenpost', 'scenarios/koppeling', 'scenarios/fundament-afronden', 'scenarios/gdi-bzk-moza'],
      },
      {
        title: 'Instanties',
        docs: ['instanties', 'instanties/nldd', 'instanties/ezk', 'instanties/bzk', 'instanties/gdi', 'instanties/moza', 'instanties/odi', 'instanties/digigilde'],
      },
    ],
  },
  {
    slug: 'vormgeving',
    title: 'Vormgeving',
    description: 'Hoe een scherm wordt opgebouwd, het merk, toegankelijkheid en de rondes op visuele hiërarchie.',
    groups: [
      { docs: ['ontwerp', 'merk', 'navigatie-evaluatie', 'toegankelijkheid', 'offerte-document', 'rondgang'] },
      { title: 'Visuele hiërarchie', docs: ['hierarchie/a', 'hierarchie/b', 'hierarchie/c', 'hierarchie/d'] },
    ],
  },
  {
    slug: 'techniek',
    title: 'Techniek',
    description: 'Hoe grip in elkaar zit: architectuur, bouwstenen, beveiliging, bewijs, snelheid, inloggen en koppelingen.',
    groups: [
      {
        docs: [
          'repo/agents',
          'architectuur',
          'bouwstenen',
          'kroniek',
          'datamodel',
          'beveiliging',
          'bewijs',
          'mandaten',
          'snelheid',
          'sso-rijk',
          'passkeys-en-installeren',
          'wies',
          'import-grist',
          'vacatureteksten',
        ],
      },
    ],
  },
  {
    slug: 'lokaal-en-uitrol',
    title: 'Lokaal en uitrol',
    description: 'Grip lokaal draaien, uitrollen op het platform en verder werken op een andere machine.',
    groups: [{ docs: ['repo/readme', 'lokaal', 'uitrol-zad', 'overdracht'] }],
  },
  {
    slug: 'project',
    title: 'Project',
    description: 'De stand van het werk: wat er gebouwd is, wat niet, en wat op een beslissing of antwoord wacht.',
    groups: [
      { docs: ['plan', 'openstaand', 'basisbeschrijving'] },
      {
        title: 'Ontwerpen en bouwplannen',
        docs: [
          'superpowers/specs/2026-11-28-afronden-met-akkoord-design',
          'superpowers/plans/2026-11-28-eindrapport-versturen',
          'superpowers/plans/2026-11-28-mandaat-uit-functie',
          'superpowers/specs/2026-11-29-scherm-mandaatregeling-design',
          'superpowers/plans/2026-11-29-scherm-mandaatregeling',
          'superpowers/specs/2026-11-29-moeder-leest-mee-design',
          'superpowers/plans/2026-11-29-moeder-leest-mee',
          'superpowers/specs/2026-11-29-mandaatbesluiten-en-keten-design',
          'superpowers/plans/2026-11-29-mandaatbesluiten-en-keten',
          'superpowers/specs/2026-11-29-eigenaar-van-een-agentschap-design',
          'superpowers/plans/2026-11-29-eigenaar-van-een-agentschap',
          'superpowers/specs/2026-11-29-inkoopfacturen-design',
          'superpowers/plans/2026-11-29-inkoopfacturen',
        ],
      },
    ],
  },
];

export const chapterRoute = (/** @type {Chapter} */ chapter) => `${ROUTES.docs}${chapter.slug}/`;

export const docRoute = (/** @type {string} */ id) => `${ROUTES.docs}${id}/`;

/** The documents of a chapter in reading order. */
export const chapterDocs = (/** @type {Chapter} */ chapter) => chapter.groups.flatMap((g) => g.docs);

/** The chapter of a document, or undefined when it has none. */
export const chapterOf = (/** @type {string} */ id) => CHAPTERS.find((c) => chapterDocs(c).includes(id));
