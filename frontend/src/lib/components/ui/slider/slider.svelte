<script lang="ts">
  import { Slider as SliderPrimitive } from 'bits-ui';
  import { cn } from '$lib/utils';

  // Single-thumb slider. `label` names the thumb for assistive tech (required, there is no visible label).
  type Props = Omit<
    Extract<SliderPrimitive.RootProps, { type: 'single' }>,
    'type' | 'value' | 'children'
  > & {
    value?: number;
    label: string;
    /** Spoken value, e.g. "45 Minuten". Defaults to the number. */
    valueText?: (value: number) => string;
    /** Neutral look for "no value chosen yet" (the thumb still sits somewhere). */
    unset?: boolean;
  };

  let {
    class: className,
    ref = $bindable(null),
    value = $bindable(0),
    label,
    valueText,
    unset = false,
    min = 0,
    max = 100,
    ...rest
  }: Props = $props();
</script>

<SliderPrimitive.Root
  bind:ref
  bind:value
  type="single"
  {min}
  {max}
  class={cn(
    'relative flex h-6 w-full touch-none items-center select-none data-[disabled]:opacity-50',
    className
  )}
  {...rest}
>
  <span class="relative h-1.5 w-full grow overflow-hidden rounded-full bg-input/50">
    <SliderPrimitive.Range class={cn('absolute h-full', unset ? 'bg-transparent' : 'bg-herb')} />
  </span>
  <SliderPrimitive.Thumb
    index={0}
    aria-label={label}
    aria-valuetext={valueText?.(value)}
    class={cn(
      'block size-6 cursor-grab rounded-full border-2 bg-popover shadow-sm active:cursor-grabbing disabled:cursor-not-allowed',
      unset ? 'border-input' : 'border-herb'
    )}
  />
</SliderPrimitive.Root>
