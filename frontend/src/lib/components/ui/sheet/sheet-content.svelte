<script lang="ts" module>
  import { tv, type VariantProps } from 'tailwind-variants';

  export const sheetVariants = tv({
    base: 'fixed z-50 flex flex-col gap-4 overflow-y-auto bg-card p-6 text-card-foreground shadow-lg data-[state=open]:animate-in',
    variants: {
      side: {
        bottom:
          'inset-x-0 bottom-(--keyboard,0px) max-h-[calc(85dvh-var(--keyboard,0px))] rounded-t-xl border-t border-border data-[state=open]:slide-in-from-bottom',
        right:
          'top-0 right-0 bottom-(--keyboard,0px) w-full max-w-md border-l border-border data-[state=open]:slide-in-from-right'
      }
    },
    defaultVariants: { side: 'bottom' }
  });
</script>

<script lang="ts">
  import { Dialog as DialogPrimitive } from 'bits-ui';
  import { cn } from '$lib/utils';
  import { Icon } from '../icon';

  type Props = DialogPrimitive.ContentProps &
    VariantProps<typeof sheetVariants> & { closeLabel?: string };

  let {
    class: className,
    side,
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
  <DialogPrimitive.Content bind:ref class={cn(sheetVariants({ side }), className)} {...rest}>
    {@render children?.()}
    <DialogPrimitive.Close
      class="absolute top-3 right-3 inline-flex size-11 items-center justify-center rounded-md text-muted-foreground hover:bg-accent"
    >
      <Icon name="x" />
      <span class="sr-only">{closeLabel}</span>
    </DialogPrimitive.Close>
  </DialogPrimitive.Content>
</DialogPrimitive.Portal>
