<script lang="ts">
  import { api, type ImportSource, type Recipe } from '$lib/api';
  import { Card, CardSection } from '$lib/components/ui/card';
  import { Stack } from '$lib/components/ui/stack';
  import { Heading } from '$lib/components/ui/typography';
  import SourceList from './source-list.svelte';

  /** Slot `recipe.detail.aside`: what the recipe was imported from. */
  type Props = { recipe: Recipe };

  let { recipe }: Props = $props();

  let sources = $state<ImportSource[]>([]);

  $effect(() => {
    api.importing
      .recipeSources(recipe.id)
      .then((list) => (sources = list))
      .catch(() => (sources = []));
  });
</script>

{#if sources.length}
  <Card>
    <CardSection>
      <Stack gap={3}>
        <Heading variant="h3">Original</Heading>
        <SourceList {sources} />
      </Stack>
    </CardSection>
  </Card>
{/if}
