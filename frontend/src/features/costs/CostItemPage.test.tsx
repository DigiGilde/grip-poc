import { fireEvent, waitFor } from '@testing-library/react';
import { useEffect, useState } from 'react';
import { Route, Routes } from 'react-router-dom';
import { afterEach, describe, expect, it, vi } from 'vitest';
import { texts } from '@/features/team/ui/testing';
import { renderApp } from '@/test/utils';
import type { CostItem, PurchaseInvoice, PurchaseInvoiceList } from './api';
import { CostItemPage } from './CostItemPage';
import { ItemSheet } from './CostSheets';

const RECEIVED = {
  id: 'l-1',
  reference: 'HOST-26-01',
  description: null,
  kind: 'actual' as const,
  amount_cents: 375000,
  period: '2026-01-01',
  attachments: [
    {
      id: 'a-1',
      filename: 'factuur-januari.pdf',
      content_type: 'application/pdf',
      size_bytes: 86016,
      uploaded_at: '2026-02-02T09:00:00Z',
      uploaded_by_name: 'Een beheerder',
    },
  ],
};

const ITEM: CostItem = {
  id: 'c-1',
  description: 'Hostingcontract',
  budgeted_cents: 1500000,
  forecast_cents: 1500000,
  actual_cents: 750000,
  estimate_cents: 750000,
  variance_cents: 0,
  covered_cents: 1200000,
  uncovered_cents: 300000,
  pct_total: '80.00',
  uncovered_pct: '20.00',
  hidden_coverage_pct: '0',
  executor_organisation_id: null,
  executor_name: null,
  reference_state: null,
  change_state: null,
  requested_by_name: null,
  executor_lines: [],
  invoice_lines: [
    {
      ...RECEIVED,
      id: 'l-3',
      reference: 'HOST-26-03',
      kind: 'estimate',
      period: '2026-10-01',
      attachments: [],
      amount_cents: 750000,
    },
    { ...RECEIVED, id: 'l-2', reference: 'HOST-26-02', period: '2026-04-01', attachments: [] },
    RECEIVED,
  ],
  coverages: [
    {
      budget_line_id: 'b-1',
      budget_line_description: 'Hosting en licenties',
      assignment_id: 'as-1',
      assignment_name: 'Opdracht Alfa 2026',
      pct: '30.00',
      amount_cents: 450000,
      may_edit: true,
    },
    {
      budget_line_id: 'b-2',
      budget_line_description: 'Hosting 2026',
      assignment_id: 'as-2',
      assignment_name: 'Opdracht Delta 2026-2027',
      pct: '50.00',
      amount_cents: 750000,
      may_edit: false,
    },
  ],
  may_edit: true,
};

/** A cost item Voorbeeldgilde keeps, read there just now. */
const REFERENCE: CostItem = {
  ...ITEM,
  description: 'Zaalhuur',
  executor_organisation_id: 'o-1',
  executor_name: 'Voorbeeldgilde',
  reference_state: 'found',
  invoice_lines: [],
  executor_lines: [
    {
      reference: null,
      description: 'Catering',
      kind: 'estimate',
      amount_cents: 750000,
      period: '2026-05-01',
    },
    {
      reference: 'ZAAL-26-04',
      description: null,
      kind: 'actual',
      amount_cents: 750000,
      period: '2026-04-01',
    },
  ],
};

/** Asked of Voorbeeldgilde, not made there yet: only the asked budget is known. */
const ASKED: CostItem = {
  ...REFERENCE,
  budgeted_cents: 450000,
  forecast_cents: null,
  actual_cents: null,
  estimate_cents: null,
  variance_cents: null,
  covered_cents: null,
  uncovered_cents: null,
  reference_state: 'waiting',
  executor_lines: [],
  coverages: ITEM.coverages.map((coverage) => ({ ...coverage, amount_cents: null })),
};

const EXECUTORS = { items: [{ organisation_id: 'o-1', name: 'Voorbeeldgilde' }] };

const OPTIONS = {
  items: [
    {
      budget_line_id: 'b-9',
      description: 'Materieel',
      kind: 'material',
      assignment_id: 'as-1',
      assignment_name: 'Opdracht Alfa 2026',
    },
  ],
};

afterEach(() => vi.unstubAllGlobals());

interface Call {
  method: string;
  url: string;
  body?: string;
}

const NO_INVOICES: PurchaseInvoiceList = { items: [], may_record: false };

