import { useId, useRef, useState } from 'react';
import { createPortal } from 'react-dom';
import { useMutation, useQuery } from '@tanstack/react-query';
import { errorMessage } from '@/api/client';
import { orUndef, useNlddEvent } from '@/components/nldd/events';
import { parseEuroToCents } from '@/features/assignments/money';
import { Button, SelectInput, TextInput } from '@/features/assignments/ui';
import { fetchPeople, peopleKey } from '@/features/team/api';
import { formatDate, formatEuroExact } from '@/lib/format';
import { todayIso } from '@/lib/today';
import { ErrorNotice, Facts, FormFields, Section, Stack, type Fact } from '@/ui/layout';
import {
  cannotCalculate,
  functionText,
  maximumText,
  shortHash,
  tryMandate,
  type MandateFunction,
  type MandateTrial,
  type MandateTrialInput,
  type MandateVersion,
  type ObligationKind,
} from './api';
import { ChainTable } from './ChainTable';
import './register';

export const CANNOT_CALCULATE = 'De regeling kan nu niet worden uitgerekend.';

function eventValue(event: Event): string {
  const detail = (event as CustomEvent<{ value?: unknown }>).detail;
  if (detail && typeof detail.value === 'string') return detail.value;
  return (event.target as { value?: string } | null)?.value ?? '';
}

/** A function from the list, or one typed by hand. */
function FunctionField({
  options,
  onChange,
}: {
  options: readonly MandateFunction[];
  onChange: (value: string) => void;
}) {
  const ref = useRef<HTMLElement>(null);
  useNlddEvent(ref, 'input', (event) => onChange(eventValue(event)));
  useNlddEvent(ref, 'change', (event) => onChange(eventValue(event)));
  return (
    <nldd-form-field label="Functie">
      <nldd-combo-box ref={ref} allow-custom>
        <nldd-menu>
          {options.map((option) => (
            <nldd-menu-item
              key={option.function_title}
              text={functionText(option.function_title)}
              value={option.function_title}
            />
          ))}
        </nldd-menu>
      </nldd-combo-box>
    </nldd-form-field>
  );
}

/** What the engine answered, in full, in a panel beside the page. */
function ReceiptSheet({
  receipt,
  open,
  onClose,
}: {
  receipt: Record<string, unknown>;
  open: boolean;
  onClose: () => void;
}) {
  const sheetRef = useRef<HTMLElement>(null);
  const barRef = useRef<HTMLElement>(null);
  const titleId = useId();
  useNlddEvent(sheetRef, 'close', onClose);
  useNlddEvent(barRef, 'dismiss', onClose);
  return createPortal(
    <nldd-sheet
      ref={sheetRef}
      open={orUndef(open)}
      placement="right"
      width="640px"
      accessible-label="Technische details"
    >
      <nldd-page sticky-header>
        <nldd-top-title-bar
          ref={barRef}
          slot="header"
          text="Technische details"
          dismiss-text="Sluit"
          collapse-anchor={titleId}
        />
        <nldd-simple-section>
          <nldd-title
            id={titleId}
            slot="header"
            size="display-2"
            text="Technische details"
            heading-level={1}
          />
          <Stack gap="related">
            <nldd-text>
              <p>
                Wat de engine van RegelRecht teruggaf: de invoer, de regeling met haar versie en wat
                eruit kwam.
              </p>
            </nldd-text>
            <nldd-code-viewer language="json" wrap>
              {JSON.stringify(receipt, null, 2)}
            </nldd-code-viewer>
          </Stack>
        </nldd-simple-section>
      </nldd-page>
    </nldd-sheet>,
    document.body,
  );
}

const KINDS: { value: ObligationKind; label: string }[] = [
  { value: 'overig', label: 'Overig' },
  { value: 'ict', label: 'ICT' },
];

type Basis = 'function' | 'person';

/** "a", "a en b", "a, b en c". */
function inWords(items: readonly string[]): string {
  if (items.length < 2) return items.join('');
  return `${items.slice(0, -1).join(', ')} en ${items[items.length - 1]}`;
}

function coSigners(trial: MandateTrial): string {
  if (trial.co_signer_functions.length > 0) {
    return functionText(inWords(trial.co_signer_functions));
  }
  return trial.co_signers === 1 ? 'Een ander' : `${trial.co_signers} anderen`;
}

function outcomeFacts(
  trial: MandateTrial,
  asked: MandateTrialInput,
  personName: string,
  regulationName: string,
): Fact[] {
  return [
    'person_id' in asked
      ? { label: 'Persoon', value: personName }
      : { label: 'Functie', value: functionText(asked.function_title.trim()) },
    {
      label: 'Soort verplichting',
      value: KINDS.find((kind) => kind.value === asked.kind)?.label ?? asked.kind,
    },
    { label: 'Bedrag', value: formatEuroExact(asked.amount_cents) },
    { label: 'Tot', value: maximumText(trial.maximum_cents, formatEuroExact) },
    ...(trial.joint_required ? [{ label: 'Samen met', value: coSigners(trial) }] : []),
    ...(trial.article
      ? [{ label: 'Artikel', value: `Artikel ${trial.article} van ${regulationName}` }]
      : []),
    { label: 'Versie', value: formatDate(trial.valid_from) },
    { label: 'Bestandskenmerk', value: shortHash(trial.sha256) },
    { label: 'Engine', value: `RegelRecht ${trial.engine_version}` },
  ];
}

