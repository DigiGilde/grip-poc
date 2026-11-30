/**
 * The mandate regulation of the instance: which one the platform set, its
 * versions and adoptions, what a version says per function, a trial, and the
 * chains of mandate of a person. Every amount is worked out by the engine on
 * the server; nothing here calculates.
 */
import { ApiError, apiGet, apiPost } from '@/api/client';
import { formatEuro } from '@/lib/format';
import { PATHS } from '@/paths';

export interface MandateVersion {
  valid_from: string;
  sha256: string;
}

export interface MandateAdoption {
  id: string;
  version: string;
  regulation_sha256: string;
  effective_from: string;
  function_title: string;
  adopted_by_id: string | null;
  adopted_at: string;
}

export interface MandateSource {
  /** The regulation the publication belongs to. */
  regulation: string;
  /** The link text; `title` adds the regulation to it. */
  label: string;
  title: string;
  url: string;
}

export interface MandateRegulation {
  /** The decree; empty when the platform has not set the regulations. */
  regulation_id: string;
  versions: MandateVersion[];
  /** An adoption without `adopted_by_id` was done by the platform. */
  adoptions: MandateAdoption[];
  /** The name in the newest version; empty without a regulation. */
  name: string;
  available: string[];
  /** The version whose adoption applies today, or null. */
  in_force: string | null;
  organisation_part: string;
  head_function: string;
  /** The decree first, then the regulations it refers to. */
  regulations: string[];
  sources: MandateSource[];
}

export interface MandateArticle {
  number: string;
  text: string;
}

export interface MandateFunction {
  function_title: string;
  /** Null is no maximum in the decree; 0 is no mandate. */
  maximum_cents: number | null;
  /** False for a function people hold today that the regulation does not name. */
  in_regulation: boolean;
}

export interface MandateVersionDetail {
  valid_from: string;
  sha256: string;
  /** The regulation file as the server reads it. */
  source: string;
  articles: MandateArticle[];
  functions: MandateFunction[];
}

export type ObligationKind = 'ict' | 'overig';

/** A function alone, or the chains of a person: one of the two. */
export type MandateTrialInput = {
  version: string;
  amount_cents: number;
  kind: ObligationKind;
} & ({ function_title: string } | { person_id: string });

/** One link of a chain, from the decree down. */
export interface MandateLink {
  position: number;
  person_id: string;
  person_name: string;
  function_title: string;
  organisation_part: string;
  /** The most the chain reaches down to this link; null is no maximum. */
  maximum_cents: number | null;
  may_pass_on: boolean;
  since: string;
  /** The last day a temporary sub-mandate counts; null when it has no end. */
  until?: string | null;
  /** Null for the link with mandate from the decree itself. */
  sub_mandate_id: string | null;
}

export interface MandateTrial {
  covers: boolean;
  /** Null is no maximum. */
  maximum_cents: number | null;
  article: string | null;
  regulation_id: string;
  valid_from: string;
  sha256: string;
  engine_version: string;
  receipt: Record<string, unknown>;
  /** The chain that gave the answer, for a person; empty for a function. */
  chain: MandateLink[];
  joint_required: boolean;
  co_signers: number;
  co_signer_functions: string[];
}

/** Where the approval of a temporary sub-mandate by the giver's manager stands. */
export type ApprovalState = 'awaiting' | 'approved' | 'refused';

export interface PersonMandateLink extends MandateLink {
  may_withdraw: boolean;
  /** Null when the sub-mandate of this link needed no approval. */
  approval?: ApprovalState | null;
}

export interface MandateChain {
  links: PersonMandateLink[];
  maximum_cents: number | null;
}

/** A sub-mandate of the person, not withdrawn, that no chain runs through today. */
export interface SubMandateOutsideChain {
  sub_mandate_id: string;
  giver_name: string;
  giver_function: string;
  receiver_function: string;
  organisation_part: string;
  /** Null: the most the decree and the giver's chain allow. */
  maximum_cents: number | null;
  effective_from: string;
  /** The last day it counts; null when it has no end. */
  effective_until?: string | null;
  /** upcoming: it goes in later; broken: its chain no longer holds. */
  reason: 'upcoming' | 'broken';
  may_withdraw: boolean;
  /** Null when it needs no approval; awaiting or refused, it does not count. */
  approval?: ApprovalState | null;
  /** Why the giver's manager refused it. */
  refusal_reason?: string | null;
  /** Whether the reader may approve or refuse it now. */
  may_approve?: boolean;
}

export interface PersonMandate {
  chains: MandateChain[];
  outside_chains: SubMandateOutsideChain[];
  /** Whether the reader may give this person a sub-mandate. */
  may_grant: boolean;
  /** Whether the reader may name another giver than himself: the owner. */
  may_choose_giver: boolean;
}

export interface SubMandateInput {
  giver_id: string;
  giver_function: string;
  receiver_function: string;
  /** Null: the most the decree and the giver's chain allow. */
  maximum_cents: number | null;
  may_pass_on: boolean;
  effective_from: string;
  /** The last day it counts; null: it has no end. */
  effective_until: string | null;
  decision_reference: string;
  /** Without date and reference: the approval of a temporary sub-mandate gives the consent. */
  consent: { function: string; on: string | null; reference: string | null } | null;
}

const BASE = '/api/instance-settings/mandate-regulation';

export const mandateKeys = {
  regulation: ['mandate-regulation'] as const,
  version: (validFrom: string) => ['mandate-regulation', 'version', validFrom] as const,
};

