import { SvelteMap } from 'svelte/reactivity';
import type { RecipeListItem, RecipeScope, RecipeSort } from '$lib/api';

export type SortField = 'created' | 'title' | 'viewed';
export type SortDir = 'asc' | 'desc';

/** Per field: label, default direction and the direction labels. API value is `<field>_<dir>`. */
export const SORT_FIELDS: Record<
  SortField,
  { label: string; default: SortDir; dirs: Record<SortDir, string>; short: Record<SortDir, string> }
> = {
  created: {
    label: 'Hinzugefügt',
    default: 'desc',
    dirs: { desc: 'Neueste zuerst', asc: 'Älteste zuerst' },
    short: { desc: 'Neueste', asc: 'Älteste' }
  },
  title: {
    label: 'Name',
    default: 'asc',
    dirs: { asc: 'A–Z', desc: 'Z–A' },
    short: { asc: 'A–Z', desc: 'Z–A' }
  },
  viewed: {
    label: 'Angesehen',
    default: 'desc',
    dirs: { desc: 'Zuletzt angesehen', asc: 'Am längsten her' },
    short: { desc: 'Zuletzt', asc: 'Am längsten her' }
  }
};

export const sortParam = (field: SortField, dir: SortDir) => `${field}_${dir}` as RecipeSort;

/** Filters survive navigating to a recipe and back (module state, not persisted). */
export const collectionFilters = $state<{
  scope: RecipeScope;
  q: string;
  tags: string[];
  maxTime: number | undefined;
  sortField: SortField;
  sortDir: SortDir;
  view: 'grid' | 'list';
}>({
  scope: 'all',
  q: '',
  tags: [],
  maxTime: undefined,
  sortField: 'created',
  sortDir: 'desc',
  // Phones start with the compact list (design: Mobil Sammlung).
  view:
    typeof matchMedia === 'function' && matchMedia('(max-width: 639px)').matches ? 'list' : 'grid'
});

/**
 * Last seen tags and first pages, shown at once while fresh data loads, so that switching between
 * the collections does not jump. Keys carry the user id: nothing leaks to the next login.
 */
export const collectionCache = {
  tags: new SvelteMap<string, string[]>(),
  pages: new SvelteMap<string, { items: RecipeListItem[]; next: string | null }>()
};
