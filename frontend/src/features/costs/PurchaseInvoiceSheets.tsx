import { useId, useRef, useState, type ReactNode } from 'react';
import { createPortal } from 'react-dom';
import { useQuery, useQueryClient } from '@tanstack/react-query';
import { errorMessage } from '@/api/client';
import { orUndef, useNlddEvent } from '@/components/nldd/events';
import { formatDateTime } from '@/features/quotes/format';
import { fetchPeople, peopleKey } from '@/features/team/api';
import { Button, DateField, FileField, SelectField, TextField } from '@/features/team/ui/controls';
import { eurosToCents } from '@/features/team/ui/money';
import { formatDate, formatEuroExact } from '@/lib/format';
import { todayIso } from '@/lib/today';
import { MultiLineField } from '@/ui/fields';
import { DocumentLink } from '@/ui/Icon';
import { ErrorNotice, Facts, FormSheet, SectionHeading, Stack } from '@/ui/layout';
import {
  ATTACHMENT_ACCEPT,
  ATTACHMENT_HELP,
  approvePurchaseInvoice,
  declarePerformance,
  formatBytes,
  markPurchaseInvoicePaid,
  overruleRejection,
  purchaseInvoiceDocumentUrl,
  recordPurchaseInvoice,
  rejectPurchaseInvoice,
  replacePurchaseInvoice,
  requestApproval,
  retractRejection,
  withdrawPurchaseInvoice,
  type FollowUp,
  type ObligationKind,
  type PurchaseInvoice,
} from './api';
import {
  FOLLOW_UP_LABELS,
  OBLIGATION_LABELS,
  courseText,
  fitsText,
  invoiceStand,
  isOpenInvoice,
} from './costText';

if (import.meta.env.MODE !== 'test') void import('./register');

function useRefreshCosts() {
  const queryClient = useQueryClient();
  return () => queryClient.invalidateQueries({ queryKey: ['costs'] });
}

/** What the invoice is called: by its number. */
const invoiceName = (invoice: Pick<PurchaseInvoice, 'invoice_number'>) =>
  `Factuur ${invoice.invoice_number}`;
const inSentence = (invoice: Pick<PurchaseInvoice, 'invoice_number'>) =>
  `factuur ${invoice.invoice_number}`;

/** Opening the sheet to record a new invoice, or the one that replaces a rejected invoice. */
export interface RecordTarget {
  replaces: PurchaseInvoice | null;
}

interface RecordFields {
  supplier: string;
  number: string;
  date: string;
  amount: string;
  kind: ObligationKind | '';
  files: File[];
}

const recordFields = (replaces: PurchaseInvoice | null): RecordFields => ({
  supplier: replaces?.supplier ?? '',
  number: '',
  date: '',
  amount: '',
  kind: replaces?.obligation_kind ?? '',
  files: [],
});

/** "A", "A en B", "A, B en C". */
const listed = (parts: readonly string[]) =>
  parts.length > 1 ? `${parts.slice(0, -1).join(', ')} en ${parts.at(-1)}` : (parts[0] ?? '');

/** What is missing from the form; null when it can be sent. */
function recordProblem(form: RecordFields): string | null {
  const unfilled = [
    form.supplier.trim() ? null : 'de leverancier',
    form.number.trim() ? null : 'het factuurnummer',
    form.date ? null : 'de factuurdatum',
    (eurosToCents(form.amount) ?? 0) > 0 ? null : 'een bedrag in euro boven nul',
  ].filter((part) => part !== null);
  const sentences = [
    unfilled.length > 0 ? `Vul ${listed(unfilled)} in.` : null,
    form.kind ? null : 'Kies de soort.',
    form.files.length > 0 ? null : 'Voeg de factuur zelf toe.',
  ].filter(Boolean);
  return sentences.length > 0 ? sentences.join(' ') : null;
}

