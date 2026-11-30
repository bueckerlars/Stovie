<script lang="ts">
  import { cn } from '$lib/utils';
  import { icons, type IconName } from './icons';

  type Props = {
    name: IconName;
    /** md = 20 px (UI), lg = 24 px (cook mode), sm = 16 px */
    size?: 'sm' | 'md' | 'lg';
    label?: string;
    class?: string;
  };

  let { name, size = 'md', label, class: className }: Props = $props();

  const Component = $derived(icons[name]);
  const sizes = { sm: 'size-4', md: 'size-5', lg: 'size-6' };
</script>

<Component
  class={cn('shrink-0', sizes[size], className)}
  strokeWidth={1.75}
  aria-hidden={label ? undefined : 'true'}
  aria-label={label}
  role={label ? 'img' : undefined}
/>
