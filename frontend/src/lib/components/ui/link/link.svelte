<script lang="ts" module>
  import { tv, type VariantProps } from 'tailwind-variants';

  export const linkVariants = tv({
    base: 'rounded-sm',
    variants: {
      variant: {
        default:
          'font-semibold text-primary underline-offset-4 hover:text-primary-hover hover:underline',
        plain: 'text-inherit'
      }
    },
    defaultVariants: { variant: 'default' }
  });
</script>

<script lang="ts">
  import type { HTMLAnchorAttributes } from 'svelte/elements';
  import { cn, type WithElementRef } from '$lib/utils';

  type Props = WithElementRef<HTMLAnchorAttributes, HTMLAnchorElement> &
    VariantProps<typeof linkVariants>;

  let { class: className, variant, ref = $bindable(null), children, ...rest }: Props = $props();
</script>

<a bind:this={ref} class={cn(linkVariants({ variant }), className)} {...rest}>
  {@render children?.()}
</a>
