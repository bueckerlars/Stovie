import { goto } from '$app/navigation';
import { resolve } from '$app/paths';
import { api, type ImportInput } from '$lib/api';

/** Queues the import and opens the new recipe form, which waits for the worker. */
export async function startImport(input: ImportInput) {
  const job = await api.importing.submit(input);
  // eslint-disable-next-line svelte/no-navigation-without-resolve -- resolved path plus query
  await goto(`${resolve('/recipes/new')}?import=${job.id}`);
}
