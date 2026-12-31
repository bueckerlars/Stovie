<script lang="ts">
  import { goto } from '$app/navigation';
  import { resolve } from '$app/paths';
  import { onMount, tick } from 'svelte';
  import { api, errorMessage, type Recipe } from '$lib/api';
  import { Alert } from '$lib/components/ui/alert';
  import { Button } from '$lib/components/ui/button';
  import { Card, CardSection } from '$lib/components/ui/card';
  import { Container } from '$lib/components/ui/container';
  import {
    DropdownMenu,
    DropdownMenuContent,
    DropdownMenuItem,
    DropdownMenuSeparator,
    DropdownMenuTrigger
  } from '$lib/components/ui/dropdown-menu';
  import { Grid } from '$lib/components/ui/grid';
  import { Icon } from '$lib/components/ui/icon';
  import { Image } from '$lib/components/ui/image';
  import { Link } from '$lib/components/ui/link';
  import { Stack } from '$lib/components/ui/stack';
  import { Stepper } from '$lib/components/ui/stepper';
  import { Tabs } from '$lib/components/ui/tabs';
  import { Heading, Text } from '$lib/components/ui/typography';
  import { ConfirmDialog, ErrorState, IngredientList } from '$lib/components/patterns';
  import { formatDateTime } from '$lib/utils';
  import Slot from '../slot.svelte';
  import { displayLines, formatMinutes } from '$lib/utils/display';
  import { collectionFilters } from './collection-state.svelte';
  import FavoriteButton from './favorite-button.svelte';
  import StepText from './step-text.svelte';
  import { hostOf, safeHref } from '$lib/utils/url';
  import HistoryDialog from './history-dialog.svelte';

  const exports = [
    { format: 'jsonld', label: 'Als JSON-LD exportieren' },
    { format: 'md', label: 'Als Markdown exportieren' }
  ] as const;

  type Props = { id: string };

  let { id }: Props = $props();

  let recipe = $state<Recipe | null>(null);
  let baseServings = $state<number | null>(null);
  let servings = $state<number | null>(null);
  let status = $state<'loading' | 'ready' | 'error'>('loading');
  let error = $state('');
  let notice = $state('');
  let deleteOpen = $state(false);
  let historyOpen = $state(false);
  let mobileTab = $state('zutaten');
  let request = 0;
  let leadEl = $state<HTMLElement>();
  let expanded = $state(false);
  let overflows = $state(false);
  let tagsExpanded = $state(false);

  const iconBtn = 'size-10 rounded-full';
  const tagClass =
    'h-auto rounded-full bg-muted px-3 py-1 text-body-sm font-normal text-muted-foreground hover:bg-accent';

  // Measure the clamped lead; only the collapsed state can tell whether text is cut off.
  $effect(() => {
    void recipe?.description;
    if (expanded) return;
    void tick().then(() => {
      const el = leadEl?.firstElementChild;
      overflows = !!el && el.scrollHeight > el.clientHeight + 1;
    });
  });

  function filterByTag(tag: string) {
    collectionFilters.tags = [tag];
    void goto(resolve('/'));
  }

  async function load(want?: number) {
    const mine = ++request;
    try {
      const loaded = await api.recipes.get(id, want);
      if (mine !== request) return;
      recipe = loaded;
      if (want === undefined) {
        baseServings = loaded.servings;
        servings = loaded.servings;
      }
      status = 'ready';
    } catch (e) {
      if (mine !== request) return;
      error = errorMessage(e);
      status = 'error';
    }
  }

  onMount(() => load());

  // Back at the written servings: plain load (original quantities), else the server scales and rounds.
  const scale = (value: number) => {
    servings = value;
    void load(value === baseServings ? undefined : value);
  };

  async function toggleFavorite(favorite: boolean) {
    if (!recipe) return;
    const previous = recipe.is_favorite;
    recipe.is_favorite = favorite;
    try {
      await api.recipes.setFavorite(recipe.id, favorite);
    } catch (e) {
      if (recipe) recipe.is_favorite = previous;
      notice = errorMessage(e);
    }
  }

  async function duplicate() {
    try {
      const copy = await api.recipes.duplicate(id);
      await goto(resolve('/recipes/[id]', { id: copy.id }));
    } catch (e) {
      notice = errorMessage(e);
    }
  }

  async function remove() {
    try {
      await api.recipes.remove(id);
      await goto(resolve('/'));
    } catch (e) {
      notice = errorMessage(e);
    }
  }

  function restored(next: Recipe) {
    recipe = next;
    baseServings = next.servings;
    servings = next.servings;
    notice = '';
  }

  const lines = $derived(recipe ? displayLines(recipe) : []);
  const sourceHref = $derived(safeHref(recipe?.source_url));
  const metaVisible = $derived(
    !!recipe && (recipe.is_owner || !!recipe.created_by_name || !!sourceHref)
  );
  const facts = $derived.by(() => {
    if (!recipe) return [];
    const { prep_min: prep, cook_min: cook, servings: n } = recipe;
    return [
      { label: 'Gesamt', value: prep || cook ? formatMinutes((prep ?? 0) + (cook ?? 0)) : '' },
      { label: 'Vorbereitung', value: prep ? formatMinutes(prep) : '' },
      { label: 'Kochen', value: cook ? formatMinutes(cook) : '' },
      { label: 'Portionen', value: n ? String(n) : '' }
    ].filter((f) => f.value);
  });
  const cookHref = $derived(
    `/recipes/${id}/cook${servings && servings !== baseServings ? `?servings=${servings}` : ''}`
  );
