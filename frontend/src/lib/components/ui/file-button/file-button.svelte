<script lang="ts">
  import type { Snippet } from 'svelte';
  import { Button, type ButtonSize, type ButtonVariant } from '../button';

  type Props = {
    /** Accessible name of the file input. */
    label: string;
    accept?: string;
    onfile: (file: File) => void;
    variant?: ButtonVariant;
    size?: ButtonSize;
    children: Snippet;
  };

  let { label, accept = 'image/*', onfile, variant, size, children }: Props = $props();

  let input = $state<HTMLInputElement>();

  function change() {
    const file = input?.files?.[0];
    input!.value = ''; // so that the same file can be picked again
    if (file) onfile(file);
  }
</script>

<input bind:this={input} type="file" {accept} class="hidden" aria-label={label} onchange={change} />
<Button {variant} {size} onclick={() => input?.click()}>{@render children()}</Button>
