import { describe, expect, it } from 'vitest';
import { describeForm, formFromDraft, openMonthsText, toInput } from './finalReportForm';
import type { FinalReportDraft } from './api';

const draft: FinalReportDraft = {
  agreed: ['Een rapport', 'Een advies'],
  delivered: ['Een rapport'],
  not_delivered: [{ description: 'Een advies', reason: null }],
  summary: null,
  period: { start_date: '2026-01-01', end_date: '2026-04-30' },
  total_cost: { amount_cents: 1250000, currency: 'EUR' },
  open_months: [],
};

describe('final report form', () => {
  it('turns the form into the input, dropping empty lines', () => {
    expect(
      toInput({
        agreed: 'A\n\nB',
        delivered: 'A',
        notDelivered: [{ description: ' ', reason: '' }],
        summary: '',
      }),
    ).toEqual({ agreed: ['A', 'B'], delivered: ['A'], not_delivered: [], summary: null });
  });

  it('keeps a line with a reason but no description, so the server can name it', () => {
    expect(
      toInput({
        agreed: '',
        delivered: '',
        notDelivered: [{ description: '', reason: ' te laat ' }],
        summary: ' Klaar. ',
      }),
    ).toEqual({
      agreed: [],
      delivered: [],
      not_delivered: [{ description: '', reason: 'te laat' }],
      summary: 'Klaar.',
    });
  });

  it('starts from the draft', () => {
    expect(formFromDraft(draft)).toEqual({
      agreed: 'Een rapport\nEen advies',
      delivered: 'Een rapport',
      notDelivered: [{ description: 'Een advies', reason: '' }],
      summary: '',
    });
  });

  it('describes the form in the words of the sheet', () => {
    expect(describeForm(formFromDraft(draft))).toContainEqual({
      label: 'Niet geleverd',
      value: 'Een advies',
    });
  });

  it('names the open months as the server does', () => {
    expect(openMonthsText(['2027-07-01'])).toBe('Sluit eerst de maanden af: juli 2027.');
    expect(openMonthsText(['2027-06-01', '2027-07-01'])).toBe(
      'Sluit eerst de maanden af: juni 2027 en juli 2027.',
    );
    expect(openMonthsText(['2026-02-01', '2026-03-01', '2026-04-01'])).toBe(
      'Sluit eerst de maanden af: februari 2026, maart 2026 en april 2026.',
    );
  });
});
