<script lang="ts">
  import type { HTMLAttributes } from 'svelte/elements';
  import { cn } from '$lib/utils';

  type Props = HTMLAttributes<HTMLElement> & {
    as?: 'p' | 'span' | 'div' | 'small' | 'dt' | 'dd';
    variant?: 'body' | 'lg' | 'sm' | 'label' | 'caption' | 'mono' | 'cook';
    tone?: 'default' | 'muted' | 'primary' | 'herb' | 'destructive';
  };

  let {
    as = 'p',
    variant = 'body',
    tone = 'default',
    class: className,
    children,
    ...rest
  }: Props = $props();

  const variants = {
    body: 'text-body',
    lg: 'text-body-lg',
    sm: 'text-body-sm',
    label: 'text-label',
    caption: 'text-caption uppercase',
    mono: 'font-mono text-mono',
    cook: 'text-cook'
  };
  const tones = {
    default: 'text-foreground',
    muted: 'text-muted-foreground',
    primary: 'text-primary',
    herb: 'text-herb-soft-foreground',
    destructive: 'text-destructive'
  };
</script>

<svelte:element this={as} class={cn(variants[variant], tones[tone], className)} {...rest}>
  {@render children?.()}
</svelte:element>
