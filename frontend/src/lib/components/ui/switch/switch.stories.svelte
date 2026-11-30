<script module lang="ts">
  import { defineMeta } from '@storybook/addon-svelte-csf';
  import Switch from './switch.svelte';

  const { Story } = defineMeta({ title: 'ui/Switch', component: Switch, tags: ['autodocs'] });
</script>

<Story name="States">
  {#snippet template()}
    <div class="flex gap-4">
      <Switch aria-label="Aus" />
      <Switch aria-label="An" checked />
      <Switch aria-label="Deaktiviert" disabled />
    </div>
  {/snippet}
</Story>
