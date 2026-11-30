<script lang="ts">
  import type { HTMLAttributes } from 'svelte/elements';
  import { cn } from '$lib/utils';

  type Props = HTMLAttributes<HTMLDivElement> & { part?: 'header' | 'content' | 'footer' };

  let { class: className, part = 'content', children, ...rest }: Props = $props();
  const parts = {
    header: 'flex flex-col gap-1 px-5 pt-5 lg:px-6 lg:pt-6',
    content: 'p-5 lg:p-6',
    footer: 'flex items-center gap-2 px-5 pb-5 lg:px-6 lg:pb-6'
  };
</script>

<div class={cn(parts[part], className)} {...rest}>{@render children?.()}</div>
