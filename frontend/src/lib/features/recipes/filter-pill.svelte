<script lang="ts">
  import type { Snippet } from 'svelte';
  import { Button } from '$lib/components/ui/button';
  import { Icon } from '$lib/components/ui/icon';
  import { Stack } from '$lib/components/ui/stack';
  import { cn } from '$lib/utils';

  type Props = {
    active: boolean;
    clearLabel: string;
    onclear: () => void;
    /** Renders the menu trigger; receives the class for its button. */
    trigger: Snippet<[string]>;
  };

  let { active, clearLabel, onclear, trigger }: Props = $props();
</script>

<Stack
  direction="row"
  gap={0}
  align="center"
  class={cn(
    'h-9 shrink-0 rounded-full text-body-sm font-semibold transition-colors motion-reduce:transition-none',
    active
      ? 'bg-primary-soft text-primary-soft-foreground'
      : 'bg-accent text-muted-foreground hover:text-foreground'
  )}
>
  {@render trigger(
    cn(
      'inline-flex h-9 cursor-pointer items-center gap-1.5 pl-3.5',
      active
        ? 'rounded-l-full rounded-r-none pr-2 hover:bg-primary-soft-foreground/10'
        : 'rounded-full pr-3'
    )
  )}
  {#if active}
    <Button
      variant="ghost"
      aria-label={clearLabel}
      class="h-9 w-9 rounded-l-none rounded-r-full px-0 text-primary-soft-foreground hover:bg-primary-soft-foreground/10"
      onclick={onclear}
    >
      <Icon name="x" size="sm" />
    </Button>
  {/if}
</Stack>