async function renderPage(
  item: CostItem,
  refuse?: { status: number; detail: string },
  {
    invoices = NO_INVOICES,
    path = '/geld/kosten/c-1',
  }: { invoices?: PurchaseInvoiceList | 'fail'; path?: string } = {},
) {
  const calls: Call[] = [];
  vi.stubGlobal(
    'fetch',
    vi.fn((input: RequestInfo | URL, init?: RequestInit) => {
      const url = String(input);
      const method = init?.method ?? 'GET';
      calls.push({ method, url, body: typeof init?.body === 'string' ? init.body : undefined });
      if (invoices === 'fail' && url.startsWith('/api/costs/c-1/purchase-invoices')) {
        return Promise.resolve(
          new Response(JSON.stringify({ title: 'Fout', status: 500, detail: 'Kapot' }), {
            status: 500,
            headers: { 'Content-Type': 'application/problem+json' },
          }),
        );
      }
      if (method === 'PUT' && refuse) {
        return Promise.resolve(
          new Response(
            JSON.stringify({ title: 'Fout', status: refuse.status, detail: refuse.detail }),
            {
              status: refuse.status,
              headers: { 'Content-Type': 'application/problem+json' },
            },
          ),
        );
      }
      const body = url.startsWith('/api/costs/coverage-options')
        ? OPTIONS
        : url.startsWith('/api/costs/executor-options')
          ? EXECUTORS
          : url.startsWith('/api/costs/c-1/purchase-invoices')
            ? invoices
            : item;
      return Promise.resolve(
        new Response(JSON.stringify(body), {
          status: 200,
          headers: { 'Content-Type': 'application/json' },
        }),
      );
    }),
  );
  const view = renderApp(
    <Routes>
      <Route path="/geld/kosten/:costItemId" element={<CostItemPage />} />
    </Routes>,
    { path },
  );
  await waitFor(() => expect(view.container.querySelector('nldd-table')).not.toBeNull());
  return { page: view.container, calls };
}

/** Amounts carry a non-breaking space after the euro sign; read them with a plain one. */
const plain = (text: string | null | undefined) => (text ?? '').replace(/\u00a0/g, ' ');

const button = (root: ParentNode, text: string) =>
  [...root.querySelectorAll('nldd-button')].find((el) => el.getAttribute('text') === text);

const openSheet = () => document.body.querySelector<HTMLElement>('nldd-sheet[open]');