interface TrialSectionProps {
  versions: readonly MandateVersion[];
  /** The version the page shows: where the trial starts. */
  version: string;
  /** The functions of that version, offered in the field. */
  functions: readonly MandateFunction[];
  /** The name of the chosen regulation, as the page shows it. */
  regulationName: string;
}

/**
 * A function or a person, a kind of obligation and an amount, and what the
 * engine answers. Decides nothing and leaves nothing behind.
 */
export function TrialSection({
  versions,
  version: shown,
  functions,
  regulationName,
}: TrialSectionProps) {
  const [basis, setBasis] = useState<Basis>('function');
  const [title, setTitle] = useState('');
  const [personId, setPersonId] = useState('');
  const [kind, setKind] = useState<ObligationKind>('overig');
  const [amount, setAmount] = useState('');
  const [version, setVersion] = useState(shown);
  const [problem, setProblem] = useState<string | null>(null);
  const [details, setDetails] = useState(false);
  const trial = useMutation({ mutationFn: tryMandate });
  const day = todayIso();
  const people = useQuery({
    queryKey: peopleKey(day, false),
    queryFn: () => fetchPeople(day, false),
    retry: false,
  });
  // The choice of a person only where there is someone to choose.
  const persons = people.data?.items ?? [];
  const byPerson = basis === 'person' && persons.length > 0;

  const changing = (current: string, set: (value: string) => void) => (value: string) => {
    if (value === current) return;
    set(value);
    trial.reset();
  };

  const submit = () => {
    const cents = parseEuroToCents(amount);
    if (byPerson ? !personId : !title.trim()) {
      return setProblem(byPerson ? 'Kies een persoon.' : 'Vul een functie in.');
    }
    if (cents === null || cents <= 0) {
      return setProblem('Vul het bedrag in euro in, bijvoorbeeld 15.000.');
    }
    setProblem(null);
    trial.mutate(
      byPerson
        ? { version, person_id: personId, amount_cents: cents, kind }
        : { version, function_title: title, amount_cents: cents, kind },
    );
  };

  const result = trial.data;
  const asked = trial.variables;
  const askedId = asked && 'person_id' in asked ? asked.person_id : null;
  const askedName = persons.find((person) => person.id === askedId)?.name ?? '';
  return (
    <Section title="Proberen">
      <FormFields>
        {persons.length > 0 ? (
          <SelectInput
            label="Reken met"
            value={basis}
            onChange={changing(basis, (value) => {
              setBasis(value as Basis);
              // The function field starts empty again when it comes back.
              setTitle('');
            })}
            options={[
              { value: 'function', label: 'Een functie' },
              { value: 'person', label: 'Een persoon' },
            ]}
          />
        ) : null}
        {byPerson ? (
          <SelectInput
            label="Persoon"
            value={personId}
            onChange={changing(personId, setPersonId)}
            placeholder="Kies een persoon"
            options={persons.map((person) => ({ value: person.id, label: person.name }))}
          />
        ) : (
          <FunctionField options={functions} onChange={changing(title, setTitle)} />
        )}
        <SelectInput
          label="Soort verplichting"
          value={kind}
          onChange={changing(kind, (value) => setKind(value as ObligationKind))}
          options={KINDS}
        />
        <TextInput
          label="Bedrag"
          hint="In euro"
          keyboard="decimal"
          value={amount}
          onChange={changing(amount, setAmount)}
        />
        <SelectInput
          label="Versie"
          value={version}
          onChange={changing(version, setVersion)}
          options={versions.map((v) => ({ value: v.valid_from, label: formatDate(v.valid_from) }))}
        />
      </FormFields>
      {problem ? <ErrorNotice message={problem} /> : null}
      <nldd-button-group>
        <Button text="Reken uit" onClick={submit} loading={trial.isPending} />
      </nldd-button-group>
      <div role="status">
        {trial.isError ? (
          cannotCalculate(trial.error) ? (
            <nldd-banner variant="warning" size="sm" text={CANNOT_CALCULATE} />
          ) : (
            <ErrorNotice message={errorMessage(trial.error)} />
          )
        ) : null}
        {result && trial.variables && !trial.isError ? (
          <Stack gap="related">
            <nldd-text>
              <p>
                {result.covers
                  ? 'Het mandaat dekt dit bedrag.'
                  : 'Het mandaat dekt dit bedrag niet.'}
              </p>
            </nldd-text>
            <Facts
              label="Uitkomst van de proef"
              facts={outcomeFacts(result, trial.variables, askedName, regulationName)}
              labelWidth="160px"
            />
            {result.chain.length > 0 ? (
              <ChainTable label="Schakels van de keten" links={result.chain} />
            ) : null}
            <nldd-button-group>
              <Button text="Technische details" onClick={() => setDetails(true)} />
            </nldd-button-group>
            <ReceiptSheet
              receipt={result.receipt}
              open={details}
              onClose={() => setDetails(false)}
            />
          </Stack>
        ) : null}
      </div>
    </Section>
  );
}
