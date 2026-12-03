<script lang="ts">
  import { onDestroy, onMount } from 'svelte';
  import { errorMessage, type Recipe } from '$lib/api';
  import { Alert } from '$lib/components/ui/alert';
  import { Button } from '$lib/components/ui/button';
  import { Card, CardSection } from '$lib/components/ui/card';
  import { Chip } from '$lib/components/ui/chip';
  import { Icon } from '$lib/components/ui/icon';
  import { Image } from '$lib/components/ui/image';
  import { Stack } from '$lib/components/ui/stack';
  import { Stepper } from '$lib/components/ui/stepper';
  import { Heading, Text } from '$lib/components/ui/typography';
  import { ErrorState, IngredientList } from '$lib/components/patterns';
  import { displayLines } from '$lib/utils/display';
  import StepText from './step-text.svelte';
  import { TimerSet } from './timer-set.svelte';
  import { findTimeMentions, formatClock } from './timers';
  import { WakeLock } from './wake-lock.svelte';

  type CookRecipe = Pick<
    Recipe,
    'title' | 'servings' | 'steps' | 'ingredients' | 'scaled_ingredients'
  > & { step_images?: ({ url: string } | null)[] };
  type Props = {
    load: (servings?: number) => Promise<CookRecipe>;
    backHref: string;
    servings?: number;
  };

  let { load: fetchRecipe, backHref, servings: initialServings }: Props = $props();

  let recipe = $state<CookRecipe | null>(null);
  let baseServings = $state<number | null>(null);
  let servings = $state<number | null>(null);
  let error = $state('');
  let current = $state(0);
  let showIngredients = $state(false);
  let checked = $state<string[]>([]);
  let touchX: number | null = null;

  const timers = new TimerSet();
  const wake = new WakeLock();

  async function load(want?: number) {
    try {
      recipe = await fetchRecipe(want);
      if (want === undefined || baseServings === null) baseServings = recipe.servings;
      servings = want ?? recipe.servings;
      error = '';
    } catch (e) {
      error = errorMessage(e);
    }
  }

  onMount(() => {
    void load(initialServings);
    void wake.enable();
  });
  onDestroy(() => {
    timers.stop();
    void wake.disable();
  });

  const steps = $derived(recipe?.steps ?? []);
  const lines = $derived(recipe ? displayLines(recipe) : []);
  const mentions = $derived(findTimeMentions(steps[current] ?? ''));
  const image = $derived(recipe?.step_images?.[current]);
  const last = $derived(current >= steps.length - 1);

  const go = (to: number) => (current = Math.min(Math.max(to, 0), Math.max(steps.length - 1, 0)));

  function scale(value: number) {
    servings = value;
    void load(value);
  }

  function toggle(key: string) {
    checked = checked.includes(key) ? checked.filter((k) => k !== key) : [...checked, key];
  }

  function onkeydown(event: KeyboardEvent) {
    const target = event.target as HTMLElement;
    if (['INPUT', 'TEXTAREA', 'SELECT'].includes(target.tagName)) return;
    if (event.key === 'ArrowRight') go(current + 1);
    else if (event.key === 'ArrowLeft') go(current - 1);
  }

  const wakeText = $derived(
    wake.state === 'active'
      ? 'Bildschirm bleibt an'
      : wake.state === 'unsupported'
        ? 'Bildschirm kann ausgehen (Browser unterstützt es nicht)'
        : 'Bildschirm kann ausgehen'
  );
</script>

<svelte:window {onkeydown} />
<svelte:head><title>{recipe?.title ?? 'Kochansicht'} · Stovie</title></svelte:head>

