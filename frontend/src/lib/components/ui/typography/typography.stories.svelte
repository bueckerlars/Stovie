<script module lang="ts">
  import { defineMeta } from '@storybook/addon-svelte-csf';
  import Heading from './heading.svelte';
  import Text from './text.svelte';

  const { Story } = defineMeta({ title: 'ui/Typography', component: Heading });
</script>

<Story name="Scale">
  {#snippet template()}
    <div class="flex flex-col gap-3">
      <Heading variant="display">Omas Apfelkuchen</Heading>
      <Heading variant="h1">Was koche ich heute?</Heading>
      <Heading variant="h2">Zutaten</Heading>
      <Heading variant="h3">Shakshuka mit Feta</Heading>
      <Text variant="lg">Die Tomaten mit etwas Zucker einkochen lassen.</Text>
      <Text>200 g Mehl, 1 Prise Salz</Text>
      <Text variant="sm" tone="muted">Zuletzt gekocht vor 3 Tagen</Text>
      <Text variant="label">Speichern</Text>
      <Text variant="caption" tone="muted">Version 3 · 25 min</Text>
      <Text variant="mono">v3 → v4 · +20 g Butter</Text>
    </div>
  {/snippet}
</Story>
