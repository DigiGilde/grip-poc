import { useQuery } from '@tanstack/react-query';
import { useAuth } from '@/auth/context';
import { useAdminBack } from '@/layout/useAdminBack';
import { useInstance } from '@/layout/useInstance';
import { formatDate } from '@/lib/format';
import { todayIso } from '@/lib/today';
import { PATHS } from '@/paths';
import { MANDATE_REGULATION_READER } from '@/routes';
import { EmptyNotice, LoadError, Loading, Page, Section, Stack } from '@/ui/layout';
import {
  adoptionInForce,
  cannotCalculate,
  changedVersions,
  fetchMandateRegulation,
  fetchMandateVersion,
  functionText,
  mandateKeys,
  maximumText,
  shortHash,
  shownVersion,
  type MandateAdoption,
  type MandateRegulation,
  type MandateVersionDetail,
} from './api';
import { MandateAgenciesSection } from './MandateAgenciesSection';
import { CANNOT_CALCULATE, TrialSection } from './TrialSection';
import './register';

const FOR_READERS = 'De mandaatregeling is voor de eigenaar van de organisatie en de beheerder.';

function headLine(regulation: MandateRegulation, today: string): string | undefined {
  if (!regulation.regulation_id) return undefined;
  const name = regulation.name || regulation.regulation_id;
  const parts = [
    regulation.organisation_part ? `${name} voor ${regulation.organisation_part}` : name,
  ];
  if (regulation.head_function) parts.push(`met als hoofd de ${regulation.head_function}`);
  const adoption = adoptionInForce(regulation, today);
  if (adoption) parts.push(`geldt sinds ${formatDate(adoption.effective_from)}`);
  return `${parts.join(', ')}.`;
}

function adoptedBy(adoption: MandateAdoption): string {
  return adoption.adopted_by_id === null
    ? 'Vastgesteld door het platform'
    : `Vastgesteld door ${adoption.function_title}`;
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
          const adoptions = regulation.adoptions
            .filter((a) => a.version === version.valid_from)
            .sort((a, b) => a.effective_from.localeCompare(b.effective_from));
          const latest = adoptions[adoptions.length - 1];
          return (
            <nldd-table-row key={version.valid_from}>
              <nldd-text-cell text={formatDate(version.valid_from)} />
              <nldd-text-cell text={shortHash(version.sha256)} />
              <nldd-text-cell
                text={
                  adoptions.length > 0
                    ? `Vanaf ${adoptions.map((a) => formatDate(a.effective_from)).join(', ')}`
                    : ''
                }
                {...(latest ? { 'supporting-text': adoptedBy(latest) } : {})}
              />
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
      <nldd-accordion>
        {detail.articles.map((article) => (
          <nldd-accordion-item key={article.number} text={`Artikel ${article.number}`}>
            <nldd-text>
              <p>{article.text}</p>
            </nldd-text>
          </nldd-accordion-item>
        ))}
        <nldd-accordion-item text="Machineleesbare regeling">
          <nldd-code-viewer language="yaml" wrap>
            {detail.source}
          </nldd-code-viewer>
        </nldd-accordion-item>
      </nldd-accordion>
    </Section>
  );
}

function FunctionsTable({ detail, inForce }: { detail: MandateVersionDetail; inForce: boolean }) {
  return (
    <Section title="Mandaat per functie" description={versionDescription(detail, inForce)}>
      <nldd-table
        accessible-label="Mandaat per functie"
        columns="minmax(160px,2fr) minmax(160px,1fr)"
      >
        <nldd-table-row slot="header">
          <nldd-text-cell text="Functie" />
          <nldd-text-cell text="Tot" horizontal-alignment="right" />
        </nldd-table-row>
        {detail.functions.map((row) => (
          <nldd-table-row key={row.function_title}>
            <nldd-text-cell text={functionText(row.function_title)} />
            <nldd-text-cell
              text={row.in_regulation ? maximumText(row.maximum_cents) : 'Geen mandaat'}
              horizontal-alignment="right"
            />
          </nldd-table-row>
        ))}
      </nldd-table>
    </Section>
  );
}

function SourcesSection({ regulation }: { regulation: MandateRegulation }) {
  const groups = [...new Set(regulation.sources.map((source) => source.regulation))];
  return (
    <Section title="Bronnen">
      <Stack gap="group">
        {groups.map((group) => (
          <Stack key={group} gap="close">
            <nldd-text>
              <p>{group}</p>
            </nldd-text>
            {regulation.sources
              .filter((source) => source.regulation === group)
              .map((source) => (
                <nldd-link
                  key={source.url}
                  href={source.url}
                  text={source.label}
                  accessible-label={source.title}
                  target="_blank"
                  rel="noopener noreferrer"
                />
              ))}
          </Stack>
        ))}
      </Stack>
    </Section>
  );
}

/**
 * Which mandate regulation decides who may accept a received quote, where it
 * comes from, what it says per function, and a trial with the engine. For the
 * owner of the organisation and the beheerder; the platform sets and adopts it.
 */
export function MandateRegulationPage() {
  const instance = useInstance();
  const adminBack = useAdminBack();
  const { state } = useAuth();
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

  const today = todayIso();

  return (
    <Page
      kind="document"
      title="Mandaatregeling"
      instanceName={instance?.name}
      spacing="sections"
      back={back}
      {...(regulation ? { lead: headLine(regulation, today) } : {})}
    >
      {query.isPending ? <Loading /> : null}
      {query.isError ? (
        <LoadError error={query.error} retry={() => void query.refetch()} who={FOR_READERS} />
      ) : null}
      {regulation && !chosen ? (
        <EmptyNotice
          text="Er is nog geen mandaatregeling ingericht"
          supportingText="Het platform richt de regeling in."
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
          {regulation.sources.length > 0 ? <SourcesSection regulation={regulation} /> : null}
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
      {regulation ? <MandateAgenciesSection /> : null}
    </Page>
  );
}
