import type { RecipeScope, RecipeSort } from '$lib/api';

/** Filters survive navigating to a recipe and back (module state, not persisted). */
export const collectionFilters = $state<{
  scope: RecipeScope;
  q: string;
  tags: string[];
  maxTime: number | undefined;
  sort: RecipeSort;
  view: 'grid' | 'list';
}>({
  scope: 'all',
  q: '',
  tags: [],
  maxTime: undefined,
  sort: 'created_desc',
  // Phones start with the compact list (design: Mobil Sammlung).
  view:
    typeof matchMedia === 'function' && matchMedia('(max-width: 639px)').matches ? 'list' : 'grid'
});
