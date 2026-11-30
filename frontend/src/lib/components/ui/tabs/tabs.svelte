<script lang="ts">
  import type { Snippet } from 'svelte';
  import { Tabs as TabsPrimitive } from 'bits-ui';

  type Props = {
    value: string;
    items: { value: string; label: string }[];
    label: string;
    /** Renders the content of the active tab. */
    panel: Snippet<[string]>;
  };

  let { value = $bindable(), items, label, panel }: Props = $props();
</script>

<TabsPrimitive.Root bind:value class="flex flex-col gap-6">
  <TabsPrimitive.List
    aria-label={label}
    class="flex max-w-full gap-1 self-start overflow-x-auto rounded-lg bg-muted p-1"
  >
    {#each items as item (item.value)}
      <TabsPrimitive.Trigger
        value={item.value}
        class="h-8 shrink-0 rounded-md px-3.5 text-label font-medium text-muted-foreground data-[state=active]:bg-card data-[state=active]:font-semibold data-[state=active]:text-foreground data-[state=active]:shadow-sm"
      >
        {item.label}
      </TabsPrimitive.Trigger>
    {/each}
  </TabsPrimitive.List>
  {#each items as item (item.value)}
    <TabsPrimitive.Content value={item.value}>
      <!-- bits keeps inactive content mounted (hidden): render it lazily so panels load on demand. -->
      {#if value === item.value}{@render panel(item.value)}{/if}
    </TabsPrimitive.Content>
  {/each}
</TabsPrimitive.Root>
