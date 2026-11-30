<script lang="ts">
  import { capabilities } from './capabilities.svelte';
  import { features } from './features';
  import { slotEntries, type SlotId } from './registry';

  type Props = { id: SlotId; props?: Record<string, unknown> };

  let { id, props = {} }: Props = $props();

  const entries = $derived(slotEntries(features, id, capabilities.current));
</script>

{#each entries as entry (entry.label ?? entry.component)}
  <entry.component {...props} />
{/each}
