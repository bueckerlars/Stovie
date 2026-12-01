<script lang="ts">
  import { DropdownMenu as DropdownMenuPrimitive } from 'bits-ui';
  import { cn } from '$lib/utils';

  // Pass `child` to render a link (href navigation) instead of a div.
  type Props = DropdownMenuPrimitive.ItemProps & { variant?: 'default' | 'destructive' };

  let {
    class: className,
    ref = $bindable(null),
    variant = 'default',
    children,
    ...rest
  }: Props = $props();
</script>

<DropdownMenuPrimitive.Item
  bind:ref
  data-variant={variant}
  class={cn(
    "relative flex cursor-default items-center gap-2 rounded-sm px-2 py-1.5 text-body-sm outline-none select-none data-[disabled]:pointer-events-none data-[disabled]:opacity-50 data-[highlighted]:bg-accent data-[highlighted]:text-accent-foreground data-[variant=destructive]:text-destructive data-[variant=destructive]:data-[highlighted]:bg-destructive/10 data-[variant=destructive]:data-[highlighted]:text-destructive pointer-coarse:min-h-11 [&_svg]:pointer-events-none [&_svg]:size-4 [&_svg]:shrink-0 data-[variant=destructive]:[&_svg]:text-destructive [&_svg:not([class*='text-'])]:text-muted-foreground",
    className
  )}
  {...rest}
>
  {@render children?.()}
</DropdownMenuPrimitive.Item>
