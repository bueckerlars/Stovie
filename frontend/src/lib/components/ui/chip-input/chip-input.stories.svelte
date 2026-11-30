<script module lang="ts">
  import { defineMeta } from '@storybook/addon-svelte-csf';
  import ChipInput from './chip-input.svelte';

  const { Story } = defineMeta({ title: 'ui/ChipInput', component: ChipInput, tags: ['autodocs'] });
</script>

<Story
  name="Tags"
  args={{
    value: ['Pasta', 'Hauptgericht'],
    id: 'tags',
    placeholder: 'Tag hinzufügen',
    suggestions: ['Backen', 'Vegan']
  }}
/>
