import { describe, expect, it } from 'vitest';
import type { CourseEntry, InvoiceLine, PurchaseInvoice } from './api';
import {
  attentionPoints,
  courseText,
  fitsText,
  invoiceState,
  lacksDocument,
  linesBesideInvoices,
  takesInvoices,
} from './costText';

const entry = (fact: string, extra: Partial<CourseEntry> = {}): CourseEntry => ({
  fact,
  on: '2026-03-02T09:00:00Z',
  by_name: 'Kim Kosten',
  ...extra,
});

const invoice = (status: PurchaseInvoice['status'], facts: string[] = []) => ({
  status,
  approver_name: 'Dina Directeur',
  paid_on: status === 'paid' ? '2026-04-15' : null,
  course: [entry('inkoopfactuur_opgevoerd'), ...facts.map((fact) => entry(fact))],
});

const line = (extra: Partial<InvoiceLine>): InvoiceLine => ({
  id: 'l',
  reference: null,
  description: null,
  kind: 'actual',
  amount_cents: 100,
  period: '2026-03-01',
  attachments: [],
  ...extra,
});

describe('invoiceState', () => {
  it('waits on the performance until it is declared, also after an early approval', () => {
    expect(invoiceState(invoice('awaiting'))).toEqual({
      text: 'Wacht op prestatieverklaring',
      color: 'neutral',
    });
    expect(invoiceState(invoice('awaiting', ['inkoopfactuur_goedgekeurd'])).text).toBe(
      'Wacht op prestatieverklaring',
    );
  });

  it('waits on the approval once the performance is declared', () => {
    expect(invoiceState(invoice('awaiting', ['prestatie_verklaard'])).text).toBe(
      'Wacht op akkoord',
    );
  });

  it('has one word per end and per decision, the meaning never in colour alone', () => {
    expect(invoiceState(invoice('approved'))).toEqual({ text: 'Goedgekeurd', color: 'success' });
    expect(invoiceState(invoice('rejected'))).toEqual({ text: 'Afgekeurd', color: 'critical' });
    expect(invoiceState(invoice('paid'))).toEqual({ text: 'Betaald', color: 'success' });
    expect(invoiceState(invoice('withdrawn'))).toEqual({ text: 'Ingetrokken', color: 'neutral' });
    expect(invoiceState(invoice('replaced'))).toEqual({ text: 'Vervangen', color: 'neutral' });
  });
});

describe('courseText', () => {
  it('says what was done and by whom', () => {
    expect(courseText(entry('prestatie_verklaard'))).toBe('Prestatie verklaard door Kim Kosten');
    expect(courseText(entry('afkeuring_overruled', { by_name: null }))).toBe('Afkeuring overruled');
  });

  it('names whom a substitute stood in for', () => {
    expect(
      courseText(entry('inkoopfactuur_goedgekeurd', { substitutes_for_name: 'Dina Directeur' })),
    ).toBe('Akkoord gegeven door Kim Kosten, als vervanger van Dina Directeur');
  });

  it('has a word for every fact of the course', () => {
    const facts = [
      'inkoopfactuur_opgevoerd',
      'prestatie_verklaard',
      'inkoopfactuur_goedgekeurd',
      'inkoopfactuur_afgekeurd',
      'afkeuring_overruled',
      'akkoord_gevraagd',
      'inkoopfactuur_vervangen',
      'inkoopfactuur_betaald',
      'inkoopfactuur_ingetrokken',
      'afkeuring_teruggenomen',
    ];
    const words = facts.map((fact) => courseText(entry(fact, { by_name: null })));
    expect(new Set(words).size).toBe(facts.length);
    expect(words.every((word) => !word.includes('_'))).toBe(true);
  });
});

describe('fitsText', () => {
  it('says in words whether the invoice fits the budget', () => {
    expect(fitsText(true)).toBe('Past bij de begroting');
    expect(fitsText(false)).toBe('Past niet bij de begroting');
  });
});

describe('the lines of a cost item that takes purchase invoices', () => {
  const lines = [
    line({ id: 'from-invoice', purchase_invoice_id: 'pi-1' }),
    line({ id: 'by-hand' }),
    line({ id: 'expected', kind: 'estimate' }),
  ];

  it('takes invoices with a responsible colleague, or once it has any', () => {
    expect(takesInvoices({ responsible_id: 'p-1' }, 0)).toBe(true);
    expect(takesInvoices({ responsible_id: null }, 1)).toBe(true);
    expect(takesInvoices({ responsible_id: null }, 0)).toBe(false);
    expect(takesInvoices({}, 0)).toBe(false);
  });

  it('splits expected costs from actuals entered by hand, and leaves out what an invoice wrote', () => {
    const { expected, byHand } = linesBesideInvoices(lines);
    expect(expected.map((l) => l.id)).toEqual(['expected']);
    expect(byHand.map((l) => l.id)).toEqual(['by-hand']);
  });

  it('does not miss a document on a line that comes from a purchase invoice', () => {
    expect(lacksDocument(lines[0] as InvoiceLine)).toBe(false);
    expect(lacksDocument(lines[1] as InvoiceLine)).toBe(true);
    const points = attentionPoints({
      budgeted_cents: 1000,
      forecast_cents: 300,
      actual_cents: 200,
      estimate_cents: 100,
      variance_cents: 700,
      covered_cents: 300,
      uncovered_cents: 0,
      pct_total: '100',
      uncovered_pct: '0',
      hidden_coverage_pct: '0',
      invoice_lines: lines,
    } as never);
    expect(points).toEqual(['1 factuur zonder bijlage']);
  });
});
