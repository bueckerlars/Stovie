<script lang="ts">
  import type { Snippet } from 'svelte';
  import { Label } from '../ui/label';
  import { Text } from '../ui/typography';

  type Props = {
    label: string;
    id: string;
    help?: string;
    error?: string;
    /** Receives the ids/aria attributes to spread on the control. */
    children: Snippet<
      [{ id: string; 'aria-describedby': string | undefined; 'aria-invalid': boolean }]
    >;
  };

  let { label, id, help, error, children }: Props = $props();

  const messageId = $derived(`${id}-message`);
</script>

<div class="flex flex-col gap-1.5">
  <Label for={id}>{label}</Label>
  {@render children({
    id,
    'aria-describedby': help || error ? messageId : undefined,
    'aria-invalid': Boolean(error)
  })}
  {#if error}
    <Text id={messageId} variant="sm" tone="destructive">{error}</Text>
  {:else if help}
    <Text id={messageId} variant="sm" tone="muted">{help}</Text>
  {/if}
</div>
