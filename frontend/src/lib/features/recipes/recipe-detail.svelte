<script lang="ts">
  import { goto } from '$app/navigation';
  import { resolve } from '$app/paths';
  import { onMount } from 'svelte';
  import { api, errorMessage, type Recipe } from '$lib/api';
  import { Alert } from '$lib/components/ui/alert';
  import { Badge } from '$lib/components/ui/badge';
  import { Button } from '$lib/components/ui/button';
  import { Card, CardSection } from '$lib/components/ui/card';
  import { Chip } from '$lib/components/ui/chip';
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
    <Stack gap={6}>
      <Stack gap={3}>
        <Link href="/" class="inline-flex w-fit items-center gap-1.5 text-body-sm">
          <Icon name="arrow-left" size="sm" />Sammlung
        </Link>
        <Heading variant="display">{recipe.title}</Heading>
        <Stack direction="row" gap={3} wrap align="center">
          {#if recipe.is_owner}
            <Badge variant={recipe.visibility === 'public' ? 'herb' : 'default'}>
              <Icon name={recipe.visibility === 'public' ? 'globe' : 'lock'} size="sm" />
              {recipe.visibility === 'public' ? 'Öffentlich' : 'Privat'}
            </Badge>
          {:else if recipe.created_by_name}
            <Text as="span" variant="sm" tone="muted">von {recipe.created_by_name}</Text>
          {/if}
          {#if recipe.prep_min || recipe.cook_min}
            <Text as="span" variant="sm" tone="muted" class="flex items-center gap-1.5">
              <Icon name="clock" size="sm" />
              {#if recipe.prep_min}{formatMinutes(recipe.prep_min)} Vorbereitung{/if}
              {#if recipe.prep_min && recipe.cook_min}·{/if}
              {#if recipe.cook_min}{formatMinutes(recipe.cook_min)} Kochen{/if}
            </Text>
          {/if}
          {#each recipe.tags as tag (tag)}<Chip>{tag}</Chip>{/each}
        </Stack>
        <Stack direction="row" gap={3} wrap align="center">
          <Button href={cookHref}><Icon name="play" size="sm" />Kochen starten</Button>
          <FavoriteButton favorite={recipe.is_favorite} onchange={toggleFavorite} />
          <DropdownMenu>
            <DropdownMenuTrigger>
              {#snippet child({ props })}
                <Button variant="outline" {...props}>
                  <Icon name="share" size="sm" />Teilen
                </Button>
              {/snippet}
            </DropdownMenuTrigger>
            <DropdownMenuContent align="start">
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
                <Button variant="outline" size="icon" aria-label="Weitere Aktionen" {...props}>
                  <Icon name="more" />
                </Button>
              {/snippet}
            </DropdownMenuTrigger>
            <DropdownMenuContent align="start">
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
        </Stack>
        {#if notice}<Alert>{notice}</Alert>{/if}
      </Stack>

      {#if recipe.images.length > 0}
        <Stack gap={3}>
          <Image src={recipe.images[0].url} alt={recipe.title} class="aspect-auto h-56 lg:h-72" />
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

      {#if recipe.description}<Text variant="lg">{recipe.description}</Text>{/if}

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
              {#if servings !== null && servings !== baseServings}
                <Alert tone="herb">
                  Mengen für {servings} statt {baseServings} Portionen umgerechnet.
                </Alert>
              {/if}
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

      {#if recipe.note || recipe.source_url || recipe.source_text}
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
            </Stack>
          </CardSection>
        </Card>
      {/if}

      <Slot id="recipe.detail.aside" props={{ recipe }} />
    </Stack>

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
