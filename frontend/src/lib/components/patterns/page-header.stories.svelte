<script module lang="ts">
  import { defineMeta } from '@storybook/addon-svelte-csf';
  import { Button } from '../ui/button';
  import PageHeader from './page-header.svelte';

  const { Story } = defineMeta({
    title: 'patterns/PageHeader',
    component: PageHeader,
    tags: ['autodocs']
  });
</script>

<Story name="With actions">
  {#snippet template()}
    <PageHeader title="Sammlung" description="54 Rezepte im Haushalt">
      {#snippet actions()}<Button variant="outline">Per Link importieren</Button><Button>
          Neues Rezept
        </Button>{/snippet}
    </PageHeader>
  {/snippet}
</Story>
