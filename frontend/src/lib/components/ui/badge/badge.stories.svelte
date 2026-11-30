<script module lang="ts">
  import { defineMeta } from '@storybook/addon-svelte-csf';
  import Badge from './badge.svelte';

  const { Story } = defineMeta({ title: 'ui/Badge', component: Badge, tags: ['autodocs'] });
</script>

<Story name="Variants">
  {#snippet template()}
    <div class="flex flex-wrap gap-2">
      {#each ['default', 'primary', 'herb', 'butter', 'plum', 'destructive'] as const as variant (variant)}
        <Badge {variant}>{variant}</Badge>
      {/each}
    </div>
  {/snippet}
</Story>
