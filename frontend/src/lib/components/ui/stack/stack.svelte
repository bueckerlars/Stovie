<script lang="ts" module>
  import { tv, type VariantProps } from 'tailwind-variants';

  export const stackVariants = tv({
    base: 'flex',
    variants: {
      direction: { column: 'flex-col', row: 'flex-row' },
      gap: {
        0: 'gap-0',
        1: 'gap-1',
        2: 'gap-2',
        3: 'gap-3',
        4: 'gap-4',
        5: 'gap-5',
        6: 'gap-6',
        8: 'gap-8',
        12: 'gap-12'
      },
      align: {
        start: 'items-start',
        center: 'items-center',
        end: 'items-end',
        stretch: 'items-stretch',
        baseline: 'items-baseline'
      },
      justify: {
        start: 'justify-start',
        center: 'justify-center',
        end: 'justify-end',
        between: 'justify-between'
      },
      wrap: { true: 'flex-wrap' }
    },
    defaultVariants: { direction: 'column', gap: 4 }
  });

  export type StackProps = VariantProps<typeof stackVariants>;
</script>

<script lang="ts">
  import type { HTMLAttributes } from 'svelte/elements';
  import { cn } from '$lib/utils';

  type Props = HTMLAttributes<HTMLElement> &
    StackProps & {
      as?: 'div' | 'section' | 'ul' | 'ol' | 'li' | 'header' | 'footer' | 'main' | 'nav' | 'aside';
    };

  let {
    as = 'div',
    direction,
    gap,
    align,
    justify,
    wrap,
    class: className,
    children,
    ...rest
  }: Props = $props();
</script>

<svelte:element
  this={as}
  class={cn(stackVariants({ direction, gap, align, justify, wrap }), className)}
  {...rest}
>
  {@render children?.()}
</svelte:element>
