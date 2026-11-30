<script lang="ts">
  import type { HTMLAttributes } from 'svelte/elements';
  import { cn } from '$lib/utils';

  type Props = HTMLAttributes<HTMLDivElement> & { tone?: 'default' | 'butter' | 'herb' };

  let { class: className, tone = 'default', children, ...rest }: Props = $props();
  const tones = {
    default: 'bg-card text-card-foreground',
    butter: 'bg-butter-soft text-butter-soft-foreground',
    herb: 'bg-herb-soft text-herb-soft-foreground'
  };
</script>

<div
  class={cn(
    'overflow-hidden rounded-lg border border-border shadow-sm transition-shadow',
    tones[tone],
    className
  )}
  {...rest}
>
  {@render children?.()}
</div>
