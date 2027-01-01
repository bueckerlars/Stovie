<script lang="ts" module>
  const TONES = {
    primary: 'bg-primary text-primary-foreground',
    herb: 'bg-herb text-herb-foreground',
    plum: 'bg-plum text-primary-foreground',
    blue: 'bg-ring text-primary-foreground',
    destructive: 'bg-destructive text-destructive-foreground',
    neutral: 'bg-muted-foreground text-card'
  };
  export type IconTone = keyof typeof TONES;
</script>

<script lang="ts">
  import { cn } from '$lib/utils';
  import Icon from './icon.svelte';
  import type { IconName } from './icons';

  type Props = { name: IconName; tone: IconTone };

  let { name, tone }: Props = $props();
</script>

<span class={cn('flex size-7 shrink-0 items-center justify-center rounded-sm', TONES[tone])}>
  <Icon {name} size="sm" />
</span>
