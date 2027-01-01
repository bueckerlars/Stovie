import { redirect } from '@sveltejs/kit';
import { features, session, settingsEntries } from '$lib/features';

/** Unknown sections, and those this person may not see, lead to the list. */
export async function load({ params, parent }) {
  const { capabilities } = await parent();
  const { section } = params;
  if (!section || section === 'profile') return;
  const entries = settingsEntries(features, capabilities, session.user?.role === 'admin');
  if (!entries.some((entry) => entry.slug === section)) redirect(307, '/settings');
}
