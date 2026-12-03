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

<!-- With a middle slot, desktop uses equal side columns: the middle stays put whatever the title. -->
<Stack
  as="header"
  direction="row"
  justify="between"
  align="center"
  wrap
  gap={4}
  class={middle
    ? 'lg:grid lg:grid-cols-[minmax(11.5rem,1fr)_minmax(0,28rem)_minmax(11.5rem,1fr)]'
    : ''}
>
  <Stack gap={1}>
    <Heading variant="h1">{title}</Heading>
    {#if description}<Text tone="muted">{description}</Text>{/if}
  </Stack>
  {#if middle}
    <Stack class="order-last w-full lg:order-none">
      {@render middle()}
    </Stack>
  {/if}
  {#if actions}
    <Stack direction="row" gap={3} align="center" wrap class={middle ? 'lg:justify-self-end' : ''}>
      {@render actions()}
    </Stack>
  {/if}
</Stack>