describe('CostItemPage', () => {
  it('leads with three figures and says the variance in words', async () => {
    const { page } = await renderPage(ITEM);
    const figures = [...page.querySelectorAll('.grip-figure')].map((el) => el.textContent);
    expect(figures).toHaveLength(3);
    expect(figures[0]).toContain('Begroot');
    expect(figures[1]).toContain('Verwacht totaal');
    expect(figures[2]).toContain('Afwijking');
    expect(figures[2]).toContain('Precies begroot');
    expect(page.querySelector('.grip-figure--attention')).toBeNull();
    expect(page.innerHTML.toLowerCase()).not.toContain('prognose');
  });

  it('flags an overrun in the headline', async () => {
    const { page } = await renderPage({
      ...ITEM,
      forecast_cents: 1600000,
      variance_cents: -100000,
    });
    expect(page.querySelector('.grip-figure--attention')?.textContent).toContain('Overschrijding');
  });

  it('draws what came in and what is expected against the budget, with the values as text', async () => {
    const { page } = await renderPage(ITEM);
    const bars = page.querySelectorAll('.cost-bar');
    expect(bars).toHaveLength(2);
    const forecast = bars[0] as HTMLElement;
    expect(plain(forecast.querySelector('[role="img"]')?.getAttribute('aria-label'))).toBe(
      'Ontvangen € 7.500, nog verwacht € 7.500, begroot € 15.000',
    );
    expect(forecast.querySelectorAll('.cost-bar__track .cost-seg')).toHaveLength(2);
    expect(forecast.querySelector('.cost-bar__mark')).not.toBeNull();
    expect(plain(forecast.querySelector('.cost-legend')?.textContent)).toContain(
      'Nog verwacht € 7.500',
    );
  });

  it('marks what nobody pays for as a part of its own, with the amount', async () => {
    const { page } = await renderPage(ITEM);
    const coverage = page.querySelectorAll('.cost-bar')[1] as HTMLElement;
    const segments = [...coverage.querySelectorAll('.cost-bar__track .cost-seg')];
    expect(
      segments.map((el) => el.getAttribute('data-kind') ?? el.getAttribute('data-step')),
    ).toEqual(['1', '2', 'uncovered']);
    expect(plain(coverage.querySelector('.cost-legend__attention')?.textContent)).toContain(
      'Ongedekt € 3.000 (20%)',
    );
    expect(plain(coverage.querySelector('[role="img"]')?.getAttribute('aria-label'))).toBe(
      'Gedekt € 12.000 (80%), ongedekt € 3.000 (20%)',
    );
  });

  it('lists the invoices in the order of time, the expected one marked', async () => {
    const { page } = await renderPage(ITEM);
    const table = page.querySelectorAll('nldd-table')[0] as HTMLElement;
    const rows = [...table.querySelectorAll('nldd-table-row:not([slot])')];
    expect(rows.map((row) => row.querySelector('nldd-link')?.getAttribute('text'))).toEqual([
      'HOST-26-01',
      'HOST-26-02',
      'HOST-26-03',
    ]);
    expect(
      rows.map((row) => row.querySelector('nldd-badge')?.getAttribute('text') ?? null),
    ).toEqual([null, null, 'Verwacht']);
  });

  it('shows a document as a download, and says it is missing only on a received invoice', async () => {
    const { page } = await renderPage(ITEM);
    const table = page.querySelectorAll('nldd-table')[0] as HTMLElement;
    const download = table.querySelector('nldd-link[start-icon="download"]');
    expect(download?.getAttribute('href')).toBe('/api/costs/c-1/invoice-lines/l-1/attachments/a-1');
    expect(download?.getAttribute('accessible-label')).toBe('Download factuur-januari.pdf, 84 kB');
    const missing = texts(
      table,
      'nldd-table-row:not([slot]) nldd-text-cell[size="sm"]',
    );
    expect(missing).toEqual(['Bijlage ontbreekt', '']);
    expect(page.innerHTML).not.toContain('Geen bijlage');
  });

  it('has one primary action and opens no form by default', async () => {
    const { page } = await renderPage(ITEM);
    const primary = [...page.querySelectorAll('nldd-button[appearance="primary"]')];
    expect(primary.map((el) => el.getAttribute('text'))).toEqual(['Voeg factuur toe']);
    expect(openSheet()).toBeNull();
    expect(page.querySelector('nldd-table nldd-button')).toBeNull();
    expect(texts(page, 'nldd-title[heading-level="2"]')).toEqual(['Facturen', 'Dekking']);
  });

  it('opens an invoice from its row, with its attachments, and validates on submit', async () => {
    const { page, calls } = await renderPage(ITEM);
    fireEvent.click(page.querySelector('nldd-table nldd-link[text="HOST-26-01"]') as Element);
    await waitFor(() => expect(openSheet()).not.toBeNull());
    const sheet = openSheet() as HTMLElement;
    expect(sheet.querySelector('nldd-top-title-bar')?.getAttribute('text')).toBe(
      'Factuur HOST-26-01',
    );
    expect(sheet.querySelector('nldd-list nldd-link')?.getAttribute('text')).toBe(
      'factuur-januari.pdf',
    );
    expect(sheet.querySelector('nldd-file-field')).not.toBeNull();
    expect(sheet.querySelector('nldd-banner')).toBeNull();

    fireEvent.click(button(page, 'Voeg factuur toe') as Element);
    await waitFor(() =>
      expect(openSheet()?.querySelector('nldd-top-title-bar')?.getAttribute('text')).toBe(
        'Nieuwe factuur',
      ),
    );
    const form = openSheet()?.querySelector('nldd-form') as HTMLElement;
    fireEvent(form, new Event('submit', { cancelable: true }));
    await waitFor(() =>
      expect(openSheet()?.querySelector('nldd-banner')?.getAttribute('text')).toBe(
        'Vul een bedrag in euro in.',
      ),
    );
    expect(calls.some((call) => call.method === 'POST')).toBe(false);
  });

  it('asks before deleting an invoice and says what goes with it', async () => {
    const { page, calls } = await renderPage(ITEM);
    const item = [...page.querySelectorAll('nldd-icon-button')].find((el) =>
      el.getAttribute('accessible-label')?.startsWith('Verwijder factuur'),
    ) as HTMLElement;
    expect(item).toHaveAttribute('appearance', 'critical-transparent');
    fireEvent.click(item);
    expect(calls.some((call) => call.method === 'DELETE')).toBe(false);
    const dialog = [...document.body.querySelectorAll('nldd-modal-dialog[open]')].find((el) =>
      el.getAttribute('text')?.includes("Factuur 'HOST-26-01'"),
    ) as HTMLElement;
    expect(dialog).toHaveAttribute(
      'supporting-text',
      expect.stringContaining('1 bijlage wordt mee verwijderd'),
    );
    fireEvent.click(button(dialog, 'Verwijder factuur') as Element);
    await waitFor(() =>
      expect(calls).toContainEqual(
        expect.objectContaining({ method: 'DELETE', url: '/api/costs/c-1/invoice-lines/l-1' }),
      ),
    );
  });

  it('names per share the assignment and its budget line, with a way to its finances', async () => {
    const { page } = await renderPage(ITEM);
    const table = page.querySelectorAll('nldd-table')[1] as HTMLElement;
    const links = [...table.querySelectorAll('nldd-link')];
    expect(links.map((el) => el.getAttribute('text'))).toEqual([
      'Opdracht Alfa 2026',
      'Opdracht Delta 2026-2027',
    ]);
    expect(links[0]?.getAttribute('href')).toBe('/opdrachten/as-1/begroting');
    expect(table.textContent).toContain('Hosting en licenties');
    expect(table.textContent).toContain('Ongedekt');
    // Only the share on an assignment the reader manages can be changed.
    const menus = [...table.querySelectorAll('nldd-icon-button')];
    expect(menus).toHaveLength(1);
  });

  it('starts dividing the remainder from the share nobody covers', async () => {
    const { page, calls } = await renderPage(ITEM);
    await waitFor(() => expect(button(page, 'Verdeel het restant')).toBeDefined());
    fireEvent.click(button(page, 'Verdeel het restant') as Element);
    await waitFor(() => expect(openSheet()).not.toBeNull());
    const sheet = openSheet() as HTMLElement;
    expect(sheet.querySelector('nldd-text-field')?.getAttribute('value')).toBe('20');
    expect(texts(sheet, 'nldd-button')).toEqual(['Leg dekking vast']);
    expect(calls.some((call) => call.method === 'PUT')).toBe(false);
  });

  it('shows a refusal of the server at the share field', async () => {
    const refusal = 'De dekking van deze kostenpost komt op 110 procent; meer dan 100 kan niet.';
    const { page, calls } = await renderPage(ITEM, { status: 422, detail: refusal });
    const change = [...page.querySelectorAll('nldd-menu-item')].find(
      (el) => el.getAttribute('text') === 'Wijzig aandeel',
    ) as HTMLElement;
    fireEvent(change, new Event('select'));
    await waitFor(() => expect(openSheet()).not.toBeNull());
    const sheet = openSheet() as HTMLElement;
    expect(sheet.querySelector('nldd-text-field')?.getAttribute('value')).toBe('30');
    fireEvent(
      sheet.querySelector('nldd-form') as HTMLElement,
      new Event('submit', { cancelable: true }),
    );
    await waitFor(() => expect(calls.some((call) => call.method === 'PUT')).toBe(true));
    await waitFor(() =>
      expect(sheet.querySelector('nldd-validation-item')?.textContent).toBe(refusal),
    );
    expect(sheet.querySelector('nldd-text-field')?.hasAttribute('invalid')).toBe(true);
    expect(sheet.querySelector('nldd-banner')).toBeNull();
  });

  it('offers a reader no action and says once who can change', async () => {
    const { page } = await renderPage({
      ...ITEM,
      may_edit: false,
      coverages: ITEM.coverages.map((coverage) => ({ ...coverage, may_edit: false })),
    });
    expect(page.querySelector('nldd-toolbar nldd-button')).toBeNull();
    expect(page.querySelector('nldd-icon-button')).toBeNull();
    expect(page.querySelector('nldd-table nldd-link[href="#"]')).toBeNull();
    expect(page.textContent).toContain(
      'Wijzigen kan een manager van een opdracht die de kostenpost dekt, of de beheerder.',
    );
    // The document itself stays within reach.
    expect(page.querySelector('nldd-link[start-icon="download"]')).not.toBeNull();
  });

  it('shows a found reference with the invoices of its executor, only to read', async () => {
    const { page } = await renderPage(REFERENCE);
    expect(page.textContent).toContain('Uitgevoerd door Voorbeeldgilde');
    expect(page.querySelectorAll('.grip-figure')).toHaveLength(3);
    expect(button(page, 'Voeg factuur toe')).toBeUndefined();
    const primary = [...page.querySelectorAll('nldd-button[appearance="primary"]')];
    expect(primary.map((el) => el.getAttribute('text'))).toEqual(['Wijzig gegevens']);
    const invoices = page.querySelectorAll('nldd-table')[0] as HTMLElement;
    expect(invoices).toHaveAttribute('accessible-label', 'Facturen van Zaalhuur');
    const names = [...invoices.querySelectorAll('nldd-table-row:not([slot]) nldd-text:not([size])')];
    expect(names.map((el) => el.textContent)).toEqual(['ZAAL-26-04', 'Catering']);
    expect(invoices.querySelector('nldd-link')).toBeNull();
    expect(invoices.querySelector('nldd-icon-button')).toBeNull();
    expect(invoices.innerHTML).not.toContain('Bijlage');
    const remove = [...page.querySelectorAll('nldd-icon-button')].find(
      (el) => el.getAttribute('accessible-label') === 'Verwijder kostenpost Zaalhuur',
    );
    expect(remove).toHaveAttribute('appearance', 'critical-transparent');
  });

  it.each([
    ['waiting', 'Wijziging gevraagd, wacht op Voorbeeldgilde'],
    ['refused', 'Wijziging geweigerd door Voorbeeldgilde'],
    ['undelivered', 'Wijziging niet aangekomen bij Voorbeeldgilde'],
  ] as const)('says what became of a change the executor has not applied (%s)', async (state, text) => {
    const { page } = await renderPage({ ...REFERENCE, change_state: state });
    expect(page.textContent).toContain('Uitgevoerd door Voorbeeldgilde');
    expect(page.textContent).toContain(text);
  });

  it('shows what was asked of an executor that has not made it yet', async () => {
    const { page } = await renderPage(ASKED);
    expect(page.textContent).toContain('Wacht op Voorbeeldgilde');
    const figures = [...page.querySelectorAll('.grip-figure')].map((el) => plain(el.textContent));
    expect(figures).toHaveLength(1);
    expect(figures[0]).toContain('Begroot');
    expect(figures[0]).toContain('€ 4.500');
    expect(page.querySelector('.cost-bar')).toBeNull();
    expect(texts(page, 'nldd-title[heading-level="2"]')).toEqual(['Dekking']);
    expect(button(page, 'Voeg factuur toe')).toBeUndefined();
  });

  it.each([
    ['refused', 'Geweigerd door Voorbeeldgilde'],
    ['undelivered', 'Niet aangekomen bij Voorbeeldgilde'],
  ] as const)('names a request that came to nothing (%s)', async (state, text) => {
    const { page } = await renderPage({ ...ASKED, reference_state: state });
    expect(page.textContent).toContain(text);
    expect(button(page, 'Voeg factuur toe')).toBeUndefined();
  });

  it('shows no amount at all when the executor cannot be read', async () => {
    const { page } = await renderPage({
      ...ASKED,
      description: '',
      budgeted_cents: null,
      reference_state: 'unreachable',
    });
    expect(page.textContent).toContain('Niet op te halen bij Voorbeeldgilde');
    expect(page.querySelector('.grip-figure')).toBeNull();
    expect(page.querySelector('.cost-bar')).toBeNull();
    expect(page.innerHTML).not.toContain('€');
    // The shares are this side's own: they stay, as percentages.
    const coverage = page.querySelector('nldd-table') as HTMLElement;
    expect(texts(coverage, 'nldd-table-row:not([slot]) nldd-text-cell')).toContain('30%');
  });

  it('asks before deleting a reference', async () => {
    const { page, calls } = await renderPage({ ...ASKED, reference_state: 'refused' });
    const remove = [...page.querySelectorAll('nldd-icon-button')].find(
      (el) => el.getAttribute('accessible-label') === 'Verwijder kostenpost Zaalhuur',
    ) as HTMLElement;
    fireEvent.click(remove);
    expect(calls.some((call) => call.method === 'DELETE')).toBe(false);
    const dialog = [...document.body.querySelectorAll('nldd-modal-dialog[open]')].find(
      (el) => el.getAttribute('text') === 'Deze kostenpost verwijderen?',
    ) as HTMLElement;
    fireEvent.click(button(dialog, 'Verwijder kostenpost') as Element);
    await waitFor(() =>
      expect(calls).toContainEqual(expect.objectContaining({ method: 'DELETE', url: '/api/costs/c-1' })),
    );
  });

  it('asks the executor for a change and offers no other executor', async () => {
    const { page, calls } = await renderPage(REFERENCE);
    fireEvent.click(button(page, 'Wijzig gegevens') as Element);
    await waitFor(() => expect(openSheet()).not.toBeNull());
    const sheet = openSheet() as HTMLElement;
    expect(sheet.textContent).toContain('Voorbeeldgilde past de wijziging toe');
    expect(texts(sheet, 'nldd-button')).toContain('Vraag wijziging');
    expect(sheet.querySelector('nldd-form-field[label="Uitgevoerd door"]')).toBeNull();
    expect(calls.some((call) => call.url.startsWith('/api/costs/executor-options'))).toBe(false);
  });

  it('offers an executor for an own item without invoices', async () => {
    const { page } = await renderPage({ ...ITEM, invoice_lines: [] });
    fireEvent.click(button(page, 'Wijzig gegevens') as Element);
    await waitFor(() =>
      expect(openSheet()?.querySelector('nldd-form-field[label="Uitgevoerd door"]')).not.toBeNull(),
    );
  });

  it('offers no executor for an own item with invoices', async () => {
    const { page, calls } = await renderPage(ITEM);
    fireEvent.click(button(page, 'Wijzig gegevens') as Element);
    await waitFor(() => expect(openSheet()).not.toBeNull());
    expect(openSheet()?.querySelector('nldd-form-field[label="Uitgevoerd door"]')).toBeNull();
    expect(calls.some((call) => call.url.startsWith('/api/costs/executor-options'))).toBe(false);
  });

  it('offers no executor for an own item with a responsible colleague', async () => {
    const { page, calls } = await renderPage({
      ...ITEM,
      invoice_lines: [],
      responsible_id: 'p-1',
      responsible_name: 'Priya Projectleider',
    });
    fireEvent.click(button(page, 'Wijzig gegevens') as Element);
    await waitFor(() => expect(openSheet()).not.toBeNull());
    expect(openSheet()?.querySelector('nldd-form-field[label="Uitgevoerd door"]')).toBeNull();
    expect(calls.some((call) => call.url.startsWith('/api/costs/executor-options'))).toBe(false);
  });

  it('says on the executor side who asked for the item, and keeps it an own item', async () => {
    const { page } = await renderPage({ ...ITEM, requested_by_name: 'Voorbeeldprogramma' });
    expect(page.textContent).toContain('Gevraagd door Voorbeeldprogramma');
    expect(page.textContent).not.toContain('Uitgevoerd door');
    expect(button(page, 'Voeg factuur toe')).toBeDefined();
    expect(
      page.querySelector('nldd-icon-button[accessible-label^="Verwijder kostenpost"]'),
    ).toBeNull();
  });
});

