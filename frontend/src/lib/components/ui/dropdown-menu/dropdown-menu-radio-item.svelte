<script lang="ts">
  import { DropdownMenu as DropdownMenuPrimitive } from 'bits-ui';
  import { cn } from '$lib/utils';

  let {
    class: className,
    ref = $bindable(null),
    children: label,
    ...rest
  }: DropdownMenuPrimitive.RadioItemProps = $props();
</script>

<DropdownMenuPrimitive.RadioItem
  bind:ref
  class={cn(
    'relative flex cursor-default items-center gap-2 rounded-sm py-1.5 pr-2 pl-8 text-body-sm outline-none select-none data-[disabled]:pointer-events-none data-[disabled]:opacity-50 data-[highlighted]:bg-accent data-[highlighted]:text-accent-foreground pointer-coarse:min-h-11',
    className
  )}
  {...rest}
>
  {#snippet children(state)}
    <span class="pointer-events-none absolute left-2 flex size-3.5 items-center justify-center">
      {#if state.checked}<span class="size-2 rounded-full bg-current"></span>{/if}
    </span>
    {@render label?.(state)}
  {/snippet}
</DropdownMenuPrimitive.RadioItem>
