<script lang="ts">
  import { onMount, untrack } from 'svelte';
  import { flip } from 'svelte/animate';
  import { api, errorMessage, type RecipeListItem } from '$lib/api';
  import { Button } from '$lib/components/ui/button';
  import { Container } from '$lib/components/ui/container';
  import { Grid } from '$lib/components/ui/grid';
  import { Icon } from '$lib/components/ui/icon';
  import { Input } from '$lib/components/ui/input';
  import { SplitButton } from '$lib/components/ui/split-button';
  import { Stack } from '$lib/components/ui/stack';
  import { Text } from '$lib/components/ui/typography';
  import { EmptyState, ErrorState, PageHeader } from '$lib/components/patterns';
  import { motion } from '$lib/utils/motion';
  import { capabilities } from '../capabilities.svelte';
  import { features } from '../features';
  import { session } from '../session.svelte';
  import { slotEntries } from '../registry';
  import Slot from '../slot.svelte';
  import CollectionFilters from './collection-filters.svelte';
  import {
    collectionCache as cache,
    collectionFilters as filters,
    sortParam
  } from './collection-state.svelte';
  import RecipeCard from './recipe-card.svelte';

  type Props = { favoritesOnly?: boolean };

  let { favoritesOnly = false }: Props = $props();

  let items = $state<RecipeListItem[]>([]);
  let next = $state<string | null>(null);
  let status = $state<'loading' | 'ready' | 'error'>('loading');
  let loadingMore = $state(false);
  let error = $state('');
  const user = session.user?.id ?? '';
  let tagNames = $state<string[]>(cache.tags.get(user) ?? []);
  let term = $state(filters.q);
  let appliedTerm = $state(filters.q);
  let request = 0;

  const query = $derived({
    q: appliedTerm.trim() || undefined,
    tags: filters.tags,
    max_time: filters.maxTime,
    favorite: favoritesOnly ? true : undefined,
    scope: filters.scope === 'mine' ? ('mine' as const) : undefined,
    sort: sortParam(filters.sortField, filters.sortDir),
    limit: 24
  });
  const filtered = $derived(
    Boolean(
      filters.scope === 'mine' || appliedTerm.trim() || filters.tags.length || filters.maxTime
    )
  );

  onMount(() => {
    api.recipes
      .tags()
      .then((page) => {
        tagNames = page.items.slice(0, 12).map((t) => t.name);
        cache.tags.set(user, tagNames);
      })
      .catch(() => {});
  });

  // Search field is debounced; everything else applies at once.
  $effect(() => {
    const value = term;
    const id = setTimeout(() => {
      appliedTerm = value;
      filters.q = value;
    }, 300);
    return () => clearTimeout(id);
  });

  const keyOf = (q: typeof query) => `${user}:${JSON.stringify(q)}`;

  async function load(cursor?: string) {
    const mine = ++request;
    const key = keyOf(query);
    if (cursor) loadingMore = true;
    else {
      const seen = cache.pages.get(key);
      if (seen) ({ items, next } = seen);
      status = seen ? 'ready' : 'loading';
    }
    try {
      const page = await api.recipes.list({ ...query, cursor });
      if (mine !== request) return;
      if (!cursor) cache.pages.set(key, { items: page.items, next: page.next_cursor });
      items = cursor ? [...items, ...page.items] : page.items;
      next = page.next_cursor;
      status = 'ready';
    } catch (e) {
      if (mine !== request) return;
      error = errorMessage(e);
      status = 'error';
    } finally {
      if (mine === request) loadingMore = false;
    }
  }

  $effect(() => {
    void [query.q, query.tags.length, query.max_time, query.favorite, query.scope, query.sort];
    untrack(() => load());
  });

  // Fetch the other collection ahead, so that the first switch has its cards too.
  onMount(() => {
    const other = { ...query, favorite: favoritesOnly ? undefined : true };
    const key = keyOf(other);
    if (cache.pages.has(key)) return;
    api.recipes
      .list(other)
      .then((page) => cache.pages.set(key, { items: page.items, next: page.next_cursor }))
      .catch(() => {});
  });

  async function toggleFavorite(recipe: RecipeListItem, favorite: boolean) {
    const previous = items;
    items =
      favoritesOnly && !favorite
        ? items.filter((i) => i.id !== recipe.id)
        : items.map((i) => (i.id === recipe.id ? { ...i, is_favorite: favorite } : i));
    try {
      cache.pages.clear();
      await api.recipes.setFavorite(recipe.id, favorite);
    } catch (e) {
      items = previous;
      error = errorMessage(e);
    }
  }

  function reset() {
    term = '';
    appliedTerm = '';
    filters.q = '';
    filters.tags = [];
    filters.maxTime = undefined;
    filters.scope = 'all';
  }

  const hasCreateMenu = $derived(
    slotEntries(features, 'collection.create', capabilities.current).length > 0
  );
  const title = $derived(favoritesOnly ? 'Favoriten' : 'Sammlung');
