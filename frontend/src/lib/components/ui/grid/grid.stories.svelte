<script module lang="ts">
  import { defineMeta } from '@storybook/addon-svelte-csf';
  import { Card, CardSection } from '../card';
  import Grid from './grid.svelte';

  const { Story } = defineMeta({ title: 'ui/Grid', component: Grid, tags: ['autodocs'] });
</script>

<Story name="Auto-fill">
  {#snippet template()}
    <Grid>
      {#each [1, 2, 3, 4, 5] as n (n)}
        <Card><CardSection>Karte {n}</CardSection></Card>
      {/each}
    </Grid>
  {/snippet}
</Story>
