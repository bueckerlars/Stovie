<script lang="ts">
  import { api, errorMessage, type Share } from '$lib/api';
  import { Alert } from '$lib/components/ui/alert';
  import { Button } from '$lib/components/ui/button';
  import { Stack } from '$lib/components/ui/stack';
  import { Text } from '$lib/components/ui/typography';
  import { ResponsiveDialog } from '$lib/components/patterns';
  import ShareForm from './share-form.svelte';
  import ShareRow from './share-row.svelte';
  import { isActive } from './share-model';

  type Props = { open: boolean; recipeId: string; recipeTitle: string };

  let { open = $bindable(false), recipeId, recipeTitle }: Props = $props();

  let shares = $state<Share[]>([]);
  let error = $state('');
  let loaded = $state(false);
  let showOld = $state(false);

  const current = $derived(shares.filter((s) => isActive(s)));
  const old = $derived(shares.filter((s) => !isActive(s)));

  $effect(() => {
    if (!open) return;
    error = '';
    api.shares
      .list(recipeId)
      .then((page) => (shares = page.items))
      .catch((e) => (error = errorMessage(e)))
      .finally(() => (loaded = true));
  });

  const replace = (next: Share) => (shares = shares.map((s) => (s.id === next.id ? next : s)));
</script>

<ResponsiveDialog
  bind:open
  title="Rezept teilen"
  description={`Links zu „${recipeTitle}“. Wer einen Link hat, sieht immer die aktuelle Fassung.`}
>
  <Stack gap={6} class="max-h-[70dvh] overflow-y-auto px-1 py-1">
    {#if error}<Alert>{error}</Alert>{/if}
    {#if !loaded}
      <Text tone="muted" role="status">Links werden geladen …</Text>
    {:else if current.length === 0}
      <Text tone="muted">Noch kein Link. Erstelle unten den ersten.</Text>
    {:else}
      <Stack as="ul" gap={4} aria-label="Aktive Links">
        {#each current as share (share.id)}
          <ShareRow {share} onchange={replace} />
        {/each}
      </Stack>
    {/if}

    {#if old.length > 0}
      <Stack gap={3}>
        <Button
          variant="ghost"
          size="sm"
          class="w-fit"
          aria-expanded={showOld}
          onclick={() => (showOld = !showOld)}
        >
          Widerrufen oder abgelaufen ({old.length})
        </Button>
        {#if showOld}
          <Stack as="ul" gap={4} aria-label="Widerrufene Links">
            {#each old as share (share.id)}
              <ShareRow {share} onchange={replace} />
            {/each}
          </Stack>
        {/if}
      </Stack>
    {/if}

    <ShareForm {recipeId} oncreated={(share) => (shares = [share, ...shares])} />
  </Stack>
</ResponsiveDialog>
