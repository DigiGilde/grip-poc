import { useState } from 'react';
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { errorMessage } from '@/api/client';
import { AUTH_STATUS_KEY } from '@/auth/authState';
import { useAuth } from '@/auth/context';
import { approvalKeys, saveInstanceSettings } from '@/features/quotes/approval';
import { Button, DateInput, SelectInput } from '@/features/assignments/ui';
import { useAdminBack } from '@/layout/useAdminBack';
import { useInstance } from '@/layout/useInstance';
import { formatDate, formatEuro } from '@/lib/format';
import { todayIso } from '@/lib/today';
import { PATHS } from '@/paths';
import { MANDATE_REGULATION_READER } from '@/routes';
import { EmptyNotice, FormSheet, LoadError, Loading, Page, Section, Stack } from '@/ui/layout';
import {
  SETTING_REGULATION,
  adoptMandateVersion,
  adoptionInForce,
  cannotCalculate,
  changedVersions,
  fetchMandateRegulation,
  fetchMandateVersion,
  functionText,
  mandateKeys,
  newestVersion,
  shortHash,
  shownVersion,
  type MandateRegulation,
  type MandateVersionDetail,
} from './api';
import { CANNOT_CALCULATE, TrialSection } from './TrialSection';
import './register';

const FOR_READERS = 'De mandaatregeling is voor de eigenaar van de organisatie en de beheerder.';

type Sheet = 'adopt' | 'choose';

function headLine(regulation: MandateRegulation, today: string): string | undefined {
  if (!regulation.regulation_id) return undefined;
  const name = regulation.name || regulation.regulation_id;
  const adoption = adoptionInForce(regulation, today);
  if (!adoption) return name;
  return `${name}, geldt sinds ${formatDate(adoption.effective_from)}, vastgesteld door ${adoption.function_title}.`;
}

function VersionsTable({ regulation }: { regulation: MandateRegulation }) {
  const versions = [...regulation.versions].sort((a, b) =>
    b.valid_from.localeCompare(a.valid_from),
  );
  return (
    <Section title="Versies">
      <nldd-table
        accessible-label="Versies"
        columns="minmax(120px,1fr) minmax(120px,1fr) minmax(160px,2fr)"
      >
        <nldd-table-row slot="header">
          <nldd-text-cell text="Geldig vanaf" />
          <nldd-text-cell text="Bestandskenmerk" />
          <nldd-text-cell text="Vastgesteld" />
        </nldd-table-row>
        {versions.map((version) => {
          const adopted = regulation.adoptions
            .filter((a) => a.version === version.valid_from)
            .map((a) => a.effective_from)
            .sort()
            .map(formatDate);
          return (
            <nldd-table-row key={version.valid_from}>
              <nldd-text-cell text={formatDate(version.valid_from)} />
              <nldd-text-cell text={shortHash(version.sha256)} />
              <nldd-text-cell text={adopted.length > 0 ? `Vanaf ${adopted.join(', ')}` : ''} />
            </nldd-table-row>
          );
        })}
      </nldd-table>
    </Section>
  );
}

function versionDescription(detail: MandateVersionDetail, inForce: boolean): string {
  const date = formatDate(detail.valid_from);
  return inForce ? `De versie die geldt, van ${date}` : `De nieuwste versie, van ${date}`;
}

function WhatItSays({ detail, inForce }: { detail: MandateVersionDetail; inForce: boolean }) {
  return (
    <Section title="Wat de regeling zegt" description={versionDescription(detail, inForce)}>
      <Stack gap="group">
        {detail.articles.map((article) => (
          <Stack key={article.number} gap="close">
            <nldd-title size="display-5" heading-level={3} text={`Artikel ${article.number}`} />
            <nldd-text>
              <p>{article.text}</p>
            </nldd-text>
          </Stack>
        ))}
        <nldd-accordion>
          <nldd-accordion-item text="Machineleesbare regeling">
            <nldd-code-viewer language="yaml" wrap>
              {detail.source}
            </nldd-code-viewer>
          </nldd-accordion-item>
        </nldd-accordion>
      </Stack>
    </Section>
  );
}

