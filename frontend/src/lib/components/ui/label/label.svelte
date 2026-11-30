<script lang="ts">
  import { Label as LabelPrimitive } from 'bits-ui';
  import { cn } from '$lib/utils';

  let { class: className, ref = $bindable(null), ...rest }: LabelPrimitive.RootProps = $props();
</script>

<LabelPrimitive.Root
  bind:ref
  class={cn('block text-label text-foreground peer-disabled:opacity-50', className)}
  {...rest}
/>
