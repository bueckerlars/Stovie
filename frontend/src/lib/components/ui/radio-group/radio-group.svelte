<script lang="ts">
  import { RadioGroup as RadioGroupPrimitive } from 'bits-ui';
  import { cn } from '$lib/utils';

  let {
    class: className,
    ref = $bindable(null),
    value = $bindable(''),
    ...rest
  }: RadioGroupPrimitive.RootProps = $props();
</script>

<RadioGroupPrimitive.Root
  bind:ref
  bind:value
  class={cn('flex flex-wrap gap-2.5', className)}
  {...rest}
/>