interface RecordSheetProps {
  costItemId: string;
  target: RecordTarget | null;
  onClose: () => void;
  /** The invoice that was recorded, so the page can open it. */
  onRecorded: (invoice: PurchaseInvoice) => void;
}

/** "Factuur opvoeren": the invoice with its document, in one step. */
export function RecordSheet({ costItemId, target, onClose, onRecorded }: RecordSheetProps) {
  const refresh = useRefreshCosts();
  const [previous, setPrevious] = useState<RecordTarget | null>(null);
  const [shown, setShown] = useState<RecordTarget | null>(null);
  const [form, setForm] = useState<RecordFields>(() => recordFields(null));
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  if (target !== previous) {
    setPrevious(target);
    if (target !== null) {
      setShown(target);
      setForm(recordFields(target.replaces));
      setError(null);
      setBusy(false);
    }
  }
  const patch = (change: Partial<RecordFields>) => setForm((old) => ({ ...old, ...change }));
  const replaces = shown?.replaces ?? null;

  async function submit() {
    const problem = recordProblem(form);
    const cents = eurosToCents(form.amount);
    const file = form.files[0];
    if (problem || !cents || !form.kind || !file) {
      setError(problem);
      return;
    }
    setBusy(true);
    try {
      const input = {
        supplier: form.supplier.trim(),
        invoice_number: form.number.trim(),
        invoice_date: form.date,
        amount_cents: cents,
        obligation_kind: form.kind,
        file,
      };
      const saved = replaces
        ? await replacePurchaseInvoice(replaces, input)
        : await recordPurchaseInvoice(costItemId, input);
      await refresh();
      onClose();
      onRecorded(saved);
    } catch (caught) {
      setError(errorMessage(caught));
    } finally {
      setBusy(false);
    }
  }

  return (
    <FormSheet
      open={target !== null}
      title={replaces ? `Vervang ${inSentence(replaces)}` : 'Factuur opvoeren'}
      submitText={replaces ? 'Voer gecorrigeerde factuur op' : 'Voer factuur op'}
      onSubmit={() => void submit()}
      onClose={onClose}
      busy={busy}
      error={error}
    >
      <TextField
        label="Leverancier"
        value={form.supplier}
        onChange={(supplier) => patch({ supplier })}
        required
      />
      <TextField
        label="Factuurnummer"
        value={form.number}
        onChange={(number) => patch({ number })}
        required
      />
      <DateField
        label="Factuurdatum"
        value={form.date}
        onChange={(date) => patch({ date })}
        required
      />
      <TextField
        label="Bedrag"
        supportingLabel="In euro, inclusief btw"
        value={form.amount}
        onChange={(amount) => patch({ amount })}
        keyboard="decimal"
        required
      />
      <SelectField
        label="Soort"
        value={form.kind}
        onChange={(kind) => patch({ kind: kind === 'ict' || kind === 'overig' ? kind : '' })}
        emptyLabel="Kies een soort"
        options={[
          { value: 'ict', label: OBLIGATION_LABELS.ict },
          { value: 'overig', label: OBLIGATION_LABELS.overig },
        ]}
      />
      {/* Keyed on the opening, so the picker is empty for the next invoice. */}
      <FileField
        key={shown ? (shown.replaces?.id ?? 'new') : 'closed'}
        label="De factuur zelf"
        supportingLabel={ATTACHMENT_HELP}
        accept={ATTACHMENT_ACCEPT}
        onChange={(files) => patch({ files })}
      />
    </FormSheet>
  );
}

