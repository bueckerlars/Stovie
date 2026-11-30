<script lang="ts">
  import type { HTMLAttributes } from 'svelte/elements';
  import { cn } from '$lib/utils';

  type Props = HTMLAttributes<HTMLDivElement> & { part: 'header' | 'footer' };

  let { part, class: className, children, ...rest }: Props = $props();
  const parts = {
    header: 'flex flex-col gap-1 pr-10',
    footer: 'flex flex-col-reverse gap-2 sm:flex-row sm:justify-end'
  };
</script>

<div class={cn(parts[part], className)} {...rest}>{@render children?.()}</div>
