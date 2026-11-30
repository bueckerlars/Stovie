<script lang="ts">
  import type { Snippet } from 'svelte';
  import { MediaQuery } from 'svelte/reactivity';
  import { Dialog, DialogContent, DialogDescription, DialogPart, DialogTitle } from '../ui/dialog';
  import { SheetContent } from '../ui/sheet';

  type Props = {
    open: boolean;
    title: string;
    description?: string;
    children: Snippet;
    footer?: Snippet;
  };

  let { open = $bindable(false), title, description, children, footer }: Props = $props();

  // Dialog from 640 px (tablet and up), bottom sheet on phones (spec 5.4).
  const desktop = new MediaQuery('min-width: 640px');
</script>

{#snippet body()}
  <DialogPart part="header">
    <DialogTitle>{title}</DialogTitle>
    {#if description}<DialogDescription>{description}</DialogDescription>{/if}
  </DialogPart>
  {@render children()}
  {#if footer}<DialogPart part="footer">{@render footer()}</DialogPart>{/if}
{/snippet}

<Dialog bind:open>
  {#if desktop.current}
    <DialogContent>{@render body()}</DialogContent>
  {:else}
    <SheetContent side="bottom">{@render body()}</SheetContent>
  {/if}
</Dialog>