const INVOICE: PurchaseInvoice = {
  id: 'pi-1',
  version: 2,
  cost_item_id: 'c-1',
  supplier: 'Voorbeeld Hosting',
  invoice_number: 'VH-2026-031',
  invoice_date: '2026-03-02',
  amount_cents: 300000,
  obligation_kind: 'ict',
  status: 'awaiting',
  paid_on: null,
  fits_budget: true,
  approver_name: 'Dina Directeur',
  approver_reason: null,
  course: [
    { fact: 'inkoopfactuur_opgevoerd', on: '2026-03-03T09:00:00Z', by_name: 'Ada Administratie' },
  ],
  document: { filename: 'VH-2026-031.pdf', size_bytes: 86016 },
  may_declare_performance: true,
  may_approve: false,
  may_reject: true,
  may_overrule: false,
  may_retract_rejection: false,
  may_request_approval: false,
  may_withdraw: false,
  may_pay: false,
  may_replace: false,
};

const REJECTED: PurchaseInvoice = {
  ...INVOICE,
  id: 'pi-2',
  supplier: 'Voorbeeld Licenties',
  invoice_number: 'VL-17',
  amount_cents: 1800000,
  status: 'rejected',
  fits_budget: false,
  course: [
    ...INVOICE.course,
    {
      fact: 'inkoopfactuur_afgekeurd',
      on: '2026-03-04T10:00:00Z',
      by_name: 'Kim Kosten',
      reason: 'De licenties zijn niet geleverd.',
    },
    {
      fact: 'afkeuring_overruled',
      on: '2026-03-05T10:00:00Z',
      by_name: 'Dina Directeur',
      argument: 'Geleverd volgens de leverancier.',
      substitutes_for_name: 'Sem Secretaris',
    },
  ],
  may_declare_performance: false,
  may_reject: false,
};

