import { describe, expect, it } from 'vitest';
import {
  agencyGroupRows,
  agencyUnitFigures,
  agencyUnitRows,
  assignmentRow,
  childProblemText,
  childrenRow,
  quotedText,
  statusLabel,
  usedText,
  type AgencyGroup,
  type AgencyUnit,
  type ChildAssignment,
} from './children';

const plain = (text: string | undefined) => (text ?? '').replace(/\u00a0/g, ' ');

const ASSIGNMENT: ChildAssignment = {
  name: 'Zaaksysteem koppelen',
  status: 'in_progress',
  start_date: '2026-03-01',
  end_date: null,
  client_name: 'BZK',
  budgeted_cents: 1_000_000,
  used_cents: 120_000,
  quoted_cents: null,
};

describe('usedText', () => {
  it('says what is used of what is budgeted', () => {
    expect(plain(usedText(120_000, 1_000_000))).toBe('uitgeput € 1.200 van € 10.000');
  });

  it('is empty without amounts', () => {
    expect(usedText(undefined, undefined)).toBe('');
    expect(usedText(null, null)).toBe('');
  });
});

describe('quotedText', () => {
  it('says the quote amount', () => {
    expect(plain(quotedText(1_250_000))).toBe('offerte € 12.500');
  });

  it('is empty without a quote or without amounts', () => {
    expect(quotedText(null)).toBe('');
    expect(quotedText(undefined)).toBe('');
  });
});

describe('statusLabel', () => {
  it('uses the words of the assignments', () => {
    expect(statusLabel('in_progress')).toBe('In uitvoering');
    expect(statusLabel('quoted')).toBe('Offerte gemaakt');
  });
});

describe('childProblemText', () => {
  it('names the child and gives the reason', () => {
    expect(childProblemText('MOZa voorbeeld', 'unreachable')).toEqual({
      text: 'Niet op te halen bij MOZa voorbeeld',
      reason: 'De instantie antwoordt niet.',
    });
    expect(childProblemText('MOZa voorbeeld', 'refused').reason).toBe(
      'De instantie kent deze instantie niet als moeder.',
    );
    expect(childProblemText('MOZa voorbeeld', 'bad_answer').reason).toBe(
      'Het antwoord was niet bruikbaar.',
    );
  });
});

describe('assignmentRow', () => {
  it('shows the client, period and amounts quietly and the status as tag', () => {
    const row = assignmentRow(ASSIGNMENT, 3, 'running');
    expect(row.key).toBe('3-Zaaksysteem koppelen');
    expect(row.text).toBe('Zaaksysteem koppelen');
    expect(plain(row.notice)).toMatch(/^BZK, vanaf .*2026, uitgeput € 1\.200 van € 10\.000$/);
    expect(row.tag).toEqual({ text: 'In uitvoering', color: 'success' });
    expect(row.href).toBeUndefined();
  });

  it('leaves out what is not there', () => {
    const row = assignmentRow(
      {
        ...ASSIGNMENT,
        client_name: null,
        start_date: null,
        budgeted_cents: undefined,
        used_cents: undefined,
      },
      0,
      'running',
    );
    expect(row.notice).toBeUndefined();
    expect(row.end).toBeUndefined();
  });
});

describe('assignmentRow by group', () => {
  const quoted: ChildAssignment = {
    ...ASSIGNMENT,
    status: 'quoted',
    budgeted_cents: 0,
    used_cents: 0,
    quoted_cents: 1_250_000,
  };

  it('shows the quote amount for a potential assignment, not what is used', () => {
    const notice = plain(assignmentRow(quoted, 0, 'potential').notice);
    expect(notice).toMatch(/, offerte € 12\.500$/);
    expect(notice).not.toContain('uitgeput');
  });

  it('shows no amount for a potential assignment without a quote', () => {
    expect(plain(assignmentRow({ ...quoted, quoted_cents: null }, 0, 'potential').notice)).toMatch(
      /2026$/,
    );
  });

  it('keeps what is used of what is budgeted for running and done', () => {
    for (const group of ['running', 'done'] as const) {
      expect(plain(assignmentRow(ASSIGNMENT, 0, group).notice)).toMatch(
        /, uitgeput € 1\.200 van € 10\.000$/,
      );
    }
  });
});

