<script lang="ts">
  import type { HTMLAttributes } from 'svelte/elements';
  import { cn } from '$lib/utils';
  import { Icon } from '../icon';

  type Props = HTMLAttributes<HTMLDivElement> & { tone?: 'destructive' | 'herb' | 'butter' };

  let { tone = 'destructive', class: className, children, ...rest }: Props = $props();

  const tones = {
    destructive: 'border-destructive bg-card text-destructive',
    herb: 'border-herb bg-herb-soft text-herb-soft-foreground',
    butter: 'border-butter bg-butter-soft text-butter-soft-foreground'
  };
  const icons = { destructive: 'triangle-alert', herb: 'check', butter: 'triangle-alert' } as const;
</script>

<!-- Errors interrupt (alert), everything else is polite (status). -->
<div
  role={tone === 'destructive' ? 'alert' : 'status'}
  class={cn(
    'flex items-start gap-2 rounded-md border px-3.5 py-3 text-body-sm font-semibold',
    tones[tone],
    className
  )}
  {...rest}
>
  <Icon name={icons[tone]} size="sm" class="mt-0.5 shrink-0" />
  <div>{@render children?.()}</div>
</div>
