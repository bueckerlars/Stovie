<script lang="ts">
  import { goto } from '$app/navigation';
  import { resolve } from '$app/paths';
  import { api, errorMessage, type PantryHit, type PantrySearch } from '$lib/api';
  import { Alert } from '$lib/components/ui/alert';
  import { Button } from '$lib/components/ui/button';
  import { Card } from '$lib/components/ui/card';
  import { ChipInput } from '$lib/components/ui/chip-input';
  import { Container } from '$lib/components/ui/container';
  import { Icon } from '$lib/components/ui/icon';
  import { Image } from '$lib/components/ui/image';
  import { Link } from '$lib/components/ui/link';
  import { SegmentedControl } from '$lib/components/ui/segmented-control';
  import { Select } from '$lib/components/ui/select';
  import { Stack } from '$lib/components/ui/stack';
  import { Text } from '$lib/components/ui/typography';
  import { EmptyState, FormField, PageHeader } from '$lib/components/patterns';
  import { formatMinutes, totalMinutes } from '$lib/utils/display';
  import { capabilities } from '../capabilities.svelte';
  import { handOverPantry } from '../contracts';
  import { session } from '../session.svelte';
  import { loadPantry, savePantry } from './pantry';

  const MAX_ENTRIES = 40;
  const PAUSE_MS = 600;
  const POLL_MS = 1500;
  const POLLS = 20;

  let pantry = $state(loadPantry(session.user?.id));
  let show = $state('all');
  let maxTime = $state('');
  let tag = $state('');
  let tagNames = $state<string[]>([]);

  let hits = $state.raw<PantryHit[] | null>(null);
  /** `<recipe id> <missing>` to what can replace it; arrives after the hits. */
  let substitutes = $state.raw<Record<string, string>>({});
  let loading = $state(false);
  let error = $state('');

  $effect(() => {
    api.recipes.tags().then(
      (tags) => (tagNames = tags.items.map((t) => t.name)),
      () => {} // the filter just stays hidden
    );
  });
  $effect(() => savePantry(session.user?.id, pantry));

  let first = true;
  $effect(() => {
    const body: PantrySearch = {
      ingredients: pantry.slice(0, MAX_ENTRIES).map((name) => name.slice(0, 60)),
      tags: tag ? [tag] : [],
      max_time: maxTime ? Number(maxTime) : null,
      favorite: show === 'favorites' || null,
      scope: show === 'mine' ? 'mine' : 'all'
    };
    if (body.ingredients.length === 0) {
      hits = null;
      error = '';
      loading = false;
      return;
    }
    const run = new AbortController();
    const timer = setTimeout(() => void search(body, run.signal), first ? 0 : PAUSE_MS);
    first = false;
    return () => {
      clearTimeout(timer);
      run.abort();
    };
  });

  async function search(body: PantrySearch, signal: AbortSignal) {
    loading = true;
    try {
      const found = await api.discovery.search(body);
      if (signal.aborted) return;
      hits = found.items;
      substitutes = {};
      error = '';
      loading = false;
      if (found.substitutes_id) await waitForSubstitutes(found.substitutes_id, signal);
    } catch (e) {
      if (signal.aborted) return;
      error = errorMessage(e);
      loading = false;
    }
  }

  async function waitForSubstitutes(id: string, signal: AbortSignal) {
    for (let i = 0; i < POLLS; i++) {
      await new Promise((done) => setTimeout(done, POLL_MS));
      if (signal.aborted) return;
      const answer = await api.discovery.substitutes(id).catch(() => null);
      if (signal.aborted || !answer || answer.status === 'failed') return; // an extra: fail silently
      if (answer.status === 'done') {
        substitutes = Object.fromEntries(
          answer.items.map((s) => [`${s.recipe_id} ${s.missing}`, s.substitute])
        );
        return;
      }
    }
  }

  /** The collection page opens the dialog with the ingredients. */
  function invent() {
    handOverPantry([...pantry]);
    void goto(resolve('/'));
  }

  const missingText = (hit: PantryHit) =>
    hit.missing
      .map((name) => {
        const instead = substitutes[`${hit.recipe.id} ${name}`];
        return instead ? `${name} (Ersatz: ${instead})` : name;
      })
      .join(', ');
</script>

