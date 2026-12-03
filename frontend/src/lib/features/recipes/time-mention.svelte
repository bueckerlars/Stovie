<script lang="ts">
  import { Button } from '$lib/components/ui/button';
  import { Chip } from '$lib/components/ui/chip';
  import { Icon } from '$lib/components/ui/icon';
  import { Popover, PopoverContent, PopoverTrigger } from '$lib/components/ui/popover';
  import { Stack } from '$lib/components/ui/stack';
  import { formatClock, type StartMention, type TimeMention } from './timers';

  type Props = { mention: TimeMention; onstart: StartMention };

  let { mention, onstart }: Props = $props();

  let open = $state(false);
  let content = $state<HTMLElement | null>(null);
  /** Unset until changed; then it survives closing the popover. */
  let chosen = $state<number>();
  const seconds = $derived(chosen ?? mention.seconds);
</script>

<Popover bind:open>
  <PopoverTrigger
    class="cursor-pointer rounded-sm bg-butter-soft px-1 text-butter-soft-foreground underline decoration-dotted underline-offset-4 hover:decoration-solid hover:ring-2 hover:ring-butter data-[state=open]:ring-2 data-[state=open]:ring-butter"
    title="Timer stellen"
  >
    {mention.text}
  </PopoverTrigger>
  <PopoverContent bind:ref={content} side="top" align="center" class="w-60 rounded-xl p-3">
    <Stack gap={2}>
      {#if mention.maxSeconds}
        <Stack direction="row" gap={2} class="justify-center">
          {#each [mention.seconds, mention.maxSeconds] as bound (bound)}
            <Chip pressed={seconds === bound} onclick={() => (chosen = bound)}>
              {formatClock(bound)}
            </Chip>
          {/each}
        </Stack>
      {/if}
      <div class="flex items-center justify-between gap-2">
        <Button
          variant="outline"
          size="icon"
          aria-label="1 Minute weniger"
          disabled={seconds <= 60}
          onclick={() => (chosen = Math.max(60, seconds - 60))}
        >
          <Icon name="minus" />
        </Button>
        <span class="font-mono text-h2 tabular-nums" aria-live="polite">
          {formatClock(seconds)}
        </span>
        <Button
          variant="outline"
          size="icon"
          aria-label="1 Minute mehr"
          onclick={() => (chosen = seconds + 60)}
        >
          <Icon name="plus" />
        </Button>
      </div>
      <!-- The handler closes the popup itself, once it has taken its picture of it. -->
      <Button onclick={() => onstart(mention.text, seconds, content, () => (open = false))}>
        <Icon name="play" />Timer starten
      </Button>
    </Stack>
  </PopoverContent>
</Popover>
