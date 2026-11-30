import { waitFor } from '@testing-library/react';
import { afterEach, describe, expect, it, vi } from 'vitest';
import { requestedGrantPeriod, subMandatePath } from '@/features/mandates/api';
import { renderApp, TEST_PERSON } from '@/test/utils';
import { absenceProblem, type Absence, type AbsenceList } from './api';
import { AbsenceSection } from './AbsenceSection';

const UPCOMING: Absence = {
  id: 'a-2',
  version: 1,
  starts_on: '2099-12-01',
  ends_on: '2099-12-15',
  substitute_id: 'p-2',
  substitute_name: 'Sam Vervanger',
  cancelled: false,
  may_change: true,
};

const PAST: Absence = {
  id: 'a-1',
  version: 3,
  starts_on: '2025-07-01',
  ends_on: '2025-07-20',
  substitute_id: 'p-3',
  substitute_name: 'Dirk Directeur',
  cancelled: false,
  may_change: false,
};

const CANCELLED: Absence = {
  ...UPCOMING,
  id: 'a-3',
  starts_on: '2099-08-01',
  ends_on: '2099-08-05',
  cancelled: true,
  may_change: false,
};

function stubApi(answer: { status?: number; body?: AbsenceList | object }) {
  vi.stubGlobal(
    'fetch',
    vi.fn(async (input: RequestInfo | URL) => {
      const path = String(input).split('?')[0] ?? '';
      const found = path === '/api/people/p-1/absences';
      const status = found ? (answer.status ?? 200) : 404;
      const body = found ? answer.body : { title: 'Niet gevonden', status: 404 };
      return new Response(JSON.stringify(body ?? null), {
        status,
        headers: {
          'Content-Type': status < 400 ? 'application/json' : 'application/problem+json',
        },
      });
    }),
  );
}

afterEach(() => vi.unstubAllGlobals());

const plain = (text: string | null | undefined) => (text ?? '').replace(/\u00a0/g, ' ');
const TABLE = 'nldd-table[accessible-label="Afwezigheid van Rik Medewerker"]';
const header = (container: ParentNode) =>
  [...container.querySelectorAll(`${TABLE} nldd-table-row[slot="header"] nldd-text-cell`)].map(
    (cell) => plain(cell.getAttribute('text')),
  );
/** Per row: the period (a link when the row opens), the narrow line, then the substitute. */
const rows = (container: ParentNode) =>
  [...container.querySelectorAll(`${TABLE} nldd-table-row:not([slot])`)].map((row) => {
    const name = row.querySelector('nldd-cell[row-header] nldd-text span');
    const link = name?.querySelector('nldd-link');
    return [
      plain(link ? link.getAttribute('text') : name?.textContent),
      Boolean(link),
      plain(row.querySelector('nldd-cell[row-header] .narrow-only')?.textContent),
      ...[...row.querySelectorAll('nldd-text-cell')].map((cell) =>
        plain(cell.getAttribute('text')),
      ),
    ];
  });

function render() {
  return renderApp(<AbsenceSection personId="p-1" name="Rik Medewerker" />, {
    auth: { status: 'authenticated', person: TEST_PERSON, functions: [] },
  }).container;
}

describe('the absences of a person', () => {
  it('shows each period with its first and last day and the substitute, not a cancelled one', async () => {
    stubApi({ body: { items: [UPCOMING, CANCELLED, PAST], may_record: true } });
    const container = render();
    await waitFor(() =>
      expect(container.querySelector('nldd-title[text="Afwezigheid"]')).not.toBeNull(),
    );
    expect(header(container)).toEqual(['Periode', 'Vervanger']);
    expect(rows(container)).toEqual([
      ['1 dec 2099 t/m 15 dec 2099', true, 'Vervanger: Sam Vervanger', 'Sam Vervanger'],
      ['1 jul 2025 t/m 20 jul 2025', false, 'Vervanger: Dirk Directeur', 'Dirk Directeur'],
    ]);
    expect(container.querySelector('nldd-button[text="Afwezigheid vastleggen"]')).not.toBeNull();
  });

  it('offers no recording when the server does not allow it', async () => {
    stubApi({ body: { items: [PAST], may_record: false } });
    const container = render();
    await waitFor(() =>
      expect(container.querySelector('nldd-title[text="Afwezigheid"]')).not.toBeNull(),
    );
    expect(container.querySelector('nldd-button[text="Afwezigheid vastleggen"]')).toBeNull();
  });

  it('draws nothing for a reader the server refuses', async () => {
    stubApi({ status: 403, body: { title: 'Geen toegang', status: 403 } });
    const container = render();
    await waitFor(() => expect(vi.mocked(fetch)).toHaveBeenCalled());
    await new Promise((resolve) => setTimeout(resolve, 0));
    expect(container.querySelector('nldd-title[text="Afwezigheid"]')).toBeNull();
  });

  it('draws nothing without absences and without the right to record one', async () => {
    stubApi({ body: { items: [CANCELLED], may_record: false } });
    const container = render();
    await waitFor(() => expect(vi.mocked(fetch)).toHaveBeenCalled());
    await new Promise((resolve) => setTimeout(resolve, 0));
    expect(container.querySelector('nldd-title[text="Afwezigheid"]')).toBeNull();
  });
});

describe('dividing the mandate for the period', () => {
  it('leads to the grant sheet of the receiver with the first and last day', () => {
    expect(subMandatePath('p-2', '2099-12-01', '2099-12-15')).toBe(
      '/mensen/p-2?ondermandaat-van=2099-12-01&ondermandaat-tot=2099-12-15',
    );
  });

  it('reads the period back from the address, and nothing that is not a period', () => {
    const read = (search: string) => requestedGrantPeriod(new URLSearchParams(search));
    expect(read('ondermandaat-van=2099-12-01&ondermandaat-tot=2099-12-15')).toEqual({
      from: '2099-12-01',
      until: '2099-12-15',
    });
    expect(read('')).toBeNull();
    expect(read('ondermandaat-van=2099-12-01')).toBeNull();
    expect(read('ondermandaat-van=morgen&ondermandaat-tot=2099-12-15')).toBeNull();
    expect(read('ondermandaat-van=2099-12-15&ondermandaat-tot=2099-12-01')).toBeNull();
  });
});

describe('checking the form on save', () => {
  it('names everything that is missing in one message', () => {
    const empty = { from: '', until: '', substituteId: '' };
    expect(absenceProblem(empty)).toBe('Vul de eerste en de laatste dag in. Kies een vervanger.');
    expect(absenceProblem({ ...empty, from: '2099-12-01', substituteId: 'p-2' })).toBe(
      'Vul de laatste dag in.',
    );
    expect(absenceProblem({ ...empty, until: '2099-12-15' })).toBe(
      'Vul de eerste dag in. Kies een vervanger.',
    );
    expect(absenceProblem({ from: '2099-12-01', until: '2099-12-15', substituteId: 'p-2' })).toBe(
      null,
    );
  });
});
