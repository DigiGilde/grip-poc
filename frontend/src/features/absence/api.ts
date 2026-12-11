/**
 * The absences of a person, each with a substitute. Who may read and record
 * them is the server's; a reader who may not see them gets a 403.
 */
import { apiGet, apiPatch, apiPost } from '@/api/client';
import type { ColleagueChoice } from '@/features/team/api';
import { ifMatch } from '@/ui/stale';

export interface Absence {
  id: string;
  version: number;
  starts_on: string;
  /** The last day of the absence. */
  ends_on: string;
  substitute_id: string;
  substitute_name: string;
  cancelled: boolean;
  may_change: boolean;
}

export interface AbsenceList {
  /** Newest first. */
  items: Absence[];
  may_record: boolean;
}

export interface AbsenceInput {
  starts_on: string;
  ends_on: string;
  substitute_id: string;
}

/** Under 'team', so a change on the person page refreshes it with the rest. */
export const absencesKey = (personId: string) => ['team', 'person', personId, 'absences'] as const;

export function fetchAbsences(personId: string): Promise<AbsenceList> {
  return apiGet(`/api/people/${personId}/absences`);
}

export const substitutesKey = (personId: string) =>
  ['team', 'person', personId, 'absence-substitutes'] as const;

/** Whom the reader can name as substitute; only for a reader who may record the absence. */
export function fetchSubstitutes(personId: string): Promise<{ items: ColleagueChoice[] }> {
  return apiGet(`/api/people/${personId}/absence-substitutes`);
}

export function recordAbsence(personId: string, input: AbsenceInput): Promise<Absence> {
  return apiPost(`/api/people/${personId}/absences`, input);
}

export function changeAbsence(
  absence: Absence,
  change: Partial<AbsenceInput> & { cancelled?: boolean },
): Promise<Absence> {
  return apiPatch(`/api/absences/${absence.id}`, change, ifMatch(absence.id, absence.version));
}

/** Whether the absence has begun: then only its end can change. */
export function hasBegun(absence: Absence, today: string): boolean {
  return absence.starts_on <= today;
}

/**
 * What is missing from the form, in one message, or null. Whether the period
 * and the substitute are right is the server's to say.
 */
export function absenceProblem(form: {
  from: string;
  until: string;
  substituteId: string;
}): string | null {
  const days = [!form.from ? 'eerste' : null, !form.until ? 'laatste' : null].filter(Boolean);
  const parts = [
    days.length > 0 ? `Vul de ${days.join(' en de ')} dag in.` : null,
    !form.substituteId ? 'Kies een vervanger.' : null,
  ].filter(Boolean);
  return parts.length > 0 ? parts.join(' ') : null;
}

/** The absences worth showing: a cancelled one never happened. */
export function shownAbsences(items: readonly Absence[]): Absence[] {
  return items.filter((item) => !item.cancelled);
}
