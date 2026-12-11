import { describe, expect, it } from 'vitest';
import type { CourseEntry, InvoiceLine, PurchaseInvoice } from './api';
import {
  attentionPoints,
  courseText,
  fitsText,
  invoiceState,
  lacksDocument,
  linesBesideInvoices,
  linesNotFromInvoices,
  recordProblem,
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

  it('counts a performance declared together with an approval', () => {
    const declared = {
      ...invoice('awaiting'),
      course: [
        entry('inkoopfactuur_opgevoerd'),
        entry('afkeuring_overruled', { with_performance: true }),
      ],
    };
    expect(invoiceState(declared).text).toBe('Wacht op akkoord');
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

  it('names the performance an approval or overrule also declared', () => {
    expect(courseText(entry('inkoopfactuur_goedgekeurd', { with_performance: true }))).toBe(
      'Prestatie verklaard en akkoord gegeven door Kim Kosten',
    );
    expect(courseText(entry('afkeuring_overruled', { with_performance: true }))).toBe(
      'Afkeuring overruled en prestatie verklaard door Kim Kosten',
    );
    expect(courseText(entry('inkoopfactuur_goedgekeurd', { with_performance: false }))).toBe(
      'Akkoord gegeven door Kim Kosten',
    );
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

  it('leaves out what an invoice wrote, once the colleague is gone and the invoices are listed', () => {
    expect(linesNotFromInvoices(lines).map((l) => l.id)).toEqual(['by-hand', 'expected']);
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

describe('recordProblem', () => {
  const file = new File(['%PDF'], 'f.pdf', { type: 'application/pdf' });
  const complete = {
    supplier: 'Voorbeeld Hosting',
    number: 'VH-1',
    date: '2026-05-01',
    amount: '1.234,56',
    kind: 'ict' as const,
    files: [file],
  };

  it('lets a complete invoice through', () => {
    expect(recordProblem(complete)).toBeNull();
  });

  it('names every field still to fill, then the choice and the file', () => {
    expect(
      recordProblem({ supplier: '  ', number: '', date: '', amount: '', kind: '', files: [] }),
    ).toBe(
      'Vul de leverancier, het factuurnummer, de factuurdatum en een bedrag in euro boven nul in. Kies de soort. Voeg de factuur zelf toe.',
    );
  });

  it('refuses an amount of zero, a negative one or one that is no amount', () => {
    for (const amount of ['0', '-5', 'tien', '0,00']) {
      expect(recordProblem({ ...complete, amount })).toBe('Vul een bedrag in euro boven nul in.');
    }
  });

  it('asks only for what is missing', () => {
    expect(recordProblem({ ...complete, files: [] })).toBe('Voeg de factuur zelf toe.');
    expect(recordProblem({ ...complete, kind: '' })).toBe('Kies de soort.');
  });
});
