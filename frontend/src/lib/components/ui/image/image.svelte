<script lang="ts">
  import type { HTMLAttributes, HTMLImgAttributes } from 'svelte/elements';
  import { cn } from '$lib/utils';

  type Props = Omit<HTMLImgAttributes, 'src'> & {
    src?: string | null;
    alt: string;
    /** Used for the placeholder initial when there is no photo. */
    fallback?: string;
  };

  let { src, alt, fallback, class: className, ...rest }: Props = $props();
  let failed = $state(false);
  const initial = $derived((fallback ?? alt).trim().charAt(0).toUpperCase());
</script>

<!-- 4:3, radius-xl, no frame. No photo: muted surface with the initial in Fraunces (design system README). -->
{#if src && !failed}
  <img
    {src}
    {alt}
    loading="lazy"
    onerror={() => (failed = true)}
    class={cn('aspect-[4/3] w-full rounded-xl object-cover', className)}
    {...rest}
  />
{:else}
  <div
    {...rest as HTMLAttributes<HTMLDivElement>}
    role={alt ? 'img' : undefined}
    aria-label={alt || undefined}
    aria-hidden={alt ? undefined : 'true'}
    class={cn(
      'flex aspect-[4/3] w-full items-center justify-center rounded-xl bg-muted font-serif text-display text-subtle-foreground',
      className
    )}
  >
    <span aria-hidden="true">{initial}</span>
  </div>
{/if}
