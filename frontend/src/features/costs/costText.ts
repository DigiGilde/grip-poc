/** The words and the order of the cost screens, in one place so both say the same. */
import { formatDate, formatEuro, formatMonth, formatPercent } from '@/lib/format';
import { PATHS } from '@/paths';
import { eurosToCents } from '@/features/team/ui/money';
import type {
  ChangeState,
  CostItem,
  CourseEntry,
  FollowUp,
  InvoiceLine,
  ObligationKind,
  PurchaseInvoice,
  ReferenceState,
} from './api';

/**
 * The fixed money words, as they read for a cost: what an assignment calls
 * "Gerealiseerd" is an invoice that has come in, and "Nog gepland" is an
 * invoice that is still expected.
 */
export const COST_LABELS = {
  budgeted: 'Begroot',
  received: 'Ontvangen',
  expected: 'Nog verwacht',
  forecast: 'Verwacht totaal',
  variance: 'Afwijking',
  covered: 'Gedekt',
  uncovered: 'Ongedekt',
} as const;

/** The variance in words, never by colour alone. */
export function varianceWord(item: { variance_cents: number }): string {
  if (item.variance_cents < 0) return 'Overschrijding';
  if (item.variance_cents > 0) return 'Ruimte';
  return 'Precies begroot';
}

/** The words searched for, in the address. */
export const SEARCH_PARAM = 'zoek';
export const YEAR_PARAM = 'jaar';
export const ALL_YEARS = 'alle';
/** The purchase invoice open in its panel: where a task leads. */
export const INVOICE_PARAM = 'factuur';

/** The choice of the year filter: the whole duration, or one of three years. */
export function yearOptions(now: Date = new Date()) {
  const year = now.getFullYear();
  return [
    { value: ALL_YEARS, label: 'Hele looptijd' },
    ...[year - 1, year, year + 1].map((value) => ({ value: String(value), label: String(value) })),
  ];
}

/** The year in the address; null for the whole duration or anything else. */
export function parseYear(value: string | null): number | null {
  return value !== null && /^\d{4}$/.test(value) ? Number(value) : null;
}

/** The page of one cost item, carrying the year the list was filtered on. */
export function costItemPath(id: string, year: number | null = null): string {
  const path = PATHS.costItem.replace(':costItemId', id);
  return year === null ? path : `${path}?${YEAR_PARAM}=${year}`;
}

/** The cost item with one of its purchase invoices open. */
export function purchaseInvoicePath(
  costItemId: string,
  invoiceId: string,
  year: number | null = null,
): string {
  const query = new URLSearchParams();
  if (year !== null) query.set(YEAR_PARAM, String(year));
  query.set(INVOICE_PARAM, invoiceId);
  return `${PATHS.costItem.replace(':costItemId', costItemId)}?${query.toString()}`;
}

export function costsPath(year: number | null = null): string {
  return year === null ? PATHS.costs : `${PATHS.costs}?${YEAR_PARAM}=${year}`;
}

/**
 * What a cost item is called. A cost item at another party that cannot be
 * fetched has no description here; a link to it still needs a name.
 */
export function costItemName(item: { description: string | null; executor_name?: string | null }): string {
  if (item.description) return item.description;
  return item.executor_name ? `Kostenpost bij ${item.executor_name}` : 'Kostenpost';
}

/** What an invoice is called: its reference, else its description. */
export function lineLabel(line: Pick<InvoiceLine, 'reference' | 'description' | 'kind'>): string {
  return (
    line.reference ?? line.description ?? (line.kind === 'actual' ? 'Factuur' : 'Verwachte factuur')
  );
}

/** The quiet line under an invoice: its month, and its description when the name is the reference. */
export function lineDetail(line: Pick<InvoiceLine, 'period' | 'reference' | 'description'>): string {
  return [line.period ? formatMonth(line.period) : '', line.reference ? line.description : null]
    .filter(Boolean)
    .join(' · ');
}

/** Invoices in the order of time; one without a period comes last. */
export function inTimeOrder<T extends Pick<InvoiceLine, 'period'>>(lines: readonly T[]): T[] {
  return [...lines].sort((a, b) => {
    if (a.period === b.period) return 0;
    if (a.period === null) return 1;
    if (b.period === null) return -1;
    return a.period < b.period ? -1 : 1;
  });
}

/**
 * A received invoice of which the invoice itself is not attached. A line
 * written by a purchase invoice has its document on that invoice.
 */
export function lacksDocument(line: InvoiceLine): boolean {
  return line.kind === 'actual' && !line.purchase_invoice_id && line.attachments.length === 0;
}

/** The lines entered by hand: an actual line an approved invoice wrote is that invoice. */
export function linesNotFromInvoices<T extends Pick<InvoiceLine, 'purchase_invoice_id'>>(
  lines: readonly T[],
): T[] {
  return lines.filter((line) => !line.purchase_invoice_id);
}

/**
 * The lines beside the purchase invoices: the expected ones, and the actual
 * ones entered by hand before. An actual line an invoice wrote is that invoice.
 */
