<script lang="ts">
  import { splitStep } from './timers';

  type Props = { text: string };

  let { text }: Props = $props();
</script>

<!-- Time mentions get the butter highlight; plain text only, never HTML. -->
{#each splitStep(text) as part, i (i)}{#if part.mention}<mark
      class="rounded-sm bg-butter-soft px-1 text-butter-soft-foreground underline decoration-dotted underline-offset-4"
    >
      {part.text}
    </mark>{:else}{part.text}{/if}{/each}
