<script lang="ts">
  import { goto } from '$app/navigation';
  import { resolve } from '$app/paths';
  import type { Snippet } from 'svelte';
  import { api, errorMessage, type ImportJobDetail } from '$lib/api';
  import { Alert } from '$lib/components/ui/alert';
  import { Button } from '$lib/components/ui/button';
  import { Container } from '$lib/components/ui/container';
  import { Link } from '$lib/components/ui/link';
  import { Stack } from '$lib/components/ui/stack';
  import { Text } from '$lib/components/ui/typography';
  import { ErrorState, PageHeader } from '$lib/components/patterns';
  import { newRecipeHref, statusLabel } from './labels';
  import SourcePanel from './source-panel.svelte';

  const POLL_MS = 1500;

  /** Waits for the worker, then renders `ready` with the job in review. */
  type Props = { id: string; ready: Snippet<[ImportJobDetail]> };

  let { id, ready }: Props = $props();

  let job = $state<ImportJobDetail | null>(null);
  let error = $state('');
  let busy = $state(false);

  async function poll() {
    try {
      job = await api.importing.job(id);
      error = '';
    } catch (e) {
      error = errorMessage(e);
    }
  }

  $effect(() => {
    void poll();
    const timer = setInterval(() => {
      if (job?.status === 'queued' || job?.status === 'extracting') void poll();
    }, POLL_MS);
    return () => clearInterval(timer);
  });

  async function retry() {
    busy = true;
    try {
      await api.importing.retry(id);
      await poll();
    } catch (e) {
      error = errorMessage(e);
    } finally {
      busy = false;
    }
  }

  async function discard() {
    busy = true;
    try {
      await api.importing.discard(id);
      await goto(resolve('/'));
    } catch (e) {
      error = errorMessage(e);
      busy = false;
    }
  }
</script>

<svelte:head><title>Import · Stovie</title></svelte:head>

{#if job?.status === 'review'}
  {@render ready(job)}
{:else}
  <Container padded>
    <Stack gap={6}>
      <PageHeader title="Neues Rezept" />
      {#if job && error}<Alert>{error}</Alert>{/if}
      {#if !job && error}
        <ErrorState message={error} onretry={poll} />
      {:else if job?.status === 'failed'}
        <Alert>{job.error?.detail ?? 'Der Import ist fehlgeschlagen.'}</Alert>
        <Stack direction="row" gap={3}>
          <Button onclick={retry} disabled={busy}>Erneut versuchen</Button>
          {#if job.replaces}
            <Button variant="secondary" href={newRecipeHref(job.replaces)}>
              Zurück zum Entwurf
            </Button>
          {/if}
          <Button variant="ghost" onclick={discard} disabled={busy}>Verwerfen</Button>
        </Stack>
        <Text variant="sm" tone="muted">
          {job.source_type === 'generate' ? 'Deine Vorgaben bleiben' : 'Das Original bleibt'} erhalten,
          bis du den Import verwirfst.
        </Text>
        <SourcePanel {job} />
      {:else if job?.status === 'done' && job.recipe_id}
        <Text>
          Dieser Import ist schon gespeichert.
          <Link href={resolve('/recipes/[id]', { id: job.recipe_id })}>Zum Rezept</Link>
        </Text>
      {:else}
        <Text role="status" tone="muted">{job ? statusLabel(job) : 'Import wird geladen …'}</Text>
        <Text variant="sm" tone="muted">
          Du kannst die Seite verlassen; das Rezept wartet dann unter „Offene Importe“.
        </Text>
      {/if}
    </Stack>
  </Container>
{/if}
