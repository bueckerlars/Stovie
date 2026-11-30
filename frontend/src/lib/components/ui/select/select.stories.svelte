<script module lang="ts">
  import { defineMeta } from '@storybook/addon-svelte-csf';
  import Select from './select.svelte';

  const { Story } = defineMeta({ title: 'ui/Select', component: Select, tags: ['autodocs'] });
</script>

<Story name="Sortieren">
  {#snippet template()}
    <div class="max-w-xs">
      <Select aria-label="Sortieren">
        <option>Relevanz</option>
        <option>Zuletzt hinzugefügt</option>
        <option>A–Z</option>
        <option>Zuletzt angesehen</option>
      </Select>
    </div>
  {/snippet}
</Story>
