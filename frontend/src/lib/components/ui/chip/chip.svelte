<script lang="ts" module>
  import { tv, type VariantProps } from 'tailwind-variants';

  export const chipVariants = tv({
    base: 'inline-flex h-8 items-center gap-1.5 rounded-full border px-3.5 text-body-sm font-semibold whitespace-nowrap',
    variants: {
      variant: {
        default: 'border-border bg-card text-foreground',
        have: 'border-transparent bg-herb-soft text-herb-soft-foreground',
        selected: 'border-transparent bg-primary-soft text-primary-soft-foreground',
        plum: 'border-transparent bg-plum-soft text-plum-soft-foreground',
        butter: 'border-transparent bg-butter-soft text-butter-soft-foreground'
      }
    },
    defaultVariants: { variant: 'default' }
  });

  export type ChipVariant = VariantProps<typeof chipVariants>['variant'];
</script>

<script lang="ts">
  import type { HTMLButtonAttributes } from 'svelte/elements';
  import { cn } from '$lib/utils';

  type Props = Omit<HTMLButtonAttributes, 'type'> & {
    variant?: ChipVariant;
    /** Toggle chip: renders a button with aria-pressed and switches to `selected`. */
    pressed?: boolean;
  };

  let {
    class: className,
    variant = 'default',
    pressed,
    children,
    onclick,
    ...rest
  }: Props = $props();

  const interactive = $derived(pressed !== undefined || onclick !== undefined);
  const resolved = $derived(pressed ? 'selected' : variant);
</script>

{#if interactive}
  <button
    type="button"
    aria-pressed={pressed}
    {onclick}
    class={cn(chipVariants({ variant: resolved }), 'cursor-pointer', className)}
    {...rest}
  >
    {@render children?.()}
  </button>
{:else}
  <span class={cn(chipVariants({ variant: resolved }), className)}>{@render children?.()}</span>
{/if}
