<script lang="ts">
  import TimeMention from './time-mention.svelte';
  import { splitStep, type StartMention } from './timers';

  type Props = {
    text: string;
    /** Makes time mentions clickable (cook view); without it they are only highlighted. */
    onstart?: StartMention;
  };

  let { text, onstart }: Props = $props();
</script>

<!-- Time mentions get the butter highlight; plain text only, never HTML. -->
{#each splitStep(text) as part, i (i)}{#if part.mention && onstart}<TimeMention
      mention={part.mention}
      {onstart}
    />{:else if part.mention}<mark
      class="rounded-sm bg-butter-soft px-1 text-butter-soft-foreground underline decoration-dotted underline-offset-4"
    >
      {part.text}
    </mark>{:else}{part.text}{/if}{/each}
