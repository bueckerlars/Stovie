<script module lang="ts">
  import { defineMeta } from '@storybook/addon-svelte-csf';
  import { Heading, Text } from '../typography';
  import Card from './card.svelte';
  import CardSection from './card-section.svelte';

  const { Story } = defineMeta({ title: 'ui/Card', component: Card, tags: ['autodocs'] });
</script>

<Story name="Tones">
  {#snippet template()}
    <div class="grid max-w-3xl gap-4 sm:grid-cols-3">
      {#each ['default', 'butter', 'herb'] as const as tone (tone)}
        <Card {tone}>
          <CardSection part="header"><Heading variant="h3">Notiz</Heading></CardSection>
          <CardSection><Text>Rauchpaprika macht den Unterschied.</Text></CardSection>
        </Card>
      {/each}
    </div>
  {/snippet}
</Story>
