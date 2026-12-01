<script lang="ts">
  import { DropdownMenu as DropdownMenuPrimitive } from 'bits-ui';
  import { cn } from '$lib/utils';

  type Props = DropdownMenuPrimitive.ContentProps;

  let {
    class: className,
    ref = $bindable(null),
    align = 'start',
    sideOffset = 4,
    children,
    ...rest
  }: Props = $props();
</script>

<DropdownMenuPrimitive.Portal>
  <!-- Width follows the content; collision handling keeps it inside the viewport. -->
  <DropdownMenuPrimitive.Content
    bind:ref
    {align}
    {sideOffset}
    collisionPadding={8}
    class={cn(
      'z-50 max-h-(--bits-dropdown-menu-content-available-height) min-w-[8rem] origin-(--bits-dropdown-menu-content-transform-origin) overflow-x-hidden overflow-y-auto rounded-md border border-border bg-popover p-1 text-popover-foreground shadow-md outline-none data-[side=bottom]:slide-in-from-top-2 data-[side=left]:slide-in-from-right-2 data-[side=right]:slide-in-from-left-2 data-[side=top]:slide-in-from-bottom-2 data-[state=closed]:animate-out data-[state=closed]:fade-out-0 data-[state=closed]:zoom-out-95 data-[state=open]:animate-in data-[state=open]:fade-in-0 data-[state=open]:zoom-in-95 motion-reduce:animate-none',
      className
    )}
    {...rest}
  >
    {@render children?.()}
  </DropdownMenuPrimitive.Content>
</DropdownMenuPrimitive.Portal>
