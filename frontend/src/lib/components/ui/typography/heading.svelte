<script lang="ts">
  import type { HTMLAttributes } from 'svelte/elements';
  import { cn } from '$lib/utils';

  type Style = 'display' | 'h1' | 'h2' | 'h3';
  type Props = HTMLAttributes<HTMLHeadingElement> & {
    /** Visual style, independent of the semantic level. */
    variant?: Style;
    level?: 1 | 2 | 3 | 4;
  };

  let { variant = 'h1', level, class: className, children, ...rest }: Props = $props();

  const styles = {
    display: 'text-h1 lg:text-display',
    h1: 'text-h1',
    h2: 'text-h2',
    h3: 'text-h3'
  };
  const defaultLevel = { display: 1, h1: 1, h2: 2, h3: 3 } as const;
  const tag = $derived(`h${level ?? defaultLevel[variant]}`);
</script>

<svelte:element
  this={tag}
  class={cn('font-serif text-foreground', styles[variant], className)}
  {...rest}
>
  {@render children?.()}
</svelte:element>
