<script module lang="ts">
  import { defineMeta } from '@storybook/addon-svelte-csf';
  import { Text } from '../typography';
  import Container from './container.svelte';

  const { Story } = defineMeta({ title: 'ui/Container', component: Container, tags: ['autodocs'] });
</script>

<Story name="Medium">
  {#snippet template()}
    <Container size="md" padded><Text>Inhalt in einer Container-Spalte.</Text></Container>
  {/snippet}
</Story>
