<script lang="ts">
  import { fly } from 'svelte/transition';
  import { motion } from '$lib/utils/motion';
  import { Button } from '../button';
  import { Icon } from '../icon';

  type Props = {
    value: number;
    min?: number;
    max?: number;
    /** Group label, e.g. "Portionen". */
    label: string;
    /** Visible value text, e.g. "4 Portionen". */
    format?: (value: number) => string;
    onchange: (value: number) => void;
  };

  let { value, min = 1, max = 1000, label, format = String, onchange }: Props = $props();
</script>

<div role="group" aria-label={label} class="inline-flex items-center gap-2">
  <Button
    variant="outline"
    size="icon"
    aria-label={`Weniger ${label}`}
    disabled={value <= min}
    onclick={() => onchange(value - 1)}
  >
    <Icon name="minus" />
  </Button>
  <span class="min-w-24 text-center text-label tabular-nums" aria-live="polite">
    {#key value}
      <span class="inline-block" in:fly={{ y: 8, duration: motion(220) }}>{format(value)}</span>
    {/key}
  </span>
  <Button
    variant="outline"
    size="icon"
    aria-label={`Mehr ${label}`}
    disabled={value >= max}
    onclick={() => onchange(value + 1)}
  >
    <Icon name="plus" />
  </Button>
</div>
