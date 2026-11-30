import { useRef, useState } from 'react';
import { useQuery } from '@tanstack/react-query';
import { useAuth } from '@/auth/context';
import { DateInput, SelectInput } from '@/features/assignments/ui';
import { fetchPersonMandate, personMandateKey, subMandatePath } from '@/features/mandates/api';
import { Button } from '@/features/team/ui/controls';
import { useSave } from '@/features/team/useSave';
import { formatDate, formatPeriod } from '@/lib/format';
import { todayIso } from '@/lib/today';
import { ErrorNotice, Facts, FormSheet, Section } from '@/ui/layout';
import {
  OpenCell,
  OpenRow,
  ROW_ACTIONS_COLUMN,
  RowActions,
  RowActionsHeader,
  type RowAction,
} from '@/ui/RowActions';
import {
  absenceProblem,
  absencesKey,
  changeAbsence,
  fetchAbsences,
  fetchSubstitutes,
  hasBegun,
  recordAbsence,
  shownAbsences,
  substitutesKey,
  type Absence,
  type AbsenceInput,
} from './api';

type Open = null | 'record' | { change: Absence };

/**
 * The periods a person is away, each with a substitute. Drawn only for a
 * reader the server lets see them; recording and changing open a sheet. After
 * the person saves an absence of their own, a link leads to giving the
 * substitute a sub-mandate for the same period, when the server allows it.
 */
export function AbsenceSection({ personId, name }: { personId: string; name: string }) {
  const query = useQuery({
    queryKey: absencesKey(personId),
    queryFn: () => fetchAbsences(personId),
    retry: false,
  });
  const { state } = useAuth();
  const isSelf = state.status === 'authenticated' && state.person.id === personId;
  const today = todayIso();
  const [open, setOpen] = useState<Open>(null);
  const [saved, setSaved] = useState<AbsenceInput | null>(null);
  const close = () => setOpen(null);
  const form = useAbsenceForm(close, (input) => setSaved(isSelf ? input : null));
  const direct = useSave();

  const data = query.data;
  if (!data) return null;
  const items = shownAbsences(data.items);
  if (items.length === 0 && !data.may_record) return null;

  const actions = (absence: Absence): RowAction[] =>
    absence.may_change && !hasBegun(absence, today)
      ? [
          {
            text: 'Laat vervallen',
            destructive: true,
            withdraws: true,
            confirm: {
              text: 'Afwezigheid laten vervallen?',
              supportingText: `De afwezigheid van ${formatPeriod(absence.starts_on, absence.ends_on)} vervalt. ${absence.substitute_name} vervangt dan niet.`,
              confirmText: 'Laat vervallen',
            },
            onSelect: () => {
              setSaved(null);
              direct.run(() => changeAbsence(absence, { cancelled: true }));
            },
          },
        ]
      : [];
  const withActions = items.some((item) => actions(item).length > 0);
  const columns = [
    'minmax(200px,1fr)',
    'minmax(160px,1fr)',
    ...(withActions ? [ROW_ACTIONS_COLUMN] : []),
  ].join(' ');
  const narrowColumns = ['minmax(0,1fr)', ...(withActions ? [ROW_ACTIONS_COLUMN] : [])].join(' ');

  return (
    <>
      <Section title="Afwezigheid">
        {direct.error ? <ErrorNotice message={direct.error} /> : null}
        {items.length > 0 ? (
          <nldd-table
            accessible-label={`Afwezigheid van ${name}`}
            columns={columns}
            sm-columns={narrowColumns}
          >
            <nldd-table-row slot="header">
              <nldd-text-cell text="Periode" />
              <nldd-text-cell text="Vervanger" hide-below="md" />
              {withActions ? <RowActionsHeader /> : null}
            </nldd-table-row>
            {items.map((absence) => {
              const period = formatPeriod(absence.starts_on, absence.ends_on);
              const change = absence.may_change
                ? () => {
                    setSaved(null);
                    form.reset(absence);
                    setOpen({ change: absence });
                  }
                : undefined;
              return (
                <OpenRow key={absence.id} onOpen={change}>
                  <OpenCell
                    text={period}
                    accessibleLabel={`Wijzig de afwezigheid van ${period}`}
                    onOpen={change}
                    narrowText={`Vervanger: ${absence.substitute_name}`}
                  />
                  <nldd-text-cell text={absence.substitute_name} hide-below="md" />
                  {withActions ? (
                    <RowActions name={`de afwezigheid van ${period}`} actions={actions(absence)} />
                  ) : null}
                </OpenRow>
              );
            })}
          </nldd-table>
        ) : null}
        {saved ? <DivideMandate period={saved} /> : null}
        {data.may_record ? (
          <nldd-container layout="row" gap="16" vertical-alignment="center">
            <Button
              size="sm"
              text="Afwezigheid vastleggen"
              onClick={() => {
                setSaved(null);
                form.reset(null);
                setOpen('record');
              }}
            />
          </nldd-container>
        ) : null}
      </Section>
      {data.may_record || items.some((item) => item.may_change) ? (
        <AbsenceSheet
          personId={personId}
          open={open !== null}
          changing={open !== null && open !== 'record' ? open.change : null}
          today={today}
          form={form}
          onClose={close}
        />
      ) : null}
    </>
  );
}

