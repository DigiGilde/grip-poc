import { useState } from 'react';
import { useQuery } from '@tanstack/react-query';
import { useSearchParams } from 'react-router-dom';
import { useAuth } from '@/auth/context';
import { parseEuroToCents } from '@/features/assignments/money';
import { DateInput, SelectInput, TextInput } from '@/features/assignments/ui';
import {
  fetchFunctionTitles,
  fetchPeople,
  functionTitlesKey,
  peopleKey,
} from '@/features/team/api';
import { Button, CheckboxField } from '@/features/team/ui/controls';
import { useSave } from '@/features/team/useSave';
import { formatDate, formatPeriod } from '@/lib/format';
import { todayIso } from '@/lib/today';
import { MultiLineField } from '@/ui/fields';
import { FormSheet, Section, Stack } from '@/ui/layout';
import { ROW_ACTIONS_COLUMN, RowActions, RowActionsHeader, type RowAction } from '@/ui/RowActions';
import {
  approveSubMandate,
  cannotCalculate,
  fetchPersonMandate,
  grantSubMandate,
  functionText,
  maximumText,
  personMandateKey,
  refuseSubMandate,
  requestedApproval,
  requestedGrantPeriod,
  withdrawSubMandate,
  withoutApproval,
  withoutGrantPeriod,
  type PersonMandate,
  type PersonMandateLink,
  type SubMandateOutsideChain,
} from './api';
import { ChainTable } from './ChainTable';
import { CANNOT_CALCULATE } from './TrialSection';

/** A sub-mandate to withdraw, as the sheet names it. */
interface Withdrawal {
  id: string;
  sentence: string;
  /** The first day it can be withdrawn on: today, or the day it goes in. */
  earliest: string;
}

/** A temporary sub-mandate that waits on the reader's approval, as the sheets name it. */
interface Pending {
  id: string;
  sentence: string;
}

type Open = null | 'grant' | { withdraw: Withdrawal } | { approve: Pending } | { refuse: Pending };

/** The function in which a person holds mandate: the last link of each of their chains. */
function functionsHeld(mandate: PersonMandate | undefined, personId: string): string[] {
  const held = (mandate?.chains ?? [])
    .map((chain) => chain.links[chain.links.length - 1])
    .filter((link) => link?.person_id === personId)
    .map((link) => link?.function_title ?? '');
  return [...new Set(held)];
}

/**
 * The chains of mandate of a person, from the decree down to them, and giving
 * and withdrawing a sub-mandate where the server says the reader may. Drawn
 * only for a reader who sees a chain or may give one.
 */
