import type { AuthStatus } from '@/api/auth';
import type { AuthState } from './context';
import {
  CHILD_READER,
  MANDATE_REGULATION_READER,
  RECEIVED_QUOTE_DECIDER,
} from '@/routes';

export const AUTH_STATUS_KEY = ['auth', 'status'] as const;

/** Maps the backend's answer onto the states the UI distinguishes. */
export function toAuthState(status: AuthStatus): AuthState {
  if (!status.authenticated) {
    if (status.guest) return { status: 'guest', guest: status.guest };
    return {
      status: 'unauthenticated',
      oidcConfigured: status.oidc_configured,
      ...(status.passkey_login ? { passkeyLogin: true } : {}),
    };
  }
  if (!status.person) return { status: 'no-access' };
  const relations = [
    ...(status.relations ?? []),
    ...(status.decides_received_quotes ? [RECEIVED_QUOTE_DECIDER] : []),
    ...(status.reads_children ? [CHILD_READER] : []),
    ...(status.reads_mandate_regulation ? [MANDATE_REGULATION_READER] : []),
  ];
  return {
    status: 'authenticated',
    person: status.person,
    functions: status.functions,
    ...(status.relations || relations.length > 0 ? { relations } : {}),
  };
}