/** A cost item with a responsible colleague: its actual amount comes from purchase invoices. */
const WITH_COLLEAGUE: CostItem = {
  ...ITEM,
  responsible_id: 'p-1',
  responsible_name: 'Kim Kosten',
  invoice_lines: [
    ...ITEM.invoice_lines,
    {
      ...RECEIVED,
      id: 'l-9',
      reference: 'VH-2026-030',
      period: '2026-02-01',
      attachments: [],
      purchase_invoice_id: 'pi-9',
    },
  ],
};

const sectionTitles = (page: HTMLElement) => texts(page, 'nldd-title[heading-level="2"]');
const rowsOf = (table: Element | null | undefined) => [
  ...(table?.querySelectorAll('nldd-table-row:not([slot])') ?? []),
];

describe('CostItemPage with a responsible colleague', () => {
  it('names the colleague and splits invoices from expected costs', async () => {
    const { page } = await renderPage(WITH_COLLEAGUE, undefined, {
      invoices: { items: [INVOICE], may_record: false },
    });
    await waitFor(() => expect(sectionTitles(page)).toContain('Verwachte kosten'));
    expect(page.innerHTML).toContain('Verantwoordelijke collega');
    expect(page.innerHTML).toContain('Kim Kosten');
    expect(sectionTitles(page)).toEqual([
      'Facturen',
      'Verwachte kosten',
      'Met de hand vastgelegd',
      'Dekking',
    ]);
    const [invoices, expected, byHand] = [...page.querySelectorAll('nldd-table')];
    const [row] = rowsOf(invoices);
    expect(rowsOf(invoices)).toHaveLength(1);
    const name = row?.querySelector('nldd-link');
    expect(name?.getAttribute('text')).toBe('Voorbeeld Hosting');
    expect(name?.getAttribute('href')).toBe('/geld/kosten/c-1?factuur=pi-1');
    expect(row?.querySelector('nldd-badge')?.getAttribute('text')).toBe(
      'Wacht op prestatieverklaring',
    );
    expect(row?.textContent).toContain('VH-2026-031 · 2 mrt 2026');
    const amount = row?.querySelector('nldd-text-cell[horizontal-alignment="right"]');
    expect(plain(amount?.getAttribute('text'))).toBe('€ 3.000');
    expect(amount?.getAttribute('supporting-text')).toBe('Past bij de begroting');
    // The actual line an approved invoice wrote is not shown a second time.
    expect(page.innerHTML).not.toContain('VH-2026-030');
    expect(texts(expected as HTMLElement, 'nldd-table-row:not([slot]) nldd-link')).toEqual([
      'HOST-26-03',
    ]);
    // Entered by hand before the colleague came: it stays, to remove but not to change.
    expect(rowsOf(byHand).map((r) => r.querySelector('nldd-text')?.textContent)).toEqual([
      'HOST-26-01',
      'HOST-26-02',
    ]);
    expect(byHand?.querySelector('nldd-link[href="#"]')).toBeNull();
  });

  it('records an invoice from the title line when the server allows it, with one primary button', async () => {
    const { page } = await renderPage(WITH_COLLEAGUE, undefined, {
      invoices: { items: [INVOICE], may_record: true },
    });
    await waitFor(() => expect(button(page, 'Factuur opvoeren')).toBeDefined());
    const primary = [...page.querySelectorAll('nldd-button[appearance="primary"]')];
    expect(primary.map((el) => el.getAttribute('text'))).toEqual(['Factuur opvoeren']);
    expect(button(page, 'Voeg verwachte factuur toe')).toBeDefined();
    expect(button(page, 'Voeg factuur toe')).toBeUndefined();
    expect(openSheet()).toBeNull();
  });

  it('offers no recording without the right to record', async () => {
    const { page } = await renderPage(WITH_COLLEAGUE, undefined, {
      invoices: { items: [INVOICE], may_record: false },
    });
    await waitFor(() => expect(sectionTitles(page)).toContain('Verwachte kosten'));
    expect(button(page, 'Factuur opvoeren')).toBeUndefined();
    const primary = [...page.querySelectorAll('nldd-button[appearance="primary"]')];
    expect(primary.map((el) => el.getAttribute('text'))).toEqual(['Voeg verwachte factuur toe']);
  });

  it('says when an invoice does not fit the budget', async () => {
    const { page } = await renderPage(WITH_COLLEAGUE, undefined, {
      invoices: { items: [REJECTED], may_record: false },
    });
    await waitFor(() => expect(page.innerHTML).toContain('Voorbeeld Licenties'));
    const [row] = rowsOf(page.querySelector('nldd-table'));
    expect(
      row
        ?.querySelector('nldd-text-cell[horizontal-alignment="right"]')
        ?.getAttribute('supporting-text'),
    ).toBe('Past niet bij de begroting');
    expect(row?.querySelector('nldd-badge')?.getAttribute('text')).toBe('Afgekeurd');
  });

  it('opens the invoice named in the address, with its course', async () => {
    await renderPage(WITH_COLLEAGUE, undefined, {
      invoices: { items: [INVOICE, REJECTED], may_record: false },
      path: '/geld/kosten/c-1?factuur=pi-2',
    });
    await waitFor(() => expect(openSheet()).not.toBeNull());
    const sheet = openSheet() as HTMLElement;
    const bar = sheet.querySelector('nldd-top-title-bar');
    expect(bar?.getAttribute('text')).toBe('Factuur VL-17');
    expect(bar?.getAttribute('dismiss-text')).toBe('Sluit');
    const course = [
      ...sheet.querySelectorAll(
        'nldd-list[accessible-label="Verloop van factuur VL-17"] nldd-text-cell',
      ),
    ];
    expect(course.map((el) => el.getAttribute('text'))).toEqual([
      'Opgevoerd door Ada Administratie',
      'Afgekeurd door Kim Kosten',
      'Afkeuring overruled door Dina Directeur, als vervanger van Sem Secretaris',
    ]);
    const supporting = course.map((el) => el.getAttribute('supporting-text') ?? '');
    expect(supporting[1]).toContain('Reden: De licenties zijn niet geleverd.');
    expect(supporting[2]).toContain('Argumentatie: Geleverd volgens de leverancier.');
    expect(sheet.querySelector('nldd-link[start-icon="download"]')?.getAttribute('href')).toBe(
      '/api/costs/c-1/purchase-invoices/pi-2/document',
    );
    // The server allows this reader nothing on this invoice: no buttons at all.
    expect(sheet.querySelector('nldd-button')).toBeNull();
  });

  it('offers the steps the server allows, the next one as the only primary button', async () => {
    await renderPage(WITH_COLLEAGUE, undefined, {
      invoices: { items: [INVOICE], may_record: false },
      path: '/geld/kosten/c-1?factuur=pi-1',
    });
    await waitFor(() => expect(openSheet()).not.toBeNull());
    const sheet = openSheet() as HTMLElement;
    expect(texts(sheet, 'nldd-button')).toEqual(['Verklaar prestatie', 'Keur af']);
    expect(
      [...sheet.querySelectorAll('nldd-button[appearance="primary"]')].map((el) =>
        el.getAttribute('text'),
      ),
    ).toEqual(['Verklaar prestatie']);
    expect(sheet.innerHTML).toContain('Wacht op prestatieverklaring');
    expect(sheet.innerHTML).toContain('Dina Directeur');
  });

  it('makes no primary button of a step that does not take the invoice on', async () => {
    await renderPage(WITH_COLLEAGUE, undefined, {
      invoices: {
        items: [{ ...INVOICE, may_declare_performance: false, may_withdraw: true }],
        may_record: false,
      },
      path: '/geld/kosten/c-1?factuur=pi-1',
    });
    await waitFor(() => expect(openSheet()).not.toBeNull());
    const sheet = openSheet() as HTMLElement;
    expect(texts(sheet, 'nldd-button')).toEqual(['Keur af', 'Trek factuur in']);
    expect(sheet.querySelector('nldd-button[appearance="primary"]')).toBeNull();
  });

  it('says why nobody can approve, when the server says so', async () => {
    await renderPage(WITH_COLLEAGUE, undefined, {
      invoices: {
        items: [
          {
            ...INVOICE,
            approver_name: null,
            approver_reason: 'De mandaatregeling is nu niet te raadplegen.',
          },
        ],
        may_record: false,
      },
      path: '/geld/kosten/c-1?factuur=pi-1',
    });
    await waitFor(() => expect(openSheet()).not.toBeNull());
    expect(openSheet()?.querySelector('nldd-banner')?.getAttribute('text')).toBe(
      'De mandaatregeling is nu niet te raadplegen.',
    );
  });

  it('opens nothing for an invoice the reader cannot see', async () => {
    const { page } = await renderPage(WITH_COLLEAGUE, undefined, {
      invoices: { items: [INVOICE], may_record: false },
      path: '/geld/kosten/c-1?factuur=pi-unknown',
    });
    await waitFor(() => expect(sectionTitles(page)).toContain('Verwachte kosten'));
    expect(openSheet()).toBeNull();
  });

  it('says the invoices could not be read, and claims no empty list', async () => {
    const { page } = await renderPage(WITH_COLLEAGUE, undefined, {
      invoices: 'fail',
      path: '/geld/kosten/c-1?factuur=pi-1',
    });
    await waitFor(() => expect(sectionTitles(page)).toContain('Facturen'));
    expect(page.innerHTML).not.toContain('Nog geen facturen opgevoerd');
    expect(page.querySelector('nldd-table[accessible-label^="Opgevoerde facturen"]')).toBeNull();
    expect(button(page, 'Probeer opnieuw')).toBeDefined();
    expect(button(page, 'Factuur opvoeren')).toBeUndefined();
    expect(openSheet()).toBeNull();
  });
});

