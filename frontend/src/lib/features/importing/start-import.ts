import { goto } from '$app/navigation';
import { resolve } from '$app/paths';
import { api, type ImportInput } from '$lib/api';

/** Opens the new recipe form, which waits for the worker. */
export async function openJob(id: string) {
  // eslint-disable-next-line svelte/no-navigation-without-resolve -- resolved path plus query
  await goto(`${resolve('/recipes/new')}?import=${id}`);
}

export async function startImport(input: ImportInput) {
  await openJob((await api.importing.submit(input)).id);
}
