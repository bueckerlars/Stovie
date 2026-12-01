<script module lang="ts">
  import { defineMeta } from '@storybook/addon-svelte-csf';
  import SegmentedControl from './segmented-control.svelte';

  const { Story } = defineMeta({
    title: 'ui/SegmentedControl',
    component: SegmentedControl,
    tags: ['autodocs']
  });
  let scope = $state('all');
  let view = $state('grid');
</script>

<Story name="Text">
  {#snippet template()}
    <SegmentedControl
      bind:value={scope}
      label="Rezepte anzeigen"
      options={[
        { value: 'all', label: 'Alle' },
        { value: 'mine', label: 'Meine' }
      ]}
    />
  {/snippet}
</Story>

<Story name="Icon only">
  {#snippet template()}
    <SegmentedControl
      bind:value={view}
      label="Ansicht"
      options={[
        { value: 'grid', label: 'Raster', icon: 'layout-grid', iconOnly: true },
        { value: 'list', label: 'Liste', icon: 'list', iconOnly: true }
      ]}
    />
  {/snippet}
</Story>
