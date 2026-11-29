import { useState } from 'react';
import { useQuery, useQueryClient } from '@tanstack/react-query';
import { loadFailure } from '@/api/client';
import { TextField } from '@/ui/fields';
import { FormSheet, LoadError, Section } from '@/ui/layout';
import { OpenCell, OpenRow } from '@/ui/RowActions';
import { useStaleForm } from '@/ui/useStaleForm';
import {
  AGENCIES_KEY,
  continuityInput,
  continuityText,
  fetchMandateAgencies,
  holdersText,
  setContinuityFunction,
  type MandateAgency,
} from './agencies';
import { functionText } from './api';

interface FunctionSheetProps {
  /** As the page holds it now: a refresh after a conflict brings the new version. */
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
    const input = continuityInput(value);
    if ('problem' in input) return setProblem(input.problem);
    setProblem(null);
    save.run(input.value);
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
      <TextField label="Functie" value={value} onChange={setValue} optional />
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
  const [editingId, setEditingId] = useState<string | null>(null);
  const [open, setOpen] = useState(false);
  const editing = query.data?.items.find((agency) => agency.peer_row_id === editingId) ?? null;
  // The row is gone after a refresh: there is nothing left to change.
  if (open && query.data && editing === null) setOpen(false);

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
          const line = continuityText(agency);
          const edit = agency.may_change
            ? () => {
                setEditingId(agency.peer_row_id);
                setOpen(true);
              }
            : undefined;
          return (
            <OpenRow key={agency.peer_row_id} {...(edit ? { onOpen: edit } : {})}>
              <OpenCell
                text={agency.name}
                {...(line ? { supportingText: line } : {})}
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
