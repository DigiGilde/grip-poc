/**
 * The mandate regulation of the instance: which one is chosen, its versions
 * and adoptions, what a version says per function, and a trial. Every amount
 * is worked out by the engine on the server; nothing here calculates.
 */
import { ApiError, apiGet, apiPost } from '@/api/client';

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

export interface MandateRegulation {
  /** Empty when the instance has not chosen a regulation. */
  regulation_id: string;
  versions: MandateVersion[];
  adoptions: MandateAdoption[];
  may_adopt: boolean;
  /** The name in the newest version; empty without a regulation. */
  name: string;
  available: string[];
  may_choose: boolean;
  /** The version whose adoption applies today, or null. */
  in_force: string | null;
}

export interface MandateArticle {
  number: string;
  text: string;
}

export interface MandateFunction {
  function_title: string;
  maximum_cents: number;
  may_adopt: boolean;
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

export interface MandateTrialInput {
  version: string;
  function_title: string;
  amount_cents: number;
}

export interface MandateTrial {
  covers: boolean;
  maximum_cents: number;
  may_adopt: boolean;
  article: string | null;
  regulation_id: string;
  valid_from: string;
  sha256: string;
  engine_version: string;
  receipt: Record<string, unknown>;
}

/** The instance setting that names the chosen regulation. */
export const SETTING_REGULATION = 'mandate.regulation';

const BASE = '/api/instance-settings/mandate-regulation';

export const mandateKeys = {
  regulation: ['mandate-regulation'] as const,
  version: (validFrom: string) => ['mandate-regulation', 'version', validFrom] as const,
};

export function fetchMandateRegulation(): Promise<MandateRegulation> {
  return apiGet(BASE);
}

export function fetchMandateVersion(validFrom: string): Promise<MandateVersionDetail> {
  return apiGet(`${BASE}/versions/${validFrom}`);
}

export function adoptMandateVersion(input: {
  version: string;
  effective_from: string;
}): Promise<MandateRegulation> {
  return apiPost(`${BASE}/adoptions`, input);
}

export function tryMandate(input: MandateTrialInput): Promise<MandateTrial> {
  return apiPost(`${BASE}/trials`, input);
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
