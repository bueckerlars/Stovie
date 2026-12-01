<script lang="ts">
  import type { HTMLAttributes } from 'svelte/elements';
  import { cn, type WithElementRef } from '$lib/utils';

  let {
    class: className,
    ref = $bindable(null),
    children,
    ...rest
  }: WithElementRef<HTMLAttributes<HTMLDivElement>> = $props();
</script>

<div
  bind:this={ref}
  class={cn('px-2 py-1.5 text-caption text-muted-foreground', className)}
  {...rest}
>
  {@render children?.()}
</div>