/** Under 'team', so a change on the person page refreshes it with the rest. */
export const personMandateKey = (personId: string) =>
  ['team', 'person', personId, 'mandate'] as const;

export function fetchMandateRegulation(): Promise<MandateRegulation> {
  return apiGet(BASE);
}

export function fetchMandateVersion(validFrom: string): Promise<MandateVersionDetail> {
  return apiGet(`${BASE}/versions/${validFrom}`);
}

export function tryMandate(input: MandateTrialInput): Promise<MandateTrial> {
  return apiPost(`${BASE}/trials`, input);
}

export function fetchPersonMandate(personId: string): Promise<PersonMandate> {
  return apiGet(`/api/people/${personId}/mandate`);
}

/**
 * A change answers with the chains of the receiver, or with an empty body
 * when the reader may not see them or the engine is down; the change is made
 * either way, and the caller refetches.
 */
export function grantSubMandate(personId: string, input: SubMandateInput): Promise<void> {
  return apiPost(`/api/people/${personId}/sub-mandates`, input);
}

export function withdrawSubMandate(subMandateId: string, on: string): Promise<void> {
  return apiPost(`/api/sub-mandates/${subMandateId}/withdrawal`, { on });
}

export function approveSubMandate(subMandateId: string): Promise<void> {
  return apiPost(`/api/sub-mandates/${subMandateId}/approval`);
}

export function refuseSubMandate(subMandateId: string, reason: string): Promise<void> {
  return apiPost(`/api/sub-mandates/${subMandateId}/refusal`, { reason });
}

const GRANT_FROM = 'ondermandaat-van';
const GRANT_UNTIL = 'ondermandaat-tot';
const ISO_DAY = /^\d{4}-\d{2}-\d{2}$/;

/** The person page of the receiver, with the grant sheet open for this period. */
export function subMandatePath(receiverId: string, from: string, until: string): string {
  const query = new URLSearchParams({ [GRANT_FROM]: from, [GRANT_UNTIL]: until });
  return `${PATHS.person.replace(':personId', receiverId)}?${query.toString()}`;
}

/** The period in the address that the grant sheet opens with, or null. */
export function requestedGrantPeriod(
  params: URLSearchParams,
): { from: string; until: string } | null {
  const from = params.get(GRANT_FROM) ?? '';
  const until = params.get(GRANT_UNTIL) ?? '';
  if (!ISO_DAY.test(from) || !ISO_DAY.test(until) || until < from) return null;
  return { from, until };
}

const APPROVAL = 'ondermandaat';

/** The sub-mandate whose approval the address asks to open: where a task leads. */
export function requestedApproval(params: URLSearchParams): string | null {
  return params.get(APPROVAL) || null;
}

/** The address without the sub-mandate of `requestedApproval`. */
export function withoutApproval(params: URLSearchParams): URLSearchParams {
  const next = new URLSearchParams(params);
  next.delete(APPROVAL);
  return next;
}

/** The address without the period of `subMandatePath`. */
export function withoutGrantPeriod(params: URLSearchParams): URLSearchParams {
  const next = new URLSearchParams(params);
  next.delete(GRANT_FROM);
  next.delete(GRANT_UNTIL);
  return next;
}

/** The engine could not run: the server then shows no amount at all. */
export function cannotCalculate(error: unknown): boolean {
  return error instanceof ApiError && error.status === 503;
}

/** The first characters of a SHA-256, enough to tell two files apart on screen. */
export function shortHash(sha256: string): string {
  return sha256.slice(0, 8);
}

/** A function title as the regulation writes it ("teamleider"), as a screen shows it. */
export function functionText(title: string): string {
  return title ? title.charAt(0).toUpperCase() + title.slice(1) : title;
}

/** A maximum as a screen shows it: null is none in the decree, 0 is no mandate. */
export function maximumText(
  cents: number | null,
  format: (cents: number) => string = formatEuro,
): string {
  if (cents === null) return 'Geen maximum in het besluit';
  return cents > 0 ? format(cents) : 'Geen mandaat';
}

/** The newest version by its date, or null without versions. */
export function newestVersion(versions: readonly MandateVersion[]): MandateVersion | null {
  return versions.reduce<MandateVersion | null>(
    (newest, version) =>
      newest === null || version.valid_from > newest.valid_from ? version : newest,
    null,
  );
}

/** The version the page shows: the one in force, else the newest. */
export function shownVersion(regulation: MandateRegulation): string | null {
  return regulation.in_force ?? newestVersion(regulation.versions)?.valid_from ?? null;
}

/**
 * The adoption that makes the version in force apply: of that version, the
 * one that took effect last on or before today.
 */
export function adoptionInForce(
  regulation: MandateRegulation,
  today: string,
): MandateAdoption | null {
  const ofVersion = regulation.adoptions.filter((a) => a.version === regulation.in_force);
  const started = ofVersion.filter((a) => a.effective_from <= today);
  const pool = started.length > 0 ? started : ofVersion;
  return pool.reduce<MandateAdoption | null>(
    (latest, a) => (latest === null || a.effective_from > latest.effective_from ? a : latest),
    null,
  );
}

/** The versions whose file is no longer the file that was adopted. */
export function changedVersions(regulation: MandateRegulation): MandateVersion[] {
  return regulation.versions.filter((version) =>
    regulation.adoptions.some(
      (a) => a.version === version.valid_from && a.regulation_sha256 !== version.sha256,
    ),
  );
}
