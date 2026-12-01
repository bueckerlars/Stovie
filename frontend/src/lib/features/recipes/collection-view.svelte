<script lang="ts">
  import { onMount, untrack } from 'svelte';
  import { api, errorMessage, type RecipeListItem } from '$lib/api';
  import { Button } from '$lib/components/ui/button';
  import { Chip } from '$lib/components/ui/chip';
  import { Card, CardSection } from '$lib/components/ui/card';
  import { Container } from '$lib/components/ui/container';
  import { Grid } from '$lib/components/ui/grid';
  import { Icon } from '$lib/components/ui/icon';
  import { Input } from '$lib/components/ui/input';
  import { Select } from '$lib/components/ui/select';
  import { Stack } from '$lib/components/ui/stack';
  import { Text } from '$lib/components/ui/typography';
  import { EmptyState, ErrorState, FormField, PageHeader } from '$lib/components/patterns';
  import Slot from '../slot.svelte';
  import { collectionFilters as filters } from './collection-state.svelte';
  import RecipeCard from './recipe-card.svelte';

  type Props = { favoritesOnly?: boolean };

  let { favoritesOnly = false }: Props = $props();

  let items = $state<RecipeListItem[]>([]);
  let next = $state<string | null>(null);
  let status = $state<'loading' | 'ready' | 'error'>('loading');
  let loadingMore = $state(false);
  let error = $state('');
  let tagNames = $state<string[]>([]);
  let term = $state(filters.q);
  let appliedTerm = $state(filters.q);
  let request = 0;

  const query = $derived({
    q: appliedTerm.trim() || undefined,
    tags: filters.tags,
    max_time: filters.maxTime,
    favorite: favoritesOnly ? true : undefined,
    scope: filters.scope === 'mine' ? ('mine' as const) : undefined,
    sort: filters.sort,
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
      .then((page) => (tagNames = page.items.slice(0, 12).map((t) => t.name)))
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

  async function load(cursor?: string) {
    const mine = ++request;
    if (cursor) loadingMore = true;
    else status = 'loading';
    try {
      const page = await api.recipes.list({ ...query, cursor });
      if (mine !== request) return;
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

  async function toggleFavorite(recipe: RecipeListItem, favorite: boolean) {
    const previous = items;
    items =
      favoritesOnly && !favorite
        ? items.filter((i) => i.id !== recipe.id)
        : items.map((i) => (i.id === recipe.id ? { ...i, is_favorite: favorite } : i));
    try {
      await api.recipes.setFavorite(recipe.id, favorite);
    } catch (e) {
      items = previous;
      error = errorMessage(e);
    }
  }

  function toggleTag(tag: string) {
    filters.tags = filters.tags.includes(tag)
      ? filters.tags.filter((t) => t !== tag)
      : [...filters.tags, tag];
  }

  function reset() {
    term = '';
    appliedTerm = '';
    filters.q = '';
    filters.tags = [];
    filters.maxTime = undefined;
    filters.scope = 'all';
  }

  const title = $derived(favoritesOnly ? 'Favoriten' : 'Sammlung');
</script>

<Container padded>
  <Stack gap={6}>
    <PageHeader
      {title}
      description={favoritesOnly
        ? 'Deine Lieblingsrezepte auf einen Blick.'
        : 'Deine Rezepte und die öffentlichen der anderen.'}
    >
      {#snippet actions()}
        <Button href="/recipes/new"><Icon name="plus" size="sm" />Neues Rezept</Button>
      {/snippet}
    </PageHeader>

    <Card>
      <CardSection>
        <Stack gap={4}>
          <FormField
            label="Rezepte durchsuchen"
            id="recipe-search"
            help="Titel, Zutaten, Schritte, Tags"
          >
            {#snippet children(attrs)}
              <Input
                {...attrs}
                type="search"
                bind:value={term}
                placeholder="Rezepte oder Zutaten suchen"
              />
            {/snippet}
          </FormField>
          <Stack
            direction="row"
            gap={2}
            align="center"
            role="group"
            aria-label="Von"
            class="overflow-x-auto pb-1 sm:flex-wrap"
          >
            <Text as="span" variant="label" tone="muted" class="w-12">Von</Text>
            {#each [{ scope: 'all', label: 'Alle' }, { scope: 'mine', label: 'Meine' }] as const as option (option.scope)}
              <Chip
                class="shrink-0"
                pressed={filters.scope === option.scope}
                onclick={() => (filters.scope = option.scope)}
              >
                {option.label}
              </Chip>
            {/each}
          </Stack>
          {#if tagNames.length > 0}
            <Stack
              direction="row"
              gap={2}
              align="center"
              role="group"
              aria-label="Tags"
              class="overflow-x-auto pb-1 sm:flex-wrap"
            >
              <Text as="span" variant="label" tone="muted" class="w-12">Tags</Text>
              {#each tagNames as tag (tag)}
                <Chip
                  class="shrink-0"
                  pressed={filters.tags.includes(tag)}
                  onclick={() => toggleTag(tag)}
                >
                  {tag}
                </Chip>
              {/each}
            </Stack>
          {/if}
          <Stack
            direction="row"
            gap={2}
            align="center"
            role="group"
            aria-label="Zeit"
            class="overflow-x-auto pb-1 sm:flex-wrap"
          >
            <Text as="span" variant="label" tone="muted" class="w-12">Zeit</Text>
            {#each [30, 60] as minutes (minutes)}
              <Chip
                class="shrink-0"
                pressed={filters.maxTime === minutes}
                onclick={() =>
                  (filters.maxTime = filters.maxTime === minutes ? undefined : minutes)}
              >
                bis {minutes} min
              </Chip>
            {/each}
            <Slot id="collection.filters" />
          </Stack>
        </Stack>
      </CardSection>
    </Card>

    <Stack direction="row" gap={4} wrap justify="between" align="end">
      <Text variant="sm" tone="muted" role="status">
        {#if status === 'ready'}
          {items.length}{next ? '+' : ''}
          {items.length === 1 && !next ? 'Rezept' : 'Rezepte'}{filtered ? ' gefunden' : ''}
        {/if}
      </Text>
      <Stack direction="row" gap={3} align="end">
        <FormField label="Sortieren" id="recipe-sort">
          {#snippet children(attrs)}
            <Select {...attrs} bind:value={filters.sort} class="w-52">
              <option value="created_desc">Zuletzt hinzugefügt</option>
              <option value="title_asc">A–Z</option>
              <option value="viewed_desc">Zuletzt angesehen</option>
            </Select>
          {/snippet}
        </FormField>
        <Stack direction="row" gap={1} role="group" aria-label="Ansicht">
          {#each [{ view: 'grid', icon: 'layout-grid', label: 'Raster' }, { view: 'list', icon: 'list', label: 'Liste' }] as const as option (option.view)}
            <Button
              variant={filters.view === option.view ? 'secondary' : 'outline'}
              size="icon"
              aria-label={option.label}
              aria-pressed={filters.view === option.view}
              onclick={() => (filters.view = option.view)}
            >
              <Icon name={option.icon} />
            </Button>
          {/each}
        </Stack>
      </Stack>
    </Stack>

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
          description="Fang mit einem Lieblingsrezept an. Du kannst es von Hand eintippen oder per Link übernehmen."
        >
          {#snippet action()}
            <Button href="/recipes/new" variant="outline">
              <Icon name="link" size="sm" />Per Link importieren
            </Button>
          {/snippet}
        </EmptyState>
      {/if}
    {:else}
      {#if filters.view === 'grid'}
        <Grid>
          {#each items as recipe (recipe.id)}
            <RecipeCard {recipe} onfavorite={toggleFavorite} />
          {/each}
        </Grid>
      {:else}
        <Stack gap={2}>
          {#each items as recipe (recipe.id)}
            <RecipeCard {recipe} view="list" onfavorite={toggleFavorite} />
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
