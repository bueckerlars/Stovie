<script module lang="ts">
  import { defineMeta } from '@storybook/addon-svelte-csf';
  import Slider from './slider.svelte';

  const { Story } = defineMeta({ title: 'ui/Slider', component: Slider, tags: ['autodocs'] });
  let value = $state(45);
</script>

<Story name="Zeit">
  {#snippet template()}
    <div class="w-64">
      <Slider label="Maximale Zeit" min={5} max={180} step={5} bind:value />
      <p class="mt-2 text-body-sm">bis {value} min</p>
    </div>
  {/snippet}
</Story>

<Story name="Deaktiviert">
  {#snippet template()}
    <div class="w-64"><Slider label="Maximale Zeit" value={30} disabled /></div>
  {/snippet}
</Story>