export function PersonMandateSection({ personId, name }: { personId: string; name: string }) {
  const query = useQuery({
    queryKey: personMandateKey(personId),
    queryFn: () => fetchPersonMandate(personId),
    retry: false,
  });
  const [open, setOpen] = useState<Open>(null);
  const [searchParams, setSearchParams] = useSearchParams();
  const requested = requestedGrantPeriod(searchParams);
  const asked = requestedApproval(searchParams);
  const close = () => {
    setOpen(null);
    let next = searchParams;
    if (requested) next = withoutGrantPeriod(next);
    if (asked) next = withoutApproval(next);
    if (next !== searchParams) setSearchParams(next, { replace: true });
  };
  const today = todayIso();
  const grant = useGrantForm(today, close);
  const withdraw = useWithdrawForm(today, close);
  const decide = useDecisionForm(close);
  // A sub-mandate in the address, from the task, opens its approval once.
  const askedItem = query.data?.outside_chains.find(
    (item) => item.sub_mandate_id === asked && item.may_approve,
  );
  const [approvalFor, setApprovalFor] = useState<string | null>(null);
  const approvalKey = askedItem ? `${personId}/${askedItem.sub_mandate_id}` : null;
  if (approvalKey !== approvalFor) {
    setApprovalFor(approvalKey);
    if (askedItem) {
      decide.reset();
      setOpen({ approve: pendingOf(askedItem, name) });
    }
  }
  // A period in the address opens the grant sheet once, filled in with it.
  const requestKey =
    requested && query.data?.may_grant ? `${personId}/${requested.from}/${requested.until}` : null;
  const [openedFor, setOpenedFor] = useState<string | null>(null);
  if (requestKey !== openedFor) {
    setOpenedFor(requestKey);
    if (requested && requestKey) {
      grant.reset(requested);
      setOpen('grant');
    }
  }

  if (query.isError && cannotCalculate(query.error)) {
    return (
      <Section title="Mandaat">
        <nldd-banner variant="warning" size="sm" text={CANNOT_CALCULATE} />
      </Section>
    );
  }
  const data = query.data;
  if (!data || (data.chains.length === 0 && data.outside_chains.length === 0 && !data.may_grant)) {
    return null;
  }
  const several = data.chains.length > 1;
  const withdrawAction = (withdrawal: Withdrawal): RowAction[] => [
    {
      text: 'Trek in',
      destructive: true,
      withdraws: true,
      onSelect: () => {
        withdraw.reset(withdrawal.earliest);
        setOpen({ withdraw: withdrawal });
      },
    },
  ];
  const actions = (link: PersonMandateLink) =>
    link.may_withdraw && link.sub_mandate_id
      ? withdrawAction({
          id: link.sub_mandate_id,
          sentence: `Het ondermandaat van ${link.person_name} als ${link.function_title}, sinds ${formatDate(link.since)}, telt vanaf deze datum niet meer.`,
          earliest: today,
        })
      : [];
  const decisionActions = (item: SubMandateOutsideChain): RowAction[] => {
    if (!item.may_approve) return [];
    const pending = pendingOf(item, name);
    return [
      {
        text: 'Keur goed',
        onSelect: () => {
          decide.reset();
          setOpen({ approve: pending });
        },
      },
      {
        text: 'Weiger',
        onSelect: () => {
          decide.reset();
          setOpen({ refuse: pending });
        },
      },
    ];
  };
  const outsideActions = (item: SubMandateOutsideChain) => [
    ...decisionActions(item),
    ...(item.may_withdraw
      ? withdrawAction({
          id: item.sub_mandate_id,
          sentence: `Het ondermandaat van ${name} als ${item.receiver_function}, van ${item.giver_name} vanaf ${formatDate(item.effective_from)}, telt vanaf deze datum niet meer.`,
          earliest: item.effective_from > today ? item.effective_from : today,
        })
      : []),
  ];
  return (
    <>
      <Section title="Mandaat">
        {data.chains.map((chain, index) => {
          const last = chain.links[chain.links.length - 1];
          const table = (
            <ChainTable
              key={index}
              label={several ? `Keten ${index + 1} van ${name}` : `Keten van ${name}`}
              links={chain.links}
              since
              actions={actions}
            />
          );
          return several ? (
            <Stack key={index} gap="related">
              <nldd-title
                size="display-5"
                heading-level={3}
                text={`Als ${last ? last.function_title : ''}`}
              />
              {table}
            </Stack>
          ) : (
            table
          );
        })}
        {data.outside_chains.length > 0 ? (
          <OutsideChainsTable name={name} items={data.outside_chains} actions={outsideActions} />
        ) : null}
        {data.may_grant ? (
          <nldd-container layout="row" gap="16" vertical-alignment="center">
            <Button
              size="sm"
              text="Ondermandaat geven"
              onClick={() => {
                grant.reset();
                setOpen('grant');
              }}
            />
          </nldd-container>
        ) : null}
      </Section>
      {data.may_grant ? (
        <GrantSheet
          personId={personId}
          name={name}
          open={open === 'grant'}
          chooseGiver={data.may_choose_giver}
          form={grant}
          onClose={close}
        />
      ) : null}
      <WithdrawSheet
        withdrawal={open !== null && open !== 'grant' && 'withdraw' in open ? open.withdraw : null}
        form={withdraw}
        onClose={close}
      />
      <ApproveSheet
        pending={open !== null && open !== 'grant' && 'approve' in open ? open.approve : null}
        form={decide}
        onClose={close}
      />
      <RefuseSheet
        pending={open !== null && open !== 'grant' && 'refuse' in open ? open.refuse : null}
        form={decide}
        onClose={close}
      />
    </>
  );
}

