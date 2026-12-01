<script lang="ts">
  import { DropdownMenu as DropdownMenuPrimitive } from 'bits-ui';
  import { cn } from '$lib/utils';

  // Pass `child` to render a link (href navigation) instead of a div.
  type Props = DropdownMenuPrimitive.ItemProps;

  let { class: className, ref = $bindable(null), children, ...rest }: Props = $props();
</script>

<DropdownMenuPrimitive.Item
  bind:ref
  class={cn(
    'flex h-11 cursor-pointer items-center gap-3 rounded-sm px-3 text-body-sm font-semibold text-foreground outline-none data-[highlighted]:bg-muted',
    className
  )}
  {...rest}
>
  {@render children?.()}
</DropdownMenuPrimitive.Item>
