<script lang="ts" module>
  import type { IconName } from '../icon';

  export type SegmentedOption = {
    value: string;
    /** Visible text, or the accessible name when `iconOnly`. */
    label: string;
    icon?: IconName;
    iconOnly?: boolean;
  };
</script>

<script lang="ts">
  import { RadioGroup } from 'bits-ui';
  import { cn } from '$lib/utils';
  import { createGlide } from '$lib/utils/glide';
  import { Icon } from '../icon';

  type Props = {
    value: string;
    options: readonly SegmentedOption[];
    /** Accessible name of the radiogroup. */
    label: string;
    class?: string;
  };

  let { value = $bindable(), options, label, class: className }: Props = $props();

  const glide = createGlide();
</script>

<RadioGroup.Root
  bind:value
  aria-label={label}
  orientation="horizontal"
  class={cn(
    'isolate inline-flex h-9 shrink-0 items-center gap-0.5 rounded-full bg-accent p-0.5',
    className
  )}
>
  {#each options as option (option.value)}
    <RadioGroup.Item
      value={option.value}
      aria-label={option.iconOnly ? option.label : undefined}
      class={cn(
        'relative inline-flex h-8 cursor-pointer items-center justify-center gap-1.5 rounded-full text-label whitespace-nowrap text-muted-foreground transition-colors duration-150 hover:text-foreground data-[state=checked]:font-semibold data-[state=checked]:text-foreground motion-reduce:transition-none',
        option.iconOnly ? 'w-9' : 'px-3.5'
      )}
    >
      {#snippet children({ checked })}
        {#if checked}
          <span
            use:glide
            class="absolute inset-0 -z-10 rounded-full bg-card shadow-sm dark:bg-foreground/15"
            aria-hidden="true"
          ></span>
        {/if}
        {#if option.icon}<Icon name={option.icon} size="sm" />{/if}
        {#if !option.iconOnly}{option.label}{/if}
      {/snippet}
    </RadioGroup.Item>
  {/each}
</RadioGroup.Root>