<!-- Covers the app shell: the cook view is full screen (design: Kochansicht). -->
<div class="fixed inset-0 z-45 flex flex-col overflow-y-auto bg-background">
  {#if error}
    <div class="p-4">
      <ErrorState message={error} onretry={() => load(servings ?? undefined)} />
    </div>
  {:else if !recipe}
    <Text tone="muted" role="status" class="p-4">Rezept wird geladen …</Text>
  {:else}
    <header class="flex flex-wrap items-center gap-3 border-b border-border bg-card px-4 py-3">
      <Button variant="ghost" size="icon" href={backHref} aria-label="Kochansicht schließen">
        <Icon name="x" size="lg" />
      </Button>
      <Stack gap={0} class="min-w-0 flex-1">
        <Text variant="label" class="truncate">{recipe.title}</Text>
        <Text variant="sm" tone="muted" class="flex items-center gap-1.5" role="status">
          <Icon name="sun" size="sm" />{wakeText}
        </Text>
      </Stack>
      <Text as="span" variant="label" class="tabular-nums">
        {#if steps.length > 0}{current + 1} / {steps.length}{/if}
      </Text>
    </header>

    {#if steps.length > 1}
      <nav aria-label="Schritte" class="flex gap-1 px-4 pt-3">
        {#each steps as step, i (`${i}:${step.length}`)}
          <Button
            variant="ghost"
            class="h-11 flex-1 px-0 hover:bg-transparent"
            aria-label={`Schritt ${i + 1}`}
            aria-current={i === current ? 'step' : undefined}
            onclick={() => go(i)}
          >
            <span class="h-1.5 w-full rounded-full {i <= current ? 'bg-primary' : 'bg-border'}"
            ></span>
          </Button>
        {/each}
      </nav>
    {/if}

    <div
      class="flex flex-1 flex-col gap-4 p-4 md:grid md:min-h-0 md:grid-cols-[minmax(18rem,2fr)_3fr] md:grid-rows-[minmax(0,1fr)] md:gap-6"
    >
      <Stack gap={3} class="order-2 md:order-1 md:min-h-0 md:overflow-y-auto">
        <Chip
          class="md:hidden"
          pressed={showIngredients}
          onclick={() => (showIngredients = !showIngredients)}
        >
          <Icon name="check" size="sm" />Zutaten {showIngredients ? 'ausblenden' : 'anzeigen'}
        </Chip>
        <Card class={showIngredients ? 'shrink-0' : 'hidden shrink-0 md:block'}>
          <CardSection>
            <Stack gap={4}>
              <Stack direction="row" gap={3} wrap justify="between" align="center">
                <Heading variant="h3" level={2}>Zutaten</Heading>
                {#if servings !== null}
                  <Stepper
                    label="Portionen"
                    value={servings}
                    format={(v) => `${v} ${v === 1 ? 'Portion' : 'Portionen'}`}
                    onchange={scale}
                  />
                {/if}
              </Stack>
              <IngredientList
                {lines}
                checkable
                checked={new Set(checked)}
                ontoggle={toggle}
                size="large"
              />
            </Stack>
          </CardSection>
        </Card>
        {#if image}
          <!-- Takes the height left under the ingredients, so the picture never needs scrolling. -->
          <div class="relative hidden min-h-40 flex-1 md:block">
            {#key image.url}
              <Image
                src={image.url}
                alt={`Bild zu Schritt ${current + 1}`}
                class="absolute inset-0 aspect-auto h-full object-contain object-top"
              />
            {/key}
          </div>
        {/if}
      </Stack>

      <Stack
        gap={4}
        class="order-1 md:order-2 md:min-h-0 md:overflow-y-auto"
        ontouchstart={(e: TouchEvent) => (touchX = e.touches[0].clientX)}
        ontouchend={(e: TouchEvent) => {
          if (touchX === null) return;
          const dx = e.changedTouches[0].clientX - touchX;
          touchX = null;
          if (Math.abs(dx) > 70) go(current + (dx < 0 ? 1 : -1));
        }}
      >
        {#if steps.length === 0}
          <Text tone="muted">Dieses Rezept hat noch keine Schritte.</Text>
        {:else}
          <Text variant="caption" tone="primary">Schritt {current + 1}</Text>
          <Text variant="cook" class="whitespace-pre-line md:font-sans md:text-h2 md:font-medium">
            <StepText text={steps[current]} />
          </Text>
          {#if image}
            {#key image.url}
              <Image
                src={image.url}
                alt={`Bild zu Schritt ${current + 1}`}
                class="aspect-auto max-h-[35vh] object-contain md:hidden"
              />
            {/key}
          {/if}

          {#each mentions as mention (mention.start)}
            <Card tone="butter">
              <CardSection class="flex flex-wrap items-center gap-3 p-4 lg:p-4">
                <Icon name="timer" size="lg" />
                <Text as="span" variant="label" class="flex-1">
                  Timer aus dem Schritt: {mention.text}
                </Text>
                <Text as="span" variant="mono">{formatClock(mention.seconds)}</Text>
                <Button
                  aria-label={`Timer ${mention.text} starten`}
                  onclick={() =>
                    timers.start(`Schritt ${current + 1}: ${mention.text}`, mention.seconds)}
                >
                  Starten
                </Button>
              </CardSection>
            </Card>
          {/each}
        {/if}

        {#if timers.timers.length > 0}
          <Stack gap={2} aria-label="Laufende Timer" role="group">
            {#each timers.timers as timer (timer.id)}
              {#if timer.done}
                <Alert tone="butter" aria-live="assertive">
                  <Stack direction="row" gap={3} align="center" wrap>
                    <span>Timer abgelaufen: {timer.label}</span>
                    <Button size="sm" variant="outline" onclick={() => timers.remove(timer.id)}>
                      Okay
                    </Button>
                  </Stack>
                </Alert>
              {:else}
                <Card>
                  <CardSection class="flex flex-wrap items-center gap-3 p-3 lg:p-3">
                    <Icon name="bell" />
                    <Text as="span" variant="sm" class="flex-1">{timer.label}</Text>
                    <Text as="span" variant="mono" aria-label="Restzeit">
                      {formatClock(timers.remaining(timer))}
                    </Text>
                    <Button size="sm" variant="ghost" onclick={() => timers.remove(timer.id)}>
                      Stoppen
                    </Button>
                  </CardSection>
                </Card>
              {/if}
            {/each}
          </Stack>
        {/if}
      </Stack>
    </div>

    <footer class="sticky bottom-0 flex gap-3 border-t border-border bg-card p-4">
      <Button
        variant="outline"
        class="h-14 flex-1"
        disabled={current === 0}
        onclick={() => go(current - 1)}
      >
        <Icon name="chevron-left" size="lg" />Zurück
      </Button>
      {#if last}
        <Button class="h-14 flex-1" href={backHref}>
          <Icon name="check" size="lg" />Fertig
        </Button>
      {:else}
        <Button class="h-14 flex-1" onclick={() => go(current + 1)}>
          Weiter<Icon name="chevron-right" size="lg" />
        </Button>
      {/if}
    </footer>
  {/if}
</div>
