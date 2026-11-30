import type { AuthStatus } from '$lib/api';

/** Pages reachable without a session. Their layout has no app shell. */
export const AUTH_PATHS = ['/login', '/setup', '/register', '/reset'];
/** Auth pages that make no sense once signed in (a reset link works for anyone). */
const GUEST_ONLY = ['/login', '/setup', '/register'];

export const isAuthPath = (pathname: string) => AUTH_PATHS.includes(pathname);

/** Where to send the visitor instead, or null to stay. Pure, so it is easy to test. */
export function guardRedirect(
  pathname: string,
  status: Pick<AuthStatus, 'setup_required'> & { user: unknown }
): string | null {
  if (status.setup_required) return pathname === '/setup' ? null : '/setup';
  if (pathname === '/setup') return status.user ? '/' : '/login';
  if (!status.user) return isAuthPath(pathname) ? null : '/login';
  return GUEST_ONLY.includes(pathname) ? '/' : null;
}
