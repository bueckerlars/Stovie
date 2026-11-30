<script module lang="ts">
  import { defineMeta } from '@storybook/addon-svelte-csf';
  import { Button } from '../ui/button';
  import { Text } from '../ui/typography';
  import ResponsiveDialog from './responsive-dialog.svelte';

  const { Story } = defineMeta({ title: 'patterns/ResponsiveDialog', component: ResponsiveDialog });
</script>

<Story name="Dialog on desktop, sheet on phone">
  {#snippet template()}
    <ResponsiveDialog open title="Person einladen" description="Den Link per Messenger schicken.">
      <Text>Einladung als Mitglied, sieben Tage gültig.</Text>
      {#snippet footer()}<Button>Link erstellen</Button>{/snippet}
    </ResponsiveDialog>
  {/snippet}
</Story>
