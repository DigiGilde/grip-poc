import { useQuery } from '@tanstack/react-query';
import { formatDate, formatEuro } from '@/lib/format';
import { useInstance } from '@/layout/useInstance';
import { PATHS } from '@/paths';
import { LinkRows } from '@/ui/LinkRows';
import {
  EmptyNotice,
  KeyFigures,
  LoadError,
  Loading,
  Page,
  Quiet,
  Section,
  Stack,
  StateNotice,
} from '@/ui/layout';
import {
  agencyGroupRows,
  agencyUnitFigures,
  agencyUnitRows,
  assignmentRow,
  childProblemText,
  childrenKey,
  fetchChildren,
  type Agency,
  type Child,
  type ChildAssignment,
} from './children';

const GROUPS: { key: 'running' | 'potential' | 'done'; title: string }[] = [
  { key: 'running', title: 'Lopend' },
  { key: 'potential', title: 'Potentieel' },
  { key: 'done', title: 'Afgerond' },
];

function RunningFigures({ child }: { child: Child }) {
  if (child.budgeted_cents == null || child.used_cents == null) return null;
  return (
    <KeyFigures
      label={`Lopende opdrachten van ${child.name}`}
      figures={[
        { label: 'Begroot', value: formatEuro(child.budgeted_cents) },
        { label: 'Uitgeput', value: formatEuro(child.used_cents) },
      ]}
    />
  );
}

function nonEmptyGroups(child: Child) {
  return GROUPS.map((group) => ({ ...group, rows: child[group.key] })).filter(
    (group): group is typeof group & { rows: ChildAssignment[] } => group.rows.length > 0,
  );
}

function ChildGroups({ child }: { child: Child }) {
  const groups = nonEmptyGroups(child);
  return (
    <>
      {groups.length === 0 && <EmptyNotice text="Er zijn geen opdrachten" />}
      {groups.map((group) => (
        <Section key={group.key} title={group.title} level={3}>
          {group.key === 'running' && <RunningFigures child={child} />}
          <LinkRows
            label={`${group.title}, ${child.name}`}
            rows={group.rows.map((item, index) => assignmentRow(item, index, group.key))}
          />
        </Section>
      ))}
    </>
  );
}

function ChildSection({ child }: { child: Child }) {
  const { problem } = child;
  if (problem) {
    const { text, reason } = childProblemText(child.name, problem);
    return (
      <Section title={child.name}>
        <StateNotice state="unreachable" text={text} detail={reason} />
      </Section>
    );
  }
  return (
    <Section
      title={child.name}
      {...(child.as_of ? { description: `Stand van ${formatDate(child.as_of)}` } : {})}
    >
      <Stack>
        <ChildGroups child={child} />
      </Stack>
    </Section>
  );
}

function AgencySection({ agency }: { agency: Agency }) {
  const { problem } = agency;
  if (problem) {
    const { text, reason } = childProblemText(agency.name, problem);
    return (
      <Section title={agency.name}>
        <StateNotice state="unreachable" text={text} detail={reason} />
      </Section>
    );
  }
  const clientRows = agencyGroupRows(agency.by_client);
  const units = agencyUnitRows(agency.by_unit);
  const own = nonEmptyGroups(agency);
  return (
    <Section
      title={agency.name}
      {...(agency.as_of ? { description: `Stand van ${formatDate(agency.as_of)}` } : {})}
    >
      <Stack>
        {own.length === 0 && clientRows.length === 0 && units.length === 0 && (
          <EmptyNotice text="Er zijn geen opdrachten" />
        )}
        {own.length > 0 && (
          <Section title="Van ons" level={3}>
            <Stack>
              {own.some((group) => group.key === 'running') && <RunningFigures child={agency} />}
              {own.map((group) => (
                <Stack key={group.key}>
                  <Quiet>{group.title}</Quiet>
                  <LinkRows
                    label={`${group.title}, ${agency.name}`}
                    rows={group.rows.map((item, index) => assignmentRow(item, index, group.key))}
                  />
                </Stack>
              ))}
            </Stack>
          </Section>
        )}
        {clientRows.length > 0 && (
          <Section title="Andere opdrachtgevers" level={3}>
            <LinkRows label={`Andere opdrachtgevers, ${agency.name}`} rows={clientRows} />
          </Section>
        )}
        {units.length > 0 && (
          <Section title="Per merk" level={3}>
            {units.map(({ row, unit }) => {
              const figures = agencyUnitFigures(unit);
              return (
                <Stack key={row.key}>
                  <LinkRows label={`${row.text}, ${agency.name}`} rows={[row]} />
                  {figures && (
                    <KeyFigures label={`Lopende opdrachten van ${row.text}`} figures={figures} />
                  )}
                </Stack>
              );
            })}
          </Section>
        )}
      </Stack>
    </Section>
  );
}

/** Onderdelen: the assignments of the child instances, read from them on each visit. */
export function ChildrenPage() {
  const instance = useInstance();
  const query = useQuery({
    queryKey: childrenKey,
    queryFn: fetchChildren,
    staleTime: 0,
    refetchOnMount: 'always',
  });
  const children = query.data?.children ?? [];
  const agencies = query.data?.agencies ?? [];
  return (
    <Page
      kind="list"
      title="Onderdelen"
      instanceName={instance?.name}
      back={{ href: PATHS.money, text: 'Terug naar Geld' }}
      spacing="sections"
    >
      {query.isPending && <Loading />}
      {query.isError && <LoadError error={query.error} retry={() => void query.refetch()} />}
      {query.isSuccess && children.length === 0 && agencies.length === 0 && (
        <EmptyNotice text="Er zijn geen onderdelen" />
      )}
      {children.map((child, index) => (
        <ChildSection key={`${index}-${child.name}`} child={child} />
      ))}
      {agencies.map((agency, index) => (
        <AgencySection key={`${index}-${agency.name}`} agency={agency} />
      ))}
    </Page>
  );
}
