<script lang="ts">
  import type { Snippet } from 'svelte';
  import { Card, CardSection } from '../ui/card';
  import { Heading, Text } from '../ui/typography';

  /** Leave the title out where the page heading already says it. */
  type Props = { title?: string; description?: string; actions?: Snippet; children: Snippet };

  let { title, description, actions, children }: Props = $props();
</script>

{#snippet text()}
  {#if description}
    <Text variant="sm" tone="muted" class={title ? '' : 'min-w-0 flex-1 basis-64'}>
      {description}
    </Text>
  {/if}
{/snippet}

<Card>
  {#if title || description || actions}
    <CardSection part="header">
      <div class="flex flex-wrap items-center justify-between gap-3">
        {#if title}<Heading variant="h3">{title}</Heading>{:else}{@render text()}{/if}
        {#if actions}{@render actions()}{/if}
      </div>
      {#if title}{@render text()}{/if}
    </CardSection>
  {/if}
  <CardSection>{@render children()}</CardSection>
</Card>
