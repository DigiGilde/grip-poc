import { fireEvent, waitFor } from '@testing-library/react';
import { afterEach, describe, expect, it, vi } from 'vitest';
import { renderApp, TEST_PERSON } from '@/test/utils';
import type { PersonMandate, PersonMandateLink, SubMandateOutsideChain } from './api';
import { PersonMandateSection } from './PersonMandateSection';

const DECREE: PersonMandateLink = {
  position: 0,
  person_id: 'p-3',
  person_name: 'Dirk Directeur',
  function_title: 'directeur',
  organisation_part: 'ODI',
  maximum_cents: 200_000_000,
  may_pass_on: true,
  since: '2025-07-01',
  sub_mandate_id: null,
  may_withdraw: false,
};

const SUB: PersonMandateLink = {
  position: 1,
  person_id: 'p-1',
  person_name: 'Rik Medewerker',
  function_title: 'afdelingshoofd',
  organisation_part: 'ODI',
  maximum_cents: null,
  may_pass_on: false,
  since: '2026-02-01',
  sub_mandate_id: 's-1',
  may_withdraw: true,
};

const MANDATE: PersonMandate = {
  chains: [{ links: [DECREE, SUB], maximum_cents: 200_000_000 }],
  outside_chains: [],
  may_grant: true,
  may_choose_giver: true,
};

const MANDATE_NO_GRANT: PersonMandate = { ...MANDATE, may_grant: false, may_choose_giver: false };

const NONE: PersonMandate = {
  chains: [],
  outside_chains: [],
  may_grant: false,
  may_choose_giver: false,
};

const UPCOMING: SubMandateOutsideChain = {
  sub_mandate_id: 's-2',
  giver_name: 'Dirk Directeur',
  giver_function: 'directeur',
  receiver_function: 'afdelingshoofd',
  organisation_part: 'ODI',
  maximum_cents: 2_500_000,
  effective_from: '2099-03-01',
  reason: 'upcoming',
  may_withdraw: true,
};

const BROKEN: SubMandateOutsideChain = {
  ...UPCOMING,
  sub_mandate_id: 's-3',
  maximum_cents: null,
  effective_from: '2025-09-01',
  reason: 'broken',
  may_withdraw: false,
};

const PEOPLE = {
  items: [
    { id: 'p-1', name: 'Rik Medewerker', email: null, is_active: true },
    { id: 'p-3', name: 'Dirk Directeur', email: null, is_active: true },
  ],
  may_manage: false,
  period_start: '2026-01-01',
  period_end: '2026-01-01',
};

interface Answer {
  status?: number;
  body?: unknown;
}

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
      return new Response(route.body === undefined ? null : JSON.stringify(route.body), {
        status,
        headers: {
          'Content-Type': status < 400 ? 'application/json' : 'application/problem+json',
        },
      });
    }),
  );
  return calls;
}

afterEach(() => vi.unstubAllGlobals());

const plain = (text: string | null | undefined) => (text ?? '').replace(/\u00a0/g, ' ');
const cellsOf = (container: ParentNode, table: string) =>
  [...container.querySelectorAll(`nldd-table[accessible-label="${table}"] nldd-text-cell`)].map(
    (cell) => plain(cell.getAttribute('text')),
  );
const button = (root: ParentNode, text: string) =>
  root.querySelector(`nldd-button[text="${text}"]`);
const sheetOf = (title: string) =>
  document.body
    .querySelector(`nldd-top-title-bar[text="${title}"]`)
    ?.closest('nldd-sheet') as HTMLElement;
const input = (root: ParentNode, label: string, value: string) => {
  const field = root.querySelector(
    `nldd-form-field[label="${label}"] nldd-text-field, nldd-form-field[label="${label}"] nldd-date-field`,
  ) as HTMLElement;
  fireEvent(field, new CustomEvent('input', { detail: { value } }));
};

function render(path = '/') {
  return renderApp(<PersonMandateSection personId="p-1" name="Rik Medewerker" />, {
    path,
    auth: { status: 'authenticated', person: { ...TEST_PERSON, id: 'p-3' }, functions: [] },
  }).container;
}

