<script lang="ts">
  import type { HTMLAttributes } from 'svelte/elements';
  import { cn } from '$lib/utils';

  type Props = HTMLAttributes<HTMLDivElement> & {
    size?: 'sm' | 'md' | 'lg' | 'full';
    /** Vertical page padding (space-6 phone, space-8 desktop). */
    padded?: boolean;
  };

  let { size = 'lg', padded = false, class: className, children, ...rest }: Props = $props();
  const sizes = { sm: 'max-w-xl', md: 'max-w-3xl', lg: 'max-w-6xl', full: 'max-w-none' };
</script>

<!-- Page gutter: space-4 on phones, space-8 on desktop (design system). -->
<div
  class={cn('mx-auto w-full px-4 lg:px-8', padded && 'py-6 lg:py-8', sizes[size], className)}
  {...rest}
>
  {@render children?.()}
</div>
