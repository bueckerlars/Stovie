<script lang="ts">
  import type { Snippet } from 'svelte';
  import { Button, type ButtonVariant } from '../button';
  import { DropdownMenu, DropdownMenuContent, DropdownMenuTrigger } from '../dropdown-menu';
  import { Icon } from '../icon';
  import { cn } from '$lib/utils';

  type Props = {
    /** Target of the main part. */
    href: string;
    variant?: ButtonVariant;
    /** Accessible name of the chevron part. */
    menuLabel: string;
    class?: string;
    /** Content of the main part. */
    children: Snippet;
    /** Menu items (DropdownMenuItem ...). */
    menu: Snippet;
  };

  let { href, variant = 'primary', menuLabel, class: className, children, menu }: Props = $props();

  // The focused half is lifted above its neighbour so the ring is not clipped by it.
  const half = 'h-9 text-body-sm pointer-coarse:h-11 focus-visible:relative focus-visible:z-10';
</script>

<div class={cn('inline-flex', className)}>
  <Button {href} {variant} size="sm" class={cn(half, 'rounded-r-none px-3')}>
    {@render children()}
  </Button>
  <DropdownMenu>
    <DropdownMenuTrigger>
      {#snippet child({ props })}
        <Button
          {...props}
          {variant}
          size="sm"
          aria-label={menuLabel}
          class={cn(half, 'w-9 rounded-l-none border-l-current/20 px-0')}
        >
          <Icon name="chevron-down" size="sm" />
        </Button>
      {/snippet}
    </DropdownMenuTrigger>
    <DropdownMenuContent align="end">{@render menu()}</DropdownMenuContent>
  </DropdownMenu>
</div>
