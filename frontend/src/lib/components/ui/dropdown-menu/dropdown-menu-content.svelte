<script lang="ts">
  import { DropdownMenu as DropdownMenuPrimitive } from 'bits-ui';
  import { cn } from '$lib/utils';

  type Props = DropdownMenuPrimitive.ContentProps;

  let { class: className, ref = $bindable(null), children, ...rest }: Props = $props();
</script>

<DropdownMenuPrimitive.Portal>
  <!-- Collision handling keeps it inside the viewport; width follows the trigger. -->
  <DropdownMenuPrimitive.Content
    bind:ref
    collisionPadding={8}
    sideOffset={6}
    class={cn(
      'z-50 w-(--bits-dropdown-menu-anchor-width) max-w-[calc(100vw-1rem)] min-w-52 rounded-md border border-border bg-card p-1 shadow-lg data-[state=open]:animate-in data-[state=open]:fade-in-0',
      className
    )}
    {...rest}
  >
    {@render children?.()}
  </DropdownMenuPrimitive.Content>
</DropdownMenuPrimitive.Portal>