describe('CostItemPage after the responsible colleague was removed', () => {
  const WITHOUT: CostItem = { ...WITH_COLLEAGUE, responsible_id: null, responsible_name: null };

  it('falls back to the plain invoices and still lists the recorded ones in Facturen', async () => {
    const { page } = await renderPage(WITHOUT, undefined, {
      invoices: { items: [INVOICE], may_record: true },
    });
    await waitFor(() =>
      expect(
        page.querySelector('nldd-table[accessible-label^="Opgevoerde facturen"]'),
      ).not.toBeNull(),
    );
    expect(sectionTitles(page)).toEqual(['Facturen', 'Dekking']);
    const purchased = page.querySelector('nldd-table[accessible-label^="Opgevoerde facturen"]');
    expect(
      rowsOf(purchased).map((r) => r.querySelector('nldd-link')?.getAttribute('text')),
    ).toEqual(['Voorbeeld Hosting']);
    const lines = page.querySelector('nldd-table[accessible-label="Facturen van Hostingcontract"]');
    expect(rowsOf(lines).map((r) => r.querySelector('nldd-link')?.getAttribute('text'))).toEqual([
      'HOST-26-01',
      'HOST-26-02',
      'HOST-26-03',
    ]);
    // Recording needs a responsible colleague; entering by hand is open again.
    expect(button(page, 'Factuur opvoeren')).toBeUndefined();
    const primary = [...page.querySelectorAll('nldd-button[appearance="primary"]')];
    expect(primary.map((el) => el.getAttribute('text'))).toEqual(['Voeg factuur toe']);
  });

  it('keeps the plain layout for an item that never had invoices', async () => {
    const { page } = await renderPage(WITHOUT);
    await waitFor(() => expect(sectionTitles(page)).toEqual(['Facturen', 'Dekking']));
    expect(page.querySelector('nldd-table[accessible-label^="Opgevoerde facturen"]')).toBeNull();
    expect(page.innerHTML).toContain('Facturen van Hostingcontract');
  });
});

