<script lang="ts">
  import type { HTMLAttributes } from 'svelte/elements';
  import { cn } from '$lib/utils';

  type Props = HTMLAttributes<HTMLSpanElement> & {
    name: string;
    size?: 'sm' | 'md' | 'lg';
    /** The picture; without one, the initial. */
    src?: string | null;
  };

  let { name, size = 'md', src, class: className, ...rest }: Props = $props();

  const sizes = { sm: 'size-8 text-body-sm', md: 'size-9 text-body', lg: 'size-20 text-h2' };

  /** The `src` that did not load, e.g. removed meanwhile: back to the initial. */
  let broken = $state<string | null>(null);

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
    'flex shrink-0 items-center justify-center overflow-hidden rounded-full font-bold',
    sizes[size],
    tone,
    className
  )}
  {...rest}
>
  {#if src && src !== broken}
    <img {src} alt="" class="size-full object-cover" onerror={() => (broken = src)} />
  {:else}
    {initial}
  {/if}
</span>