function FunctionsTable({ detail, inForce }: { detail: MandateVersionDetail; inForce: boolean }) {
  return (
    <Section title="Mandaat per functie" description={versionDescription(detail, inForce)}>
      <nldd-table
        accessible-label="Mandaat per functie"
        columns="minmax(160px,2fr) minmax(120px,1fr) minmax(120px,1fr)"
      >
        <nldd-table-row slot="header">
          <nldd-text-cell text="Functie" />
          <nldd-text-cell text="Mag vaststellen" />
          <nldd-text-cell text="Tot" horizontal-alignment="right" />
        </nldd-table-row>
        {detail.functions.map((row) => (
          <nldd-table-row key={row.function_title}>
            <nldd-text-cell text={functionText(row.function_title)} />
            <nldd-text-cell text={row.in_regulation ? (row.may_adopt ? 'Ja' : 'Nee') : ''} />
            <nldd-text-cell
              text={
                row.in_regulation && row.maximum_cents > 0
                  ? formatEuro(row.maximum_cents)
                  : 'Geen mandaat'
              }
              horizontal-alignment="right"
            />
          </nldd-table-row>
        ))}
      </nldd-table>
    </Section>
  );
}

/**
 * Which mandate regulation decides who may accept a received quote, what it
 * says per function, and a trial with the engine. For the owner of the
 * organisation and the beheerder; the owner adopts a version.
 */
