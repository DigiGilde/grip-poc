import { useId, useRef, useState } from 'react';
import { createPortal } from 'react-dom';
import { useMutation } from '@tanstack/react-query';
import { errorMessage } from '@/api/client';
import { orUndef, useNlddEvent } from '@/components/nldd/events';
import { parseEuroToCents } from '@/features/assignments/money';
import { Button, SelectInput, TextInput } from '@/features/assignments/ui';
import { formatDate, formatEuroExact } from '@/lib/format';
import { ErrorNotice, Facts, FormFields, Section, Stack, type Fact } from '@/ui/layout';
import {
  cannotCalculate,
  functionText,
  shortHash,
  tryMandate,
  type MandateFunction,
  type MandateTrial,
  type MandateTrialInput,
  type MandateVersion,
} from './api';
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

function outcomeFacts(
  trial: MandateTrial,
  asked: MandateTrialInput,
  regulationName: string,
): Fact[] {
  return [
    { label: 'Functie', value: functionText(asked.function_title.trim()) },
    { label: 'Bedrag', value: formatEuroExact(asked.amount_cents) },
    {
      label: 'Tot',
      value: trial.maximum_cents > 0 ? formatEuroExact(trial.maximum_cents) : 'Geen mandaat',
    },
    { label: 'Mag vaststellen', value: trial.may_adopt ? 'Ja' : 'Nee' },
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
 * A function and an amount, and what the engine answers. Decides nothing
 * and leaves nothing behind.
 */
export function TrialSection({
  versions,
  version: shown,
  functions,
  regulationName,
}: TrialSectionProps) {
  const [title, setTitle] = useState('');
  const [amount, setAmount] = useState('');
  const [version, setVersion] = useState(shown);
  const [problem, setProblem] = useState<string | null>(null);
  const [details, setDetails] = useState(false);
  const trial = useMutation({ mutationFn: tryMandate });

  const changing = (current: string, set: (value: string) => void) => (value: string) => {
    if (value === current) return;
    set(value);
    trial.reset();
  };

  const submit = () => {
    const cents = parseEuroToCents(amount);
    if (!title.trim()) return setProblem('Vul een functie in.');
    if (cents === null || cents <= 0) {
      return setProblem('Vul het bedrag in euro in, bijvoorbeeld 15.000.');
    }
    setProblem(null);
    trial.mutate({ version, function_title: title, amount_cents: cents });
  };

  const result = trial.data;
  return (
    <Section title="Proberen">
      <FormFields>
        <FunctionField options={functions} onChange={changing(title, setTitle)} />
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
              facts={outcomeFacts(result, trial.variables, regulationName)}
              labelWidth="160px"
            />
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
