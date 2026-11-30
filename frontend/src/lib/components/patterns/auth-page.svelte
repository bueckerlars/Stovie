<script lang="ts">
  import type { Snippet } from 'svelte';
  import { Container } from '../ui/container';
  import { Icon } from '../ui/icon';
  import { Stack } from '../ui/stack';
  import { Heading, Text } from '../ui/typography';

  type Props = {
    title: string;
    description?: string;
    children: Snippet;
    /** Line under the form, e.g. "Schon ein Konto? Anmelden". */
    footer?: Snippet;
  };

  let { title, description, children, footer }: Props = $props();
</script>

<!-- Page without app shell: login, setup, register, reset (design: "Einladung annehmen"). -->
<main class="min-h-dvh bg-background py-12 lg:py-20">
  <Container size="sm" class="max-w-sm">
    <Stack gap={8}>
      <Stack gap={3} align="center" class="text-center">
        <span
          class="flex size-16 items-center justify-center rounded-xl bg-primary text-primary-foreground"
        >
          <Icon name="chef-hat" size="lg" />
        </span>
        <Heading variant="h1">{title}</Heading>
        {#if description}<Text tone="muted">{description}</Text>{/if}
      </Stack>
      {@render children()}
      {#if footer}<Text tone="muted" class="text-center">{@render footer()}</Text>{/if}
    </Stack>
  </Container>
</main>
