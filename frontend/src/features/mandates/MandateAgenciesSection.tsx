import { useState } from 'react';
import { useQuery, useQueryClient } from '@tanstack/react-query';
import { loadFailure } from '@/api/client';
import { TextField } from '@/ui/fields';
import { FormSheet, LoadError, Section } from '@/ui/layout';
import { OpenCell, OpenRow } from '@/ui/RowActions';
import { useStaleForm } from '@/ui/useStaleForm';
import {
  AGENCIES_KEY,
  continuityText,
  fetchMandateAgencies,
  functionProblem,
  holdersText,
  setContinuityFunction,
  type MandateAgency,
} from './agencies';
import { functionText } from './api';

interface FunctionSheetProps {
  agency: MandateAgency | null;
  open: boolean;
  onClose: () => void;
}

function FunctionSheet({ agency, open, onClose }: FunctionSheetProps) {
  const queryClient = useQueryClient();
  const [value, setValue] = useState('');
  const [problem, setProblem] = useState<string | null>(null);
  const [failure, setFailure] = useState<string | null>(null);
  const [opened, setOpened] = useState<string | null>(null);
  const key = open && agency ? agency.peer_row_id : null;
  if (key !== opened) {
    setOpened(key);
    setValue(agency ? functionText(agency.continuity_function) : '');
    setProblem(null);
    setFailure(null);
  }
  const refresh = () => queryClient.invalidateQueries({ queryKey: AGENCIES_KEY });
  const save = useStaleForm({
    recordKey: agency?.peer_row_id,
    version: agency?.version,
    restart: key,
    save: (input: string, headers) =>
      setContinuityFunction(agency?.peer_row_id ?? '', input, headers),
    refresh,
    onSaved: async () => {
      await refresh();
      onClose();
    },
    onError: setFailure,
    onTakeTheirs: onClose,
  });

  function submit() {
    setFailure(null);
    const found = functionProblem(value);
    setProblem(found);
    if (found === null) save.run(value.trim());
  }

  return (
    <FormSheet
      open={open}
      title={agency ? `Continuïteitsfunctie van ${agency.name}` : 'Continuïteitsfunctie'}
      submitText="Bewaar"
      onSubmit={submit}
      onClose={onClose}
      busy={save.busy}
      error={problem ?? failure}
    >
      {save.panel}
      <TextField
        label="Functie"
        hint="Leeg: niemand leest het agentschap."
        value={value}
        onChange={setValue}
        optional
      />
    </FormSheet>
  );
}

/**
 * Every agency coupling with the function that reads it and who holds that
 * function today. Absent without agencies, and for a reader the server
 * refuses: the page says that already.
 */
export function MandateAgenciesSection() {
  const query = useQuery({
    queryKey: AGENCIES_KEY,
    queryFn: fetchMandateAgencies,
    retry: false,
  });
  const [editing, setEditing] = useState<MandateAgency | null>(null);
  const [open, setOpen] = useState(false);

  if (query.isError) {
    const failure = loadFailure(query.error);
    if (failure === 'no-access' || failure === 'not-found') return null;
    return (
      <Section title="Agentschappen">
        <LoadError error={query.error} retry={() => void query.refetch()} />
      </Section>
    );
  }
  const agencies = query.data?.items ?? [];
  if (agencies.length === 0) return null;

  return (
    <Section
      title="Agentschappen"
      description="Wie de continuïteitsfunctie heeft, leest het agentschap onder Geld."
    >
      <nldd-table accessible-label="Agentschappen" columns="minmax(240px,2fr) minmax(160px,1fr)">
        <nldd-table-row slot="header">
          <nldd-text-cell text="Agentschap en continuïteitsfunctie" />
          <nldd-text-cell text="Vervuld door" />
        </nldd-table-row>
        {agencies.map((agency) => {
          const edit = agency.may_change
            ? () => {
                setEditing(agency);
                setOpen(true);
              }
            : undefined;
          return (
            <OpenRow key={agency.peer_row_id} {...(edit ? { onOpen: edit } : {})}>
              <OpenCell
                text={agency.name}
                supportingText={continuityText(agency)}
                {...(edit
                  ? {
                      onOpen: edit,
                      accessibleLabel: `Wijzig de continuïteitsfunctie van ${agency.name}`,
                    }
                  : {})}
              />
              <nldd-text-cell text={holdersText(agency)} />
            </OpenRow>
          );
        })}
      </nldd-table>
      <FunctionSheet agency={editing} open={open} onClose={() => setOpen(false)} />
    </Section>
  );
}
