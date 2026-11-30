<script lang="ts">
  import { Checkbox as CheckboxPrimitive } from 'bits-ui';
  import { cn } from '$lib/utils';
  import { Icon } from '../icon';

  let {
    class: className,
    ref = $bindable(null),
    checked = $bindable(false),
    ...rest
  }: CheckboxPrimitive.RootProps = $props();
</script>

<CheckboxPrimitive.Root
  bind:ref
  bind:checked
  class={cn(
    'peer flex size-6 shrink-0 items-center justify-center rounded-sm border border-input bg-card text-primary-foreground transition-colors disabled:cursor-not-allowed disabled:opacity-50 data-[state=checked]:border-transparent data-[state=checked]:bg-herb data-[state=checked]:text-herb-foreground',
    className
  )}
  {...rest}
>
  {#snippet children({ checked })}
    {#if checked}<Icon name="check" size="sm" />{/if}
  {/snippet}
</CheckboxPrimitive.Root>