/** A sheet to read in, with the steps the reader may take; no form of its own. */
function ReadSheet({
  open,
  title,
  onClose,
  children,
}: {
  open: boolean;
  title: string;
  onClose: () => void;
  children: ReactNode;
}) {
  const sheetRef = useRef<HTMLElement>(null);
  const barRef = useRef<HTMLElement>(null);
  const titleId = useId();
  // The sheet says it closed once its animation ends, also when this page
  // closed it to open a step's form: only a close while open is the reader's.
  useNlddEvent(sheetRef, 'close', open ? onClose : undefined);
  useNlddEvent(barRef, 'dismiss', onClose);
  return createPortal(
    <nldd-sheet
      ref={sheetRef}
      open={orUndef(open)}
      placement="right"
      width="480px"
      accessible-label={title}
    >
      <nldd-page sticky-header>
        <nldd-top-title-bar
          ref={barRef}
          slot="header"
          text={title}
          dismiss-text="Sluit"
          collapse-anchor={titleId}
        />
        <nldd-simple-section>
          <nldd-title id={titleId} slot="header" size="display-2" text={title} heading-level={1} />
          <nldd-container gap="24">{children}</nldd-container>
        </nldd-simple-section>
      </nldd-page>
    </nldd-sheet>,
    document.body,
  );
}

/** A step that asks something first, in a form of its own. */
type FormStep = 'declare' | 'approve' | 'reject' | 'overrule' | 'withdraw' | 'pay';

interface StepButton {
  text: string;
  run: () => void;
  /** Takes the invoice on towards payment: only such a step is the next one. */
  forward?: boolean;
}

interface StepFields {
  reason: string;
  followUp: FollowUp | '';
  person: string;
  argument: string;
  paidOn: string;
}

const NO_FIELDS: StepFields = { reason: '', followUp: '', person: '', argument: '', paidOn: '' };

interface InvoicePanelProps {
  /** Null while closed; the panel keeps showing the last invoice as it slides out. */
  invoice: PurchaseInvoice | null;
  onClose: () => void;
  /** Opens the form for the corrected invoice that replaces this one. */
  onReplace: (invoice: PurchaseInvoice) => void;
}

/**
 * One purchase invoice: its facts, its document and its course, and the steps
 * the server allows this reader. A step that needs a reason, an argument or a
 * date opens its own form; back from it, the panel shows the invoice again.
 */