describe('the mandate of a person', () => {
  it('shows each link of the chain: function, person, amount and since when', async () => {
    stubApi({ 'GET /api/people/p-1/mandate': { body: { ...MANDATE, may_grant: false } } });
    const container = render();
    await waitFor(() =>
      expect(container.querySelector('nldd-title[text="Mandaat"]')).not.toBeNull(),
    );
    expect(cellsOf(container, 'Keten van Rik Medewerker')).toEqual([
      'Functie',
      'Persoon',
      'Sinds',
      'Tot',
      'Directeur',
      'Dirk Directeur',
      '1 jul 2025',
      '€ 2.000.000',
      'Afdelingshoofd',
      'Rik Medewerker',
      '1 feb 2026',
      'Geen maximum in het besluit',
    ]);
    expect(button(container, 'Ondermandaat geven')).toBeNull();
    expect(
      container.querySelector('nldd-title[text="Nog niet of niet meer in een keten"]'),
    ).toBeNull();
  });

  it('lists the sub-mandates outside a chain, with Trek in where the answer allows', async () => {
    const calls = stubApi({
      'GET /api/people/p-1/mandate': {
        body: { ...NONE, outside_chains: [UPCOMING, BROKEN] },
      },
      'POST /api/sub-mandates/s-2/withdrawal': { status: 200 },
    });
    const container = render();
    await waitFor(() =>
      expect(
        container.querySelector('nldd-title[text="Nog niet of niet meer in een keten"]'),
      ).not.toBeNull(),
    );
    const table = 'Ondermandaten van Rik Medewerker buiten een keten';
    expect(cellsOf(container, table)).toEqual([
      'Functie',
      'Gever',
      'Tot',
      'Afdelingshoofd',
      'Dirk Directeur',
      '€ 25.000',
      'Afdelingshoofd',
      'Dirk Directeur',
      'Zoveel als de gever mag',
    ]);
    const supporting = [
      ...container.querySelectorAll(`nldd-table[accessible-label="${table}"] nldd-text-cell`),
    ]
      .map((cell) => plain(cell.getAttribute('supporting-text')))
      .filter(Boolean);
    expect(supporting).toEqual([
      'Gaat in op 1 mrt 2099',
      'Directeur',
      'Keten is verbroken',
      'Directeur',
    ]);
    const withdraw = [...container.querySelectorAll('nldd-icon-button')].filter((el) =>
      el.getAttribute('accessible-label')?.startsWith('Trek in '),
    );
    expect(withdraw).toHaveLength(1);
    fireEvent.click(withdraw[0] as Element);
    const sheet = sheetOf('Ondermandaat intrekken');
    await waitFor(() => expect(sheet).toHaveAttribute('open'));
    // One that goes in later is withdrawn from the day it goes in, at the earliest.
    fireEvent(
      sheet.querySelector('nldd-form') as HTMLElement,
      new Event('submit', { cancelable: true }),
    );
    await waitFor(() =>
      expect(calls.find((c) => c.method === 'POST')).toEqual({
        method: 'POST',
        path: '/api/sub-mandates/s-2/withdrawal',
        body: { on: '2099-03-01' },
      }),
    );
  });

  it('offers Ondermandaat geven only when the answer allows it', async () => {
    stubApi({ 'GET /api/people/p-1/mandate': { body: MANDATE } });
    const container = render();
    await waitFor(() => expect(button(container, 'Ondermandaat geven')).not.toBeNull());
  });

  it('offers to withdraw only the links the answer allows', async () => {
    stubApi({ 'GET /api/people/p-1/mandate': { body: MANDATE } });
    const container = render();
    await waitFor(() =>
      expect(container.querySelector('nldd-title[text="Mandaat"]')).not.toBeNull(),
    );
    const withdraw = [...container.querySelectorAll('nldd-icon-button')].filter((el) =>
      el.getAttribute('accessible-label')?.startsWith('Trek in '),
    );
    expect(withdraw).toHaveLength(1);
  });

  it('leaves the section out without chains and without the right to give one', async () => {
    stubApi({ 'GET /api/people/p-1/mandate': { body: NONE } });
    const container = render();
    await waitFor(() => expect(container.querySelector('nldd-title')).toBeNull());
    expect(plain(container.textContent)).toBe('');
  });

  it('leaves the section out for a reader the server refuses', async () => {
    stubApi({ 'GET /api/people/p-1/mandate': { status: 403, body: { detail: 'Nee' } } });
    const container = render();
    await waitFor(() => expect(container.querySelector('nldd-title')).toBeNull());
  });

  it('says so when the engine cannot run', async () => {
    stubApi({
      'GET /api/people/p-1/mandate': {
        status: 503,
        body: { detail: 'De regeling kan nu niet worden uitgerekend.' },
      },
    });
    const container = render();
    await waitFor(() =>
      expect(container.querySelector('nldd-banner')?.getAttribute('text')).toBe(
        'De regeling kan nu niet worden uitgerekend.',
      ),
    );
  });

  it('gives a sub-mandate with what was filled in and refetches after an empty answer', async () => {
    const calls = stubApi({
      'GET /api/people/p-1/mandate': {
        body: { ...NONE, may_grant: true, may_choose_giver: true },
      },
      'GET /api/people/p-3/mandate': {
        body: { ...NONE, chains: [{ links: [DECREE], maximum_cents: 200_000_000 }] },
      },
      'GET /api/people': { body: PEOPLE },
      'POST /api/people/p-1/sub-mandates': { status: 201 },
    });
    const container = render();
    await waitFor(() => expect(button(container, 'Ondermandaat geven')).not.toBeNull());
    fireEvent.click(button(container, 'Ondermandaat geven')!);
    const sheet = sheetOf('Ondermandaat geven aan Rik Medewerker');
    await waitFor(() =>
      expect(
        sheet
          .querySelector('nldd-form-field[label="Functie van de gever"] nldd-text-field')
          ?.getAttribute('value'),
      ).toBe('directeur'),
    );
    expect(
      (sheet.querySelector('nldd-form-field[label="Gever"] select') as HTMLSelectElement).value,
    ).toBe('p-3');
    input(sheet, 'Functie van de ontvanger', 'afdelingshoofd');
    input(sheet, 'Bedrag', '60.000');
    input(sheet, 'Gaat in op', '2026-12-01');
    input(sheet, 'Kenmerk van het besluit', 'BZK-2026-1');
    fireEvent(
      sheet.querySelector('nldd-checkbox-field[label="Met instemming"]') as HTMLElement,
      new CustomEvent('change', { detail: { checked: true } }),
    );
    await waitFor(() =>
      expect(sheet.querySelector('nldd-form-field[label="Functie die instemde"]')).not.toBeNull(),
    );
    input(sheet, 'Functie die instemde', 'directeur-generaal');
    input(sheet, 'Datum van de instemming', '2026-11-20');
    input(sheet, 'Kenmerk van de instemming', 'DG-7');
    fireEvent(
      sheet.querySelector('nldd-form') as HTMLElement,
      new Event('submit', { cancelable: true }),
    );
    await waitFor(() =>
      expect(calls.find((c) => c.method === 'POST')?.body).toEqual({
        giver_id: 'p-3',
        giver_function: 'directeur',
        receiver_function: 'afdelingshoofd',
        maximum_cents: 6_000_000,
        may_pass_on: false,
        effective_from: '2026-12-01',
        effective_until: null,
        decision_reference: 'BZK-2026-1',
        consent: { function: 'directeur-generaal', on: '2026-11-20', reference: 'DG-7' },
      }),
    );
    await waitFor(() =>
      expect(
        calls.filter((c) => c.method === 'GET' && c.path === '/api/people/p-1/mandate').length,
      ).toBe(2),
    );
  });

  it('gives as the reader without a Gever to choose unless the answer allows it', async () => {
    const calls = stubApi({
      'GET /api/people/p-1/mandate': { body: { ...NONE, may_grant: true } },
      'GET /api/people/p-3/mandate': {
        body: { ...NONE, chains: [{ links: [DECREE], maximum_cents: 200_000_000 }] },
      },
      'GET /api/people': { body: PEOPLE },
      'POST /api/people/p-1/sub-mandates': { status: 201 },
    });
    const container = render();
    await waitFor(() => expect(button(container, 'Ondermandaat geven')).not.toBeNull());
    fireEvent.click(button(container, 'Ondermandaat geven')!);
    const sheet = sheetOf('Ondermandaat geven aan Rik Medewerker');
    await waitFor(() =>
      expect(
        sheet
          .querySelector('nldd-form-field[label="Functie van de gever"] nldd-text-field')
          ?.getAttribute('value'),
      ).toBe('directeur'),
    );
    expect(sheet.querySelector('nldd-form-field[label="Gever"]')).toBeNull();
    expect(calls.some((c) => c.path === '/api/people')).toBe(false);
    input(sheet, 'Functie van de ontvanger', 'afdelingshoofd');
    input(sheet, 'Kenmerk van het besluit', 'BZK-2026-2');
    fireEvent(
      sheet.querySelector('nldd-form') as HTMLElement,
      new Event('submit', { cancelable: true }),
    );
    await waitFor(() =>
      expect(calls.find((c) => c.method === 'POST')?.body).toMatchObject({
        giver_id: 'p-3',
        giver_function: 'directeur',
        receiver_function: 'afdelingshoofd',
      }),
    );
  });

  it('checks on save and shows the refusal of the server', async () => {
    stubApi({
      'GET /api/people/p-1/mandate': { body: { ...NONE, may_grant: true } },
      'GET /api/people/p-3/mandate': { body: NONE },
      'GET /api/people': { body: PEOPLE },
      'POST /api/people/p-1/sub-mandates': {
        status: 422,
        body: { detail: 'Boven € 50.000 is instemming nodig.' },
      },
    });
    const container = render();
    await waitFor(() => expect(button(container, 'Ondermandaat geven')).not.toBeNull());
    fireEvent.click(button(container, 'Ondermandaat geven')!);
    const sheet = sheetOf('Ondermandaat geven aan Rik Medewerker');
    const submit = () =>
      fireEvent(
        sheet.querySelector('nldd-form') as HTMLElement,
        new Event('submit', { cancelable: true }),
      );
    submit();
    await waitFor(() =>
      expect(sheet.querySelector('nldd-banner')?.getAttribute('text')).toBe(
        'Vul de functie van de gever in.',
      ),
    );
    input(sheet, 'Functie van de gever', 'directeur');
    input(sheet, 'Functie van de ontvanger', 'afdelingshoofd');
    input(sheet, 'Kenmerk van het besluit', 'BZK-2026-1');
    submit();
    await waitFor(() =>
      expect(sheet.querySelector('nldd-banner')?.getAttribute('text')).toBe(
        'Boven € 50.000 is instemming nodig.',
      ),
    );
  });

  it('withdraws a sub-mandate from a date', async () => {
    const calls = stubApi({
      'GET /api/people/p-1/mandate': { body: MANDATE },
      'POST /api/sub-mandates/s-1/withdrawal': { status: 200 },
    });
    const container = render();
    await waitFor(() =>
      expect(container.querySelector('nldd-title[text="Mandaat"]')).not.toBeNull(),
    );
    const withdraw = [...container.querySelectorAll('nldd-icon-button')].find((el) =>
      el.getAttribute('accessible-label')?.startsWith('Trek in '),
    );
    fireEvent.click(withdraw as Element);
    const sheet = sheetOf('Ondermandaat intrekken');
    await waitFor(() => expect(sheet).toHaveAttribute('open'));
    input(sheet, 'Vanaf', '2026-12-31');
    fireEvent(
      sheet.querySelector('nldd-form') as HTMLElement,
      new Event('submit', { cancelable: true }),
    );
    await waitFor(() =>
      expect(calls.find((c) => c.method === 'POST')).toEqual({
        method: 'POST',
        path: '/api/sub-mandates/s-1/withdrawal',
        body: { on: '2026-12-31' },
      }),
    );
  });

  it('shows the last day of a temporary sub-mandate under since when', async () => {
    stubApi({
      'GET /api/people/p-1/mandate': {
        body: {
          ...MANDATE,
          may_grant: false,
          chains: [{ links: [DECREE, { ...SUB, until: '2099-12-15' }], maximum_cents: null }],
        },
      },
    });
    const container = render();
    await waitFor(() =>
      expect(container.querySelector('nldd-title[text="Mandaat"]')).not.toBeNull(),
    );
    const supporting = [
      ...container.querySelectorAll(
        'nldd-table[accessible-label="Keten van Rik Medewerker"] nldd-text-cell',
      ),
    ]
      .map((cell) => plain(cell.getAttribute('supporting-text')))
      .filter(Boolean);
    expect(supporting).toEqual(['t/m 15 dec 2099']);
  });

  it('shows the period of a temporary sub-mandate that goes in later', async () => {
    stubApi({
      'GET /api/people/p-1/mandate': {
        body: { ...NONE, outside_chains: [{ ...UPCOMING, effective_until: '2099-03-31' }] },
      },
    });
    const container = render();
    const table = 'Ondermandaten van Rik Medewerker buiten een keten';
    await waitFor(() =>
      expect(container.querySelector(`nldd-table[accessible-label="${table}"]`)).not.toBeNull(),
    );
    const cell = container.querySelector(
      `nldd-table[accessible-label="${table}"] nldd-table-row:not([slot]) nldd-text-cell`,
    );
    expect(plain(cell?.getAttribute('supporting-text'))).toBe('Geldt 1 mrt 2099 t/m 31 mrt 2099');
  });

  it('opens the grant sheet with the period from the address filled in', async () => {
    stubApi({
      'GET /api/people/p-1/mandate': { body: { ...NONE, may_grant: true } },
      'GET /api/people/p-3/mandate': { body: NONE },
    });
    render('/mensen/p-1?ondermandaat-van=2099-12-01&ondermandaat-tot=2099-12-15');
    const sheet = () => sheetOf('Ondermandaat geven aan Rik Medewerker');
    await waitFor(() => expect(sheet()).toHaveAttribute('open'));
    const date = (label: string) =>
      sheet()
        .querySelector(`nldd-form-field[label="${label}"] nldd-date-field`)
        ?.getAttribute('value');
    expect(date('Gaat in op')).toBe('2099-12-01');
    expect(date('Tot en met')).toBe('2099-12-15');
  });

  it('opens nothing from the address for a reader who may not give a sub-mandate', async () => {
    const calls = stubApi({ 'GET /api/people/p-1/mandate': { body: MANDATE_NO_GRANT } });
    const container = render('/mensen/p-1?ondermandaat-van=2099-12-01&ondermandaat-tot=2099-12-15');
    await waitFor(() =>
      expect(container.querySelector('nldd-title[text="Mandaat"]')).not.toBeNull(),
    );
    expect(calls.length).toBe(1);
    expect(document.body.querySelector('nldd-sheet[open]')).toBeNull();
  });
});

