<script lang="ts">
  import type { Snippet } from 'svelte';
  import { Heading, Text } from '../ui/typography';
  import { Stack } from '../ui/stack';

  type Props = {
    title: string;
    description?: string;
    /** Buttons, right aligned on desktop. */
    actions?: Snippet;
  };

  let { title, description, actions }: Props = $props();
</script>

<Stack as="header" direction="row" justify="between" align="center" wrap gap={4}>
  <Stack gap={1}>
    <Heading variant="h1">{title}</Heading>
    {#if description}<Text tone="muted">{description}</Text>{/if}
  </Stack>
  {#if actions}
    <Stack direction="row" gap={3} align="center" wrap>{@render actions()}</Stack>
  {/if}
</Stack>
