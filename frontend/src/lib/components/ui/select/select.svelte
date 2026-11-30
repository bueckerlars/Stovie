<script lang="ts">
  import type { HTMLSelectAttributes } from 'svelte/elements';
  import { cn, type WithElementRef } from '$lib/utils';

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

<select
  bind:this={ref}
  bind:value
  class={cn(
    'h-11 w-full rounded-md border border-input bg-card px-3.5 text-body text-foreground disabled:cursor-not-allowed disabled:opacity-50',
    className
  )}
  {...rest}
>
  {@render children?.()}
</select>
