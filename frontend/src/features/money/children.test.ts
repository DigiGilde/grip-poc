import { describe, expect, it } from 'vitest';
import type { Steering } from '@/features/reports/api';
import {
  assignmentRow,
  childProblemText,
  childrenRow,
  countsChildren,
  quotedText,
  statusLabel,
  usedText,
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
  it('shows the client and period quietly, the status as tag and the amounts at the end', () => {
    const row = assignmentRow(ASSIGNMENT, 3, 'running');
    expect(row.key).toBe('3-Zaaksysteem koppelen');
    expect(row.text).toBe('Zaaksysteem koppelen');
    expect(plain(row.notice)).toMatch(/^BZK, vanaf .*2026$/);
    expect(row.tag).toEqual({ text: 'In uitvoering', color: 'success' });
    expect(plain(row.end)).toBe('uitgeput € 1.200 van € 10.000');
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
    expect(plain(assignmentRow(quoted, 0, 'potential').end)).toBe('offerte € 12.500');
  });

  it('shows nothing at the end of a potential assignment without a quote', () => {
    expect(assignmentRow({ ...quoted, quoted_cents: null }, 0, 'potential').end).toBeUndefined();
  });

  it('keeps what is used of what is budgeted for running and done', () => {
    for (const group of ['running', 'done'] as const) {
      expect(plain(assignmentRow(ASSIGNMENT, 0, group).end)).toBe('uitgeput € 1.200 van € 10.000');
    }
  });
});

describe('countsChildren', () => {
  const steering = (scope: 'all' | 'own') => ({ year: 2026, turnover: { scope } }) as Steering;

  it('counts only for a reader with all the figures', () => {
    expect(countsChildren(steering('all'))).toBe(true);
    expect(countsChildren(steering('own'))).toBe(false);
    expect(countsChildren({ year: 2026 })).toBe(false);
    expect(countsChildren(undefined)).toBe(false);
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
