/** What the page Onderdelen says: the assignments of the child instances. */
import { apiGet } from '@/api/client';
import { STATUS_COLORS, STATUS_LABELS } from '@/features/assignments/labels';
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

export type AgencyKind = 'government' | 'third_party';

interface AgencyCounts {
  running_count: number;
  potential_count: number;
  done_count: number;
  without_amount_count: number;
}

export interface AgencyGroup extends AgencyCounts {
  kind: AgencyKind;
}

export interface AgencyUnit extends AgencyCounts {
  name: string;
  unit_key?: string | null;
  /** Absent for a reader without the amounts, or where the agency left them out. */
  budgeted_cents?: number | null;
  used_cents?: number | null;
}

export interface Agency extends Child {
  by_client: AgencyGroup[];
  by_unit: AgencyUnit[];
}

export interface Children {
  children: Child[];
  agencies: Agency[];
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

/** The row on Geld: absent when the reader may read no child. */
export function childrenRow(count: number | undefined): LinkRow | null {
  if (!count) return null;
  return { key: 'children', text: 'Onderdelen', href: PATHS.moneyChildren, end: String(count) };
}

const KIND_LABELS: Record<AgencyKind, string> = { government: 'Overheid', third_party: 'Derden' };

function countsText(counts: AgencyCounts): string {
  return [
    [counts.running_count, 'lopend'],
    [counts.potential_count, 'potentieel'],
    [counts.done_count, 'afgerond'],
  ]
    .filter(([count]) => count !== 0)
    .map(([count, word]) => `${count} ${word}`)
    .join(', ');
}

/** The groups of other clients: a count per kind, never an amount. */
export function agencyGroupRows(groups: readonly AgencyGroup[]): LinkRow[] {
  return groups
    .map((group) => ({ group, notice: countsText(group) }))
    .filter(({ notice }) => notice !== '')
    .map(({ group, notice }) => ({
      key: group.kind,
      text: KIND_LABELS[group.kind] ?? group.kind,
      notice,
    }));
}

/** The units of an agency: a count per unit, with the unit the row came from. */
export function agencyUnitRows(units: readonly AgencyUnit[]): { row: LinkRow; unit: AgencyUnit }[] {
  return units
    .map((unit, index) => ({ unit, index, notice: countsText(unit) }))
    .filter(({ notice }) => notice !== '')
    .map(({ unit, index, notice }) => ({
      unit,
      row: { key: unit.unit_key ?? `${index}-${unit.name}`, text: unit.name, notice },
    }));
}

/** Begroot and Uitgeput of a unit; null where the amounts are not there. */
export function agencyUnitFigures(unit: AgencyUnit): { label: string; value: string }[] | null {
  if (unit.budgeted_cents == null || unit.used_cents == null) return null;
  return [
    { label: 'Begroot', value: formatEuro(unit.budgeted_cents) },
    { label: 'Uitgeput', value: formatEuro(unit.used_cents) },
  ];
}
