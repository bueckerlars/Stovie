<script lang="ts">
  import { RadioGroup as RadioGroupPrimitive } from 'bits-ui';
  import { cn } from '$lib/utils';

  type Props = Omit<RadioGroupPrimitive.ItemProps, 'children'> & {
    label: string;
    description?: string;
  };

  let { label, description, class: className, ...rest }: Props = $props();
</script>

<!-- Card style option (design: "Registrierung"). The whole card is the radio. -->
<RadioGroupPrimitive.Item
  class={cn(
    'flex min-w-44 flex-1 basis-44 flex-col items-start gap-0.5 rounded-md border border-border bg-card p-3 text-left transition-colors disabled:opacity-50 data-[state=checked]:border-primary data-[state=checked]:bg-primary-soft data-[state=checked]:text-primary-soft-foreground',
    className
  )}
  {...rest}
>
  <span class="text-label">{label}</span>
  {#if description}<span class="text-body-sm opacity-80">{description}</span>{/if}
</RadioGroupPrimitive.Item>
