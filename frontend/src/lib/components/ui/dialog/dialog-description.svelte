<script lang="ts">
  import { Dialog as DialogPrimitive } from 'bits-ui';
  import { cn } from '$lib/utils';

  let {
    class: className,
    ref = $bindable(null),
    ...rest
  }: DialogPrimitive.DescriptionProps = $props();
</script>

<DialogPrimitive.Description
  bind:ref
  class={cn('text-body-sm text-muted-foreground', className)}
  {...rest}
/>