export function linesBesideInvoices<T extends Pick<InvoiceLine, 'kind' | 'purchase_invoice_id'>>(
  lines: readonly T[],
): { expected: T[]; byHand: T[] } {
  return {
    expected: lines.filter((line) => line.kind === 'estimate'),
    byHand: lines.filter((line) => line.kind === 'actual' && !line.purchase_invoice_id),
  };
}

export type BadgeColor = 'neutral' | 'success' | 'critical';

/** Where a purchase invoice stands, as the word of its badge. */
export function invoiceState(invoice: Pick<PurchaseInvoice, 'status' | 'course'>): {
  text: string;
  color: BadgeColor;
} {
  switch (invoice.status) {
    case 'awaiting':
      return {
        text: invoice.course.some(
          (entry) => entry.fact === 'prestatie_verklaard' || entry.with_performance,
        )
          ? 'Wacht op akkoord'
          : 'Wacht op prestatieverklaring',
        color: 'neutral',
      };
    case 'approved':
      return { text: 'Goedgekeurd', color: 'success' };
    case 'rejected':
      return { text: 'Afgekeurd', color: 'critical' };
    case 'paid':
      return { text: 'Betaald', color: 'success' };
    case 'withdrawn':
      return { text: 'Ingetrokken', color: 'neutral' };
    case 'replaced':
      return { text: 'Vervangen', color: 'neutral' };
  }
}

/** The stand in a sentence, with who is to act when the server names them. */
export function invoiceStand(
  invoice: Pick<PurchaseInvoice, 'status' | 'course' | 'approver_name' | 'paid_on'>,
): string {
  const { text } = invoiceState(invoice);
  if (text === 'Wacht op akkoord' && invoice.approver_name) {
    return `Wacht op akkoord van ${invoice.approver_name}`;
  }
  if (invoice.status === 'paid' && invoice.paid_on) {
    return `Betaald op ${formatDate(invoice.paid_on)}`;
  }
  return text;
}

/** Whether the invoice is still on its way: then whether it fits the budget matters. */
export function isOpenInvoice(invoice: Pick<PurchaseInvoice, 'status'>): boolean {
  return invoice.status === 'awaiting' || invoice.status === 'rejected';
}

export function fitsText(fits: boolean): string {
  return fits ? 'Past bij de begroting' : 'Past niet bij de begroting';
}

export const OBLIGATION_LABELS: Record<ObligationKind, string> = {
  ict: 'ICT',
  overig: 'Overig',
};

/** What happens after a rejection, as the choices of the form. */
export const FOLLOW_UP_LABELS: Record<FollowUp, string> = {
  administratie: 'Een taak voor de administratie',
  colleague: 'Een taak voor een collega',
  self: 'Ik neem contact op met de leverancier',
};

const COURSE_WORDS: Record<string, string> = {
  inkoopfactuur_opgevoerd: 'Opgevoerd',
  prestatie_verklaard: 'Prestatie verklaard',
  inkoopfactuur_goedgekeurd: 'Akkoord gegeven',
  inkoopfactuur_afgekeurd: 'Afgekeurd',
  afkeuring_overruled: 'Afkeuring overruled',
  akkoord_gevraagd: 'Akkoord gevraagd',
  inkoopfactuur_vervangen: 'Vervangen door een gecorrigeerde factuur',
  inkoopfactuur_betaald: 'Betaald gezet',
  inkoopfactuur_ingetrokken: 'Ingetrokken',
  afkeuring_teruggenomen: 'Afkeuring teruggenomen',
};

/** An approval or overrule that also declared the performance: one act, named as both. */
const WITH_PERFORMANCE_WORDS: Record<string, string> = {
  inkoopfactuur_goedgekeurd: 'Prestatie verklaard en akkoord gegeven',
  afkeuring_overruled: 'Afkeuring overruled en prestatie verklaard',
};

/** One step of the course: what was done, by whom, and for whom a substitute stood in. */
export function courseText(entry: CourseEntry): string {
  const word =
    (entry.with_performance ? WITH_PERFORMANCE_WORDS[entry.fact] : undefined) ??
    COURSE_WORDS[entry.fact] ??
    'Vastgelegd';
  return [
    entry.by_name ? `${word} door ${entry.by_name}` : word,
    entry.substitutes_for_name ? `als vervanger van ${entry.substitutes_for_name}` : null,
  ]
    .filter(Boolean)
    .join(', ');
}

export function attachmentCount(count: number): string {
  return count === 1 ? '1 bijlage' : `${count} bijlagen`;
}

/**
 * What asks for attention on a cost item, most pressing first: money nobody
 * pays for, an overrun, and a received invoice without its document.
 */
export function attentionPoints(item: CostItem): string[] {
  if (!isCounted(item)) return [];
  const points: string[] = [];
  if (item.uncovered_cents === null) points.push('Dekking boven 100%');
  else if (item.uncovered_cents > 0) points.push(`${formatEuro(item.uncovered_cents)} ongedekt`);
  if (item.variance_cents < 0) points.push('Overschrijding');
  const missing = item.invoice_lines.filter(lacksDocument).length;
  if (missing === 1) points.push('1 factuur zonder bijlage');
  else if (missing > 1) points.push(`${missing} facturen zonder bijlage`);
  return points;
}