describe('the responsible colleague in the form of a cost item', () => {
  const PEOPLE = {
    items: [
      { id: 'p-2', name: 'Mo Ondersteuning', is_active: true },
      { id: 'p-3', name: 'Ada Administratie', is_active: true },
    ],
    may_manage: false,
  };

  /** The sheet as the page has it: in the document while closed, then opened. */
  function Opened({ item }: { item: CostItem }) {
    const [target, setTarget] = useState<{ item: CostItem } | null>(null);
    useEffect(() => queueMicrotask(() => setTarget({ item })), [item]);
    return <ItemSheet target={target} onClose={() => {}} />;
  }

  function renderSheet(item: CostItem) {
    const calls: string[] = [];
    vi.stubGlobal(
      'fetch',
      vi.fn((input: RequestInfo | URL) => {
        const url = String(input);
        calls.push(url);
        const body = url.startsWith('/api/people') ? PEOPLE : EXECUTORS;
        return Promise.resolve(
          new Response(JSON.stringify(body), {
            status: 200,
            headers: { 'Content-Type': 'application/json' },
          }),
        );
      }),
    );
    renderApp(<Opened item={item} />);
    return { calls };
  }

  const field = () =>
    openSheet()?.querySelector<HTMLSelectElement>(
      'nldd-form-field[label="Verantwoordelijke collega"] select',
    ) ?? null;

  it('offers the colleagues, keeps the one named now and can name none', async () => {
    renderSheet(WITH_COLLEAGUE);
    await waitFor(() => expect(field()?.options.length).toBe(4));
    const select = field() as HTMLSelectElement;
    expect([...select.options].map((option) => option.textContent)).toEqual([
      'Geen',
      'Kim Kosten',
      'Mo Ondersteuning',
      'Ada Administratie',
    ]);
    expect(select.value).toBe('p-1');
  });

  it('offers none on a cost item another organisation keeps', async () => {
    const { calls } = renderSheet(REFERENCE);
    await waitFor(() => expect(openSheet()).not.toBeNull());
    expect(field()).toBeNull();
    expect(calls.some((url) => url.startsWith('/api/people'))).toBe(false);
  });
});
