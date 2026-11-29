import { waitFor } from '@testing-library/react';
import { afterEach, describe, expect, it, vi } from 'vitest';
import type { AuthStatus } from '@/api/auth';
import { toAuthState } from '@/auth/authState';
import { AdminPage } from '@/pages/AdminPage';
import { PATHS } from '@/paths';
import { MANDATE_REGULATION_READER, routesFor, navLabel } from '@/routes';
import { renderApp, TEST_PERSON } from '@/test/utils';
import { fireEvent } from '@testing-library/react';
import type { MandateRegulation, MandateTrial, MandateVersionDetail } from './api';
import { MandateRegulationPage } from './MandateRegulationPage';

const SHA = `a45deb5e${'0'.repeat(56)}`;
const BASE = '/api/instance-settings/mandate-regulation';

const REGULATION: MandateRegulation = {
  regulation_id: 'mandaatregeling_voorbeeld',
  name: 'Mandaatregeling (voorbeeld)',
  versions: [{ valid_from: '2026-01-01', sha256: SHA }],
  adoptions: [
    {
      id: 'ad-1',
      version: '2026-01-01',
      regulation_sha256: SHA,
      effective_from: '2026-01-01',
      function_title: '',
      adopted_by_id: null,
      adopted_at: '2025-12-20T10:00:00Z',
    },
  ],
  available: ['mandaatregeling_voorbeeld'],
  in_force: '2026-01-01',
  organisation_part: 'BZK Kerndepartement en ABD',
  head_function: 'secretaris-generaal',
  regulations: ['mandaatregeling_voorbeeld'],
  sources: [
    {
      regulation: 'Mandaatbesluit',
      label: 'Staatscourant 2025, 1',
      title: 'Mandaatbesluit, Staatscourant 2025, 1',
      url: 'https://zoek.officielebekendmakingen.nl/stcrt-2025-1.html',
    },
    {
      regulation: 'Mandaatbesluit',
      label: 'Wijziging in Staatscourant 2026, 2',
      title: 'Mandaatbesluit, Wijziging in Staatscourant 2026, 2',
      url: 'https://zoek.officielebekendmakingen.nl/stcrt-2026-2.html',
    },
    {
      regulation: 'Mandaatbesluit',
      label: 'wetten.overheid.nl (BWBR0000001)',
      title: 'Mandaatbesluit, wetten.overheid.nl (BWBR0000001)',
      url: 'https://wetten.overheid.nl/BWBR0000001',
    },
  ],
};

const DETAIL: MandateVersionDetail = {
  valid_from: '2026-01-01',
  sha256: SHA,
  source: '$id: mandaatregeling_voorbeeld\nname: Mandaatregeling (voorbeeld)\n',
  articles: [
    {
      number: '1',
      text: 'Fictieve voorbeeldregeling, naar het voorbeeld van het Mandaatbesluit BZK 2020.',
    },
  ],
  functions: [
    { function_title: 'secretaris-generaal', maximum_cents: null, in_regulation: true },
    { function_title: 'directeur-generaal', maximum_cents: 1_000_000_000, in_regulation: true },
    { function_title: 'teamleider', maximum_cents: 1_500_000, in_regulation: true },
    { function_title: 'projectleider', maximum_cents: 0, in_regulation: false },
  ],
};

const TRIAL: MandateTrial = {
  covers: false,
  maximum_cents: 1_500_000,
  article: '1',
  regulation_id: 'mandaatregeling_voorbeeld',
  valid_from: '2026-01-01',
  sha256: SHA,
  engine_version: '0.3.0',
  receipt: { provenance: { regulation_id: 'mandaatregeling_voorbeeld' } },
  chain: [],
  joint_required: false,
  co_signers: 0,
  co_signer_functions: [],
};

const PEOPLE = {
  items: [
    {
      id: 'p-7',
      name: 'Ada Afdelingshoofd',
      email: null,
      is_active: true,
      manager_id: null,
      manager_name: null,
    },
  ],
  may_manage: false,
  period_start: '2026-01-01',
  period_end: '2026-01-01',
};