/** What the approval sheets say of a temporary sub-mandate. */
function pendingOf(item: SubMandateOutsideChain, name: string): Pending {
  const period = item.effective_until
    ? formatPeriod(item.effective_from, item.effective_until)
    : `vanaf ${formatDate(item.effective_from)}`;
  const amount =
    item.maximum_cents === null ? 'zoveel als de gever mag' : maximumText(item.maximum_cents);
  return {
    id: item.sub_mandate_id,
    sentence: `${item.giver_name} gaf ${name} een tijdelijk ondermandaat als ${item.receiver_function}, ${period}, tot ${amount}.`,
  };
}

function useGrantForm(today: string, onDone: () => void) {
  const { state } = useAuth();
  const self = state.status === 'authenticated' ? state.person.id : '';
  const selfName = state.status === 'authenticated' ? state.person.name : '';
  const save = useSave(onDone);
  const [giverId, setGiverId] = useState(self);
  // Null until typed: the field then shows what the server says the person holds.
  const [giverFunction, setGiverFunction] = useState<string | null>(null);
  const [receiverFunction, setReceiverFunction] = useState<string | null>(null);
  const [amount, setAmount] = useState('');
  const [mayPassOn, setMayPassOn] = useState(false);
  const [from, setFrom] = useState(today);
  const [until, setUntil] = useState('');
  const [reference, setReference] = useState('');
  const [withConsent, setWithConsent] = useState(false);
  const [consentFunction, setConsentFunction] = useState('');
  const [consentOn, setConsentOn] = useState('');
  const [consentReference, setConsentReference] = useState('');
  return {
    save,
    self,
    selfName,
    giverId,
    setGiverId: (value: string) => {
      setGiverId(value);
      setGiverFunction(null);
    },
    giverFunction,
    setGiverFunction,
    receiverFunction,
    setReceiverFunction,
    amount,
    setAmount,
    mayPassOn,
    setMayPassOn,
    from,
    setFrom,
    until,
    setUntil,
    reference,
    setReference,
    withConsent,
    setWithConsent,
    consentFunction,
    setConsentFunction,
    consentOn,
    setConsentOn,
    consentReference,
    setConsentReference,
    // The sheet stays mounted while closed, so every opening starts clean.
    reset: (period?: { from: string; until: string }) => {
      setGiverId(self);
      setGiverFunction(null);
      setReceiverFunction(null);
      setAmount('');
      setMayPassOn(false);
      setFrom(period?.from ?? today);
      setUntil(period?.until ?? '');
      setReference('');
      setWithConsent(false);
      setConsentFunction('');
      setConsentOn('');
      setConsentReference('');
      save.setError(null);
    },
  };
}

function useDecisionForm(onDone: () => void) {
  const save = useSave(onDone);
  const [reason, setReason] = useState('');
  return {
    save,
    reason,
    setReason,
    reset: () => {
      setReason('');
      save.setError(null);
    },
  };
}

/**
 * What is missing from the consent. A temporary sub-mandate may name only the
 * function: the approval by the giver's manager then gives the consent.
 */
function consentProblem(form: ReturnType<typeof useGrantForm>): string | null {
  const dated = form.consentOn !== '';
  const referenced = form.consentReference.trim() !== '';
  if (!form.consentFunction.trim()) return 'Vul bij de instemming de functie in.';
  if (dated && referenced) return null;
  if (form.until && !dated && !referenced) return null;
  return form.until
    ? 'Vul bij de instemming de datum en het kenmerk allebei in, of laat ze allebei leeg.'
    : 'Vul bij de instemming de functie, de datum en het kenmerk in.';
}