/** "80% gedekt", or what to say when the shares do not add up. */
export function coverageText(item: CostItem): string {
  return item.uncovered_pct === null
    ? `${formatPercent(item.pct_total)} vastgelegd`
    : `${formatPercent(item.pct_total)} gedekt`;
}

/**
 * Who can change a cost item, for a reader who cannot. An item no budget
 * covers is managed by whoever made it and the beheerder; otherwise by the
 * managers of the assignments that cover it.
 */
export function whoCanEdit(item: CostItem): string {
  const covered = item.coverages.length > 0 || Number(item.hidden_coverage_pct) > 0;
  return covered
    ? 'Je kunt deze kostenpost bekijken. Wijzigen kan een manager van een opdracht die de kostenpost dekt, of de beheerder.'
    : 'Je kunt deze kostenpost bekijken. Wijzigen kan de beheerder, of wie de kostenpost heeft aangemaakt.';
}

/** The action that adds a share: the first one, or what is left after the others. */
export function addCoverageText(item: CostItem): string {
  const covered = item.coverages.length > 0 || Number(item.hidden_coverage_pct) > 0;
  return covered ? 'Verdeel het restant' : 'Leg dekking vast';
}

/** The step of the ramp for the nth covering budget line; past four they share the last. */
export function coverageStep(index: number): string {
  return String(Math.min(index, 3) + 1);
}

/** "20.00" as someone types it: "20"; "12.50" as "12,5". */
export function pctToInput(pct: string | null | undefined): string {
  if (!pct) return '';
  return pct
    .replace(/(\.\d*?)0+$/, '$1')
    .replace(/\.$/, '')
    .replace('.', ',');
}

/** A cost item whose amounts are known: one of this organisation, or a reference read just now. */
export type CountedItem = CostItem & {
  budgeted_cents: number;
  forecast_cents: number;
  actual_cents: number;
  estimate_cents: number;
  variance_cents: number;
};

export function isCounted(item: CostItem): item is CountedItem {
  return (
    item.budgeted_cents !== null &&
    item.forecast_cents !== null &&
    item.actual_cents !== null &&
    item.estimate_cents !== null &&
    item.variance_cents !== null
  );
}

/** "A", "A en B", "A, B en C". */
function nameList(names: readonly string[]): string {
  return names.length > 1 ? `${names.slice(0, -1).join(', ')} en ${names.at(-1)}` : (names[0] ?? '');
}

const executorOrFallback = (name: string | null | undefined) => name || 'de uitvoerder';

/**
 * Where a cost item another organisation keeps stands, in the same words on
 * every screen.
 */
export function referenceStateText(state: ReferenceState, executor: string | null | undefined): string {
  const name = executorOrFallback(executor);
  switch (state) {
    case 'waiting':
      return `Wacht op ${name}`;
    case 'refused':
      return `Geweigerd door ${name}`;
    case 'undelivered':
      return `Niet aangekomen bij ${name}`;
    case 'unreachable':
      return `Niet op te halen bij ${name}`;
    case 'found':
      return `Uitgevoerd door ${name}`;
  }
}

/** What became of a requested change the executor has not applied. */
export function changeStateText(state: ChangeState, executor: string | null | undefined): string {
  const name = executorOrFallback(executor);
  switch (state) {
    case 'waiting':
      return `Wijziging gevraagd, wacht op ${name}`;
    case 'refused':
      return `Wijziging geweigerd door ${name}`;
    case 'undelivered':
      return `Wijziging niet aangekomen bij ${name}`;
  }
}

export function requestedByText(name: string): string {
  return `Gevraagd door ${name}`;
}

/** A total that misses cost items that could not be read at another organisation. */
export function incompleteText(names: readonly string[]): string {
  return `Onvolledig: niet alles is op te halen bij ${nameList(names)}`;
}

/** The fields of the form that records a purchase invoice, as typed. */
export interface RecordFields {
  supplier: string;
  number: string;
  date: string;
  amount: string;
  kind: ObligationKind | '';
  files: File[];
}

/** What is missing from the form that records an invoice; null when it can be sent. */
export function recordProblem(form: RecordFields): string | null {
  const unfilled = [
    form.supplier.trim() ? null : 'de leverancier',
    form.number.trim() ? null : 'het factuurnummer',
    form.date ? null : 'de factuurdatum',
    (eurosToCents(form.amount) ?? 0) > 0 ? null : 'een bedrag in euro boven nul',
  ].filter((part) => part !== null);
  const sentences = [
    unfilled.length > 0 ? `Vul ${nameList(unfilled)} in.` : null,
    form.kind ? null : 'Kies de soort.',
    form.files.length > 0 ? null : 'Voeg de factuur zelf toe.',
  ].filter(Boolean);
  return sentences.length > 0 ? sentences.join(' ') : null;
}