interface Answer {
  status?: number;
  body: unknown;
}

/** Answers fetch per "METHOD path"; anything else is a 404. */
function stubApi(routes: Record<string, Answer>) {
  const calls: { method: string; path: string; body: unknown }[] = [];
  vi.stubGlobal(
    'fetch',
    vi.fn(async (input: RequestInfo | URL, init?: RequestInit) => {
      const method = init?.method ?? 'GET';
      const path = String(input).split('?')[0] ?? '';
      calls.push({ method, path, body: init?.body ? JSON.parse(String(init.body)) : null });
      const route = routes[`${method} ${path}`] ?? {
        status: 404,
        body: { title: 'Niet gevonden', status: 404 },
      };
      const status = route.status ?? 200;
      return new Response(JSON.stringify(route.body), {
        status,
        headers: {
          'Content-Type': status < 400 ? 'application/json' : 'application/problem+json',
        },
      });
    }),
  );
  return calls;
}

function stubRegulation(regulation: MandateRegulation = REGULATION, detail?: Answer) {
  return stubApi({
    [`GET ${BASE}`]: { body: regulation },
    [`GET ${BASE}/versions/2026-01-01`]: detail ?? { body: DETAIL },
    [`POST ${BASE}/trials`]: { body: TRIAL },
    'GET /api/people': { body: PEOPLE },
  });
}

afterEach(() => vi.unstubAllGlobals());

const OWNER = {
  status: 'authenticated' as const,
  person: TEST_PERSON,
  functions: [],
  relations: [MANDATE_REGULATION_READER],
};

const plain = (text: string | null | undefined) => (text ?? '').replace(/\u00a0/g, ' ');
const cellsOf = (container: ParentNode, table: string) =>
  [...container.querySelectorAll(`nldd-table[accessible-label="${table}"] nldd-text-cell`)].map(
    (cell) => plain(cell.getAttribute('text')),
  );
const button = (container: ParentNode, text: string) =>
  container.querySelector(`nldd-button[text="${text}"]`);
const openSheet = () =>
  [...document.body.querySelectorAll('nldd-sheet')].find((el) => el.hasAttribute('open'));

async function renderPage(auth = OWNER) {
  const view = renderApp(<MandateRegulationPage />, { path: PATHS.mandateRegulation, auth });
  await waitFor(() =>
    expect(view.container.querySelector('nldd-table[accessible-label="Versies"]')).not.toBeNull(),
  );
  return view.container;
}