function useWithdrawForm(today: string, onDone: () => void) {
  const save = useSave(onDone);
  const [on, setOn] = useState(today);
  return {
    save,
    on,
    setOn,
    reset: (from: string) => {
      setOn(from);
      save.setError(null);
    },
  };
}

/** Where a sub-mandate outside a chain stands: its approval first, then its period. */
function standing(item: SubMandateOutsideChain): string {
  if (item.approval === 'refused') {
    return item.refusal_reason ? `Geweigerd: ${item.refusal_reason}` : 'Geweigerd';
  }
  if (item.approval === 'awaiting') return 'Wacht op goedkeuring';
  if (item.reason === 'broken') return 'Keten is verbroken';
  return item.effective_until
    ? `Geldt ${formatPeriod(item.effective_from, item.effective_until)}`
    : `Gaat in op ${formatDate(item.effective_from)}`;
}

/**
 * The person's sub-mandates that no chain runs through today: one that goes
 * in later, one whose chain broke above it, or a temporary one that waits on
 * the approval of the giver's manager or was refused.
 */
function OutsideChainsTable({
  name,
  items,
  actions,
}: {
  name: string;
  items: SubMandateOutsideChain[];
  actions: (item: SubMandateOutsideChain) => RowAction[];
}) {
  const withActions = items.some((item) => actions(item).length > 0);
  const columns = [
    'minmax(160px,1fr)',
    'minmax(160px,1fr)',
    'minmax(120px,1fr)',
    ...(withActions ? [ROW_ACTIONS_COLUMN] : []),
  ].join(' ');
  return (
    <Section level={3} title="Nog niet of niet meer in een keten">
      <nldd-table accessible-label={`Ondermandaten van ${name} buiten een keten`} columns={columns}>
        <nldd-table-row slot="header">
          <nldd-text-cell text="Functie" />
          <nldd-text-cell text="Gever" />
          <nldd-text-cell text="Tot" horizontal-alignment="right" />
          {withActions ? <RowActionsHeader /> : null}
        </nldd-table-row>
        {items.map((item) => (
          <nldd-table-row key={item.sub_mandate_id}>
            <nldd-text-cell
              text={functionText(item.receiver_function)}
              supporting-text={standing(item)}
            />
            <nldd-text-cell
              text={item.giver_name}
              supporting-text={functionText(item.giver_function)}
            />
            <nldd-text-cell
              text={
                item.maximum_cents === null
                  ? 'Zoveel als de gever mag'
                  : maximumText(item.maximum_cents)
              }
              horizontal-alignment="right"
            />
            {withActions ? (
              <RowActions
                name={`het ondermandaat van ${item.giver_name}`}
                actions={actions(item)}
              />
            ) : null}
          </nldd-table-row>
        ))}
      </nldd-table>
    </Section>
  );
}