/** The way to give the substitute a sub-mandate for the period just saved. */
function DivideMandate({ period }: { period: AbsenceInput }) {
  const mandate = useQuery({
    queryKey: personMandateKey(period.substitute_id),
    queryFn: () => fetchPersonMandate(period.substitute_id),
    retry: false,
  });
  if (!mandate.data?.may_grant) return null;
  return (
    <nldd-link
      href={subMandatePath(period.substitute_id, period.starts_on, period.ends_on)}
      text="Mandaat verdelen voor deze periode"
    />
  );
}

function useAbsenceForm(onDone: () => void, onSaved: (input: AbsenceInput) => void) {
  // What the last save sent, for the link after it.
  const sent = useRef<AbsenceInput | null>(null);
  const save = useSave(() => {
    if (sent.current) onSaved(sent.current);
    onDone();
  });
  const [from, setFrom] = useState('');
  const [until, setUntil] = useState('');
  const [substituteId, setSubstituteId] = useState('');
  return {
    save,
    remember: (input: AbsenceInput) => {
      sent.current = input;
    },
    from,
    setFrom,
    until,
    setUntil,
    substituteId,
    setSubstituteId,
    // The sheet stays mounted while closed, so every opening starts clean.
    reset: (absence: Absence | null) => {
      setFrom(absence?.starts_on ?? '');
      setUntil(absence?.ends_on ?? '');
      setSubstituteId(absence?.substitute_id ?? '');
      sent.current = null;
      save.setError(null);
    },
  };
}

function AbsenceSheet({
  personId,
  open,
  changing,
  today,
  form,
  onClose,
}: {
  personId: string;
  open: boolean;
  /** The absence being changed; null while recording a new one. */
  changing: Absence | null;
  today: string;
  form: ReturnType<typeof useAbsenceForm>;
  onClose: () => void;
}) {
  const { save } = form;
  const substitutes = useQuery({
    queryKey: substitutesKey(personId),
    queryFn: () => fetchSubstitutes(personId),
    enabled: open,
    retry: false,
  });
  // The sheet keeps its last fields while it animates out.
  const [shown, setShown] = useState<Absence | null>(changing);
  if (open && changing !== shown) setShown(changing);
  const begun = shown !== null && hasBegun(shown, today);
  const options = (substitutes.data?.items ?? []).map((person) => ({
    value: person.id,
    label: person.name,
  }));
  if (shown && !options.some((option) => option.value === shown.substitute_id)) {
    options.unshift({ value: shown.substitute_id, label: shown.substitute_name });
  }

  const submit = () => {
    const problem = absenceProblem(form);
    if (problem) {
      save.setError(problem);
      return;
    }
    const input = { starts_on: form.from, ends_on: form.until, substitute_id: form.substituteId };
    form.remember(input);
    if (shown === null) {
      save.run(() => recordAbsence(personId, input));
      return;
    }
    const current = shown;
    save.run(() => changeAbsence(current, begun ? { ends_on: input.ends_on } : input));
  };

  return (
    <FormSheet
      open={open}
      title={shown ? 'Afwezigheid wijzigen' : 'Afwezigheid vastleggen'}
      submitText={shown ? 'Bewaar' : 'Leg afwezigheid vast'}
      busy={save.pending}
      error={save.error}
      onClose={onClose}
      onSubmit={submit}
    >
      {begun && shown ? (
        <Facts
          label="De lopende afwezigheid"
          facts={[
            { label: 'Van', value: formatDate(shown.starts_on) },
            { label: 'Vervanger', value: shown.substitute_name },
          ]}
        />
      ) : (
        <DateInput label="Van" value={form.from} onChange={form.setFrom} required />
      )}
      <DateInput label="Tot en met" value={form.until} onChange={form.setUntil} required />
      {begun ? null : (
        <SelectInput
          label="Vervanger"
          value={form.substituteId}
          onChange={form.setSubstituteId}
          placeholder="Kies een collega"
          options={options}
          required
        />
      )}
    </FormSheet>
  );
}
