/** What the page Onderdelen says: the assignments of the child instances. */
import { apiGet } from '@/api/client';
import { STATUS_COLORS, STATUS_LABELS } from '@/features/assignments/labels';
import type { Steering } from '@/features/reports/api';
import { formatEuro, formatPeriod } from '@/lib/format';
import { PATHS } from '@/paths';
import type { LinkRow } from '@/ui/LinkRows';

export interface ChildAssignment {
  name: string;
  status: string;
  start_date: string | null;
  end_date: string | null;
  client_name: string | null;
  /** Absent for a reader without the amounts. */
  budgeted_cents?: number;
  used_cents?: number;
  quoted_cents?: number | null;
  /** Running with a budget of zero; budgeted_cents is then the quote amount, or zero. */
  budget_missing?: boolean;
}

export type ChildProblem = 'unreachable' | 'refused' | 'bad_answer';

export type ChildGroup = 'running' | 'potential' | 'done';

export interface Child {
  name: string;
  as_of: string | null;
  problem: ChildProblem | null;
  running: ChildAssignment[];
  potential: ChildAssignment[];
  done: ChildAssignment[];
  budgeted_cents?: number | null;
  used_cents?: number | null;
}

export interface Children {
  children: Child[];
}

export const childrenKey = ['reports', 'children'] as const;
export const childCountKey = ['reports', 'children', 'count'] as const;

export const fetchChildren = () => apiGet<Children>('/api/reports/children');

export const fetchChildCount = () => apiGet<{ count: number }>('/api/reports/children/count');

export function usedText(
  used: number | null | undefined,
  budgeted: number | null | undefined,
  ofQuote = false,
): string {
  if (used == null || budgeted == null) return '';
  return `uitgeput ${formatEuro(used)} van ${ofQuote ? 'offerte ' : ''}${formatEuro(budgeted)}`;
}

const NO_BUDGET: LinkRow['tag'] = { text: 'Geen begroting', color: 'warning' };

export function quotedText(quoted: number | null | undefined): string {
  if (quoted == null) return '';
  return `offerte ${formatEuro(quoted)}`;
}

export const statusLabel = (status: string) => STATUS_LABELS[status] ?? status;

const PROBLEM_REASONS: Record<ChildProblem, string> = {
  unreachable: 'De instantie antwoordt niet.',
  refused: 'De instantie kent deze instantie niet als moeder.',
  bad_answer: 'Het antwoord was niet bruikbaar.',
};

export function childProblemText(name: string, problem: ChildProblem) {
  return { text: `Niet op te halen bij ${name}`, reason: PROBLEM_REASONS[problem] };
}

export function assignmentRow(
  assignment: ChildAssignment,
  index: number,
  group: ChildGroup,
): LinkRow {
  const missing = group === 'running' && assignment.budget_missing === true;
  const amounts =
    group === 'potential'
      ? quotedText(assignment.quoted_cents)
      : usedText(
          assignment.used_cents,
          assignment.budgeted_cents,
          missing && assignment.quoted_cents != null,
        );
  const notice = [
    assignment.client_name,
    formatPeriod(assignment.start_date, assignment.end_date),
    amounts,
  ]
    .filter(Boolean)
    .join(', ');
  return {
    key: `${index}-${assignment.name}`,
    text: assignment.name,
    ...(notice ? { notice } : {}),
    tag: missing
      ? NO_BUDGET
      : {
          text: statusLabel(assignment.status),
          color: STATUS_COLORS[assignment.status] ?? 'neutral',
        },
  };
}

/** Whether to count the children: the server answers only who reads every assignment's amounts. */
export const countsChildren = (steering: Steering | undefined) =>
  steering?.turnover?.scope === 'all';

/** The row on Geld: absent when there are no children. */
export function childrenRow(count: number | undefined): LinkRow | null {
  if (!count) return null;
  return { key: 'children', text: 'Onderdelen', href: PATHS.moneyChildren, end: String(count) };
}
