<script module lang="ts">
  import { defineMeta } from '@storybook/addon-svelte-csf';
  import Icon from './icon.svelte';
  import { icons } from './icons';

  const { Story } = defineMeta({ title: 'ui/Icon', component: Icon, tags: ['autodocs'] });
</script>

<Story name="All icons">
  {#snippet template()}
    <div class="flex flex-wrap gap-4 text-foreground">
      {#each Object.keys(icons) as name (name)}
        <Icon name={name as keyof typeof icons} size="lg" />
      {/each}
    </div>
  {/snippet}
</Story>
