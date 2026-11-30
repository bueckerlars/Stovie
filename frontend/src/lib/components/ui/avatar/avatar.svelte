<script lang="ts">
  import type { HTMLAttributes } from 'svelte/elements';
  import { cn } from '$lib/utils';

  type Props = HTMLAttributes<HTMLSpanElement> & { name: string; size?: 'sm' | 'md' };

  let { name, size = 'md', class: className, ...rest }: Props = $props();

  const initial = $derived(name.trim().charAt(0).toUpperCase());
  // Two tones from the design (herb for L, primary for J), picked by the letter so it stays stable.
  const tone = $derived(
    initial.charCodeAt(0) % 2
      ? 'bg-primary-soft text-primary-soft-foreground'
      : 'bg-herb-soft text-herb-soft-foreground'
  );
</script>

<span
  aria-hidden="true"
  class={cn(
    'flex shrink-0 items-center justify-center rounded-full font-bold',
    size === 'sm' ? 'size-8 text-body-sm' : 'size-9 text-body',
    tone,
    className
  )}
  {...rest}
>
  {initial}
</span>
