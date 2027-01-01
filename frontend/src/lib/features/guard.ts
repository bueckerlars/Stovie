import type { AuthStatus } from '$lib/api';

/** Pages reachable without a session. Their layout has no app shell. */
export const AUTH_PATHS = ['/login', '/setup', '/register', '/reset'];
/** Auth pages that make no sense once signed in (a reset link works for anyone). */
const GUEST_ONLY = ['/login', '/setup', '/register'];

/** German addresses from before 0.6, kept for bookmarks. */
const MOVED: Record<string, string> = {
  '/haushalt': '/settings',
  '/favoriten': '/favorites',
  '/kochen': '/cook'
};

/** Shared recipe links: reachable without a session, the page decides what a guest sees. */
export const isSharePath = (pathname: string) => pathname.startsWith('/s/');

export const isAuthPath = (pathname: string) => AUTH_PATHS.includes(pathname);

/** Where to send the visitor instead, or null to stay. Pure, so it is easy to test. */
export function guardRedirect(
  pathname: string,
  status: Pick<AuthStatus, 'setup_required'> & { user: unknown },
  search = ''
): string | null {
  if (status.setup_required) return pathname === '/setup' ? null : '/setup';
  if (pathname === '/setup') return status.user ? '/' : '/login';
  if (!status.user) {
    if (isAuthPath(pathname) || isSharePath(pathname)) return null;
    // A share or bookmarklet import survives the login.
    return pathname === '/import'
      ? `/login?next=${encodeURIComponent(pathname + search)}`
      : '/login';
  }
  return GUEST_ONLY.includes(pathname) ? '/' : (MOVED[pathname] ?? null);
}
