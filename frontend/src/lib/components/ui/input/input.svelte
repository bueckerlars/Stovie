<script lang="ts">
  import type { HTMLInputAttributes } from 'svelte/elements';
  import { cn, type WithElementRef } from '$lib/utils';

  type Props = WithElementRef<HTMLInputAttributes, HTMLInputElement>;

  let { class: className, ref = $bindable(null), value = $bindable(), ...rest }: Props = $props();
</script>

<input
  bind:this={ref}
  bind:value
  class={cn(
    'h-11 w-full rounded-md border border-input bg-card px-3.5 text-body text-foreground placeholder:text-muted-foreground disabled:cursor-not-allowed disabled:opacity-50 aria-invalid:border-destructive',
    className
  )}
  {...rest}
/>
