import { formatDate, formatEuro } from '@/lib/format';
import { OpenCell, OpenRow } from '@/ui/RowActions';
import { LoadError } from '@/ui/layout';
import type { PurchaseInvoice } from './api';
import { fitsText, invoiceState, isOpenInvoice } from './costText';

interface PurchaseInvoiceTableProps {
  description: string;
  invoices: PurchaseInvoice[];
  /** The list could not be read: say so, with a way to try again. */
  failure: { error: unknown; retry: () => void } | null;
  /** The address that opens one invoice in its panel. */
  hrefOf: (invoice: PurchaseInvoice) => string;
  onOpen: (invoice: PurchaseInvoice) => void;
}

/**
 * The purchase invoices of a cost item, newest first as the server gives
 * them: who sent it, its number and date, its stand, and the amount with
 * whether it fits the budget while it is still on its way.
 */
export function PurchaseInvoiceTable({
  description,
  invoices,
  failure,
  hrefOf,
  onOpen,
}: PurchaseInvoiceTableProps) {
  if (failure) return <LoadError error={failure.error} retry={failure.retry} />;
  return (
    <nldd-table
      accessible-label={`Opgevoerde facturen van ${description}`}
      columns="minmax(200px,1fr) 200px"
      sm-columns="minmax(0,1fr) 110px"
    >
      <nldd-table-row slot="header">
        <nldd-text-cell text="Factuur" />
        <nldd-text-cell text="Bedrag" horizontal-alignment="right" />
      </nldd-table-row>
      {invoices.map((invoice) => {
        const state = invoiceState(invoice);
        const open = () => onOpen(invoice);
        const fits = isOpenInvoice(invoice) ? fitsText(invoice.fits_budget) : null;
        const amount = formatEuro(invoice.amount_cents);
        return (
          <OpenRow key={invoice.id} onOpen={open}>
            <OpenCell
              text={invoice.supplier}
              supportingText={`${invoice.invoice_number} · ${formatDate(invoice.invoice_date)}`}
              href={hrefOf(invoice)}
              onOpen={open}
              accessibleLabel={`Open factuur ${invoice.invoice_number} van ${invoice.supplier}`}
              {...(fits && !invoice.fits_budget ? { narrowText: fits } : {})}
            >
              <nldd-badge size="sm" color={state.color} text={state.text} />
            </OpenCell>
            <nldd-text-cell
              text={amount}
              {...(fits ? { 'supporting-text': fits } : {})}
              horizontal-alignment="right"
              hide-below="md"
            />
            {/* Narrow, the name needs the room: only a misfit is said, under it. */}
            <nldd-text-cell text={amount} horizontal-alignment="right" hide-above="sm" />
          </OpenRow>
        );
      })}
      <nldd-inline-dialog slot="empty" text="Nog geen facturen opgevoerd" />
    </nldd-table>
  );
}
