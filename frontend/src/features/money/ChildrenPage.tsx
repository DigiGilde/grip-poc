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
  Section,
  Stack,
  StateNotice,
} from '@/ui/layout';
import {
  assignmentRow,
  childProblemText,
  childrenKey,
  fetchChildren,
  type Child,
  type ChildAssignment,
} from './children';

const GROUPS: { key: 'running' | 'potential' | 'done'; title: string }[] = [
  { key: 'running', title: 'Lopend' },
  { key: 'potential', title: 'Potentieel' },
  { key: 'done', title: 'Afgerond' },
];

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
  const groups = GROUPS.map((group) => ({ ...group, rows: child[group.key] })).filter(
    (group): group is typeof group & { rows: ChildAssignment[] } => group.rows.length > 0,
  );
  const hasTotals = child.budgeted_cents != null && child.used_cents != null;
  return (
    <Section
      title={child.name}
      {...(child.as_of ? { description: `Stand van ${formatDate(child.as_of)}` } : {})}
    >
      <Stack>
        {groups.length === 0 && <EmptyNotice text="Er zijn geen opdrachten" />}
        {groups.map((group) => (
          <Section key={group.key} title={group.title} level={3}>
            {group.key === 'running' && hasTotals && (
              <KeyFigures
                label={`Lopende opdrachten van ${child.name}`}
                figures={[
                  { label: 'Begroot', value: formatEuro(child.budgeted_cents) },
                  { label: 'Uitgeput', value: formatEuro(child.used_cents) },
                ]}
              />
            )}
            <LinkRows
              label={`${group.title}, ${child.name}`}
              rows={group.rows.map((item, index) => assignmentRow(item, index, group.key))}
            />
          </Section>
        ))}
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
      {query.isSuccess && children.length === 0 && <EmptyNotice text="Er zijn geen onderdelen" />}
      {children.map((child, index) => (
        <ChildSection key={`${index}-${child.name}`} child={child} />
      ))}
    </Page>
  );
}