describe('a temporary sub-mandate that needs the approval of the giver’s manager', () => {
  const WAITING: SubMandateOutsideChain = {
    ...UPCOMING,
    sub_mandate_id: 's-4',
    effective_from: '2026-12-01',
    effective_until: '2026-12-14',
    reason: 'broken',
    may_withdraw: false,
    approval: 'awaiting',
    refusal_reason: null,
    may_approve: true,
  };
  const REFUSED: SubMandateOutsideChain = {
    ...WAITING,
    sub_mandate_id: 's-5',
    approval: 'refused',
    refusal_reason: 'Liever bij de plaatsvervanger.',
    may_approve: false,
  };
  const table = 'Ondermandaten van Rik Medewerker buiten een keten';
  const supporting = (container: ParentNode) =>
    [...container.querySelectorAll(`nldd-table[accessible-label="${table}"] nldd-text-cell`)]
      .map((cell) => plain(cell.getAttribute('supporting-text')))
      .filter(Boolean);
  const items = (container: ParentNode) =>
    [...container.querySelectorAll('nldd-menu-item')].map((item) => item.getAttribute('text'));

  it('shows waiting and refused, with the reason', async () => {
    stubApi({
      'GET /api/people/p-1/mandate': {
        body: { ...NONE, outside_chains: [{ ...WAITING, may_approve: false }, REFUSED] },
      },
    });
    const container = render();
    await waitFor(() => expect(supporting(container)).not.toEqual([]));
    expect(supporting(container)).toEqual([
      'Wacht op goedkeuring',
      'Directeur',
      'Geweigerd: Liever bij de plaatsvervanger.',
      'Directeur',
    ]);
    // Without the right to decide, nothing to approve or refuse.
    expect(items(container)).toEqual([]);
  });

  it('offers approve and refuse only where the server allows it', async () => {
    stubApi({
      'GET /api/people/p-1/mandate': { body: { ...NONE, outside_chains: [WAITING] } },
    });
    const container = render();
    await waitFor(() => expect(items(container)).toEqual(['Keur goed', 'Weiger']));
  });

  it('opens the approval from the address of the task', async () => {
    stubApi({
      'GET /api/people/p-1/mandate': { body: { ...NONE, outside_chains: [WAITING] } },
    });
    render('/mensen/p-1?ondermandaat=s-4');
    const sheet = () => sheetOf('Tijdelijk ondermandaat goedkeuren');
    await waitFor(() => expect(sheet()).toHaveAttribute('open'));
    expect(plain(sheet().textContent)).toContain(
      'Dirk Directeur gaf Rik Medewerker een tijdelijk ondermandaat als afdelingshoofd',
    );
  });

  it('opens nothing from the address for a reader who may not decide', async () => {
    stubApi({
      'GET /api/people/p-1/mandate': {
        body: { ...NONE, outside_chains: [{ ...WAITING, may_approve: false }] },
      },
    });
    const container = render('/mensen/p-1?ondermandaat=s-4');
    await waitFor(() => expect(supporting(container)).not.toEqual([]));
    expect(document.body.querySelector('nldd-sheet[open]')).toBeNull();
  });
});
