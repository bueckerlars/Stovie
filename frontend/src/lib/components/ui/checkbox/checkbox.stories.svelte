<script module lang="ts">
  import { defineMeta } from '@storybook/addon-svelte-csf';
  import Checkbox from './checkbox.svelte';

  const { Story } = defineMeta({ title: 'ui/Checkbox', component: Checkbox, tags: ['autodocs'] });
</script>

<Story name="States">
  {#snippet template()}
    <div class="flex gap-4">
      <Checkbox aria-label="Offen" />
      <Checkbox aria-label="Abgehakt" checked />
      <Checkbox aria-label="Deaktiviert" disabled />
    </div>
  {/snippet}
</Story>
