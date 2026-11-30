<script lang="ts">
  import { Switch as SwitchPrimitive } from 'bits-ui';
  import { cn } from '$lib/utils';

  let {
    class: className,
    ref = $bindable(null),
    checked = $bindable(false),
    ...rest
  }: SwitchPrimitive.RootProps = $props();
</script>

<SwitchPrimitive.Root
  bind:ref
  bind:checked
  class={cn(
    'peer inline-flex h-6 w-11 shrink-0 items-center rounded-full border border-input bg-card p-0.5 transition-colors disabled:cursor-not-allowed disabled:opacity-50 data-[state=checked]:border-transparent data-[state=checked]:bg-herb',
    className
  )}
  {...rest}
>
  <SwitchPrimitive.Thumb
    class="pointer-events-none block size-4.5 rounded-full bg-input transition-transform data-[state=checked]:translate-x-5 data-[state=checked]:bg-herb-foreground"
  />
</SwitchPrimitive.Root>