describe('assignmentRow without a budget', () => {
  const missing: ChildAssignment = {
    ...ASSIGNMENT,
    budgeted_cents: 900_000,
    used_cents: 30_000,
    quoted_cents: 900_000,
    budget_missing: true,
  };

  it('holds what is used against the quote and says there is no budget', () => {
    const row = assignmentRow(missing, 0, 'running');
    expect(plain(row.notice)).toMatch(/, uitgeput € 300 van offerte € 9\.000$/);
    expect(row.tag).toEqual({ text: 'Geen begroting', color: 'warning' });
  });

  it('keeps the budget of zero without a quote', () => {
    const row = assignmentRow({ ...missing, budgeted_cents: 0, quoted_cents: null }, 0, 'running');
    expect(plain(row.notice)).toMatch(/, uitgeput € 300 van € 0$/);
    expect(row.tag).toEqual({ text: 'Geen begroting', color: 'warning' });
  });

  it('marks only a running assignment', () => {
    const row = assignmentRow(missing, 0, 'done');
    expect(plain(row.notice)).toMatch(/, uitgeput € 300 van € 9\.000$/);
    expect(row.tag).toEqual({ text: 'In uitvoering', color: 'success' });
  });
});

describe('usedText of a quote', () => {
  it('names the quote', () => {
    expect(plain(usedText(30_000, 900_000, true))).toBe('uitgeput € 300 van offerte € 9.000');
  });
});

describe('childrenRow', () => {
  it('is absent without children', () => {
    expect(childrenRow(undefined)).toBeNull();
    expect(childrenRow(0)).toBeNull();
  });

  it('leads to Onderdelen with the count', () => {
    expect(childrenRow(2)).toMatchObject({ text: 'Onderdelen', end: '2' });
  });
});

describe('agencyGroupRows', () => {
  const group = (over: Partial<AgencyGroup>): AgencyGroup => ({
    kind: 'government',
    running_count: 8,
    potential_count: 2,
    done_count: 3,
    without_amount_count: 1,
    ...over,
  });

  it('names the kinds and says the counts', () => {
    const rows = agencyGroupRows([group({}), group({ kind: 'third_party', potential_count: 0 })]);
    expect(rows.map((row) => row.text)).toEqual(['Overheid', 'Derden']);
    expect(rows[0]?.notice).toBe('8 lopend, 2 potentieel, 3 afgerond');
    expect(rows[1]?.notice).toBe('8 lopend, 3 afgerond');
  });

  it('leaves out a group without assignments and carries no amount', () => {
    const rows = agencyGroupRows([
      group({ running_count: 0, potential_count: 0, done_count: 0 }),
      group({ kind: 'third_party' }),
    ]);
    expect(rows.map((row) => row.text)).toEqual(['Derden']);
    expect(JSON.stringify(rows)).not.toMatch(/€/);
  });

  it('is empty without groups', () => {
    expect(agencyGroupRows([])).toEqual([]);
  });
});

describe('agencyUnitRows', () => {
  const unit = (over: Partial<AgencyUnit>): AgencyUnit => ({
    name: 'Voorbeeldmerk',
    unit_key: 'voorbeeldmerk',
    running_count: 3,
    potential_count: 0,
    done_count: 1,
    without_amount_count: 1,
    ...over,
  });

  it('keys a unit by its key, and tells two of one name apart', () => {
    const rows = agencyUnitRows([unit({}), unit({ unit_key: null }), unit({ unit_key: null })]);
    expect(rows[0]?.row.key).toBe('voorbeeldmerk');
    expect(new Set(rows.map(({ row }) => row.key)).size).toBe(3);
    expect(rows[0]?.row.notice).toBe('3 lopend, 1 afgerond');
    expect(rows[0]?.unit.name).toBe('Voorbeeldmerk');
  });

  it('gives figures only with both amounts', () => {
    expect(agencyUnitFigures(unit({}))).toBeNull();
    expect(agencyUnitFigures(unit({ budgeted_cents: 300_000_000 }))).toBeNull();
    const figures = agencyUnitFigures(unit({ budgeted_cents: 300_000_000, used_cents: 0 }));
    expect(figures?.map((figure) => figure.label)).toEqual(['Begroot', 'Uitgeput']);
    expect(plain(figures?.[0]?.value)).toBe('€ 3.000.000');
  });
});
