<script module lang="ts">
  import { defineMeta } from '@storybook/addon-svelte-csf';
  import { Button } from '../ui/button';
  import EmptyState from './empty-state.svelte';

  const { Story } = defineMeta({
    title: 'patterns/EmptyState',
    component: EmptyState,
    tags: ['autodocs']
  });
</script>

<Story name="With action">
  {#snippet template()}
    <EmptyState title="Noch keine Rezepte" description="Fang mit einem Lieblingsrezept an.">
      {#snippet action()}<Button>Neues Rezept</Button>{/snippet}
    </EmptyState>
  {/snippet}
</Story>
