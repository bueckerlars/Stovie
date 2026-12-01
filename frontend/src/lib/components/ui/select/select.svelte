<script lang="ts">
  import type { HTMLSelectAttributes } from 'svelte/elements';
  import { cn, type WithElementRef } from '$lib/utils';
  import { Icon } from '../icon';

  // shortcut: native <select> styled to the tokens, switch to a Bits UI Select once a design needs rich options.
  type Props = WithElementRef<HTMLSelectAttributes, HTMLSelectElement>;

  let {
    class: className,
    ref = $bindable(null),
    value = $bindable(),
    children,
    ...rest
  }: Props = $props();
</script>

<!-- The wrapper takes the width classes; the chevron is ours, so the text never runs under it. -->
<div class={cn('relative w-full', className)}>
  <select
    bind:this={ref}
    bind:value
    class="h-11 w-full appearance-none truncate rounded-md border border-input bg-card pr-10 pl-3.5 text-body text-foreground disabled:cursor-not-allowed disabled:opacity-50"
    {...rest}
  >
    {@render children?.()}
  </select>
  <Icon
    name="chevron-down"
    class="pointer-events-none absolute top-1/2 right-3 -translate-y-1/2 text-muted-foreground"
  />
</div>
