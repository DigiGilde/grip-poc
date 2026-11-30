import { formatDate } from '@/lib/format';
import { ROW_ACTIONS_COLUMN, RowActions, RowActionsHeader, type RowAction } from '@/ui/RowActions';
import { functionText, maximumText, type MandateLink } from './api';

interface ChainTableProps<Link extends MandateLink> {
  label: string;
  links: readonly Link[];
  /** Adds the column Sinds, before the amount: a right-aligned amount last keeps its distance. */
  since?: boolean;
  /** What a link can do besides being read; adds the actions column when any link has one. */
  actions?: (link: Link) => RowAction[];
}

/** The links of a chain from the decree down: function, person and how far the mandate reaches. */
export function ChainTable<Link extends MandateLink>({
  label,
  links,
  since = false,
  actions,
}: ChainTableProps<Link>) {
  const withActions = actions !== undefined && links.some((link) => actions(link).length > 0);
  const columns = [
    'minmax(160px,1fr)',
    'minmax(160px,1fr)',
    ...(since ? ['minmax(100px,120px)'] : []),
    'minmax(120px,1fr)',
    ...(withActions ? [ROW_ACTIONS_COLUMN] : []),
  ].join(' ');
  return (
    <nldd-table accessible-label={label} columns={columns}>
      <nldd-table-row slot="header">
        <nldd-text-cell text="Functie" />
        <nldd-text-cell text="Persoon" />
        {since ? <nldd-text-cell text="Sinds" /> : null}
        <nldd-text-cell text="Tot" horizontal-alignment="right" />
        {withActions ? <RowActionsHeader /> : null}
      </nldd-table-row>
      {links.map((link) => (
        <nldd-table-row key={`${link.position}-${link.person_id}`}>
          <nldd-text-cell text={functionText(link.function_title)} />
          <nldd-text-cell text={link.person_name} />
          {since ? (
            <nldd-text-cell
              text={formatDate(link.since)}
              {...(link.until ? { 'supporting-text': `t/m ${formatDate(link.until)}` } : {})}
            />
          ) : null}
          <nldd-text-cell text={maximumText(link.maximum_cents)} horizontal-alignment="right" />
          {withActions ? (
            <RowActions name={`het ondermandaat van ${link.person_name}`} actions={actions(link)} />
          ) : null}
        </nldd-table-row>
      ))}
    </nldd-table>
  );
}
