import { redirect } from '@sveltejs/kit';
import { api } from '$lib/api';
import { capabilities, guardRedirect, loadSession, session } from '$lib/features';

// Pure client-side SPA, the backend serves the build output.
export const ssr = false;
export const prerender = false;

export async function load({ url }) {
  // Re-runs on every navigation (reads url), the status itself is fetched only once.
  await loadSession();
  const target = guardRedirect(
    url.pathname,
    { setup_required: session.setupRequired, user: session.user },
    url.search
  );
  if (target) redirect(307, target);

  // Without a reachable backend the shell still renders, with no optional features.
  const known = Object.keys(capabilities.current).length > 0;
  return {
    capabilities:
      known || !session.user
        ? capabilities.current
        : await api.system.capabilities().catch(() => ({}))
  };
}
