<script lang="ts">
  import type { HTMLAttributes } from 'svelte/elements';
  import { cn } from '$lib/utils';

  type Props = HTMLAttributes<HTMLDivElement> & {
    /** Minimum column width: auto-fill grid. */
    min?: 'sm' | 'md' | 'lg';
    gap?: 2 | 4 | 6;
  };

  let { min = 'md', gap = 4, class: className, children, ...rest }: Props = $props();

  const mins = {
    sm: 'grid-cols-[repeat(auto-fill,minmax(12.5rem,1fr))]',
    md: 'grid-cols-[repeat(auto-fill,minmax(15.5rem,1fr))]',
    lg: 'grid-cols-[repeat(auto-fill,minmax(20rem,1fr))]'
  };
  const gaps = { 2: 'gap-2', 4: 'gap-4', 6: 'gap-6' };
</script>

<div class={cn('grid', mins[min], gaps[gap], className)} {...rest}>{@render children?.()}</div>