<Container padded>
  <Stack gap={6}>
    <PageHeader
      title="Was kann ich kochen?"
      description="Gib ein, was du da hast. Salz, Öl und andere Basiszutaten zählen nicht mit."
    />

    <Stack gap={4}>
      <FormField
        label="Vorhandene Zutaten"
        id="pantry"
        help={pantry.length > MAX_ENTRIES
          ? `Es zählen nur die ersten ${MAX_ENTRIES} Zutaten.`
          : 'Mit Enter oder Komma trennen. Eine Liste lässt sich auch einfügen.'}
      >
        {#snippet children(attrs)}
          <ChipInput
            id={attrs.id}
            aria-describedby={attrs['aria-describedby']}
            itemLabel="Zutat"
            placeholder="z. B. Möhren, Sahne, Reis"
            suggest={api.ingredients.suggest}
            bind:value={pantry}
          />
        {/snippet}
      </FormField>
      <Stack direction="row" gap={3} align="center" wrap>
        <SegmentedControl
          label="Rezepte anzeigen"
          options={[
            { value: 'all', label: 'Alle' },
            { value: 'mine', label: 'Meine' },
            { value: 'favorites', label: 'Favoriten' }
          ]}
          bind:value={show}
        />
        <Select aria-label="Gesamtzeit" class="w-40" bind:value={maxTime}>
          <option value="">Zeit egal</option>
          {#each [15, 30, 45, 60, 90, 120] as minutes (minutes)}
            <option value={String(minutes)}>bis {formatMinutes(minutes)}</option>
          {/each}
        </Select>
        {#if tagNames.length > 0}
          <Select aria-label="Tag" class="w-40" bind:value={tag}>
            <option value="">Alle Tags</option>
            {#each tagNames as name (name)}<option value={name}>{name}</option>{/each}
          </Select>
        {/if}
      </Stack>
    </Stack>

    {#if error}<Alert>{error}</Alert>{/if}
    <Text role="status" variant="sm" tone="muted">
      {#if loading}
        Suche …
      {:else if hits && hits.length > 0}
        {hits.length === 1 ? '1 Rezept passt' : `${hits.length} Rezepte passen`}
      {/if}
    </Text>

    {#if hits?.length === 0}
      <EmptyState
        icon="search"
        title="Dazu passt noch kein Rezept"
        description="Gib weitere Zutaten ein oder nimm einen Filter heraus."
      />
    {:else if hits}
      <Stack as="ul" gap={3} aria-label="Passende Rezepte">
        {#each hits as hit (hit.recipe.id)}
          {@const minutes = totalMinutes(hit.recipe)}
          <li>
            <Card class="relative flex items-center gap-3 p-2 pr-4 hover:shadow-md sm:gap-4">
              <Image
                src={hit.recipe.cover_image_url}
                alt=""
                fallback={hit.recipe.title}
                class="size-20 shrink-0 rounded-md text-h2"
              />
              <Stack gap={1} class="min-w-0 flex-1">
                <Link
                  variant="plain"
                  href={resolve('/recipes/[id]', { id: hit.recipe.id })}
                  class="line-clamp-2 font-serif text-h3 leading-snug font-semibold text-foreground after:absolute after:inset-0 after:content-[''] hover:underline"
                >
                  {hit.recipe.title}
                </Link>
                <Text variant="sm">
                  {#if hit.missing.length === 0}
                    Alles da
                  {:else}
                    fehlt: {missingText(hit)}
                  {/if}
                </Text>
                {#if minutes > 0 || (!hit.recipe.is_owner && hit.recipe.created_by_name)}
                  <Text variant="sm" tone="muted">
                    {[
                      minutes > 0 && formatMinutes(minutes),
                      !hit.recipe.is_owner &&
                        hit.recipe.created_by_name &&
                        `von ${hit.recipe.created_by_name}`
                    ]
                      .filter(Boolean)
                      .join(' · ')}
                  </Text>
                {/if}
              </Stack>
              <Text variant="label" class="shrink-0">
                <span aria-hidden="true">{hit.have}/{hit.need}</span>
                <span class="sr-only">{hit.have} von {hit.need} Zutaten vorhanden</span>
              </Text>
            </Card>
          </li>
        {/each}
      </Stack>
    {:else if pantry.length === 0}
      <EmptyState
        title="Was ist im Kühlschrank?"
        description="Schon mit zwei oder drei Zutaten siehst du, welche deiner Rezepte passen."
      />
    {/if}

    {#if pantry.length > 0 && capabilities.current['ai.generate']}
      <Button variant="secondary" class="self-center" onclick={invent}>
        <Icon name="chef-hat" size="sm" />Mit KI etwas Neues kochen
      </Button>
    {/if}
  </Stack>
</Container>
