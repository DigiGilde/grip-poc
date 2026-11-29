/**
 * The agencies on the Mandaatregeling screen: the function that reads each
 * one (ADR 0066) and who holds it today. The owner of the organisation
 * changes the function; the server says per row whether the reader may.
 */
import { apiGet, apiPut, type RequestHeaders } from '@/api/client';
import { functionText } from './api';

export interface ContinuityHolder {
  person_id: string;
  name: string;
}

export interface MandateAgency {
  peer_row_id: string;
  version: number;
  name: string;
  /** As stored: the key of a function title, or empty. */
  continuity_function: string;
  /** Empty when nobody holds the function today. */
  holders: ContinuityHolder[];
  may_change: boolean;
}

export interface MandateAgencies {
  items: MandateAgency[];
}

export const AGENCIES_KEY = ['mandate-regulation', 'agencies'] as const;

/** As long as a function title may be; the server checks it too. */
export const MAX_FUNCTION_LENGTH = 100;

export function fetchMandateAgencies(): Promise<MandateAgencies> {
  return apiGet('/api/instance-settings/mandate-regulation/agencies');
}

export function setContinuityFunction(
  peerRowId: string,
  value: string,
  headers?: RequestHeaders,
): Promise<{ continuity_function: string }> {
  return apiPut(
    `/api/peers/${peerRowId}/continuity-function`,
    { continuity_function: value },
    headers,
  );
}

/** The function as the table shows it. */
export function continuityText(agency: MandateAgency): string {
  return agency.continuity_function
    ? functionText(agency.continuity_function)
    : 'Nog niet ingevuld';
}

/** Who holds the function today, as the table shows it. */
export function holdersText(agency: MandateAgency): string {
  return agency.holders.length > 0
    ? agency.holders.map((holder) => holder.name).join(', ')
    : 'Niemand';
}

/** What is wrong with the typed function, checked on save; null when nothing. */
export function functionProblem(value: string): string | null {
  return value.trim().length > MAX_FUNCTION_LENGTH
    ? `De functie mag niet langer zijn dan ${MAX_FUNCTION_LENGTH} tekens.`
    : null;
}
