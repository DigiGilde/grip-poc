import { useState } from 'react';
import { useQuery } from '@tanstack/react-query';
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
import { formatDate } from '@/lib/format';
import { todayIso } from '@/lib/today';
import { FormSheet, Section, Stack } from '@/ui/layout';
import {
  cannotCalculate,
  fetchPersonMandate,
  grantSubMandate,
  personMandateKey,
  withdrawSubMandate,
  type PersonMandate,
  type PersonMandateLink,
} from './api';
import { ChainTable } from './ChainTable';
import { CANNOT_CALCULATE } from './TrialSection';

type Open = null | 'grant' | { withdraw: PersonMandateLink };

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
  const close = () => setOpen(null);
  const today = todayIso();
  const grant = useGrantForm(today, close);
  const withdraw = useWithdrawForm(today, close);

  if (query.isError && cannotCalculate(query.error)) {
    return (
      <Section title="Mandaat">
        <nldd-banner variant="warning" size="sm" text={CANNOT_CALCULATE} />
      </Section>
    );
  }
  const data = query.data;
  if (!data || (data.chains.length === 0 && !data.may_grant)) return null;
  const several = data.chains.length > 1;
  const actions = (link: PersonMandateLink) =>
    link.may_withdraw && link.sub_mandate_id
      ? [
          {
            text: 'Intrekken',
            destructive: true,
            withdraws: true,
            onSelect: () => {
              withdraw.reset();
              setOpen({ withdraw: link });
            },
          },
        ]
      : [];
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
          form={grant}
          onClose={close}
        />
      ) : null}
      <WithdrawSheet
        link={open !== null && open !== 'grant' ? open.withdraw : null}
        form={withdraw}
        onClose={close}
      />
    </>
  );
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
    reset: () => {
      setGiverId(self);
      setGiverFunction(null);
      setReceiverFunction(null);
      setAmount('');
      setMayPassOn(false);
      setFrom(today);
      setReference('');
      setWithConsent(false);
      setConsentFunction('');
      setConsentOn('');
      setConsentReference('');
      save.setError(null);
    },
  };
}

function useWithdrawForm(today: string, onDone: () => void) {
  const save = useSave(onDone);
  const [on, setOn] = useState(today);
  return {
    save,
    on,
    setOn,
    reset: () => {
      setOn(today);
      save.setError(null);
    },
  };
}

function GrantSheet({
  personId,
  name,
  open,
  form,
  onClose,
}: {
  personId: string;
  name: string;
  open: boolean;
  form: ReturnType<typeof useGrantForm>;
  onClose: () => void;
}) {
  const { save } = form;
  const day = todayIso();
  const people = useQuery({
    queryKey: peopleKey(day, false),
    queryFn: () => fetchPeople(day, false),
    enabled: open,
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
              : !form.reference.trim()
                ? 'Vul het kenmerk van het besluit in.'
                : form.withConsent &&
                    (!form.consentFunction.trim() ||
                      !form.consentOn ||
                      !form.consentReference.trim())
                  ? 'Vul bij de instemming de functie, de datum en het kenmerk in.'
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
        decision_reference: form.reference,
        consent: form.withConsent
          ? {
              function: form.consentFunction,
              on: form.consentOn,
              reference: form.consentReference,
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
      <SelectInput
        label="Gever"
        value={form.giverId}
        onChange={form.setGiverId}
        placeholder="Kies wie het mandaat geeft"
        options={options}
        required
      />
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
            value={form.consentOn}
            onChange={form.setConsentOn}
            required
          />
          <TextInput
            label="Kenmerk van de instemming"
            value={form.consentReference}
            onChange={form.setConsentReference}
            required
          />
        </>
      ) : null}
    </FormSheet>
  );
}

function WithdrawSheet({
  link,
  form,
  onClose,
}: {
  link: PersonMandateLink | null;
  form: ReturnType<typeof useWithdrawForm>;
  onClose: () => void;
}) {
  const { save, on, setOn } = form;
  // The sheet keeps its last text while it animates out.
  const [shown, setShown] = useState<PersonMandateLink | null>(link);
  if (link && link !== shown) setShown(link);
  return (
    <FormSheet
      open={link !== null}
      title="Ondermandaat intrekken"
      submitText="Trek in"
      busy={save.pending}
      error={save.error}
      onClose={onClose}
      onSubmit={() => {
        if (!shown?.sub_mandate_id) return;
        if (!on) {
          save.setError('Vul de datum in vanaf wanneer het ondermandaat niet meer telt.');
          return;
        }
        if (on < todayIso()) {
          save.setError('Een ondermandaat trek je in vanaf vandaag of later.');
          return;
        }
        const id = shown.sub_mandate_id;
        save.run(() => withdrawSubMandate(id, on));
      }}
    >
      {shown ? (
        <nldd-text>
          <p>
            Het ondermandaat van {shown.person_name} als {shown.function_title}, sinds{' '}
            {formatDate(shown.since)}, telt vanaf deze datum niet meer.
          </p>
        </nldd-text>
      ) : null}
      <DateInput label="Vanaf" value={on} onChange={setOn} required />
    </FormSheet>
  );
}