export function InvoicePanel({ invoice, onClose, onReplace }: InvoicePanelProps) {
  const refresh = useRefreshCosts();
  const [last, setLast] = useState<PurchaseInvoice | null>(invoice);
  const [step, setStep] = useState<FormStep | null>(null);
  const [fields, setFields] = useState<StepFields>(NO_FIELDS);
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  if (invoice !== null && invoice !== last) {
    if (invoice.id !== last?.id) {
      setStep(null);
      setError(null);
    }
    setLast(invoice);
  }
  const shown = invoice ?? last;
  const day = todayIso();
  const people = useQuery({
    queryKey: peopleKey(day, false),
    queryFn: () => fetchPeople(day, false),
    enabled: step === 'reject' && fields.followUp === 'colleague',
    retry: false,
  });
  const patch = (change: Partial<StepFields>) => setFields((old) => ({ ...old, ...change }));

  async function act(run: (invoice: PurchaseInvoice) => Promise<unknown>) {
    if (!shown) return;
    setBusy(true);
    setError(null);
    try {
      await run(shown);
      setStep(null);
    } catch (caught) {
      setError(errorMessage(caught));
    } finally {
      // Also after a refusal: a colleague may have taken a step in between.
      await refresh();
      setBusy(false);
    }
  }

  const open = (next: FormStep) => {
    setFields({ ...NO_FIELDS, paidOn: day });
    setError(null);
    setStep(next);
  };

  function submit() {
    if (!step) return;
    const reason = fields.reason.trim();
    const argument = fields.argument.trim();
    switch (step) {
      case 'declare':
        return void act(declarePerformance);
      case 'approve':
        return void act(approvePurchaseInvoice);
      case 'reject': {
        if (!reason) return setError('Geef een reden.');
        if (!fields.followUp) return setError('Kies wat er nu moet gebeuren.');
        if (fields.followUp === 'colleague' && !fields.person) {
          return setError('Kies de collega die de taak krijgt.');
        }
        const followUp = fields.followUp;
        return void act((target) =>
          rejectPurchaseInvoice(target, {
            reason,
            follow_up: followUp,
            follow_up_person_id: followUp === 'colleague' ? fields.person : null,
          }),
        );
      }
      case 'overrule':
        if (!argument) return setError('Geef een argumentatie.');
        return void act((target) => overruleRejection(target, argument));
      case 'withdraw':
        if (!reason) return setError('Geef een reden.');
        return void act((target) => withdrawPurchaseInvoice(target, reason));
      case 'pay':
        if (!fields.paidOn) return setError('Vul de betaaldatum in.');
        return void act((target) => markPurchaseInvoicePaid(target, fields.paidOn));
    }
  }

  if (!shown) return null;
  const name = invoiceName(shown);
  const named = inSentence(shown);
  const amount = formatEuroExact(shown.amount_cents);

  // The steps in the order of the flow; the first forward one is the next step.
  const steps: StepButton[] = [
    ...(shown.may_declare_performance
      ? [{ text: 'Verklaar prestatie', run: () => open('declare'), forward: true }]
      : []),
    ...(shown.may_approve
      ? [{ text: 'Geef akkoord', run: () => open('approve'), forward: true }]
      : []),
    ...(shown.may_overrule
      ? [{ text: 'Overrule de afkeuring', run: () => open('overrule'), forward: true }]
      : []),
    ...(shown.may_pay ? [{ text: 'Zet op betaald', run: () => open('pay'), forward: true }] : []),
    ...(shown.may_replace
      ? [{ text: 'Vervang factuur', run: () => onReplace(shown), forward: true }]
      : []),
    ...(shown.may_request_approval
      ? [{ text: 'Vraag akkoord', run: () => void act(requestApproval), forward: true }]
      : []),
    ...(shown.may_reject ? [{ text: 'Keur af', run: () => open('reject') }] : []),
    ...(shown.may_retract_rejection
      ? [{ text: 'Neem afkeuring terug', run: () => void act(retractRejection) }]
      : []),
    ...(shown.may_withdraw ? [{ text: 'Trek factuur in', run: () => open('withdraw') }] : []),
  ];

  const formOpen = invoice !== null && step !== null;
  const forms: Record<FormStep, { title: string; submit: string; body: ReactNode }> = {
    declare: {
      title: 'Prestatie verklaren',
      submit: 'Verklaar prestatie',
      body: (
        <nldd-text>
          <p>
            Je verklaart dat {shown.supplier} heeft geleverd wat {named} vraagt, {amount}.
          </p>
        </nldd-text>
      ),
    },
    approve: {
      title: 'Akkoord geven',
      submit: 'Geef akkoord',
      body: (
        <nldd-text>
          <p>
            Je geeft akkoord op {named} van {shown.supplier}, {amount}.
          </p>
        </nldd-text>
      ),
    },
    reject: {
      title: 'Factuur afkeuren',
      submit: 'Keur af',
      body: (
        <>
          <MultiLineField
            label="Reden"
            value={fields.reason}
            onChange={(reason) => patch({ reason })}
            required
          />
          <SelectField
            label="Wat moet er nu gebeuren"
            value={fields.followUp}
            onChange={(value) =>
              patch({
                followUp:
                  value === 'administratie' || value === 'colleague' || value === 'self'
                    ? value
                    : '',
              })
            }
            emptyLabel="Kies een vervolg"
            options={(['administratie', 'colleague', 'self'] as const).map((value) => ({
              value,
              label: FOLLOW_UP_LABELS[value],
            }))}
          />
          {fields.followUp === 'colleague' && (
            <SelectField
              label="Collega"
              value={fields.person}
              onChange={(person) => patch({ person })}
              emptyLabel="Kies een collega"
              options={(people.data?.items ?? []).map((person) => ({
                value: person.id,
                label: person.name,
              }))}
            />
          )}
        </>
      ),
    },
    overrule: {
      title: 'Afkeuring overrulen',
      submit: 'Overrule de afkeuring',
      body: (
        <MultiLineField
          label="Argumentatie"
          hint="Staat in het verloop van de factuur; wie afkeurde krijgt er bericht van"
          value={fields.argument}
          onChange={(argument) => patch({ argument })}
          required
        />
      ),
    },
    withdraw: {
      title: 'Factuur intrekken',
      submit: 'Trek factuur in',
      body: (
        <MultiLineField
          label="Reden"
          hint="Bijvoorbeeld een creditnota of een dubbele factuur"
          value={fields.reason}
          onChange={(reason) => patch({ reason })}
          required
        />
      ),
    },
    pay: {
      title: 'Betaald zetten',
      submit: 'Zet op betaald',
      body: (
        <DateField
          label="Betaald op"
          value={fields.paidOn}
          onChange={(paidOn) => patch({ paidOn })}
          required
        />
      ),
    },
  };
  const form = step ? forms[step] : null;

  return (
    <>
      <ReadSheet open={invoice !== null && step === null} title={name} onClose={onClose}>
        {error && !formOpen ? <ErrorNotice message={error} /> : null}
        {isOpenInvoice(shown) && shown.approver_reason ? (
          <nldd-banner variant="warning" size="sm" text={shown.approver_reason} />
        ) : null}
        <Facts
          label={`Gegevens van ${named}`}
          labelWidth="160px"
          omitEmpty
          facts={[
            { label: 'Stand', value: invoiceStand(shown) },
            { label: 'Leverancier', value: shown.supplier },
            { label: 'Factuurdatum', value: formatDate(shown.invoice_date) },
            { label: 'Bedrag', value: amount },
            {
              label: 'Begroting',
              value: isOpenInvoice(shown) ? fitsText(shown.fits_budget) : '',
            },
            { label: 'Soort', value: OBLIGATION_LABELS[shown.obligation_kind] },
            {
              label: 'Goedkeurder',
              value: isOpenInvoice(shown) ? (shown.approver_name ?? '') : '',
            },
          ]}
        />
        {shown.document ? (
          <DocumentLink
            kind="download"
            href={purchaseInvoiceDocumentUrl(shown)}
            text={shown.document.filename}
            accessibleLabel={`Download ${shown.document.filename}, ${formatBytes(shown.document.size_bytes)}`}
          />
        ) : null}
        {steps.length > 0 ? (
          <nldd-button-group>
            {steps.map((entry, index) => (
              <Button
                key={entry.text}
                text={entry.text}
                appearance={index === 0 && entry.forward ? 'primary' : 'secondary'}
                disabled={busy}
                onClick={entry.run}
              />
            ))}
          </nldd-button-group>
        ) : null}
        <Stack gap="related">
          <SectionHeading text="Verloop" size="display-5" />
          <nldd-list accessible-label={`Verloop van ${named}`}>
            {shown.course.map((entry, index) => (
              <nldd-list-item key={`${entry.fact}-${index}`}>
                <nldd-text-cell
                  text={courseText(entry)}
                  supporting-text={[
                    formatDateTime(entry.on),
                    entry.reason ? `Reden: ${entry.reason}` : null,
                    entry.argument ? `Argumentatie: ${entry.argument}` : null,
                  ]
                    .filter(Boolean)
                    .join(' · ')}
                />
              </nldd-list-item>
            ))}
          </nldd-list>
        </Stack>
      </ReadSheet>
      <FormSheet
        open={formOpen}
        title={form?.title ?? ''}
        submitText={form?.submit ?? null}
        onSubmit={submit}
        onClose={() => {
          setStep(null);
          setError(null);
        }}
        busy={busy}
        error={formOpen ? error : null}
      >
        {form?.body ?? null}
      </FormSheet>
    </>
  );
}
