<script lang="ts">
  import { goto, replaceState } from '$app/navigation';
  import { onMount } from 'svelte';
  import { ApiError, api, errorMessage, type SharedView } from '$lib/api';
  import { Button } from '$lib/components/ui/button';
  import { Card, CardSection } from '$lib/components/ui/card';
  import { Chip } from '$lib/components/ui/chip';
  import { Container } from '$lib/components/ui/container';
  import { Grid } from '$lib/components/ui/grid';
  import { Icon } from '$lib/components/ui/icon';
  import { Image } from '$lib/components/ui/image';
  import { Link } from '$lib/components/ui/link';
  import { Stack } from '$lib/components/ui/stack';
  import { Stepper } from '$lib/components/ui/stepper';
  import { Heading, Text } from '$lib/components/ui/typography';
  import { EmptyState, ErrorState, IngredientList } from '$lib/components/patterns';
  import { displayLines, formatMinutes } from '$lib/utils/display';
  import { hostOf, safeHref } from '$lib/utils/url';
  import { session } from '../session.svelte';

  type Props = { slug: string; servings?: number };

  let { slug, servings: wanted }: Props = $props();

  let view = $state<SharedView | null>(null);
  let status = $state<'loading' | 'ready' | 'missing' | 'error'>('loading');
  let error = $state('');
  let baseServings = $state<number | null>(null);
  let servings = $state<number | null>(null);
  let request = 0;

  const loginHref = $derived(`/login?next=${encodeURIComponent(`/s/${slug}`)}`);

  async function load(want?: number) {
    const mine = ++request;
    try {
      const loaded = await api.shares.view(slug, want);
      if (mine !== request) return;
      view = loaded;
      if (baseServings === null) {
        // The first answer may already be scaled (?servings=): the written amount is only known unscaled.
        baseServings = want === undefined ? loaded.recipe.servings : null;
        servings = want ?? loaded.recipe.servings;
      }
      status = 'ready';
    } catch (e) {
      if (mine !== request) return;
      if (e instanceof ApiError && e.problem.code === 'login_required') {
        // eslint-disable-next-line svelte/no-navigation-without-resolve -- fixed internal path
        await goto(loginHref);
      } else if (e instanceof ApiError && e.status === 404) {
        status = 'missing';
      } else {
        error = errorMessage(e);
        status = 'error';
      }
    }
  }

  onMount(() => load(wanted));

  const scale = (value: number) => {
    servings = value;
    try {
      // eslint-disable-next-line svelte/no-navigation-without-resolve -- query only
      replaceState(value === baseServings ? '?' : `?servings=${value}`, {});
    } catch {
      // The URL is only a convenience.
    }
    void load(value);
  };

  const recipe = $derived(view?.recipe);
  const lines = $derived(recipe ? displayLines(recipe) : []);
  const sourceHref = $derived(safeHref(recipe?.source_url));
  const cookHref = $derived(
    `/s/${slug}/cook${servings && servings !== baseServings ? `?servings=${servings}` : ''}`
  );
  const member = $derived(Boolean(session.user));
</script>

<svelte:head>
  <title>{recipe?.title ?? 'Geteiltes Rezept'} · Stovie</title>
  <meta name="robots" content="noindex" />
</svelte:head>

{#snippet body()}
  {#if status === 'missing'}
    <EmptyState title="Dieser Link ist ungültig oder abgelaufen.">
      {#snippet action()}
        <Button href={member ? '/' : '/login'} variant="outline">
          {member ? 'Zur Sammlung' : 'Zur Anmeldung'}
        </Button>
      {/snippet}
    </EmptyState>
  {:else if status === 'error'}
    <ErrorState message={error} onretry={() => load(servings ?? undefined)} />
  {:else if !view || !recipe}
    <Text tone="muted" role="status">Rezept wird geladen …</Text>
  {:else}
    <Stack gap={6}>
      <Stack gap={3}>
        <Heading variant="display">{recipe.title}</Heading>
        <Stack direction="row" gap={3} wrap align="center">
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
          {#if member && recipe.id}
            <Button href={`/recipes/${recipe.id}`}>Im Rezept öffnen</Button>
          {/if}
        </Stack>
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

      <div class="grid items-start gap-6 lg:grid-cols-[minmax(0,2fr)_minmax(0,3fr)]">
        <Card>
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

        <Card>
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
                      <Text variant="lg" class="min-w-0 flex-1 whitespace-pre-line">{step}</Text>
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

      {#if recipe.note || recipe.source_url || recipe.source_text}
        <Card>
          <CardSection>
            <Stack gap={3}>
              <Heading variant="h3">Quelle</Heading>
              {#if recipe.note}<Text class="whitespace-pre-line">{recipe.note}</Text>{/if}
              {#if sourceHref}
                <Text variant="sm">
                  Quelle:
                  <Link href={sourceHref} target="_blank" rel="noopener noreferrer">
                    {hostOf(sourceHref)}<Icon name="external-link" size="sm" class="ml-1 inline" />
                  </Link>
                </Text>
              {:else if recipe.source_url}
                <Text variant="sm">Quelle: {recipe.source_url}</Text>
              {/if}
              {#if recipe.source_text}<Text variant="sm">Quelle: {recipe.source_text}</Text>{/if}
            </Stack>
          </CardSection>
        </Card>
      {/if}
    </Stack>
  {/if}
{/snippet}

{#if member}
  <Container padded>{@render body()}</Container>
{:else}
  <main class="min-h-dvh bg-background py-8 lg:py-12">
    <Container padded>
      <Stack gap={8}>
        <Stack direction="row" gap={3} align="center">
          <span
            class="flex size-10 items-center justify-center rounded-lg bg-primary text-primary-foreground"
          >
            <Icon name="chef-hat" />
          </span>
          <Stack gap={0}>
            <Text as="span" variant="label">Stovie</Text>
            <Text as="span" variant="sm" tone="muted">Mit Stovie geteilt</Text>
          </Stack>
        </Stack>
        {@render body()}
      </Stack>
    </Container>
  </main>
{/if}