describe('MandateRegulationPage', () => {
  it('shows the regulation in force, its versions, its text and the mandate per function', async () => {
    stubRegulation();
    const container = await renderPage();
    expect(plain(container.textContent)).toContain('Mandaatregeling (voorbeeld)');
    expect(plain(container.textContent)).toContain('BZK Kerndepartement en ABD');
    expect(plain(container.textContent)).toContain('met als hoofd de secretaris-generaal');
    expect(plain(container.textContent)).toContain('geldt sinds 1 jan 2026');
    expect(cellsOf(container, 'Versies')).toEqual(
      expect.arrayContaining(['1 jan 2026', 'a45deb5e', 'Vanaf 1 jan 2026']),
    );
    const adopted = container.querySelector(
      'nldd-table[accessible-label="Versies"] nldd-text-cell[text="Vanaf 1 jan 2026"]',
    );
    expect(adopted?.getAttribute('supporting-text')).toBe('Vastgesteld door het platform');
    await waitFor(() =>
      expect(container.querySelector('nldd-title[text="Wat de regeling zegt"]')).not.toBeNull(),
    );
    expect(container.textContent).toContain('Fictieve voorbeeldregeling');
    // Each article folded in one accordion with the machine-readable text.
    const items = [...container.querySelectorAll('nldd-accordion > nldd-accordion-item')];
    expect(container.querySelectorAll('nldd-accordion')).toHaveLength(1);
    expect(items.map((each) => each.getAttribute('text'))).toEqual([
      ...DETAIL.articles.map((article) => `Artikel ${article.number}`),
      'Machineleesbare regeling',
    ]);
    expect(items.some((each) => each.hasAttribute('open'))).toBe(false);
    expect(container.querySelector('nldd-title[text^="Artikel"]')).toBeNull();
    const item = container.querySelector('nldd-accordion-item[text="Machineleesbare regeling"]');
    expect(item).not.toBeNull();
    expect(item?.hasAttribute('open')).toBe(false);
    expect(item?.querySelector('nldd-code-viewer')?.textContent).toBe(DETAIL.source);
    const functions = cellsOf(container, 'Mandaat per functie');
    expect(functions).toEqual(expect.arrayContaining(['Teamleider', '€ 15.000', 'Geen mandaat']));
    expect(functions).toContain('Directeur-generaal');
    expect(functions).toContain('€ 10.000.000');
    expect(functions.slice(0, 4)).toEqual([
      'Functie',
      'Tot',
      'Secretaris-generaal',
      'Geen maximum in het besluit',
    ]);
    expect(plain(container.innerHTML)).toContain('De versie die geldt, van 1 jan 2026');
  });

  it('says Geen mandaat for a maximum of zero', async () => {
    stubRegulation(REGULATION, {
      body: {
        ...DETAIL,
        functions: [{ function_title: 'stagiair', maximum_cents: 0, in_regulation: true }],
      },
    });
    const container = await renderPage();
    await waitFor(() => expect(cellsOf(container, 'Mandaat per functie')).toContain('Stagiair'));
    expect(cellsOf(container, 'Mandaat per functie')).toContain('Geen mandaat');
    expect(cellsOf(container, 'Mandaat per functie')).not.toContain('€ 0');
  });

  it('shows no maxima of a version whose file changed after its adoption', async () => {
    stubRegulation({
      ...REGULATION,
      adoptions: [{ ...REGULATION.adoptions[0]!, regulation_sha256: 'b'.repeat(64) }],
    });
    const container = await renderPage();
    await waitFor(() => expect(container.querySelector('nldd-combo-box')).not.toBeNull());
    expect(cellsOf(container, 'Mandaat per functie')).toEqual([]);
  });

  it('forgets a trial result as soon as the function, the amount or the version changes', async () => {
    stubRegulation();
    const container = await renderPage();
    await waitFor(() => expect(container.querySelector('nldd-combo-box')).not.toBeNull());
    container
      .querySelector('nldd-combo-box')!
      .dispatchEvent(new CustomEvent('change', { detail: { value: 'teamleider' } }));
    const amount = container.querySelector('nldd-form-field[label="Bedrag"] nldd-text-field')!;
    amount.dispatchEvent(new CustomEvent('input', { detail: { value: '16.000' } }));
    await waitFor(() => expect(amount.getAttribute('value')).toBe('16.000'));
    button(container, 'Reken uit')?.dispatchEvent(new Event('click'));
    await waitFor(() =>
      expect(plain(container.textContent)).toContain('Het mandaat dekt dit bedrag niet'),
    );
    amount.dispatchEvent(new CustomEvent('input', { detail: { value: '17.000' } }));
    await waitFor(() =>
      expect(plain(container.textContent)).not.toContain('Het mandaat dekt dit bedrag'),
    );
  });

  it('warns when the file of an adopted version is no longer the file that was adopted', async () => {
    stubRegulation({
      ...REGULATION,
      in_force: null,
      adoptions: [{ ...REGULATION.adoptions[0]!, regulation_sha256: 'b'.repeat(64) }],
    });
    const container = await renderPage();
    const warning = container.querySelector('nldd-banner[variant="warning"]');
    expect(warning?.getAttribute('text')).toContain('wijkt af van wat is vastgesteld');
  });

  it('works a trial out with the engine and shows where the answer comes from', async () => {
    const calls = stubRegulation();
    const container = await renderPage();
    await waitFor(() => expect(container.querySelector('nldd-combo-box')).not.toBeNull());
    const combo = container.querySelector('nldd-combo-box')!;
    // The functions of the version are the options; free text is allowed.
    expect(
      [...combo.querySelectorAll('nldd-menu-item')].map((item) => item.getAttribute('text')),
    ).toContain('Teamleider');
    expect(combo.hasAttribute('allow-custom')).toBe(true);
    combo.dispatchEvent(new CustomEvent('change', { detail: { value: 'teamleider' } }));
    const amount = container.querySelector('nldd-form-field[label="Bedrag"] nldd-text-field')!;
    amount.dispatchEvent(new CustomEvent('input', { detail: { value: '16.000' } }));
    await waitFor(() => expect(amount.getAttribute('value')).toBe('16.000'));
    button(container, 'Reken uit')?.dispatchEvent(new Event('click'));

    await waitFor(() =>
      expect(plain(container.textContent)).toContain('Het mandaat dekt dit bedrag niet'),
    );
    expect(calls.find((call) => call.method === 'POST')?.body).toEqual({
      version: '2026-01-01',
      function_title: 'teamleider',
      amount_cents: 1_600_000,
      kind: 'overig',
    });
    const outcome = [
      ...container.querySelectorAll(
        'nldd-list[accessible-label="Uitkomst van de proef"] nldd-text-cell',
      ),
    ].map((cell) => plain(cell.getAttribute('text')));
    expect(outcome).toEqual(
      expect.arrayContaining([
        '€ 15.000,00',
        'Teamleider',
        '€ 16.000,00',
        'Artikel 1 van Mandaatregeling (voorbeeld)',
        'Overig',
        '1 jan 2026',
        'a45deb5e',
        'RegelRecht 0.3.0',
      ]),
    );
    expect(outcome).not.toContain(SHA);

    button(container, 'Technische details')?.dispatchEvent(new Event('click'));
    await waitFor(() => expect(openSheet()).toBeDefined());
    expect(openSheet()?.querySelector('nldd-code-viewer')?.textContent).toContain(
      '"regulation_id": "mandaatregeling_voorbeeld"',
    );
  });

  it('says so when the trial is covered', async () => {
    stubApi({
      [`GET ${BASE}`]: { body: REGULATION },
      [`GET ${BASE}/versions/2026-01-01`]: { body: DETAIL },
      [`POST ${BASE}/trials`]: { body: { ...TRIAL, covers: true } },
    });
    const container = await renderPage();
    await waitFor(() => expect(container.querySelector('nldd-combo-box')).not.toBeNull());
    container
      .querySelector('nldd-combo-box')!
      .dispatchEvent(new CustomEvent('change', { detail: { value: 'teamleider' } }));
    const amount = container.querySelector('nldd-form-field[label="Bedrag"] nldd-text-field')!;
    amount.dispatchEvent(new CustomEvent('input', { detail: { value: '14000' } }));
    await waitFor(() => expect(amount.getAttribute('value')).toBe('14000'));
    button(container, 'Reken uit')?.dispatchEvent(new Event('click'));
    await waitFor(() =>
      expect(plain(container.textContent)).toContain('Het mandaat dekt dit bedrag'),
    );
    expect(plain(container.textContent)).not.toContain('Het mandaat dekt dit bedrag niet');
  });

  it('shows no amount when the engine cannot run', async () => {
    stubRegulation(REGULATION, {
      status: 503,
      body: {
        title: 'Service Unavailable',
        status: 503,
        detail: 'De regeling kan nu niet worden uitgerekend.',
      },
    });
    const container = await renderPage();
    await waitFor(() =>
      expect(
        [...container.querySelectorAll('nldd-banner[variant="warning"]')].map((el) =>
          el.getAttribute('text'),
        ),
      ).toContain('De regeling kan nu niet worden uitgerekend.'),
    );
    expect(
      container.querySelector('nldd-table[accessible-label="Mandaat per functie"]'),
    ).toBeNull();
    expect(plain(container.textContent)).not.toContain('€');
    expect(button(container, 'Reken uit')).toBeNull();
  });

  it('without a regulation says so and offers nothing to choose or adopt', async () => {
    stubApi({
      [`GET ${BASE}`]: {
        body: {
          ...REGULATION,
          regulation_id: '',
          name: '',
          versions: [],
          adoptions: [],
          in_force: null,
          regulations: [],
          sources: [],
        },
      },
    });
    const { container } = renderApp(<MandateRegulationPage />, {
      path: PATHS.mandateRegulation,
      auth: OWNER,
    });
    await waitFor(() =>
      expect(container.querySelector('[data-state="empty"]')?.getAttribute('text')).toBe(
        'Er is nog geen mandaatregeling ingericht',
      ),
    );
    expect(container.querySelector('nldd-table')).toBeNull();
    expect(container.querySelector('nldd-combo-box')).toBeNull();
    expect(container.querySelectorAll('nldd-button')).toHaveLength(0);
  });

  it('shows the sources as links and offers neither Stel vast nor Kies regeling', async () => {
    stubRegulation();
    const container = await renderPage();
    await waitFor(() => expect(cellsOf(container, 'Mandaat per functie')).toContain('Teamleider'));
    expect(container.querySelector('nldd-title[text="Bronnen"]')).not.toBeNull();
    const links = [...container.querySelectorAll('nldd-link[target="_blank"]')].map((link) => [
      link.getAttribute('text'),
      link.getAttribute('accessible-label'),
      link.getAttribute('href'),
    ]);
    expect(links).toEqual(
      REGULATION.sources.map((source) => [source.label, source.title, source.url]),
    );
    expect(plain(container.textContent)).toContain('Mandaatbesluit');
    expect(button(container, 'Stel vast')).toBeNull();
    expect(button(container, 'Kies regeling')).toBeNull();
    expect(document.body.querySelectorAll('nldd-sheet nldd-form')).toHaveLength(0);
  });

  it('names who adopted when a person did', async () => {
    stubRegulation({
      ...REGULATION,
      adoptions: [
        { ...REGULATION.adoptions[0]!, adopted_by_id: 'p-9', function_title: 'directeur' },
      ],
    });
    const container = await renderPage();
    const adopted = container.querySelector(
      'nldd-table[accessible-label="Versies"] nldd-text-cell[text="Vanaf 1 jan 2026"]',
    );
    expect(adopted?.getAttribute('supporting-text')).toBe('Vastgesteld door directeur');
  });

  it('tries the chains of a person for a kind of obligation and shows the links', async () => {
    const calls = stubApi({
      [`GET ${BASE}`]: { body: REGULATION },
      [`GET ${BASE}/versions/2026-01-01`]: { body: DETAIL },
      'GET /api/people': { body: PEOPLE },
      [`POST ${BASE}/trials`]: {
        body: {
          ...TRIAL,
          covers: true,
          maximum_cents: null,
          joint_required: true,
          co_signers: 1,
          co_signer_functions: ['directeur-generaal'],
          chain: [
            {
              position: 0,
              person_id: 'p-1',
              person_name: 'Sam Secretaris',
              function_title: 'secretaris-generaal',
              organisation_part: 'BZK Kerndepartement en ABD',
              maximum_cents: null,
              may_pass_on: true,
              since: '2025-07-01',
              sub_mandate_id: null,
            },
            {
              position: 1,
              person_id: 'p-7',
              person_name: 'Ada Afdelingshoofd',
              function_title: 'afdelingshoofd',
              organisation_part: 'BZK Kerndepartement en ABD',
              maximum_cents: 5_000_000,
              may_pass_on: false,
              since: '2026-02-01',
              sub_mandate_id: 's-1',
            },
          ],
        },
      },
    });
    const container = await renderPage();
    await waitFor(() =>
      expect(container.querySelector('nldd-form-field[label="Reken met"] select')).not.toBeNull(),
    );
    fireEvent.change(container.querySelector('nldd-form-field[label="Reken met"] select')!, {
      target: { value: 'person' },
    });
    await waitFor(() =>
      expect(container.querySelector('nldd-form-field[label="Persoon"] select')).not.toBeNull(),
    );
    expect(container.querySelector('nldd-combo-box')).toBeNull();
    fireEvent.change(container.querySelector('nldd-form-field[label="Persoon"] select')!, {
      target: { value: 'p-7' },
    });
    fireEvent.change(
      container.querySelector('nldd-form-field[label="Soort verplichting"] select')!,
      {
        target: { value: 'ict' },
      },
    );
    const amount = container.querySelector('nldd-form-field[label="Bedrag"] nldd-text-field')!;
    amount.dispatchEvent(new CustomEvent('input', { detail: { value: '12.000.000' } }));
    await waitFor(() => expect(amount.getAttribute('value')).toBe('12.000.000'));
    button(container, 'Reken uit')?.dispatchEvent(new Event('click'));

    await waitFor(() =>
      expect(cellsOf(container, 'Schakels van de keten')).toContain('Ada Afdelingshoofd'),
    );
    expect(calls.find((call) => call.method === 'POST')?.body).toEqual({
      version: '2026-01-01',
      person_id: 'p-7',
      amount_cents: 1_200_000_000,
      kind: 'ict',
    });
    expect(cellsOf(container, 'Schakels van de keten')).toEqual([
      'Functie',
      'Persoon',
      'Tot',
      'Secretaris-generaal',
      'Sam Secretaris',
      'Geen maximum in het besluit',
      'Afdelingshoofd',
      'Ada Afdelingshoofd',
      '€ 50.000',
    ]);
    const outcome = [
      ...container.querySelectorAll(
        'nldd-list[accessible-label="Uitkomst van de proef"] nldd-text-cell',
      ),
    ].map((cell) => plain(cell.getAttribute('text')));
    expect(outcome).toEqual(
      expect.arrayContaining([
        'Persoon',
        'Ada Afdelingshoofd',
        'ICT',
        'Geen maximum in het besluit',
        'Samen met',
        'Directeur-generaal',
      ]),
    );
  });
});

