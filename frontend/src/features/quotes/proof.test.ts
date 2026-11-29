import { describe, expect, it } from 'vitest';
import { canRetry, decisionErrorText } from './proof';

describe('a decision the mandate refused at completion', () => {
  it('says why, and only offers to try again when that can help', () => {
    expect(decisionErrorText('mandate_insufficient')).toBe('Je mandaat dekt dit bedrag niet.');
    expect(canRetry('mandate_insufficient')).toBe(false);
    expect(decisionErrorText('mandate_unavailable')).toBe(
      'Het mandaat is nu niet te controleren. Probeer het later opnieuw.',
    );
    expect(canRetry('mandate_unavailable')).toBe(true);
    expect(decisionErrorText('mandate_joint_required')).toBe(
      'Dit bedrag vraagt een tweede handtekening; dat kan grip nog niet.',
    );
    expect(canRetry('mandate_joint_required')).toBe(false);
  });
});
