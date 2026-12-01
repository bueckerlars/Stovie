<script lang="ts">
  import type { Snippet } from 'svelte';
  import { Heading, Text } from '../ui/typography';
  import { Stack } from '../ui/stack';

  type Props = {
    title: string;
    description?: string;
    /** Buttons, right aligned on desktop. */
    actions?: Snippet;
    /** Optional middle slot (e.g. search): own full-width row on mobile, fills the space on desktop. */
    middle?: Snippet;
  };

  let { title, description, actions, middle }: Props = $props();
</script>

<Stack as="header" direction="row" justify="between" align="center" wrap gap={4}>
  <Stack gap={1}>
    <Heading variant="h1">{title}</Heading>
    {#if description}<Text tone="muted">{description}</Text>{/if}
  </Stack>
  {#if middle}
    <Stack class="order-last w-full sm:order-none sm:w-auto sm:max-w-md sm:flex-1">
      {@render middle()}
    </Stack>
  {/if}
  {#if actions}
    <Stack direction="row" gap={3} align="center" wrap>{@render actions()}</Stack>
  {/if}
</Stack>
