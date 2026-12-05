<script lang="ts">
  import { onDestroy, onMount, tick, untrack } from 'svelte';
  import { fly } from 'svelte/transition';
  import { beforeNavigate, goto } from '$app/navigation';
  import { errorMessage, type Recipe } from '$lib/api';
  import { Button } from '$lib/components/ui/button';
  import { Card, CardSection } from '$lib/components/ui/card';
  import { Chip } from '$lib/components/ui/chip';
  import { Dialog, DialogContent, DialogTitle } from '$lib/components/ui/dialog';
  import { Icon } from '$lib/components/ui/icon';
  import { Form } from '$lib/components/ui/form';
  import { Image } from '$lib/components/ui/image';
  import { Input } from '$lib/components/ui/input';
  import { Popover, PopoverContent, PopoverTrigger } from '$lib/components/ui/popover';
  import { Stack } from '$lib/components/ui/stack';
  import { Stepper } from '$lib/components/ui/stepper';
  import { Text } from '$lib/components/ui/typography';
  import { ConfirmDialog, ErrorState, IngredientList } from '$lib/components/patterns';
  import { displayLines } from '$lib/utils/display';
  import { stepParagraphs, stepUses } from './cook';
  import { flyToTimer } from './fly-to-timer';
  import { implode } from './implode';
  import StepText from './step-text.svelte';
  import { TimerSet } from './timer-set.svelte';
  import { formatClock, type StartMention } from './timers';
  import { WakeLock } from './wake-lock.svelte';

  type CookRecipe = Pick<
    Recipe,
    'title' | 'servings' | 'steps' | 'ingredients' | 'scaled_ingredients' | 'step_ingredients'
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
  let enlarged = $state(false);
  let adding = $state(false);
  let ownMinutes = $state('');
  let touchX: number | null = null;
  /** 1 forwards, -1 back: the side the next step slides in from. */
  let heading = $state(1);
  const still = window.matchMedia?.('(prefers-reduced-motion: reduce)').matches;
  let openTimer = $state<number | null>(null);
  let ownPopup = $state<HTMLElement | null>(null);
  let alertPopup = $state<HTMLElement | null>(null);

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
  const image = $derived(recipe?.step_images?.[current]);
  const paragraphs = $derived(stepParagraphs(steps[current] ?? ''));
  const matches = $derived(stepUses(steps, lines, recipe?.title ?? '', recipe?.step_ingredients));
  const used = $derived(matches[current] ?? lines.map(() => false));
  /** A name listed twice needs its group on the chip. */
  const twice = (name: string) => lines.filter((l) => l.name === name).length > 1;
  const unused = $derived(used.map((u) => !u));
  const anyUsed = $derived(used.some(Boolean));
  const doneTimers = $derived(timers.timers.filter((t) => t.done));
  const alerts = $derived(timers.timers.filter((t) => t.alert));
  /** Short steps without a picture can afford large type. */
  const large = $derived(!image && (steps[current]?.length ?? 0) < 160);
  /** Very long steps step down a size, so they fit without scrolling more often. */
  const long = $derived((steps[current]?.length ?? 0) > 350);
  const last = $derived(current >= steps.length - 1);

  // The popout grows out of the ringing timer's box in the bar.
  $effect(() => {
    const popup = alertPopup;
    const box = untrack(() => document.querySelector(`[data-timer="${alerts[0]?.id}"]`));
    if (!popup?.animate || !box || still) return;
    const from = box.getBoundingClientRect();
    const to = popup.getBoundingClientRect();
    const dx = from.x + from.width / 2 - (to.x + to.width / 2);
    const dy = from.y + from.height / 2 - (to.y + to.height / 2);
    const scale = `${from.width / to.width}, ${from.height / to.height}`;
    popup.animate(
      [
        { transform: `translate(${dx}px, ${dy}px) scale(${scale})`, opacity: 0.4 },
        { transform: 'none', opacity: 1 }
      ],
      { duration: 450, easing: 'cubic-bezier(0.2, 0.9, 0.3, 1.15)' }
    );
  });

  function go(to: number) {
    const next = Math.min(Math.max(to, 0), Math.max(steps.length - 1, 0));
    heading = next < current ? -1 : 1;
    current = next;
  }

  function scale(value: number) {
    servings = value;
    void load(value);
  }

  /** Starts a timer from `popup`, which flies into its new box in the timer bar. */
  function launch(popup: HTMLElement | null, close: () => void, start: () => number) {
    flyToTimer(popup, async () => {
      close();
      const id = start();
      await tick();
      return document.querySelector<HTMLElement>(`[data-timer="${id}"]`);
    });
  }

  function closeOwn() {
    adding = false;
    ownMinutes = '';
  }

  function startOwn() {
    const minutes = Number(ownMinutes);
    if (!(minutes > 0 && minutes <= 1440)) return;
    launch(ownPopup, closeOwn, () =>
      timers.start(`Eigener Timer: ${minutes} min`, Math.round(minutes * 60))
    );
  }

  const startMention: StartMention = (text, seconds, popup, close) => {
    const label = `Schritt ${current + 1}: ${text}`;
    launch(popup, close, () => timers.start(label, seconds));
  };

  function dismiss(id: number) {
    openTimer = null;
    implode(document.querySelector<HTMLElement>(`[data-timer="${id}"]`), async () => {
      timers.remove(id);
      await tick();
    });
  }

  function stepOwn(delta: number) {
    ownMinutes = String(Math.min(1440, Math.max(1, (Number(ownMinutes) || 0) + delta)));
  }

  function toggle(key: string) {
    checked = checked.includes(key) ? checked.filter((k) => k !== key) : [...checked, key];
  }

  let leaveOpen = $state(false);
  const timerRunning = $derived(timers.timers.some((t) => !t.done));
  /** Leaving loses ticks, timers and the place: ask if there is any of that to lose. */
  const unfinished = $derived(checked.length > 0 || timerRunning || (current > 0 && !last));

  function exit() {
    // backHref comes resolved from the route.
    // eslint-disable-next-line svelte/no-navigation-without-resolve
    void goto(backHref);
  }

  // The browser's or phone's Back leaves too. The links and Escape ask for themselves.
  beforeNavigate((navigation) => {
    if (navigation.type !== 'popstate' || !unfinished) return;
    navigation.cancel();
    leaveOpen = true;
  });

  /** For the links out: holds them back while the question is open. */
  function ask(event: MouseEvent, needed: boolean) {
    if (!needed) return;
    event.preventDefault();
    leaveOpen = true;
  }

  function onkeydown(event: KeyboardEvent) {
    if (event.key === 'Escape') {
      // An open popup takes Escape for itself.
      if (document.querySelector('[role="dialog"]')) return;
      event.preventDefault();
      if (unfinished) leaveOpen = true;
      else exit();
      return;
    }
    const target = event.target as HTMLElement;
    if (['INPUT', 'TEXTAREA', 'SELECT'].includes(target.tagName)) return;
    // Space on a focused control keeps pressing that control.
    if (event.key === ' ' && !target.closest('button, a, [role="dialog"]')) {
      event.preventDefault();
      go(current + 1);
    } else if (event.key === 'ArrowRight') go(current + 1);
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
<div class="fixed inset-0 bottom-(--keyboard,0px) z-45 flex flex-col bg-background">
  {#if error}
    <div class="p-4">
      <ErrorState message={error} onretry={() => load(servings ?? undefined)} />
    </div>
  {:else if !recipe}
    <Text tone="muted" role="status" class="p-4">Rezept wird geladen …</Text>
  {:else}
    <header data-cook class="border-b border-border bg-card">
      <div class="flex items-center gap-2 px-3 pt-1">
        <Button
          variant="ghost"
          size="icon"
          href={backHref}
          aria-label="Kochansicht schließen"
          onclick={(e: MouseEvent) => ask(e, unfinished)}
        >
          <Icon name="x" size="lg" />
        </Button>
        <Stack gap={0} class="min-w-0 flex-1">
          <Text variant="label" class="truncate">{recipe.title}</Text>
          <Text variant="sm" tone="muted" class="flex items-center gap-1.5" role="status">
            <Icon name="sun" size="sm" />{wakeText}
          </Text>
        </Stack>
        <Text as="span" variant="label" class="whitespace-nowrap tabular-nums">
          {#if steps.length > 0}Schritt {current + 1} von {steps.length}{/if}
        </Text>
      </div>
      {#if steps.length > 1}
        <nav aria-label="Schritte" class="flex gap-1 px-3">
          {#each steps as step, i (`${i}:${step.length}`)}
            <Button
              variant="ghost"
              class="h-6 flex-1 px-0 hover:bg-transparent"
              aria-label={`Schritt ${i + 1}`}
              aria-current={i === current ? 'step' : undefined}
              onclick={() => go(i)}
            >
              <span
                class="h-1 w-full rounded-full transition-colors duration-300 {i <= current
                  ? 'bg-primary'
                  : 'bg-border'}"
              ></span>
            </Button>
          {/each}
        </nav>
      {/if}
    </header>

    <div class="flex min-h-0 flex-1 flex-col overflow-y-auto md:flex-row md:overflow-hidden">
      <aside
        aria-label="Zutaten"
        class="order-2 flex shrink-0 flex-col gap-3 p-4 md:order-1 md:w-80 md:overflow-y-auto md:border-r md:border-border"
      >
        <Chip
          class="self-start md:hidden"
          pressed={showIngredients}
          onclick={() => (showIngredients = !showIngredients)}
        >
          <Icon name="list" size="sm" />Alle Zutaten {showIngredients ? 'ausblenden' : 'anzeigen'}
        </Chip>
        <div class="flex-col gap-3 md:flex {showIngredients ? 'flex' : 'hidden'}">
          {#if servings !== null}
            <Stepper
              label="Portionen"
              value={servings}
              format={(v) => `${v} ${v === 1 ? 'Portion' : 'Portionen'}`}
              onchange={scale}
            />
          {/if}
          {#if anyUsed}
            <Text variant="caption" tone="primary">Für diesen Schritt</Text>
            {#key current}
              <div
                class="animate-in duration-300 fade-in-0 slide-in-from-bottom-2 motion-reduce:animate-none"
              >
                <Card>
                  <CardSection class="p-3 lg:p-3">
                    <IngredientList
                      {lines}
                      only={used}
                      checkable
                      checked={new Set(checked)}
                      ontoggle={toggle}
                      size="large"
                    />
                  </CardSection>
                </Card>
              </div>
            {/key}
          {/if}
          {#if unused.some(Boolean)}
            <Text variant="caption" tone="muted">{anyUsed ? 'Übrige' : 'Zutaten'}</Text>
            <div class="px-3">
              <IngredientList
                {lines}
                only={unused}
                checkable
                checked={new Set(checked)}
                ontoggle={toggle}
              />
            </div>
          {/if}
        </div>
      </aside>

      <div
        role="group"
        aria-label="Aktueller Schritt"
        class="order-1 min-w-0 flex-1 overflow-x-hidden p-4 md:order-2 md:overflow-y-auto md:p-6"
        ontouchstart={(e: TouchEvent) => (touchX = e.touches[0].clientX)}
        ontouchend={(e: TouchEvent) => {
          if (touchX === null) return;
          const dx = e.changedTouches[0].clientX - touchX;
          touchX = null;
          if (Math.abs(dx) > 70) go(current + (dx < 0 ? 1 : -1));
        }}
      >
        {#key current}
          <div
            class="flex flex-col gap-4 min-[900px]:flex-row min-[900px]:items-start"
            in:fly={{ x: heading * 56, duration: still ? 0 : 280 }}
          >
            {#if image}
              <Button
                variant="ghost"
                class="h-44 w-full shrink-0 overflow-hidden rounded-xl p-0 min-[900px]:order-2 min-[900px]:size-72"
                aria-label={`Bild zu Schritt ${current + 1} vergrößern`}
                onclick={() => (enlarged = true)}
              >
                {#key image.url}
                  <Image src={image.url} alt="" class="aspect-auto h-full" />
                {/key}
              </Button>
              <Dialog bind:open={enlarged}>
                <DialogContent class="max-w-3xl">
                  <DialogTitle>Schritt {current + 1}</DialogTitle>
                  <Image
                    src={image.url}
                    alt={`Bild zu Schritt ${current + 1}`}
                    class="aspect-auto max-h-[75dvh] object-contain"
                  />
                </DialogContent>
              </Dialog>
            {/if}
            <Stack gap={long ? 2 : 3} class="min-w-0 flex-1">
              {#if steps.length === 0}
                <Text tone="muted">Dieses Rezept hat noch keine Schritte.</Text>
              {:else}
                <Text variant="caption" tone="primary">Schritt {current + 1}</Text>
                {#if anyUsed}
                  <ul
                    aria-label="Zutaten für diesen Schritt"
                    class="flex flex-wrap gap-2 md:hidden"
                  >
                    {#each lines as line, i (i)}
                      {#if used[i]}
                        <li>
                          <Chip>
                            {[line.quantity, line.unit, line.name]
                              .filter(Boolean)
                              .join(' ')}{line.group && twice(line.name) ? ` · ${line.group}` : ''}
                          </Chip>
                        </li>
                      {/if}
                    {/each}
                  </ul>
                {/if}
                {#each paragraphs as paragraph, i (`${current}:${i}`)}
                  <Text
                    variant={long ? 'lg' : 'cook'}
                    class={large ? 'md:font-sans md:text-h1 md:font-medium' : ''}
                  >
                    <StepText text={paragraph} onstart={startMention} />
                  </Text>
                {/each}
              {/if}
            </Stack>
          </div>
        {/key}
      </div>
    </div>

    <Dialog bind:open={() => alerts.length > 0, (open) => !open && timers.silence()}>
      <DialogContent
        bind:ref={alertPopup}
        class="items-center border-2 border-primary text-center data-[state=open]:animate-none"
      >
        <span class="animate-bounce text-primary motion-reduce:animate-none">
          <Icon name="bell" class="size-20" />
        </span>
        <DialogTitle>Timer abgelaufen</DialogTitle>
        {#each alerts as timer (timer.id)}
          <Stack gap={2} class="w-full">
            <Text variant="lg">{timer.label}</Text>
            <div class="grid grid-cols-2 gap-2">
              <Button class="h-14" variant="outline" onclick={() => timers.adjust(timer.id, 60)}>
                <Icon name="plus" />1 Min
              </Button>
              <Button class="h-14" onclick={() => timers.remove(timer.id)}>
                <Icon name="stop" />Stopp
              </Button>
            </div>
          </Stack>
        {/each}
      </DialogContent>
    </Dialog>

    <ConfirmDialog
      bind:open={leaveOpen}
      title="Kochansicht verlassen?"
      description="Abgehakte Zutaten, Timer und dein Schritt gehen verloren."
      confirmLabel="Verlassen"
      cancelLabel="Weiter kochen"
      destructive
      onconfirm={exit}
    />

    <p class="sr-only" aria-live="assertive">
      {#each doneTimers as timer (timer.id)}Timer abgelaufen: {timer.label}.
      {/each}
    </p>

    <footer class="flex flex-wrap items-center gap-3 border-t border-border bg-card p-3">
      <div
        role="group"
        aria-label="Timer"
        class="order-first flex w-full min-w-0 gap-2 overflow-x-auto md:order-2 md:w-auto md:flex-1"
      >
        {#each timers.timers as timer (timer.id)}
          <Popover
            bind:open={() => openTimer === timer.id, (open) => (openTimer = open ? timer.id : null)}
          >
            <PopoverTrigger>
              {#snippet child({ props })}
                <Button
                  variant={timer.done ? 'primary' : 'outline'}
                  class="relative h-14 min-w-48 shrink-0 flex-col items-start gap-0 overflow-hidden px-3"
                  aria-label={`Timer ${timer.label} anpassen`}
                  data-timer={timer.id}
                  {...props}
                >
                  {#if !timer.stopwatch && !timer.done}
                    <!-- SVG attribute instead of an inline style, which the CSP forbids. -->
                    <svg
                      class="absolute inset-0 size-full fill-primary/35"
                      viewBox="0 0 100 1"
                      preserveAspectRatio="none"
                      aria-hidden="true"
                    >
                      <!-- The transition bridges the 250 ms timer ticks. -->
                      <rect
                        class="transition-[width] duration-300 ease-linear motion-reduce:transition-none"
                        width={timers.progress(timer) * 100}
                        height="1"
                      />
                    </svg>
                  {/if}
                  <span class="relative flex items-center gap-2 font-mono">
                    <Icon name={timer.stopwatch ? 'timer' : 'bell'} size="sm" />
                    {timer.stopwatch
                      ? formatClock(timers.elapsed(timer))
                      : timer.done
                        ? 'fertig'
                        : formatClock(timers.remaining(timer))}
                  </span>
                  <span class="relative text-body-sm font-normal">
                    {timer.label}{timer.pausedAt !== undefined ? ' · angehalten' : ''}
                  </span>
                </Button>
              {/snippet}
            </PopoverTrigger>
            <PopoverContent side="top" class="w-(--bits-popover-anchor-width) rounded-xl p-2">
              <Stack gap={2}>
                {#if timer.stopwatch}
                  <Button class="px-2" variant="outline" onclick={() => timers.toggle(timer.id)}>
                    <Icon name={timer.pausedAt === undefined ? 'pause' : 'play'} />
                    {timer.pausedAt === undefined ? 'Anhalten' : 'Weiter laufen'}
                  </Button>
                {:else}
                  <div class="grid gap-2 {timer.done ? '' : 'grid-cols-2'}">
                    {#if !timer.done}
                      <Button
                        class="px-2"
                        variant="outline"
                        disabled={timers.remaining(timer) <= 60}
                        onclick={() => timers.adjust(timer.id, -60)}
                      >
                        <Icon name="minus" />1 Min
                      </Button>
                    {/if}
                    <Button
                      class="px-2"
                      variant="outline"
                      onclick={() => timers.adjust(timer.id, 60)}
                    >
                      <Icon name="plus" />1 Min
                    </Button>
                  </div>
                {/if}
                <Button
                  variant={timer.done ? 'primary' : 'destructive'}
                  onclick={() => dismiss(timer.id)}
                >
                  <Icon name={timer.done ? 'check' : timer.stopwatch ? 'trash' : 'stop'} />
                  {timer.done ? 'Okay' : timer.stopwatch ? 'Entfernen' : 'Stoppen'}
                </Button>
              </Stack>
            </PopoverContent>
          </Popover>
        {/each}
        <Popover bind:open={adding}>
          <PopoverTrigger>
            {#snippet child({ props })}
              <Button
                variant="outline"
                class="order-first h-14 w-14 shrink-0 px-0 md:order-none"
                aria-label="Eigener Timer oder Stoppuhr"
                data-own-timer
                {...props}
              >
                <Icon name="timer" size="lg" />
              </Button>
            {/snippet}
          </PopoverTrigger>
          <PopoverContent bind:ref={ownPopup} side="top">
            <Stack gap={3}>
              <Form onsubmit={startOwn}>
                <Stack gap={2}>
                  <Stack direction="row" gap={2}>
                    <Button
                      variant="outline"
                      size="icon"
                      aria-label="1 Minute weniger"
                      disabled={!(Number(ownMinutes) > 1)}
                      onclick={() => stepOwn(-1)}
                    >
                      <Icon name="minus" />
                    </Button>
                    <Input
                      bind:value={ownMinutes}
                      type="number"
                      inputmode="decimal"
                      min={1}
                      max={1440}
                      step="any"
                      required
                      class="min-w-0 flex-1 [appearance:textfield] text-center [&::-webkit-inner-spin-button]:appearance-none"
                      aria-label="Dauer in Minuten"
                      placeholder="Minuten"
                    />
                    <Button
                      variant="outline"
                      size="icon"
                      aria-label="1 Minute mehr"
                      onclick={() => stepOwn(1)}
                    >
                      <Icon name="plus" />
                    </Button>
                  </Stack>
                  <Button type="submit"><Icon name="play" />Timer starten</Button>
                </Stack>
              </Form>
              <Button
                variant="outline"
                onclick={() => launch(ownPopup, closeOwn, () => timers.startStopwatch())}
              >
                <Icon name="play" />Stoppuhr starten
              </Button>
            </Stack>
          </PopoverContent>
        </Popover>
      </div>
      <Button
        variant="outline"
        class="h-14 w-16 md:order-1"
        aria-label="Zurück"
        disabled={current === 0}
        onclick={() => go(current - 1)}
      >
        <Icon name="chevron-left" size="lg" />
      </Button>
      {#if last}
        <!-- "Fertig" is meant: only a running timer is worth a question. -->
        <Button
          class="h-14 flex-1 md:order-3 md:w-40 md:flex-none"
          href={backHref}
          onclick={(e: MouseEvent) => ask(e, timerRunning)}
        >
          <Icon name="check" size="lg" />Fertig
        </Button>
      {:else}
        <Button class="h-14 flex-1 md:order-3 md:w-40 md:flex-none" onclick={() => go(current + 1)}>
          Weiter<Icon name="chevron-right" size="lg" />
        </Button>
      {/if}
    </footer>
  {/if}
</div>