function GrantSheet({
  personId,
  name,
  open,
  chooseGiver,
  form,
  onClose,
}: {
  personId: string;
  name: string;
  open: boolean;
  /** Only the owner names another giver; anyone else gives as himself. */
  chooseGiver: boolean;
  form: ReturnType<typeof useGrantForm>;
  onClose: () => void;
}) {
  const { save } = form;
  const day = todayIso();
  const people = useQuery({
    queryKey: peopleKey(day, false),
    queryFn: () => fetchPeople(day, false),
    enabled: open && chooseGiver,
    retry: false,
  });
  const giverMandate = useQuery({
    queryKey: personMandateKey(form.giverId),
    queryFn: () => fetchPersonMandate(form.giverId),
    enabled: open && form.giverId !== '',
    retry: false,
  });
  const titles = useQuery({
    queryKey: functionTitlesKey(personId),
    queryFn: () => fetchFunctionTitles(personId),
    enabled: open,
    retry: false,
  });
  const currentTitle =
    titles.data?.items.find(
      (item) => item.start_date <= day && (item.end_date === null || item.end_date >= day),
    )?.title ?? '';
  const giverFunction =
    form.giverFunction ?? functionsHeld(giverMandate.data, form.giverId)[0] ?? '';
  const receiverFunction = form.receiverFunction ?? currentTitle;
  const givers = (people.data?.items ?? []).filter((person) => person.id !== personId);
  const options = givers.map((person) => ({ value: person.id, label: person.name }));
  if (form.self && !givers.some((person) => person.id === form.self)) {
    options.unshift({ value: form.self, label: form.selfName });
  }

  const submit = () => {
    const cents = form.amount.trim() ? parseEuroToCents(form.amount) : null;
    const problem = !form.giverId
      ? 'Kies wie het mandaat geeft.'
      : !giverFunction.trim()
        ? 'Vul de functie van de gever in.'
        : !receiverFunction.trim()
          ? 'Vul de functie van de ontvanger in.'
          : form.amount.trim() && (cents === null || cents <= 0)
            ? 'Vul het bedrag in euro in, bijvoorbeeld 15.000, of laat het leeg.'
            : !form.from
              ? 'Vul de datum in waarop het ondermandaat ingaat.'
              : form.until && form.until < form.from
                ? 'Vul bij Tot en met een dag op of na de ingangsdatum in, of laat het leeg.'
                : !form.reference.trim()
                  ? 'Vul het kenmerk van het besluit in.'
                  : form.withConsent && consentProblem(form)
                    ? consentProblem(form)
                    : null;
    if (problem) {
      save.setError(problem);
      return;
    }
    save.run(() =>
      grantSubMandate(personId, {
        giver_id: form.giverId,
        giver_function: giverFunction,
        receiver_function: receiverFunction,
        maximum_cents: cents,
        may_pass_on: form.mayPassOn,
        effective_from: form.from,
        effective_until: form.until || null,
        decision_reference: form.reference,
        consent: form.withConsent
          ? {
              function: form.consentFunction,
              on: form.consentOn || null,
              reference: form.consentReference.trim() || null,
            }
          : null,
      }),
    );
  };

  return (
    <FormSheet
      open={open}
      title={`Ondermandaat geven aan ${name}`}
      submitText="Geef ondermandaat"
      busy={save.pending}
      error={save.error}
      onClose={onClose}
      onSubmit={submit}
    >
      {chooseGiver ? (
        <SelectInput
          label="Gever"
          value={form.giverId}
          onChange={form.setGiverId}
          placeholder="Kies wie het mandaat geeft"
          options={options}
          required
        />
      ) : null}
      <TextInput
        label="Functie van de gever"
        value={giverFunction}
        onChange={form.setGiverFunction}
        required
      />
      <TextInput
        label="Functie van de ontvanger"
        value={receiverFunction}
        onChange={form.setReceiverFunction}
        required
      />
      <TextInput
        label="Bedrag"
        optional
        hint="In euro; leeg is zoveel als de gever mag"
        keyboard="decimal"
        value={form.amount}
        onChange={form.setAmount}
      />
      <CheckboxField
        label="Mag verder doorgeven"
        checked={form.mayPassOn}
        onChange={form.setMayPassOn}
      />
      <DateInput label="Gaat in op" value={form.from} onChange={form.setFrom} required />
      <DateInput
        label="Tot en met"
        optional
        hint="Leeg is zonder einde"
        value={form.until}
        onChange={form.setUntil}
      />
      <TextInput
        label="Kenmerk van het besluit"
        value={form.reference}
        onChange={form.setReference}
        required
      />
      <CheckboxField
        label="Met instemming"
        checked={form.withConsent}
        onChange={form.setWithConsent}
      />
      {form.withConsent ? (
        <>
          <TextInput
            label="Functie die instemde"
            value={form.consentFunction}
            onChange={form.setConsentFunction}
            required
          />
          <DateInput
            label="Datum van de instemming"
            {...(form.until
              ? {
                  optional: true,
                  hint: 'Leeg bij een tijdelijk ondermandaat: de goedkeuring door de leidinggevende van de gever is dan de instemming',
                }
              : { required: true })}
            value={form.consentOn}
            onChange={form.setConsentOn}
          />
          <TextInput
            label="Kenmerk van de instemming"
            {...(form.until ? { optional: true } : { required: true })}
            value={form.consentReference}
            onChange={form.setConsentReference}
          />
        </>
      ) : null}
    </FormSheet>
  );
}