describe('Beheer for who reads the mandate regulation', () => {
  it('comes from the session as a relation', () => {
    const status: AuthStatus = {
      authenticated: true,
      oidc_configured: true,
      person: TEST_PERSON,
      functions: [],
      reads_mandate_regulation: true,
    };
    const state = toAuthState(status);
    expect(state.status === 'authenticated' && state.relations).toEqual([
      MANDATE_REGULATION_READER,
    ]);
  });

  it('offers the tab Beheer to a reader who is not a beheerder', () => {
    expect(
      routesFor({ functions: [], relations: [MANDATE_REGULATION_READER] }).map(navLabel),
    ).toContain('Beheer');
  });

  it('shows such a reader only the mandate regulation', () => {
    const { container } = renderApp(<AdminPage />, { path: PATHS.admin, auth: OWNER });
    expect(
      [...container.querySelectorAll('nldd-list-item')].map((el) => el.getAttribute('href')),
    ).toEqual([PATHS.mandateRegulation]);
    expect(container.querySelector('[data-state="no-access"]')).toBeNull();
  });

  it('shows a beheerder the mandate regulation under Mensen en rollen', () => {
    const { container } = renderApp(<AdminPage />, {
      path: PATHS.admin,
      auth: { status: 'authenticated', person: TEST_PERSON, functions: ['beheerder'] },
    });
    const group = [...container.querySelectorAll('nldd-list')].find(
      (list) => list.getAttribute('accessible-label') === 'Mensen en rollen',
    );
    expect(
      [...(group?.querySelectorAll('nldd-list-item') ?? [])].map((el) => el.getAttribute('href')),
    ).toContain(PATHS.mandateRegulation);
  });
});