export function MandateRegulationPage() {
  const instance = useInstance();
  const adminBack = useAdminBack();
  const { state } = useAuth();
  const queryClient = useQueryClient();
  const readsMandates =
    state.status === 'authenticated' && (state.relations ?? []).includes(MANDATE_REGULATION_READER);
  const back = readsMandates ? { href: PATHS.admin, text: 'Terug naar Beheer' } : adminBack;

  const query = useQuery({
    queryKey: mandateKeys.regulation,
    queryFn: fetchMandateRegulation,
    retry: false,
  });
  const regulation = query.data;
  const chosen = Boolean(regulation?.regulation_id);
  const shown = regulation && chosen ? shownVersion(regulation) : null;
  const detail = useQuery({
    queryKey: mandateKeys.version(shown ?? ''),
    queryFn: () => fetchMandateVersion(shown ?? ''),
    enabled: shown !== null,
    retry: false,
  });

  const [sheet, setSheet] = useState<Sheet | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [version, setVersion] = useState('');
  const [effectiveFrom, setEffectiveFrom] = useState('');
  const [choice, setChoice] = useState('');
  const today = todayIso();

  const refresh = () => {
    void queryClient.invalidateQueries({ queryKey: mandateKeys.regulation });
  };
  const adopt = useMutation({
    mutationFn: adoptMandateVersion,
    onSuccess: () => {
      refresh();
      void queryClient.invalidateQueries({ queryKey: AUTH_STATUS_KEY });
      setSheet(null);
    },
    onError: (failure) => setError(errorMessage(failure)),
  });
  const choose = useMutation({
    mutationFn: (id: string) => saveInstanceSettings({ [SETTING_REGULATION]: id }),
    onSuccess: () => {
      refresh();
      void queryClient.invalidateQueries({ queryKey: approvalKeys.settings });
      void queryClient.invalidateQueries({ queryKey: AUTH_STATUS_KEY });
      setSheet(null);
    },
    onError: (failure) => setError(errorMessage(failure)),
  });

  const openAdopt = () => {
    if (!regulation) return;
    const newest = newestVersion(regulation.versions)?.valid_from ?? '';
    setVersion(newest);
    setEffectiveFrom(newest > today ? newest : today);
    setError(null);
    setSheet('adopt');
  };
  const openChoose = () => {
    if (!regulation) return;
    setChoice(regulation.regulation_id || regulation.available[0] || '');
    setError(null);
    setSheet('choose');
  };

  const submitAdopt = () => {
    if (!effectiveFrom) return setError('Vul de datum in waarop de regeling ingaat.');
    if (effectiveFrom < version) {
      return setError(
        `De regeling kan niet ingaan vóór ${formatDate(version)}, de datum waarop deze versie geldt.`,
      );
    }
    setError(null);
    adopt.mutate({ version, effective_from: effectiveFrom });
  };
  const submitChoose = () => {
    if (!regulation) return;
    // Choosing the regulation that is chosen already changes nothing.
    if (choice === regulation.regulation_id) return setSheet(null);
    setError(null);
    choose.mutate(choice);
  };

  const mayChoose = Boolean(
    regulation?.may_choose && regulation.available.some((id) => id !== regulation.regulation_id),
  );
  const mayAdopt = Boolean(regulation?.may_adopt && chosen && regulation.versions.length > 0);
  const action = mayAdopt ? (
    <Button text="Stel vast" appearance="primary" onClick={openAdopt} />
  ) : !chosen && mayChoose ? (
    <Button text="Kies regeling" appearance="primary" onClick={openChoose} />
  ) : null;

  return (
    <>
      <Page
        kind="document"
        title="Mandaatregeling"
        instanceName={instance?.name}
        spacing="sections"
        back={back}
        {...(regulation ? { lead: headLine(regulation, today) } : {})}
        {...(action ? { action } : {})}
      >
        {query.isPending ? <Loading /> : null}
        {query.isError ? (
          <LoadError error={query.error} retry={() => void query.refetch()} who={FOR_READERS} />
        ) : null}
        {regulation && !chosen ? (
          <EmptyNotice
            text="Er is nog geen mandaatregeling gekozen"
            {...(mayChoose ? {} : { supportingText: 'De beheerder kiest de regeling.' })}
          />
        ) : null}
        {regulation && chosen ? (
          <>
            {changedVersions(regulation).map((changed) => (
              <nldd-banner
                key={changed.valid_from}
                variant="warning"
                size="sm"
                text={`Het bestand van de versie van ${formatDate(changed.valid_from)} wijkt af van wat is vastgesteld`}
                supporting-text="Grip rekent niet met een bestand dat na de vaststelling is gewijzigd."
              />
            ))}
            {mayChoose ? (
              <nldd-button-group>
                <Button text="Kies regeling" onClick={openChoose} />
              </nldd-button-group>
            ) : null}
            <VersionsTable regulation={regulation} />
            {detail.isPending && shown !== null ? <Loading /> : null}
            {detail.isError ? (
              cannotCalculate(detail.error) ? (
                <nldd-banner
                  variant="warning"
                  size="sm"
                  text={CANNOT_CALCULATE}
                  supporting-text="Probeer het later opnieuw."
                />
              ) : (
                <LoadError error={detail.error} retry={() => void detail.refetch()} />
              )
            ) : null}
            {detail.data && shown !== null ? (
              <>
                <WhatItSays detail={detail.data} inForce={regulation.in_force === shown} />
                {changedVersions(regulation).some((v) => v.valid_from === shown) ? null : (
                  <FunctionsTable detail={detail.data} inForce={regulation.in_force === shown} />
                )}
                <TrialSection
                  key={shown}
                  versions={regulation.versions}
                  version={shown}
                  functions={detail.data.functions}
                  regulationName={regulation.name || regulation.regulation_id}
                />
              </>
            ) : null}
          </>
        ) : null}
      </Page>

      {regulation ? (
        <FormSheet
          open={sheet === 'adopt'}
          title="Versie vaststellen"
          submitText="Stel vast"
          busy={adopt.isPending}
          error={sheet === 'adopt' ? error : null}
          onClose={() => setSheet(null)}
          onSubmit={submitAdopt}
        >
          {regulation.adoptions.length === 0 ? (
            <nldd-text>
              <p>
                Dit is de eerste vaststelling. Daarna beslist het recht tekenbevoegde niet meer wie
                een ontvangen offerte mag aanvaarden; dat doet de regeling.
              </p>
            </nldd-text>
          ) : null}
          <SelectInput
            label="Versie"
            value={version}
            onChange={setVersion}
            options={regulation.versions.map((v) => ({
              value: v.valid_from,
              label: formatDate(v.valid_from),
            }))}
            required
          />
          <DateInput
            label="Gaat in op"
            value={effectiveFrom}
            onChange={setEffectiveFrom}
            required
          />
        </FormSheet>
      ) : null}

      {regulation ? (
        <FormSheet
          open={sheet === 'choose'}
          title="Regeling kiezen"
          submitText="Kies"
          busy={choose.isPending}
          error={sheet === 'choose' ? error : null}
          onClose={() => setSheet(null)}
          onSubmit={submitChoose}
        >
          <SelectInput
            label="Regeling"
            value={choice}
            onChange={setChoice}
            options={regulation.available.map((id) => ({ value: id, label: id }))}
            required
          />
        </FormSheet>
      ) : null}
    </>
  );
}