</script>

<svelte:head><title>{recipe?.title ?? 'Rezept'} · Stovie</title></svelte:head>

<Container padded>
  {#if status === 'error'}
    <ErrorState message={error} onretry={() => load()} />
  {:else if !recipe}
    <Text tone="muted" role="status">Rezept wird geladen …</Text>
  {:else}
    <div data-recipe-page class="flex flex-col gap-6">
      <Stack gap={3}>
        <Link href="/" class="inline-flex w-fit items-center gap-1.5 text-body-sm">
          <Icon name="arrow-left" size="sm" />Sammlung
        </Link>
        <div class="grid gap-3 md:grid-cols-[minmax(0,1fr)_auto] md:gap-x-6">
          <Heading variant="h1" class="text-balance md:col-start-1">{recipe.title}</Heading>
          {#if recipe.description}
            <div bind:this={leadEl} class="max-w-prose md:col-span-2">
              <Text
                as="div"
                tone="muted"
                class={`whitespace-pre-line ${expanded ? '' : 'line-clamp-3'}`}
              >
                {recipe.description}
              </Text>
              {#if overflows || expanded}
                <Button
                  variant="ghost"
                  class="mt-1 h-auto px-0 text-body-sm text-primary hover:bg-transparent"
                  aria-expanded={expanded}
                  onclick={() => (expanded = !expanded)}
                >
                  {expanded ? 'Weniger' : 'Mehr anzeigen'}
                </Button>
              {/if}
            </div>
          {/if}
          {#if metaVisible}
            <Text
              as="div"
              variant="sm"
              tone="muted"
              class="flex flex-wrap items-center gap-x-2 gap-y-1 md:col-span-2"
            >
              {#if recipe.is_owner}
                <span class="inline-flex items-center gap-1.5">
                  <Icon name={recipe.visibility === 'public' ? 'globe' : 'lock'} size="sm" />
                  {recipe.visibility === 'public' ? 'Öffentlich' : 'Privat'}
                </span>
              {:else if recipe.created_by_name}
                <span>von {recipe.created_by_name}</span>
              {/if}
              {#if sourceHref}
                {#if recipe.is_owner || recipe.created_by_name}<span aria-hidden="true">
                    ·
                  </span>{/if}
                <Link
                  variant="plain"
                  href={sourceHref}
                  target="_blank"
                  rel="noopener noreferrer"
                  class="inline-flex items-center gap-1.5 hover:underline"
                >
                  {hostOf(sourceHref)}<Icon name="external-link" size="sm" />
                </Link>
              {/if}
            </Text>
          {/if}
          <div
            class="flex flex-wrap items-center gap-1.5 sm:gap-2 md:col-start-2 md:row-start-1 md:mt-1 md:self-start"
          >
            <Button href={cookHref} class="h-10 flex-1 px-3 sm:px-5 md:flex-none">
              <Icon name="play" size="sm" class="max-[389px]:hidden" />Kochen starten
            </Button>
            <FavoriteButton
              favorite={recipe.is_favorite}
              onchange={toggleFavorite}
              class={iconBtn}
            />
            <DropdownMenu>
              <DropdownMenuTrigger>
                {#snippet child({ props })}
                  <Button
                    variant="outline"
                    size="icon"
                    class={iconBtn}
                    aria-label="Teilen"
                    title="Teilen"
                    {...props}
                  >
                    <Icon name="share" />
                  </Button>
                {/snippet}
              </DropdownMenuTrigger>
              <DropdownMenuContent align="end">
                {#if recipe.is_owner}<Slot id="recipe.detail.share" props={{ recipe }} />{/if}
                {#each exports as item (item.format)}
                  <DropdownMenuItem>
                    {#snippet child({ props })}
                      <Link
                        variant="plain"
                        href={api.exporting.one(id, item.format)}
                        download
                        {...props}
                      >
                        <Icon name="download" class="text-muted-foreground" />{item.label}
                      </Link>
                    {/snippet}
                  </DropdownMenuItem>
                {/each}
              </DropdownMenuContent>
            </DropdownMenu>
            <DropdownMenu>
              <DropdownMenuTrigger>
                {#snippet child({ props })}
                  <Button
                    variant="outline"
                    size="icon"
                    class={iconBtn}
                    aria-label="Weitere Aktionen"
                    title="Weitere Aktionen"
                    {...props}
                  >
                    <Icon name="more" />
                  </Button>
                {/snippet}
              </DropdownMenuTrigger>
              <DropdownMenuContent align="end">
                {#if recipe.is_owner}
                  <DropdownMenuItem>
                    {#snippet child({ props })}
                      <Link variant="plain" href={`/recipes/${id}/edit`} {...props}>
                        <Icon name="pencil" class="text-muted-foreground" />Bearbeiten
                      </Link>
                    {/snippet}
                  </DropdownMenuItem>
                {/if}
                <DropdownMenuItem onSelect={duplicate}>
                  <Icon name="copy" class="text-muted-foreground" />Duplizieren
                </DropdownMenuItem>
                {#if recipe.is_owner}
                  <DropdownMenuItem onSelect={() => (historyOpen = true)}>
                    <Icon name="history" class="text-muted-foreground" />Verlauf
                  </DropdownMenuItem>
                  <DropdownMenuSeparator />
                  <DropdownMenuItem variant="destructive" onSelect={() => (deleteOpen = true)}>
                    <Icon name="trash" />Löschen
                  </DropdownMenuItem>
                {/if}
              </DropdownMenuContent>
            </DropdownMenu>
            <Slot id="recipe.detail.actions" props={{ recipe }} />
          </div>
        </div>
        {#if notice}<Alert>{notice}</Alert>{/if}
      </Stack>

      {#if recipe.images.length > 0}
        <Stack gap={3}>
          <Image
            src={recipe.images[0].url}
            alt={recipe.title}
            data-recipe-image
            class="aspect-auto h-56 lg:h-72"
          />
          {#if recipe.images.length > 1}
            <Grid min="sm" gap={2}>
              {#each recipe.images.slice(1) as image (image.id)}
                <Image
                  src={image.url}
                  alt={`${recipe.title}, weiteres Bild`}
                  class="aspect-[16/10]"
                />
              {/each}
            </Grid>
          {/if}
        </Stack>
      {/if}

      {#if facts.length > 0}
        <dl class="grid grid-cols-2 gap-y-4 sm:flex sm:flex-wrap sm:gap-y-0">
          {#each facts as fact (fact.label)}
            <div
              class="flex flex-col gap-1 pr-6 sm:border-r sm:border-border sm:px-6 sm:first:pl-0 sm:last:border-r-0"
            >
              <Text as="dt" variant="caption" tone="muted">{fact.label}</Text>
              <Text as="dd" variant="lg" class="font-semibold">{fact.value}</Text>
            </div>
          {/each}
        </dl>
      {/if}

      {#if recipe.tags.length > 0}
        <Stack direction="row" gap={2} wrap align="center">
          {#each tagsExpanded ? recipe.tags : recipe.tags.slice(0, 5) as tag (tag)}
            <Button
              variant="ghost"
              class={tagClass}
              aria-label={`Sammlung nach Tag ${tag} filtern`}
              onclick={() => filterByTag(tag)}
            >
              {tag}
            </Button>
          {/each}
          {#if !tagsExpanded && recipe.tags.length > 5}
            <Button
              variant="ghost"
              class={tagClass}
              aria-label={`${recipe.tags.length - 5} weitere Tags anzeigen`}
              onclick={() => (tagsExpanded = true)}
            >
              +{recipe.tags.length - 5}
            </Button>
          {/if}
        </Stack>
      {/if}

      <div class="lg:hidden">
        <Tabs
          bind:value={mobileTab}
          label="Rezeptteile"
          items={[
            { value: 'zutaten', label: 'Zutaten' },
            { value: 'zubereitung', label: 'Zubereitung' }
          ]}
        >
          {#snippet panel()}{/snippet}
        </Tabs>
      </div>

      <div class="grid items-start gap-6 lg:grid-cols-[minmax(0,2fr)_minmax(0,3fr)]">
        <Card class={mobileTab === 'zutaten' ? '' : 'hidden lg:block'}>
          <CardSection>
            <Stack gap={4}>
              <Stack direction="row" gap={3} wrap justify="between" align="center">
                <Heading variant="h2">Zutaten</Heading>
                {#if servings !== null}
                  <Stepper
                    label="Portionen"
                    value={servings}
                    format={(v) => `${v} ${v === 1 ? 'Portion' : 'Portionen'}`}
                    onchange={scale}
                  />
                {/if}
              </Stack>
              {#if lines.length > 0}
                <IngredientList {lines} />
              {:else}
                <Text tone="muted">Keine Zutaten angegeben.</Text>
              {/if}
            </Stack>
          </CardSection>
        </Card>

        <Card class={mobileTab === 'zubereitung' ? '' : 'hidden lg:block'}>
          <CardSection>
            <Stack gap={4}>
              <Heading variant="h2">Zubereitung</Heading>
              {#if recipe.steps.length > 0}
                <Stack as="ol" gap={4}>
                  {#each recipe.steps as step, i (i)}
                    <li class="flex gap-3">
                      <span
                        class="flex size-7 shrink-0 items-center justify-center rounded-full bg-primary-soft text-label text-primary-soft-foreground"
                        aria-hidden="true"
                      >
                        {i + 1}
                      </span>
                      <Text variant="lg" class="min-w-0 flex-1 whitespace-pre-line">
                        <StepText text={step} />
                      </Text>
                    </li>
                  {/each}
                </Stack>
              {:else}
                <Text tone="muted">Keine Schritte angegeben.</Text>
              {/if}
            </Stack>
          </CardSection>
        </Card>
      </div>

      <Slot id="recipe.detail.tabs" props={{ recipe }} />

      {#if recipe.note || recipe.source_url || recipe.source_text || recipe.origin === 'ai_generated'}
        <Card tone={recipe.note ? 'butter' : 'default'}>
          <CardSection>
            <Stack gap={3}>
              <Heading variant="h3">Notiz &amp; Quelle</Heading>
              {#if recipe.note}<Text class="whitespace-pre-line">{recipe.note}</Text>{/if}
              {#if sourceHref}
                <Text variant="sm">
                  Quelle:
                  <Link href={sourceHref} target="_blank" rel="noopener noreferrer">
                    {hostOf(sourceHref)}<Icon name="external-link" size="sm" class="ml-1 inline" />
                  </Link>
                  {#if recipe.origin === 'import_url'}
                    <span class="text-muted-foreground">
                      · importiert am {formatDateTime(recipe.created_at)}
                    </span>
                  {/if}
                </Text>
              {:else if recipe.source_url}
                <Text variant="sm">Quelle: {recipe.source_url}</Text>
              {/if}
              {#if recipe.source_text}<Text variant="sm">Quelle: {recipe.source_text}</Text>{/if}
              {#if recipe.origin === 'ai_generated'}
                <Text variant="sm" tone="muted">
                  KI-generiert am {formatDateTime(recipe.created_at)}
                </Text>
              {/if}
            </Stack>
          </CardSection>
        </Card>
      {/if}

      <Slot id="recipe.detail.aside" props={{ recipe }} />
    </div>

    <Slot id="recipe.detail.overlays" props={{ recipe }} />
    {#if recipe.is_owner}
      <HistoryDialog
        bind:open={historyOpen}
        recipeId={id}
        versionId={recipe.version_id}
        onrestored={restored}
      />
    {/if}
    <ConfirmDialog
      bind:open={deleteOpen}
      title="Rezept löschen?"
      description={`„${recipe.title}“ wird endgültig gelöscht, samt allen Fassungen und Bildern.`}
      confirmLabel="Rezept löschen"
      destructive
      onconfirm={remove}
    />
  {/if}
</Container>
