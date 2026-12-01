<script lang="ts" module>
  import { tv, type VariantProps } from 'tailwind-variants';

  export const buttonVariants = tv({
    base: 'inline-flex shrink-0 items-center justify-center gap-2 rounded-md border border-transparent text-label whitespace-nowrap transition-[background-color,box-shadow] disabled:pointer-events-none disabled:opacity-50 aria-disabled:pointer-events-none aria-disabled:opacity-50',
    variants: {
      variant: {
        primary: 'bg-primary text-primary-foreground shadow-sm hover:bg-primary-hover',
        secondary: 'bg-accent text-foreground hover:shadow-sm',
        outline: 'border-input bg-card text-foreground hover:shadow-sm',
        ghost: 'bg-transparent text-foreground hover:bg-accent',
        plum: 'bg-plum-soft text-plum-soft-foreground hover:shadow-sm',
        destructive: 'bg-destructive text-destructive-foreground hover:shadow-sm'
      },
      size: {
        default: 'h-11 px-5',
        sm: 'h-9 px-3.5',
        icon: 'size-11'
      }
    },
    defaultVariants: { variant: 'primary', size: 'default' }
  });

  export type ButtonVariant = VariantProps<typeof buttonVariants>['variant'];
  export type ButtonSize = VariantProps<typeof buttonVariants>['size'];
</script>

<script lang="ts">
  import type { HTMLAnchorAttributes, HTMLButtonAttributes } from 'svelte/elements';
  import { cn, type WithElementRef } from '$lib/utils';

  type Props = WithElementRef<HTMLButtonAttributes & Omit<HTMLAnchorAttributes, 'type'>> & {
    variant?: ButtonVariant;
    size?: ButtonSize;
  };

  let {
    class: className,
    variant = 'primary',
    size = 'default',
    ref = $bindable(null),
    href = undefined,
    type = 'button',
    disabled,
    children,
    ...rest
  }: Props = $props();
</script>

{#if href}
  <a
    bind:this={ref}
    class={cn(buttonVariants({ variant, size }), className)}
    href={disabled ? undefined : href}
    aria-disabled={disabled}
    {...rest as HTMLAnchorAttributes}
  >
    {@render children?.()}
  </a>
{:else}
  <button
    bind:this={ref}
    class={cn(buttonVariants({ variant, size }), className)}
    {type}
    {disabled}
    {...rest as HTMLButtonAttributes}
  >
    {@render children?.()}
  </button>
{/if}