function WithdrawSheet({
  withdrawal,
  form,
  onClose,
}: {
  withdrawal: Withdrawal | null;
  form: ReturnType<typeof useWithdrawForm>;
  onClose: () => void;
}) {
  const { save, on, setOn } = form;
  // The sheet keeps its last text while it animates out.
  const [shown, setShown] = useState<Withdrawal | null>(withdrawal);
  if (withdrawal && withdrawal !== shown) setShown(withdrawal);
  return (
    <FormSheet
      open={withdrawal !== null}
      title="Ondermandaat intrekken"
      submitText="Trek in"
      busy={save.pending}
      error={save.error}
      onClose={onClose}
      onSubmit={() => {
        if (!shown) return;
        if (!on) {
          save.setError('Vul de datum in vanaf wanneer het ondermandaat niet meer telt.');
          return;
        }
        if (on < todayIso()) {
          save.setError('Een ondermandaat trek je in vanaf vandaag of later.');
          return;
        }
        const id = shown.id;
        save.run(() => withdrawSubMandate(id, on));
      }}
    >
      {shown ? (
        <nldd-text>
          <p>{shown.sentence}</p>
        </nldd-text>
      ) : null}
      <DateInput label="Vanaf" value={on} onChange={setOn} required />
    </FormSheet>
  );
}

function ApproveSheet({
  pending,
  form,
  onClose,
}: {
  pending: Pending | null;
  form: ReturnType<typeof useDecisionForm>;
  onClose: () => void;
}) {
  const { save } = form;
  // The sheet keeps its last text while it animates out.
  const [shown, setShown] = useState<Pending | null>(pending);
  if (pending && pending !== shown) setShown(pending);
  return (
    <FormSheet
      open={pending !== null}
      title="Tijdelijk ondermandaat goedkeuren"
      submitText="Keur goed"
      busy={save.pending}
      error={save.error}
      onClose={onClose}
      onSubmit={() => {
        if (!shown) return;
        const id = shown.id;
        save.run(() => approveSubMandate(id));
      }}
    >
      {shown ? (
        <nldd-text>
          <p>{shown.sentence}</p>
          <p>Na je goedkeuring telt het ondermandaat.</p>
        </nldd-text>
      ) : null}
    </FormSheet>
  );
}

function RefuseSheet({
  pending,
  form,
  onClose,
}: {
  pending: Pending | null;
  form: ReturnType<typeof useDecisionForm>;
  onClose: () => void;
}) {
  const { save, reason, setReason } = form;
  const [shown, setShown] = useState<Pending | null>(pending);
  if (pending && pending !== shown) setShown(pending);
  return (
    <FormSheet
      open={pending !== null}
      title="Tijdelijk ondermandaat weigeren"
      submitText="Weiger"
      busy={save.pending}
      error={save.error}
      onClose={onClose}
      onSubmit={() => {
        if (!shown) return;
        const text = reason.trim();
        if (!text) {
          save.setError('Geef een reden.');
          return;
        }
        const id = shown.id;
        save.run(() => refuseSubMandate(id, text));
      }}
    >
      {shown ? (
        <nldd-text>
          <p>{shown.sentence}</p>
        </nldd-text>
      ) : null}
      <MultiLineField label="Reden" value={reason} onChange={setReason} required />
    </FormSheet>
  );
}
