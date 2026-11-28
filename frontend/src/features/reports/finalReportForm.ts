/** The form behind the final report: what a person types, and the input it becomes. */
import { formatMonth } from '@/lib/format';
import type { FinalReportDraft, FinalReportInput } from './api';

export interface NotDeliveredLine {
  description: string;
  reason: string;
}

export interface FinalReportFormState {
  /** One point per line. */
  agreed: string;
  /** One point per line. */
  delivered: string;
  notDelivered: NotDeliveredLine[];
  summary: string;
}

const lines = (text: string) =>
  text
    .split('\n')
    .map((line) => line.trim())
    .filter((line) => line !== '');

export function formFromDraft(draft: FinalReportDraft): FinalReportFormState {
  return {
    agreed: draft.agreed.join('\n'),
    delivered: draft.delivered.join('\n'),
    notDelivered: draft.not_delivered.map((item) => ({
      description: item.description,
      reason: item.reason ?? '',
    })),
    summary: draft.summary ?? '',
  };
}

/** A line with only a reason stays, so the server says what it misses. */
export function toInput(form: FinalReportFormState): FinalReportInput {
  return {
    agreed: lines(form.agreed),
    delivered: lines(form.delivered),
    not_delivered: form.notDelivered
      .map((item) => ({ description: item.description.trim(), reason: item.reason.trim() }))
      .filter((item) => item.description !== '' || item.reason !== '')
      .map((item) => ({ description: item.description, reason: item.reason || null })),
    summary: form.summary.trim() || null,
  };
}

/** Why the report cannot go out yet, in the words the server refuses with. */
export function openMonthsText(months: string[]): string {
  const words = months.map(formatMonth);
  const last = words.pop() ?? '';
  const named = words.length > 0 ? `${words.join(', ')} en ${last}` : last;
  return `Sluit eerst de maanden af: ${named}.`;
}

/** The fields side by side in a conflict. */
export function describeForm(form: FinalReportFormState) {
  return [
    { label: 'Afgesproken', value: lines(form.agreed).join('; ') },
    { label: 'Geleverd', value: lines(form.delivered).join('; ') },
    {
      label: 'Niet geleverd',
      value: toInput(form)
        .not_delivered.map((item) =>
          item.reason ? `${item.description} (${item.reason})` : item.description,
        )
        .join('; '),
    },
    { label: 'Samenvatting', value: form.summary.trim() },
  ];
}
