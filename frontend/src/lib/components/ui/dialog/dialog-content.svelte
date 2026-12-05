<script lang="ts">
  import { Dialog as DialogPrimitive } from 'bits-ui';
  import { cn } from '$lib/utils';
  import { Icon } from '../icon';

  type Props = DialogPrimitive.ContentProps & { closeLabel?: string };

  let {
    class: className,
    ref = $bindable(null),
    closeLabel = 'Schließen',
    children,
    ...rest
  }: Props = $props();
</script>

<DialogPrimitive.Portal>
  <DialogPrimitive.Overlay
    class="fixed inset-0 z-50 bg-foreground/40 data-[state=open]:animate-in data-[state=open]:fade-in-0"
  />
  <DialogPrimitive.Content
    bind:ref
    class={cn(
      'text-card-foreground fixed top-[calc(50%-var(--keyboard,0px)/2)] left-1/2 z-50 flex max-h-[calc(100dvh-2rem-var(--keyboard,0px))] w-[calc(100%-2rem)] max-w-lg -translate-x-1/2 -translate-y-1/2 flex-col gap-4 overflow-y-auto rounded-lg border border-border bg-card p-6 shadow-lg data-[state=open]:animate-in data-[state=open]:fade-in-0 data-[state=open]:zoom-in-95',
      className
    )}
    {...rest}
  >
    {@render children?.()}
    <DialogPrimitive.Close
      class="absolute top-3 right-3 inline-flex size-11 items-center justify-center rounded-md text-muted-foreground hover:bg-accent"
    >
      <Icon name="x" />
      <span class="sr-only">{closeLabel}</span>
    </DialogPrimitive.Close>
  </DialogPrimitive.Content>
</DialogPrimitive.Portal>
