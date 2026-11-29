import { waitFor } from '@testing-library/react';
import { afterEach, describe, expect, it, vi } from 'vitest';
import { ApiError, errorMessage } from '@/api/client';
import { renderApp, TEST_PERSON } from '@/test/utils';
import {
  continuityInput,
  continuityText,
  holdersText,
  type MandateAgencies,
  type MandateAgency,
} from './agencies';
import { MandateAgenciesSection } from './MandateAgenciesSection';

const URL = '/api/instance-settings/mandate-regulation/agencies';

const ODI: MandateAgency = {
  peer_row_id: 'peer-1',
  version: 3,
  name: 'Voorbeeldagentschap ODI',
  continuity_function: 'plaatsvervangend directeur-generaal vastgoed en bedrijfsvoering rijk',
  holders: [{ name: 'Ad Adjunct' }, { name: 'Bea Beleid' }],
  may_change: true,
};

const EMPTY: MandateAgency = {
  ...ODI,
  peer_row_id: 'peer-2',
  name: 'Agentschap zonder functie',
  continuity_function: '',
  holders: [],
};

function stubAgencies(status: number, body: MandateAgencies | object) {
  vi.stubGlobal(
    'fetch',
    vi.fn(async (input: RequestInfo | URL) => {
      const path = String(input).split('?')[0];
      const answer = path === URL ? { status, body } : { status: 404, body: { status: 404 } };
      return new Response(JSON.stringify(answer.body), {
        status: answer.status,
        headers: {
          'Content-Type': answer.status < 400 ? 'application/json' : 'application/problem+json',
        },
      });
    }),
  );
}

afterEach(() => vi.unstubAllGlobals());

const plain = (text: string | null | undefined) => (text ?? '').replace(/\u00a0/g, ' ');

function render() {
  return renderApp(<MandateAgenciesSection />, {
    auth: { status: 'authenticated', person: TEST_PERSON, functions: [] },
  }).container;
}

const table = (container: ParentNode) =>
  container.querySelector('nldd-table[accessible-label="Agentschappen"]');

describe('the agencies on the mandate regulation', () => {
  it('says what the table shows for the function and its holders', () => {
    expect(continuityText(ODI)).toBe(
      'Plaatsvervangend directeur-generaal vastgoed en bedrijfsvoering rijk',
    );
    expect(continuityText(EMPTY)).toBeUndefined();
    expect(holdersText(ODI)).toBe('Ad Adjunct, Bea Beleid');
    expect(holdersText(EMPTY)).toBe('Niemand');
  });

  it('sends the trimmed function, and checks its length after trimming', () => {
    expect(continuityInput(`  ${'x'.repeat(100)}  `)).toEqual({ value: 'x'.repeat(100) });
    expect(continuityInput('x'.repeat(101))).toEqual({
      problem: 'De functie mag niet langer zijn dan 100 tekens.',
    });
    expect(continuityInput(' Plaatsvervangend  DG ')).toEqual({ value: 'Plaatsvervangend  DG' });
  });

  it('sends an empty function to clear it', () => {
    expect(continuityInput('')).toEqual({ value: '' });
    expect(continuityInput('   ')).toEqual({ value: '' });
  });

  it("shows the server's refusal in its own words", () => {
    const refusal = new ApiError(422, 'Unprocessable Entity', '', {
      detail: 'Alleen een agentschap heeft een functie voor de continuïteit.',
    });
    expect(errorMessage(refusal)).toBe(
      'Alleen een agentschap heeft een functie voor de continuïteit.',
    );
  });

  it('lists each agency with its function and who holds it today', async () => {
    stubAgencies(200, { items: [EMPTY, ODI] });
    const container = render();
    await waitFor(() => expect(table(container)).not.toBeNull());
    const cells = [...container.querySelectorAll('nldd-text-cell')].map((cell) =>
      plain(cell.getAttribute('text')),
    );
    expect(cells).toEqual([
      'Agentschap en continuïteitsfunctie',
      'Vervuld door',
      'Niemand',
      'Ad Adjunct, Bea Beleid',
    ]);
    // The name is the link in the cell; the function is the line under it.
    const functions = [...container.querySelectorAll('nldd-cell[row-header]')].map((cell) =>
      plain(cell.textContent),
    );
    expect(functions).toEqual([
      '',
      'Plaatsvervangend directeur-generaal vastgoed en bedrijfsvoering rijk',
    ]);
    expect(
      [...container.querySelectorAll('nldd-link')].map((link) => link.getAttribute('text')),
    ).toEqual(['Agentschap zonder functie', 'Voorbeeldagentschap ODI']);
    const links = [...container.querySelectorAll('nldd-link')].map((link) =>
      link.getAttribute('accessible-label'),
    );
    expect(links).toEqual([
      'Wijzig de continuïteitsfunctie van Agentschap zonder functie',
      'Wijzig de continuïteitsfunctie van Voorbeeldagentschap ODI',
    ]);
  });

  it('offers no change to a reader the server does not let change it', async () => {
    stubAgencies(200, { items: [{ ...ODI, may_change: false }] });
    const container = render();
    await waitFor(() => expect(table(container)).not.toBeNull());
    expect(container.querySelector('nldd-link')).toBeNull();
    expect(plain(container.textContent)).toContain('Voorbeeldagentschap ODI');
  });

  it('leaves the section out without agencies', async () => {
    stubAgencies(200, { items: [] });
    const container = render();
    await waitFor(() => expect(vi.mocked(fetch)).toHaveBeenCalled());
    await waitFor(() => expect(container.querySelector('nldd-title')).toBeNull());
    expect(plain(container.textContent)).toBe('');
  });

  it('leaves the section out for a reader the server refuses', async () => {
    stubAgencies(403, { detail: 'Je hebt hier geen toegang toe' });
    const container = render();
    await waitFor(() => expect(vi.mocked(fetch)).toHaveBeenCalled());
    await waitFor(() => expect(container.querySelector('nldd-title')).toBeNull());
    expect(plain(container.textContent)).toBe('');
  });
});
