<script lang="ts">
  import { DropdownMenu as DropdownMenuPrimitive } from 'bits-ui';
  import { cn } from '$lib/utils';
  import { Icon } from '../icon';

  let {
    class: className,
    ref = $bindable(null),
    checked = $bindable(false),
    children: label,
    ...rest
  }: DropdownMenuPrimitive.CheckboxItemProps = $props();
</script>

<DropdownMenuPrimitive.CheckboxItem
  bind:ref
  bind:checked
  closeOnSelect={false}
  class={cn(
    'relative flex cursor-default items-center gap-2 rounded-sm py-1.5 pr-2 pl-8 text-body-sm outline-none select-none data-[disabled]:pointer-events-none data-[disabled]:opacity-50 data-[highlighted]:bg-accent data-[highlighted]:text-accent-foreground pointer-coarse:min-h-11',
    className
  )}
  {...rest}
>
  {#snippet children(state)}
    <!-- Visual checkbox (same look as ui/checkbox, radius scaled to 16px: rounded-sm would be a circle); the item itself carries role and state. -->
    <span
      class={cn(
        'pointer-events-none absolute left-2 flex size-4 items-center justify-center rounded-[5px] border transition-colors',
        state.checked
          ? 'border-transparent bg-herb text-herb-foreground'
          : 'border-input bg-popover'
      )}
    >
      {#if state.checked}<Icon name="check" size="sm" class="size-3" />{/if}
    </span>
    {@render label?.(state)}
  {/snippet}
</DropdownMenuPrimitive.CheckboxItem>
