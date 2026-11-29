import { useState } from 'react';
import { useQuery } from '@tanstack/react-query';
import { formatPeriod } from '@/lib/format';
import { todayIso } from '@/lib/today';
import { FormSheet, Section } from '@/ui/layout';
import {
  endFunctionTitle,
  fetchFunctionTitles,
  functionTitlesKey,
  recordFunctionTitle,
  type FunctionTitle,
} from './api';
import { Button, DateField, TextField } from './ui/controls';
import { useSave } from './useSave';

/** The title is stored as a normalised key; the screen shows it as a word. */
function shownTitle(title: string): string {
  return title.charAt(0).toUpperCase() + title.slice(1);
}

type Open = null | 'record' | 'end';

/**
 * The function this person has in the organisation, and the ones before. The
 * section is drawn for a reader who sees a function or may record one. HR
 * records a function in a sheet and ends the current one in another.
 */
export function FunctionSection({ personId, name }: { personId: string; name: string }) {
  const query = useQuery({
    queryKey: functionTitlesKey(personId),
    queryFn: () => fetchFunctionTitles(personId),
    retry: false,
  });
  const [open, setOpen] = useState<Open>(null);
  const close = () => setOpen(null);
  const today = todayIso();
  const record = useRecordForm(today, close);
  const end = useEndForm(today, close);
  const data = query.data;
  if (!data || (data.items.length === 0 && !data.may_record)) return null;
  const current = data.items.find(
    (item) => item.start_date <= today && (item.end_date === null || item.end_date >= today),
  );
  // The server says per title whether the reader may end it.
  const mayEnd = current?.may_end === true;
  return (
    <>
      <Section title="Functie">
        {data.items.length > 0 ? (
          <nldd-table
            accessible-label={`Functies van ${name}`}
            columns="minmax(200px,1fr) minmax(200px,1fr) 120px"
            sm-columns="minmax(140px,1fr) 110px"
          >
            <nldd-table-row slot="header">
              <nldd-text-cell text="Functie" />
              <nldd-text-cell text="Periode" hide-below="md" />
              <nldd-text-cell text="Status" />
            </nldd-table-row>
            {data.items.map((item) => (
              <nldd-table-row key={item.id}>
                <nldd-text-cell text={shownTitle(item.title)} />
                <nldd-text-cell
                  hide-below="md"
                  text={formatPeriod(item.start_date, item.end_date)}
                />
                <nldd-cell>
                  {item.id === current?.id ? <nldd-badge color="success" text="Geldt nu" /> : null}
                </nldd-cell>
              </nldd-table-row>
            ))}
          </nldd-table>
        ) : null}
        {data.may_record || mayEnd ? (
          <nldd-container layout="row" gap="16" vertical-alignment="center">
            {data.may_record ? (
              <Button
                size="sm"
                text="Functie vastleggen"
                onClick={() => {
                  record.reset();
                  setOpen('record');
                }}
              />
            ) : null}
            {mayEnd ? (
              <Button
                size="sm"
                text="Beëindigen"
                onClick={() => {
                  end.reset();
                  setOpen('end');
                }}
              />
            ) : null}
          </nldd-container>
        ) : null}
      </Section>
      {data.may_record ? (
        <RecordSheet personId={personId} open={open === 'record'} form={record} onClose={close} />
      ) : null}
      {mayEnd ? (
        <EndSheet
          personId={personId}
          open={open === 'end'}
          current={current ?? null}
          form={end}
          onClose={close}
        />
      ) : null}
    </>
  );
}

function useRecordForm(today: string, onDone: () => void) {
  const save = useSave(onDone);
  const [title, setTitle] = useState('');
  const [from, setFrom] = useState(today);
  const [to, setTo] = useState('');
  return {
    save,
    title,
    setTitle,
    from,
    setFrom,
    to,
    setTo,
    // The sheet stays mounted while closed, so every opening starts clean.
    reset: () => {
      setTitle('');
      setFrom(today);
      setTo('');
      save.setError(null);
    },
  };
}

function useEndForm(today: string, onDone: () => void) {
  const save = useSave(onDone);
  const [to, setTo] = useState(today);
  return {
    save,
    to,
    setTo,
    reset: () => {
      setTo(today);
      save.setError(null);
    },
  };
}

function RecordSheet({
  personId,
  open,
  form,
  onClose,
}: {
  personId: string;
  open: boolean;
  form: ReturnType<typeof useRecordForm>;
  onClose: () => void;
}) {
  const { save, title, setTitle, from, setFrom, to, setTo } = form;
  return (
    <FormSheet
      open={open}
      title="Functie vastleggen"
      submitText="Leg functie vast"
      busy={save.pending}
      error={save.error}
      onClose={onClose}
      onSubmit={() => {
        if (!title.trim() || !from) {
          save.setError('Vul een functie en een startdatum in.');
          return;
        }
        save.run(() =>
          recordFunctionTitle(personId, { title, start_date: from, end_date: to || null }),
        );
      }}
    >
      <TextField label="Functie" value={title} onChange={setTitle} required />
      <DateField label="Vanaf" value={from} onChange={setFrom} required />
      <DateField label="Tot" optional value={to} onChange={setTo} />
    </FormSheet>
  );
}

function EndSheet({
  personId,
  open,
  current,
  form,
  onClose,
}: {
  personId: string;
  open: boolean;
  current: FunctionTitle | null;
  form: ReturnType<typeof useEndForm>;
  onClose: () => void;
}) {
  const { save, to, setTo } = form;
  return (
    <FormSheet
      open={open}
      title="Functie beëindigen"
      submitText="Beëindig functie"
      busy={save.pending}
      error={save.error}
      onClose={onClose}
      onSubmit={() => {
        if (!current || !to) {
          save.setError('Vul een einddatum in.');
          return;
        }
        save.run(() => endFunctionTitle(personId, current.id, to));
      }}
    >
      <DateField label="Tot" value={to} onChange={setTo} required />
    </FormSheet>
  );
}
