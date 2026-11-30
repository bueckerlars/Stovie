<script module lang="ts">
  import { defineMeta } from '@storybook/addon-svelte-csf';
  import Tabs from './tabs.svelte';

  const { Story } = defineMeta({ title: 'ui/Tabs', component: Tabs, tags: ['autodocs'] });
  const items = [
    { value: 'a', label: 'Haushalt' },
    { value: 'b', label: 'Mein Konto' },
    { value: 'c', label: 'Sitzungen' }
  ];
</script>

<Story name="Default">
  {#snippet template()}
    <Tabs value="a" {items} label="Bereiche">
      {#snippet panel(value)}<p>Inhalt von {value}</p>{/snippet}
    </Tabs>
  {/snippet}
</Story>
