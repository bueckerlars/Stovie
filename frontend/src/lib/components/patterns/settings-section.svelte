<script lang="ts">
  import type { Snippet } from 'svelte';
  import { Card, CardSection } from '../ui/card';
  import { Heading, Text } from '../ui/typography';

  type Props = { title: string; description?: string; actions?: Snippet; children: Snippet };

  let { title, description, actions, children }: Props = $props();
</script>

<Card>
  <CardSection part="header">
    <div class="flex flex-wrap items-center justify-between gap-3">
      <Heading variant="h3">{title}</Heading>
      {#if actions}{@render actions()}{/if}
    </div>
    {#if description}<Text variant="sm" tone="muted">{description}</Text>{/if}
  </CardSection>
  <CardSection>{@render children()}</CardSection>
</Card>
