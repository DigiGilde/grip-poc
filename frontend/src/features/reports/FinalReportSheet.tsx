import { useState } from 'react';
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { errorMessage } from '@/api/client';
import { assignmentKeys, fetchAssignment } from '@/features/assignments/api';
import { TextInput } from '@/features/assignments/ui';
import { formatEuro, formatPeriod } from '@/lib/format';
import { Button } from '@/ui/Button';
import { ConflictPanel } from '@/ui/ConflictPanel';
import { ErrorNotice, FormSheet, Loading, Stack } from '@/ui/layout';
import { useStaleRecord } from '@/ui/stale';
import {
  fetchFinalReportDraft,
  issueFinalReport,
  reportKeys,
  type FinalReportDraft,
} from './api';
import {
  describeForm,
  formFromDraft,
  openMonthsText,
  toInput,
  type FinalReportFormState,
} from './finalReportForm';

interface Props {
  open: boolean;
  /** Changes each time the sheet is opened, so the form starts fresh. */
  session: number;
  assignmentId: string;
  version?: number;
  /** The client has its own grip: the report is sent there, not only issued. */
  sharedWithClient: boolean;
  onClose: () => void;
  onIssued: () => void;
}

/**
 * The final report of a completed assignment. Grip fills in what it knows;
 * the contractor adds and corrects, and the report goes out as it stands.
 */
export function FinalReportSheet({
  open,
  session,
  assignmentId,
  version,
  sharedWithClient,
  onClose,
  onIssued,
}: Props) {
  const queryClient = useQueryClient();
  const draftKey = [...reportKeys.assignment(assignmentId, 'internal'), 'draft', session] as const;
  const draft = useQuery({
    queryKey: draftKey,
    queryFn: () => fetchFinalReportDraft(assignmentId),
    enabled: open,
    staleTime: Infinity,
    gcTime: 0,
  });
  const [form, setForm] = useState<FinalReportFormState | null>(null);
  const [problem, setProblem] = useState<string | null>(null);
  const [seenSession, setSeenSession] = useState(session);
  const [seenDraft, setSeenDraft] = useState<FinalReportDraft | undefined>(undefined);
  const [onTopOf, setOnTopOf] = useState(version);
  const stale = useStaleRecord<{ version?: number; draft: FinalReportDraft }>(async () => {
    const [assignment, fresh] = await Promise.all([
      fetchAssignment(assignmentId),
      fetchFinalReportDraft(assignmentId),
    ]);
    return { version: assignment.version, draft: fresh };
  });
  if (seenSession !== session) {
    setSeenSession(session);
    setSeenDraft(undefined);
    setForm(null);
    setOnTopOf(version);
    stale.clear();
    setProblem(null);
  }
  if (draft.data && draft.data !== seenDraft) {
    setSeenDraft(draft.data);
    setForm(formFromDraft(draft.data));
  }

  const set = (patch: Partial<FinalReportFormState>) => {
    setProblem(null);
    setForm((current) => (current ? { ...current, ...patch } : current));
  };
  const setLine = (index: number, patch: { description?: string; reason?: string }) => {
    if (!form) return;
    set({
      notDelivered: form.notDelivered.map((line, at) => (at === index ? { ...line, ...patch } : line)),
    });
  };

  const save = useMutation({
    mutationFn: ({ state, on }: { state: FinalReportFormState; on?: number }) =>
      issueFinalReport(assignmentId, toInput(state), on),
    onSuccess: () => {
      void queryClient.invalidateQueries({ queryKey: assignmentKeys.all });
      void queryClient.invalidateQueries({ queryKey: ['reports'] });
      setProblem(null);
      stale.clear();
      onIssued();
    },
    onError: async (error) => {
      if (await stale.caught(error)) {
        setProblem(null);
        return;
      }
      setProblem(errorMessage(error));
    },
  });

  const submit = (on: number | undefined = onTopOf) => {
    if (!form) return;
    setOnTopOf(on);
    save.mutate({ state: form, on });
  };

  const period = draft.data?.period ?? null;
  // Absent for a reader without class B; null when grip cannot compute it.
  const cost = draft.data?.total_cost;
  const openMonths = draft.data?.open_months ?? [];
  const title = 'Eindrapport';

  return (
    <FormSheet
      open={open}
      title={title}
      submitText={
        openMonths.length > 0
          ? null
          : sharedWithClient
            ? 'Verstuur het eindrapport'
            : 'Geef het eindrapport uit'
      }
      onSubmit={() => submit()}
      onClose={onClose}
      busy={save.isPending}
      submitDisabled={!form}
      error={problem}
    >
      {draft.isError ? <ErrorNotice message={errorMessage(draft.error)} /> : null}
      {draft.isPending && open ? <Loading /> : null}
      {stale.theirs && form ? (
        <ConflictPanel
          conflict={stale.theirs.conflict}
          theirs={describeForm(formFromDraft(stale.theirs.record.draft))}
          mine={describeForm(form)}
          onKeepMine={() => submit(stale.theirs?.record.version)}
          onTakeTheirs={() => {
            if (!stale.theirs) return;
            setForm(formFromDraft(stale.theirs.record.draft));
            setOnTopOf(stale.theirs.record.version);
            stale.clear();
          }}
          busy={save.isPending}
        />
      ) : null}
      {openMonths.length > 0 ? (
        <nldd-banner variant="warning" size="sm" text={openMonthsText(openMonths)} />
      ) : null}
      {form && openMonths.length === 0 ? (
        <>
          <TextInput
            label="Afgesproken"
            hint="Een punt per regel."
            optional
            multiline
            value={form.agreed}
            onChange={(agreed) => set({ agreed })}
          />
          <TextInput
            label="Geleverd"
            hint="Een punt per regel."
            multiline
            value={form.delivered}
            onChange={(delivered) => set({ delivered })}
          />
          <Stack gap="related">
            {form.notDelivered.map((line, index) => (
              <Stack key={index} gap="related">
                <TextInput
                  label={`Niet geleverd ${index + 1}`}
                  optional
                  value={line.description}
                  onChange={(description) => setLine(index, { description })}
                />
                <TextInput
                  label={`Reden ${index + 1}`}
                  optional
                  value={line.reason}
                  onChange={(reason) => setLine(index, { reason })}
                />
                <nldd-button-group>
                  <Button
                    size="sm"
                    text="Verwijder"
                    accessibleLabel={`Verwijder regel ${index + 1}`}
                    onClick={() =>
                      set({ notDelivered: form.notDelivered.filter((_, at) => at !== index) })
                    }
                  />
                </nldd-button-group>
              </Stack>
            ))}
            <nldd-button-group>
              <Button
                text="Voeg regel toe"
                onClick={() =>
                  set({ notDelivered: [...form.notDelivered, { description: '', reason: '' }] })
                }
              />
            </nldd-button-group>
          </Stack>
          <TextInput
            label="Samenvatting"
            optional
            multiline
            value={form.summary}
            onChange={(summary) => set({ summary })}
          />
          <nldd-list accessible-label="Wat grip invult">
            {period ? (
              <nldd-list-item>
                <nldd-text-cell
                  overline="Periode"
                  text={formatPeriod(period.start_date, period.end_date)}
                />
              </nldd-list-item>
            ) : null}
            {cost !== undefined ? (
              <nldd-list-item>
                <nldd-text-cell
                  overline="Totale kosten"
                  text={cost ? formatEuro(cost.amount_cents) : 'niet te berekenen'}
                />
              </nldd-list-item>
            ) : null}
          </nldd-list>
        </>
      ) : null}
    </FormSheet>
  );
}