</script>

<Container padded>
  <Stack gap={6}>
    <PageHeader {title}>
      {#snippet middle()}
        <Stack class="relative w-full">
          <Icon
            name="search"
            size="sm"
            class="pointer-events-none absolute top-1/2 left-3.5 -translate-y-1/2 text-muted-foreground"
          />
          <Input
            type="search"
            aria-label="Rezepte durchsuchen"
            bind:value={term}
            placeholder="Rezepte oder Zutaten suchen"
            class="px-10 [&::-webkit-search-cancel-button]:hidden"
          />
          {#if term}
            <Button
              variant="ghost"
              size="sm"
              aria-label="Suche leeren"
              class="absolute top-1/2 right-1 size-9 -translate-y-1/2 px-0"
              onclick={() => (term = '')}
            >
              <Icon name="x" size="sm" />
            </Button>
          {/if}
        </Stack>
      {/snippet}
      {#snippet actions()}
        {#if hasCreateMenu}
          <SplitButton href="/recipes/new" menuLabel="Weitere Möglichkeiten, ein Rezept anzulegen">
            <Icon name="plus" size="sm" />Neues Rezept
            {#snippet menu()}<Slot id="collection.create" />{/snippet}
          </SplitButton>
        {:else}
          <Button href="/recipes/new"><Icon name="plus" size="sm" />Neues Rezept</Button>
        {/if}
      {/snippet}
    </PageHeader>

    <CollectionFilters {tagNames} />
    <Slot id="collection.overlays" />

    {#if status === 'error'}
      <ErrorState message={error} onretry={() => load()} />
    {:else if status === 'loading' && items.length === 0}
      <Text tone="muted" role="status">Rezepte werden geladen …</Text>
    {:else if items.length === 0}
      {#if filtered}
        <EmptyState
          icon="search"
          title="Nichts gefunden"
          description="Zu dieser Suche gibt es kein Rezept. Probier andere Begriffe oder weniger Filter."
        >
          {#snippet action()}
            <Button variant="outline" onclick={reset}>Filter zurücksetzen</Button>
          {/snippet}
        </EmptyState>
      {:else if favoritesOnly}
        <EmptyState
          icon="heart"
          title="Noch keine Favoriten"
          description="Tippe bei einem Rezept auf das Herz, dann taucht es hier auf."
        />
      {:else}
        <EmptyState
          title="Noch keine Rezepte"
          description="Fang mit einem Lieblingsrezept an. Du kannst es von Hand eintippen oder per Link importieren."
        >
          {#snippet action()}
            <Button href="/recipes/new" variant="outline">
              <Icon name="plus" size="sm" />Neues Rezept
            </Button>
          {/snippet}
        </EmptyState>
      {/if}
    {:else}
      {#if filters.view === 'grid'}
        <Grid>
          {#each items as recipe (recipe.id)}
            <div class="grid" animate:flip={{ duration: motion(340) }}>
              <RecipeCard {recipe} onfavorite={toggleFavorite} />
            </div>
          {/each}
        </Grid>
      {:else}
        <Stack gap={2}>
          {#each items as recipe (recipe.id)}
            <div animate:flip={{ duration: motion(340) }}>
              <RecipeCard {recipe} view="list" onfavorite={toggleFavorite} />
            </div>
          {/each}
        </Stack>
      {/if}
      {#if next}
        <Stack align="center">
          <Button variant="outline" disabled={loadingMore} onclick={() => load(next ?? undefined)}>
            {loadingMore ? 'Lade …' : 'Mehr laden'}
          </Button>
        </Stack>
      {/if}
    {/if}
  </Stack>
</Container>
