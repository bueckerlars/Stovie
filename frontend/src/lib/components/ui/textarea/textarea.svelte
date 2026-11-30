<script lang="ts">
  import type { HTMLTextareaAttributes } from 'svelte/elements';
  import { cn, type WithElementRef } from '$lib/utils';

  type Props = WithElementRef<HTMLTextareaAttributes, HTMLTextAreaElement>;

  let { class: className, ref = $bindable(null), value = $bindable(), ...rest }: Props = $props();
</script>

<textarea
  bind:this={ref}
  bind:value
  class={cn(
    'min-h-24 w-full rounded-md border border-input bg-card px-3.5 py-2.5 text-body text-foreground placeholder:text-muted-foreground disabled:cursor-not-allowed disabled:opacity-50 aria-invalid:border-destructive',
    className
  )}
  {...rest}></textarea>
