<script lang="ts" module>
  import { tv, type VariantProps } from 'tailwind-variants';

  export const badgeVariants = tv({
    base: 'inline-flex items-center gap-1 rounded-sm px-2 py-0.5 text-caption',
    variants: {
      variant: {
        default: 'bg-muted text-muted-foreground',
        primary: 'bg-primary-soft text-primary-soft-foreground',
        herb: 'bg-herb-soft text-herb-soft-foreground',
        butter: 'bg-butter-soft text-butter-soft-foreground',
        plum: 'bg-plum-soft text-plum-soft-foreground',
        destructive: 'bg-destructive text-destructive-foreground'
      }
    },
    defaultVariants: { variant: 'default' }
  });

  export type BadgeVariant = VariantProps<typeof badgeVariants>['variant'];
</script>

<script lang="ts">
  import type { HTMLAttributes } from 'svelte/elements';
  import { cn } from '$lib/utils';

  type Props = HTMLAttributes<HTMLSpanElement> & { variant?: BadgeVariant };

  let { class: className, variant = 'default', children, ...rest }: Props = $props();
</script>

<span class={cn(badgeVariants({ variant }), className)} {...rest}>{@render children?.()}</span>
